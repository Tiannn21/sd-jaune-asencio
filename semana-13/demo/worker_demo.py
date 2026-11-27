"""worker_demo.py, demo B del jueves. Toma tareas de demo_tareas, simula el
trabajo con una espera y avisa en demo_resultados.

PREFETCH=0 deja que RabbitMQ le empuje todo lo que quiera (round-robin puro).
PREFETCH=1 le entrega una tarea a la vez (reparto justo).
"""
import os
import signal
import sys
import time

from cola import conectar, declarar_cola, leer, log, nombre_nodo, publicar

PREFETCH = int(os.environ.get("PREFETCH", "1"))


def main():
    conexion = conectar()
    canal = conexion.channel()
    declarar_cola(canal, "demo_tareas")
    declarar_cola(canal, "demo_resultados")
    canal.basic_qos(prefetch_count=PREFETCH)

    def al_recibir(ch, metodo, propiedades, cuerpo):
        t = leer(cuerpo)
        log(f"tarea {t['id']:>2} ({t['seg']} s) {'#' * int(t['seg'] * 2)}")
        time.sleep(t["seg"])
        publicar(ch, "demo_resultados", {"corrida": t["corrida"], "id": t["id"],
                                         "seg": t["seg"], "worker": nombre_nodo()})
        ch.basic_ack(delivery_tag=metodo.delivery_tag)

    signal.signal(signal.SIGTERM, lambda *_: canal.stop_consuming())
    canal.basic_consume(queue="demo_tareas", on_message_callback=al_recibir)
    log(f"worker listo, prefetch={PREFETCH} ({'sin limite, round-robin' if PREFETCH == 0 else 'reparto justo'})")
    try:
        canal.start_consuming()
    finally:
        conexion.close()
        sys.exit(0)


if __name__ == "__main__":
    main()
