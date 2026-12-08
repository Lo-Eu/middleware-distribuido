# protocolo.py - Formato de los mensajes del clúster
import json
import uuid

# Tipos de mensaje permitidos
TIPOS = [
    "DEPOSITO", "RETIRO", "CONSULTA",                     # cliente
    "REPLICA",                                            # sincronización entre nodos
    "PREPARAR", "VOTO_SI", "VOTO_NO", "COMMIT", "ABORT",  # 2PC
    "REGISTRAR", "LISTAR",                                # registro de middleware
    "RESPUESTA",                                          # respuestas
]


def crear_mensaje(tipo, monto, timestamp, nodo_origen, id_transaccion=None):
    """Crea un mensaje con los 5 campos de control que exige la ficha."""
    if tipo not in TIPOS:
        raise ValueError("Tipo de mensaje no válido: " + tipo)
    if id_transaccion is None:
        id_transaccion = str(uuid.uuid4())
    return {
        "ID_Transaccion": id_transaccion,
        "Tipo": tipo,
        "Monto": monto,
        "Timestamp_Lamport": timestamp,
        "Nodo_Origen": nodo_origen,
    }


def a_texto(mensaje):
    """Convierte el mensaje en texto JSON para enviarlo por la red."""
    return json.dumps(mensaje) + "\n"


def desde_texto(texto):
    """Convierte el texto recibido de vuelta en un mensaje."""
    return json.loads(texto)


def enviar(conexion, mensaje):
    """Envía un mensaje por un socket ya conectado."""
    conexion.sendall(a_texto(mensaje).encode("utf-8"))


def recibir(archivo):
    """Lee un mensaje completo (una línea). Devuelve None si la conexión se cerró."""
    linea = archivo.readline()
    if not linea:
        return None
    return desde_texto(linea)
