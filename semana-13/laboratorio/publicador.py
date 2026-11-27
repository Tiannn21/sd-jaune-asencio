"""publicador.py, publica operaciones del dominio del equipo en una cola durable.

Uso (siempre a traves de docker compose run, desde la carpeta semana13)
    docker compose run --rm publicador ENVIAR ana beto "hola"
    docker compose run --rm publicador --n 20 ENVIAR ana beto "persistencia"
    docker compose run --rm -e PERSISTENTE=0 publicador --n 5 USUARIOS

Cada mensaje es un JSON con la forma
    {"id": "UUID", "op": "ENVIAR", "args": ["ana", "beto", "hola"], ...}

Variables de entorno
    COLA         nombre de la cola (por defecto operaciones)
    PERSISTENTE  1 publica mensajes persistentes, 0 transientes (por defecto 1)
"""
import argparse
import os
import time
from uuid import uuid4

from cola import conectar, declarar_cola, env_bool, log, nombre_cola, nombre_nodo, publicar

COLA = nombre_cola(os.environ.get("COLA", "operaciones"))


def main():
    p = argparse.ArgumentParser(description="Publica operaciones en una cola")
    p.add_argument("--n", type=int, default=1, help="cuantas veces repetir la operacion")
    p.add_argument("op", help="USUARIOS, REGISTRAR, ENVIAR o LEER")
    p.add_argument("args", nargs="*", help="argumentos de la operacion")
    a = p.parse_args()

    persistente = env_bool("PERSISTENTE", "1")
    conexion = conectar()
    canal = conexion.channel()
    declarar_cola(canal, COLA)
    canal.confirm_delivery()

    for i in range(1, a.n + 1):
        mensaje = {
            "id": str(uuid4()),
            "op": a.op.upper(),
            "args": a.args,
            "origen": nombre_nodo(),
            "t": time.time(),
        }
        publicar(canal, COLA, mensaje, persistente=persistente)
        log(f"publicado id={mensaje['id']} op={mensaje['op']} args={a.args} persistente={persistente}")

    conexion.close()
    log(f"listo, {a.n} mensaje(s) en la cola '{COLA}'")


if __name__ == "__main__":
    main()
