"""Conexiones internas del despliegue Ev5."""
import grpc
import pika

from cola import nombre_cola

COLA = nombre_cola("operaciones")
PLAZO = 2.0


def conectar_grpc():
    return grpc.insecure_channel("grpc:50051")


def conectar_broker():
    parametros = pika.ConnectionParameters(
        host="rabbitmq", socket_timeout=2, stack_timeout=3,
        blocked_connection_timeout=2, heartbeat=15,
    )
    return pika.BlockingConnection(parametros)
