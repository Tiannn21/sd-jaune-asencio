"""consumidor.py, demo A del jueves. Lee lo que haya en demo_pedidos y termina
cuando pasan 3 segundos sin mensajes nuevos.

    docker compose run --rm consumidor
"""
from collections import Counter

from cola import conectar, declarar_cola, leer, log

COLA = "demo_pedidos"


def main():
    conexion = conectar()
    canal = conexion.channel()
    pendientes = declarar_cola(canal, COLA).method.message_count
    log(f"la cola '{COLA}' tiene {pendientes} mensajes esperando")
    tipos = Counter()
    for metodo, _, cuerpo in canal.consume(COLA, inactivity_timeout=3):
        if metodo is None:
            break
        m = leer(cuerpo)
        tipos[m["tipo"]] += 1
        log(f"recibi pedido {m['pedido']} ({m['tipo']})")
        canal.basic_ack(metodo.delivery_tag)
    canal.cancel()
    conexion.close()
    log(f"resumen, persistentes={tipos['persistente']} transientes={tipos['transiente']}")


if __name__ == "__main__":
    main()
