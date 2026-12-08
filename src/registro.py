# registro.py - Registro de middleware
# Los nodos se inscriben al arrancar (REGISTRAR) y consultan a sus pares (LISTAR).
import socket
import threading

import config
import protocolo


class Registro:
    """Directorio central: guarda en qué dirección y puerto está cada nodo."""

    def __init__(self):
        self.host, self.puerto = config.REGISTRO
        self.nodos = {}
        self.candado = threading.Lock()

    def log(self, texto):
        print(f"[Registro] {texto}", flush=True)

    def iniciar(self):
        """Escucha conexiones y atiende cada una en un hilo propio."""
        servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        servidor.bind((self.host, self.puerto))
        servidor.listen()
        servidor.settimeout(1.0)  # permite apagar con Ctrl + C en Windows
        self.log(f"Registro de middleware escuchando en {self.host}:{self.puerto}")
        try:
            while True:
                try:
                    conexion, _ = servidor.accept()
                except socket.timeout:
                    continue
                conexion.settimeout(None)
                threading.Thread(target=self.atender, args=(conexion,), daemon=True).start()
        except KeyboardInterrupt:
            self.log("Apagando registro")
        finally:
            servidor.close()

    def atender(self, conexion):
        archivo = conexion.makefile("r", encoding="utf-8")
        try:
            while True:
                mensaje = protocolo.recibir(archivo)
                if mensaje is None:
                    break
                protocolo.enviar(conexion, self.procesar(mensaje))
        except (OSError, ValueError) as error:
            self.log(f"Error: {error}")
        finally:
            conexion.close()

    def procesar(self, mensaje):
        respuesta = protocolo.crear_mensaje(
            "RESPUESTA", 0, 0, "Registro", mensaje["ID_Transaccion"]
        )
        if mensaje["Tipo"] == "REGISTRAR":
            nombre = mensaje["Nodo_Origen"]
            with self.candado:
                self.nodos[nombre] = [mensaje["Host"], mensaje["Puerto"]]
            self.log(f"Nodo {nombre} registrado en {mensaje['Host']}:{mensaje['Puerto']}")
            respuesta["Estado"] = "OK"
        elif mensaje["Tipo"] == "LISTAR":
            with self.candado:
                respuesta["Nodos"] = dict(self.nodos)
            respuesta["Estado"] = "OK"
        else:
            respuesta["Estado"] = "ERROR: el registro solo acepta REGISTRAR y LISTAR"
        return respuesta


if __name__ == "__main__":
    Registro().iniciar()
