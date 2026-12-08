# Middleware Distribuido de Replicación de Datos

Prototipo de un middleware de mensajería replicado que coordina el saldo de una cuenta bancaria entre tres servidores independientes (Nodo A, Nodo B y Nodo C). Los nodos se comunican por sockets TCP persistentes en la máquina loopback (127.0.0.1).

Computación Paralela y Distribuida, Unidades 3 y 4. Universidad Mayor.

## Requisitos

- Python 3.8 o superior.
- No usa librerías externas: solo módulos estándar de Python (`socket`, `threading`, `json`, `uuid`, `sys`). No hay que instalar nada con `pip`.

Para comprobar la versión de Python:

```
python --version
```

## Estructura

```
middleware-distribuido/
├── README.md
└── src/
    ├── config.py      Direcciones y puertos del registro y de los 3 nodos, timeout y saldo inicial
    ├── protocolo.py   Formato JSON de los mensajes y funciones para enviarlos y recibirlos
    ├── registro.py    Registro de middleware (puerto 5000)
    ├── nodo.py        Servidor multihilo de cada nodo (puertos 5001, 5002 y 5003)
    └── cliente.py     Instancia de cliente: deposita, retira o consulta
```

## Puertos

| Componente | Dirección |
|---|---|
| Registro de middleware | 127.0.0.1:5000 |
| Nodo A | 127.0.0.1:5001 |
| Nodo B | 127.0.0.1:5002 |
| Nodo C | 127.0.0.1:5003 |

## Despliegue local

Cada componente se ejecuta en **su propia terminal**, abierta en la carpeta `middleware-distribuido`. Hay que respetar el orden.

### 1. Arrancar el registro de middleware (terminal 1)

```
python src/registro.py
```

Salida esperada:

```
[Registro] Registro de middleware escuchando en 127.0.0.1:5000
```

### 2. Levantar los servidores concurrentes (terminales 2, 3 y 4)

```
python src/nodo.py A
```
```
python src/nodo.py B
```
```
python src/nodo.py C
```

Cada nodo muestra:

```
[Nodo A] Escuchando en 127.0.0.1:5001
[Nodo A] Registrado en el registro de middleware
```

Si el registro no está encendido, el nodo igual arranca y usa las direcciones de `config.py`.

### 3. Ejecutar instancias de cliente (terminal 5)

```
python src/cliente.py A deposito 100
python src/cliente.py B retiro 30
python src/cliente.py C consulta
```

Ejemplo de salida:

```
Nodo A -> DEPOSITO 100: OK | saldo = 100
Réplica confirmada por: ['B', 'C']
```

El nodo que recibe la operación la aplica y la replica a los otros dos. Al consultar cualquier nodo, el saldo debe ser el mismo.

### 4. Detener

En cada terminal, presionar `Ctrl + C`.

## Protocolo de mensajería

Todos los mensajes son objetos JSON que viajan por TCP, uno por línea (terminan en `\n`). Cada mensaje lleva los 5 campos de control:

| Campo | Descripción |
|---|---|
| `ID_Transaccion` | Identificador único de la operación (UUID) |
| `Tipo` | Clase de mensaje (ver tabla siguiente) |
| `Monto` | Cantidad de dinero. En `REPLICA` es positivo para depósitos y negativo para retiros |
| `Timestamp_Lamport` | Marca de tiempo del reloj lógico de Lamport |
| `Nodo_Origen` | Quién envía el mensaje: A, B, C, Cliente o Registro |

Ejemplo:

```json
{"ID_Transaccion": "4e982382-ab1f-476f-95d2-47ffb2dfcbc3", "Tipo": "DEPOSITO", "Monto": 100, "Timestamp_Lamport": 1, "Nodo_Origen": "Cliente"}
```

| Grupo | Tipos |
|---|---|
| Cliente | `DEPOSITO`, `RETIRO`, `CONSULTA` |
| Sincronización | `REPLICA` |
| 2PC | `PREPARAR`, `VOTO_SI`, `VOTO_NO`, `COMMIT`, `ABORT` |
| Registro | `REGISTRAR`, `LISTAR` |
| Respuesta | `RESPUESTA` (agrega `Estado` y `Saldo`) |

## Estado del desarrollo

| Componente | Estado |
|---|---|
| Configuración y protocolo JSON | Listo |
| Registro de middleware | Listo |
| Servidor multihilo con conexiones persistentes entre nodos | Listo |
| Réplica entre nodos con timeout | Listo |
| Cliente | Listo |
| Reloj de Lamport (`reloj_evento_local` y `reloj_al_recibir` en `nodo.py`) | Pendiente |
| Protocolo 2PC (reemplaza la réplica directa en `operacion_cliente`) | Pendiente |
| Simulador de fallos (crash-stop y partición de red) | Pendiente |
