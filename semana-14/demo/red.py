"""red.py, demo A del jueves. Simula un tramo de red con retardo variable.

Recibe cada paquete UDP del emisor, lo retiene un tiempo y lo reenvia al
receptor. El tiempo de retencion sale de una distribucion normal
    retardo = RETARDO_MS en promedio, con desviacion JITTER_MS
Como cada paquete se demora distinto, pueden llegar desordenados, igual que
en Internet. Es una version de juguete de lo que hace tc netem (semana 2),
pero escrita en Python para que corra igual en Windows, macOS y Linux.

Variables de entorno
    ESCUCHA_PUERTO  puerto donde recibe (por defecto 6000)
    DESTINO_HOST    receptor (por defecto receptor)
    DESTINO_PUERTO  puerto del receptor (por defecto 6001)
    RETARDO_MS      retardo medio en ms (por defecto 40)
    JITTER_MS       desviacion del retardo en ms (por defecto 0)
    PERDIDA         fraccion de paquetes que se botan, entre 0 y 1 (por defecto 0)
"""
import heapq
import os
import random
import select
import socket
import time

PUERTO = int(os.environ.get("ESCUCHA_PUERTO", "6000"))
DESTINO = (os.environ.get("DESTINO_HOST", "receptor"), int(os.environ.get("DESTINO_PUERTO", "6001")))
RETARDO_MS = float(os.environ.get("RETARDO_MS", "40"))
JITTER_MS = float(os.environ.get("JITTER_MS", "0"))
PERDIDA = float(os.environ.get("PERDIDA", "0"))


def log(*partes):
    print(f"[{time.strftime('%H:%M:%S')}] [red]", *partes, flush=True)


def main():
    entrada = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    entrada.bind(("0.0.0.0", PUERTO))
    salida = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    pendientes = []  # monticulo de (hora_de_salida, n, datos)
    n = reenviados = botados = 0
    ultimo_log = time.time()
    log(f"retardo {RETARDO_MS:g} ms, jitter {JITTER_MS:g} ms, perdida {PERDIDA:.0%}, reenvio a {DESTINO[0]}:{DESTINO[1]}")
    while True:
        ahora = time.time()
        espera = max(0.0, pendientes[0][0] - ahora) if pendientes else 0.5
        listos, _, _ = select.select([entrada], [], [], espera)
        if listos:
            datos, _ = entrada.recvfrom(2048)
            if random.random() < PERDIDA:
                botados += 1
            else:
                retardo = max(0.0, random.gauss(RETARDO_MS, JITTER_MS)) / 1000.0
                n += 1
                heapq.heappush(pendientes, (time.time() + retardo, n, datos))
        ahora = time.time()
        while pendientes and pendientes[0][0] <= ahora:
            _, _, datos = heapq.heappop(pendientes)
            try:
                salida.sendto(datos, DESTINO)
                reenviados += 1
            except OSError:
                botados += 1
        if ahora - ultimo_log >= 10:
            log(f"reenviados {reenviados}, botados {botados}")
            ultimo_log = ahora


if __name__ == "__main__":
    main()
