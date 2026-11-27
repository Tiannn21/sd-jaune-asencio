"""tareas.py, demo B del jueves. Publica 12 tareas de duracion desigual
(una larga cada tres) y espera los resultados para mostrar como se repartio
el trabajo entre los workers.

    docker compose run --rm tareas
"""
import time
from collections import defaultdict

from cola import conectar, declarar_cola, leer, log, publicar

DURACIONES = [4, 0.5, 0.5] * 4   # las largas caen en las posiciones 0, 3, 6 y 9


def main():
    conexion = conectar()
    canal = conexion.channel()
    declarar_cola(canal, "demo_tareas")
    declarar_cola(canal, "demo_resultados")
    canal.queue_purge("demo_tareas")
    canal.queue_purge("demo_resultados")
    # espera a que los workers recien recreados terminen de conectarse,
    # si no, el primero en llegar se llevaria todas las tareas
    previo, iguales = -1, 0
    for _ in range(20):
        workers = declarar_cola(canal, "demo_tareas").method.consumer_count
        iguales = iguales + 1 if workers == previo else 0
        if workers > 0 and iguales >= 2:
            break
        previo = workers
        time.sleep(1)
    log(f"workers conectados {workers}. Trabajo total {sum(DURACIONES)} s. Ideal con {workers} workers "
        f"{sum(DURACIONES) / max(workers, 1):.1f} s")

    corrida = str(time.time())
    t0 = time.perf_counter()
    for i, seg in enumerate(DURACIONES):
        publicar(canal, "demo_tareas", {"corrida": corrida, "id": i, "seg": seg})

    carga = defaultdict(list)
    for metodo, _, cuerpo in canal.consume("demo_resultados", inactivity_timeout=60):
        if metodo is None:
            break
        r = leer(cuerpo)
        canal.basic_ack(metodo.delivery_tag)
        if r["corrida"] != corrida:
            continue
        carga[r["worker"]].append(r["seg"])
        if sum(len(v) for v in carga.values()) == len(DURACIONES):
            break
    total = time.perf_counter() - t0
    canal.cancel()
    log("-" * 50)
    for w, segs in sorted(carga.items()):
        log(f"{w:<8} {len(segs):>2} tareas  {sum(segs):5.1f} s ocupado  {'#' * int(sum(segs) * 2)}")
    log("-" * 50)
    log(f"tiempo total {total:.1f} s")
    conexion.close()


if __name__ == "__main__":
    main()
