# cliente.py - Instancia de cliente: deposita, retira o consulta en un nodo
#
# Uso:
#   python src/cliente.py A deposito 100
#   python src/cliente.py B retiro 30
#   python src/cliente.py C consulta
import socket
import sys

import config
import protocolo

OPERACIONES = {"deposito": "DEPOSITO", "retiro": "RETIRO", "consulta": "CONSULTA"}


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in config.NODOS or sys.argv[2] not in OPERACIONES:
        print("Uso: python src/cliente.py <A|B|C> <deposito|retiro|consulta> [monto]")
        sys.exit(1)

    nodo = sys.argv[1]
    tipo = OPERACIONES[sys.argv[2]]
    monto = int(sys.argv[3]) if len(sys.argv) > 3 else 0

    mensaje = protocolo.crear_mensaje(tipo, monto, 0, "Cliente")
    try:
        with socket.create_connection(config.NODOS[nodo], timeout=config.TIMEOUT * 3) as conexion:
            protocolo.enviar(conexion, mensaje)
            respuesta = protocolo.recibir(conexion.makefile("r", encoding="utf-8"))
    except OSError as error:
        print(f"No se pudo contactar al Nodo {nodo}: {error}")
        sys.exit(1)

    print(f"Nodo {nodo} -> {tipo} {monto}: {respuesta['Estado']} | saldo = {respuesta['Saldo']}")
    if "Replicas_OK" in respuesta:
        print(f"Réplica confirmada por: {respuesta['Replicas_OK']}")


if __name__ == "__main__":
    main()
