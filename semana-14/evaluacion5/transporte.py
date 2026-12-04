"""Conexiones internas del despliegue Ev5 y topología RabbitMQ de la semana 14."""
import grpc
import pika

from topico import declarar_exchange, suscribir

EXCHANGE = "chat"                      # topic exchange durable
COLA = "operaciones"                   # cola durable del procesador (suscriptor durable)
CLAVE_ENLACE = "chat.mensaje.#"        # el procesador recibe todo envío de mensajes
PLAZO = 2.0


def clave_envio(destino):
    """Routing key de un envío, por ejemplo chat.mensaje.beto."""
    return f"chat.mensaje.{destino}"


def preparar_topologia(canal):
    """Declara exchange topic, cola durable y binding. Es idempotente."""
    declarar_exchange(canal, EXCHANGE)
    return suscribir(canal, EXCHANGE, [CLAVE_ENLACE], cola=COLA)


def conectar_grpc():
    return grpc.insecure_channel("grpc:50051")


def conectar_broker():
    parametros = pika.ConnectionParameters(
        host="rabbitmq", socket_timeout=2, stack_timeout=3,
        blocked_connection_timeout=2, heartbeat=15,
    )
    return pika.BlockingConnection(parametros)
