"""productor.py, demo A del jueves. Publica pedidos en la cola durable demo_pedidos.

    docker compose run --rm productor                    (10 persistentes)
    docker compose run --rm -e PERSISTENTE=0 productor   (10 transientes)
"""
import os
import time

from cola import conectar, declarar_cola, env_bool, log, publicar

COLA = "demo_pedidos"
CANTIDAD = int(os.environ.get("CANTIDAD", "10"))


def main():
    persistente = env_bool("PERSISTENTE", "1")
    tipo = "persistente" if persistente else "transiente"
    conexion = conectar()
    canal = conexion.channel()
    declarar_cola(canal, COLA)
    for i in range(1, CANTIDAD + 1):
        publicar(canal, COLA, {"pedido": f"{tipo[0].upper()}{i:02d}", "tipo": tipo, "t": time.time()},
                 persistente=persistente)
    conexion.close()
    log(f"publique {CANTIDAD} pedidos {tipo}s en '{COLA}'. Nadie los esta leyendo todavia.")


if __name__ == "__main__":
    main()
