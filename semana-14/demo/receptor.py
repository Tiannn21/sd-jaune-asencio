"""receptor.py, demo A del jueves. Reproduce el flujo con un buffer de reproduccion.

El receptor decide reproducir cada paquete exactamente BUFFER_MS despues de
que salio del emisor. Si el paquete llega antes, espera en el buffer. Si
llega despues de su hora de reproduccion, ya no sirve, y eso es un corte
(en una llamada se escucharia como un salto o un silencio).

Cada INFORME_SEG segundos imprime
    cuantos paquetes llegaron, cuantos llegaron tarde (cortes), perdidas,
    jitter segun el RFC 3550 y el retardo medio de la red.

Variables de entorno
    ESCUCHA_PUERTO  puerto UDP (por defecto 6001)
    BUFFER_MS       retardo de reproduccion medido desde la salida (por defecto 60)
    INFORME_SEG     cada cuantos segundos informa (por defecto 2)
"""
import json
import os
import socket
import time

PUERTO = int(os.environ.get("ESCUCHA_PUERTO", "6001"))
BUFFER_MS = float(os.environ.get("BUFFER_MS", "60"))
INFORME_SEG = float(os.environ.get("INFORME_SEG", "2"))


def log(*partes):
    print(f"[{time.strftime('%H:%M:%S')}] [receptor]", *partes, flush=True)


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", PUERTO))
    s.settimeout(0.5)
    log(f"escuchando UDP en {PUERTO}, cada paquete se reproduce {BUFFER_MS:g} ms despues de emitido")

    jitter = 0.0
    anterior = None
    primero = None
    max_seq = -1
    vistos = set()
    llegaron = tarde = desorden = 0
    retardos = []
    ultimo = time.time()
    while True:
        try:
            datos, _ = s.recvfrom(2048)
            llegada = time.time()
            p = json.loads(datos)
            seq, envio = p["seq"], p["t"]
            if primero is None:
                primero = seq
            transito = (llegada - envio) * 1000.0
            retardos.append(transito)
            llegaron += 1
            vistos.add(seq)
            if transito > BUFFER_MS:
                tarde += 1
            if seq < max_seq:
                desorden += 1
            max_seq = max(max_seq, seq)
            if anterior is not None:
                d = (llegada - anterior[0]) - (envio - anterior[1])
                jitter += (abs(d) * 1000.0 - jitter) / 16.0
            anterior = (llegada, envio)
        except socket.timeout:
            pass
        ahora = time.time()
        if ahora - ultimo >= INFORME_SEG and llegaron:
            # se cuenta como perdido lo que falta con mas de 1 s de antiguedad,
            # lo mas reciente puede venir todavia en camino (desordenado)
            limite = max_seq - 50
            perdidos = sum(1 for k in range(primero, limite) if k not in vistos)
            log(f"llegaron {llegaron:>3} | tarde {tarde:>3} ({tarde / llegaron:4.0%}) = cortes"
                f" | perdidos {perdidos:>3} | desorden {desorden:>3}"
                f" | jitter {jitter:5.1f} ms | retardo red medio {sum(retardos) / len(retardos):5.1f} ms"
                f" | reproduce a {BUFFER_MS:g} ms")
            llegaron = tarde = desorden = 0
            retardos = []
            ultimo = ahora


if __name__ == "__main__":
    main()
