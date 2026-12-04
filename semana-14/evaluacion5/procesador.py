"""Consume operaciones del chat y confirma después de aplicar Enviar por gRPC."""
import os
import time

import grpc
import pika

import servicio_pb2 as pb
from cola import leer, log
from servicio_pb2_grpc import MensajeriaStub
from transporte import CLAVE_ENLACE, COLA, EXCHANGE, PLAZO, conectar_broker, conectar_grpc, preparar_topologia

PAUSA_ACK = float(os.getenv("PAUSA_ACK", "0"))


def consumir(conexion, chat):
    canal = conexion.channel()
    preparar_topologia(canal)
    canal.basic_qos(prefetch_count=1)

    def entregar(ch, entrega, propiedades, cuerpo):
        try:
            tarea = leer(cuerpo)
            if tarea["op"] != "ENVIAR":
                raise ValueError("operación desconocida")
            origen, destino, texto = tarea["args"]
            solicitud = pb.EnviarSolicitud(id_solicitud=tarea["id"], origen=origen,
                                            destino=destino, texto=texto)
            chat.Enviar(solicitud, timeout=PLAZO)
        except (ValueError, TypeError, KeyError) as error:
            log("Tarea inválida:", error)
            ch.basic_nack(entrega.delivery_tag, requeue=False)
            return
        except grpc.RpcError as error:
            if error.code() in (grpc.StatusCode.INVALID_ARGUMENT, grpc.StatusCode.FAILED_PRECONDITION):
                log("Rechazo del dominio:", error.details(), tarea["id"])
                ch.basic_nack(entrega.delivery_tag, requeue=False)
            else:
                log("gRPC temporalmente indisponible:", error.code(), tarea["id"])
                conexion.sleep(1)
                ch.basic_nack(entrega.delivery_tag, requeue=True)
            return
        log("Aplicado", tarea["id"], "reentregado=", entrega.redelivered)
        if PAUSA_ACK:
            conexion.sleep(PAUSA_ACK)
        ch.basic_ack(entrega.delivery_tag)
        log("ACK", tarea["id"])

    canal.basic_consume(COLA, entregar, auto_ack=False)
    log("Consumiendo", COLA, "enlazada a", EXCHANGE, CLAVE_ENLACE, "con ACK manual y prefetch=1")
    canal.start_consuming()


def main():
    with conectar_grpc() as canal_grpc:
        chat = MensajeriaStub(canal_grpc)
        while True:
            try:
                with conectar_broker() as conexion:
                    consumir(conexion, chat)
            except (pika.exceptions.AMQPConnectionError, OSError) as error:
                log("Reconectando a RabbitMQ:", type(error).__name__)
                time.sleep(1)


if __name__ == "__main__":
    main()
