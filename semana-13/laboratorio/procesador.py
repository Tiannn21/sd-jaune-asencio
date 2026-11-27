"""Consumidor sin estado: llama al servidor Pyro5 y confirma al terminar.

TRABAJO_SEG y PAUSA_ACK crean ventanas observables para las fallas del lab.
En el uso normal ambas valen cero. AUTO_ACK=1 se usa solo en el contraste.
"""
import os
import signal
import time

import dominio
from cliente_pyro import directorio
from Pyro5.errors import CommunicationError, NamingError
from cola import conectar, declarar_cola, env_bool, leer, log, nombre_cola

COLA = nombre_cola(os.environ.get("COLA", "operaciones"))
PREFETCH = int(os.environ.get("PREFETCH", "1"))
AUTO_ACK = env_bool("AUTO_ACK", "0")
TRABAJO_SEG = float(os.environ.get("TRABAJO_SEG", "0"))
PAUSA_ACK = float(os.environ.get("PAUSA_ACK", "0"))
OPERACIONES_VALIDAS = {"USUARIOS", "REGISTRAR", "ENVIAR", "LEER"}


def procesar(mensaje):
    if TRABAJO_SEG:
        time.sleep(TRABAJO_SEG)
    with directorio() as servidor:
        return servidor.procesar_operacion(mensaje["id"], mensaje["op"], mensaje["args"])


def main():
    conexion = conectar()
    canal = conexion.channel()
    declarar_cola(canal, COLA)
    canal.basic_qos(prefetch_count=PREFETCH)

    def al_recibir(ch, metodo, propiedades, cuerpo):
        try:
            mensaje = leer(cuerpo)
            if not isinstance(mensaje, dict) or mensaje.get("op") not in OPERACIONES_VALIDAS:
                raise ValueError("operación desconocida")
            marca = " (REENTREGADO)" if metodo.redelivered else ""
            log(f"recibido id={mensaje['id']} op={mensaje['op']}{marca}")
            log(f"procesando id={mensaje['id']} ...")
            resultado = procesar(mensaje)
        except (dominio.ErrorDominio, dominio.ErrorParametros, ValueError, TypeError, KeyError) as error:
            log(f"descartado sin reintentar: {error}")
            if not AUTO_ACK:
                ch.basic_nack(delivery_tag=metodo.delivery_tag, requeue=False)
            return
        except (CommunicationError, NamingError) as error:
            log(f"servidor no disponible, se reintentará: {error}")
            if not AUTO_ACK:
                ch.basic_nack(delivery_tag=metodo.delivery_tag, requeue=True)
            time.sleep(1)
            return
        log(f"aplicado id={mensaje['id']} -> {resultado}")
        if PAUSA_ACK:
            time.sleep(PAUSA_ACK)
        if not AUTO_ACK:
            ch.basic_ack(delivery_tag=metodo.delivery_tag)
        log(f"terminado id={mensaje['id']}")

    def detener(*_):
        canal.stop_consuming()

    signal.signal(signal.SIGTERM, detener)
    canal.basic_consume(queue=COLA, on_message_callback=al_recibir, auto_ack=AUTO_ACK)
    log(f"esperando en '{COLA}', prefetch={PREFETCH}, auto_ack={AUTO_ACK}")
    try:
        canal.start_consuming()
    finally:
        if conexion.is_open:
            conexion.close()


if __name__ == "__main__":
    main()
