# nodo.py - Servidor multihilo de un nodo del clúster
import socket
import sys
import threading

import config
import protocolo


class ConexionPar:
    """Conexión TCP persistente hacia otro nodo. Se reconecta sola si se cae."""

    def __init__(self, nombre, host, puerto):
        self.nombre = nombre
        self.host = host
        self.puerto = puerto
        self.conexion = None
        self.archivo = None
        self.candado = threading.Lock()  # un mensaje a la vez por esta conexión

    def solicitar(self, mensaje):
        """Envía un mensaje y espera la respuesta. Devuelve None si el par no responde."""
        with self.candado:
            try:
                if self.conexion is None:
                    self.conexion = socket.create_connection(
                        (self.host, self.puerto), timeout=config.TIMEOUT
                    )
                    self.archivo = self.conexion.makefile("r", encoding="utf-8")
                protocolo.enviar(self.conexion, mensaje)
                respuesta = protocolo.recibir(self.archivo)
                if respuesta is None:
                    raise ConnectionError("el par cerró la conexión")
                return respuesta
            except (OSError, ValueError):
                self.cerrar()
                return None

    def cerrar(self):
        if self.conexion is not None:
            try:
                self.conexion.close()
            except OSError:
                pass
        self.conexion = None
        self.archivo = None


