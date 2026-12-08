# config.py - Configuración del clúster

# Dirección de este computador (loopback)
HOST = "127.0.0.1"

# Registro de middleware: los nodos se inscriben aquí al arrancar
REGISTRO = (HOST, 5000)

# Los 3 nodos y sus puertos (según la ficha)
NODOS = {
    "A": (HOST, 5001),
    "B": (HOST, 5002),
    "C": (HOST, 5003),
}

# Segundos de espera antes de considerar caído a un nodo
TIMEOUT = 3

# Saldo inicial de la cuenta en cada nodo
SALDO_INICIAL = 0