class NodoServidor:
    """Servidor de un nodo: atiende a clientes y a nodos pares al mismo tiempo (multihilo)."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.host, self.puerto = config.NODOS[nombre]
        self.saldo = config.SALDO_INICIAL
        self.candado = threading.Lock()  # evita que dos hilos cambien el saldo a la vez
        self.pares = {}                  # nombre -> ConexionPar
        self.candado_pares = threading.Lock()

    def log(self, texto):
        """Muestra un mensaje con el nombre del nodo."""
        print(f"[Nodo {self.nombre}] {texto}", flush=True)

    # ------------------------------------------------------------------
    # Reloj lógico de Lamport  ->  PENDIENTE: lo implementa Fabián
    # ------------------------------------------------------------------
    def reloj_evento_local(self):
        """Debe sumar 1 al reloj y devolver el nuevo valor."""
        return 0

    def reloj_al_recibir(self, timestamp_mensaje):
        """Debe aplicar L = max(L_receptor, L_mensaje) + 1."""
        return 0

    # ------------------------------------------------------------------
    # Registro de middleware
    # ------------------------------------------------------------------
    def consultar_registro(self, tipo, **extra):
        """Envía REGISTRAR o LISTAR al registro. Devuelve None si no responde."""
        mensaje = protocolo.crear_mensaje(tipo, 0, 0, self.nombre)
        mensaje.update(extra)
        try:
            with socket.create_connection(config.REGISTRO, timeout=config.TIMEOUT) as conexion:
                protocolo.enviar(conexion, mensaje)
                return protocolo.recibir(conexion.makefile("r", encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def obtener_pares(self):
        """Pide al registro las direcciones de los otros nodos (o usa config si no está)."""
        respuesta = self.consultar_registro("LISTAR")
        if respuesta is not None:
            directorio = {n: tuple(d) for n, d in respuesta["Nodos"].items()}
            for nombre in config.NODOS:  # los que aún no se registran
                directorio.setdefault(nombre, config.NODOS[nombre])
        else:
            directorio = dict(config.NODOS)
        with self.candado_pares:
            for nombre, (host, puerto) in directorio.items():
                if nombre != self.nombre and nombre not in self.pares:
                    self.pares[nombre] = ConexionPar(nombre, host, puerto)
            return list(self.pares.values())

    # ------------------------------------------------------------------
    # Servidor multihilo
    # ------------------------------------------------------------------
    def iniciar(self):
        """Abre el socket, se registra y crea un hilo nuevo por cada conexión que llega."""
        servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        servidor.bind((self.host, self.puerto))
        servidor.listen()
        servidor.settimeout(1.0)  # permite apagar con Ctrl + C en Windows
        self.log(f"Escuchando en {self.host}:{self.puerto}")

        if self.consultar_registro("REGISTRAR", Host=self.host, Puerto=self.puerto):
            self.log("Registrado en el registro de middleware")
        else:
            self.log("AVISO: registro no disponible, se usará config.py")

        try:
            while True:
                try:
                    conexion, direccion = servidor.accept()
                except socket.timeout:
                    continue
                conexion.settimeout(None)
                hilo = threading.Thread(
                    target=self.atender, args=(conexion, direccion), daemon=True
                )
                hilo.start()
        except KeyboardInterrupt:
            self.log("Apagando nodo")
        finally:
            servidor.close()

    def atender(self, conexion, direccion):
        """Corre en su propio hilo: atiende todos los mensajes de una conexión."""
        hilo = threading.current_thread().name
        archivo = conexion.makefile("r", encoding="utf-8")
        try:
            while True:
                mensaje = protocolo.recibir(archivo)
                if mensaje is None:
                    break
                self.log(f"{hilo} recibió {mensaje['Tipo']} de {mensaje['Nodo_Origen']}")
                protocolo.enviar(conexion, self.procesar(mensaje))
        except (OSError, ValueError) as error:
            self.log(f"Error con {direccion}: {error}")
        finally:
            conexion.close()

    # ------------------------------------------------------------------
    # Lógica del saldo
    # ------------------------------------------------------------------
    def procesar(self, mensaje):
        """Decide qué hacer según el Tipo del mensaje."""
        tipo = mensaje["Tipo"]
        if tipo in ("DEPOSITO", "RETIRO"):
            return self.operacion_cliente(mensaje)
        if tipo == "REPLICA":
            return self.aplicar_replica(mensaje)
        if tipo == "CONSULTA":
            return self.responder(mensaje, "OK")
        # PREPARAR / COMMIT / ABORT  ->  PENDIENTE: 2PC de Fabián
        return self.responder(mensaje, "ERROR: tipo no soportado todavía")

    def operacion_cliente(self, mensaje):
        """Aplica un depósito o retiro local y lo replica a los otros nodos."""
        monto = mensaje["Monto"]
        cambio = monto if mensaje["Tipo"] == "DEPOSITO" else -monto
        if monto <= 0:
            return self.responder(mensaje, "ERROR: el monto debe ser mayor que 0")

        with self.candado:
            if self.saldo + cambio < 0:
                return self.responder(mensaje, "ERROR: saldo insuficiente")
            self.saldo += cambio
            timestamp = self.reloj_evento_local()
        self.log(f"{mensaje['Tipo']} {monto} aplicado | saldo = {self.saldo}")

        # PENDIENTE (Fabián): aquí el 2PC reemplaza esta réplica directa
        replica = protocolo.crear_mensaje(
            "REPLICA", cambio, timestamp, self.nombre, mensaje["ID_Transaccion"]
        )
        confirmados = []
        for par in self.obtener_pares():
            respuesta = par.solicitar(replica)
            if respuesta is not None and respuesta.get("Estado") == "OK":
                confirmados.append(par.nombre)
            else:
                self.log(f"Nodo {par.nombre} no respondió a la réplica (timeout)")
        self.log(f"Réplica confirmada por: {confirmados or 'ningún nodo'}")

        respuesta = self.responder(mensaje, "OK")
        respuesta["Replicas_OK"] = confirmados
        return respuesta

    def aplicar_replica(self, mensaje):
        """Aplica un cambio que viene de otro nodo."""
        self.reloj_al_recibir(mensaje["Timestamp_Lamport"])
        with self.candado:
            self.saldo += mensaje["Monto"]
        self.log(f"Réplica de Nodo {mensaje['Nodo_Origen']}: {mensaje['Monto']:+} | saldo = {self.saldo}")
        return self.responder(mensaje, "OK")

    def responder(self, mensaje, estado):
        """Arma la respuesta con el mismo ID de la transacción recibida."""
        respuesta = protocolo.crear_mensaje(
            "RESPUESTA", mensaje["Monto"], 0, self.nombre, mensaje["ID_Transaccion"]
        )
        respuesta["Estado"] = estado
        respuesta["Saldo"] = self.saldo
        return respuesta


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in config.NODOS:
        print("Uso: python src/nodo.py A   (o B, o C)")
        sys.exit(1)
    NodoServidor(sys.argv[1]).iniciar()
