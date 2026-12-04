"""emisor.py, demo A del jueves. Emite un flujo de audio simulado por UDP.

Manda HZ paquetes por segundo (50 por defecto, un paquete cada 20 ms, como
una llamada de voz tipica). Cada paquete lleva su numero de secuencia y la
hora exacta en que salio. No espera respuesta ni reintenta, igual que un
flujo real sobre UDP.

Variables de entorno
    DESTINO_HOST    a quien se le manda (por defecto red, el simulador de red)
    DESTINO_PUERTO  puerto UDP de destino (por defecto 6000)
    HZ              paquetes por segundo (por defecto 50)
"""
import json
import os
import socket
import time

DESTINO = (os.environ.get("DESTINO_HOST", "red"), int(os.environ.get("DESTINO_PUERTO", "6000")))
HZ = float(os.environ.get("HZ", "50"))


def log(*partes):
    print(f"[{time.strftime('%H:%M:%S')}] [emisor]", *partes, flush=True)


def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    log(f"emitiendo {HZ:g} paquetes por segundo hacia {DESTINO[0]}:{DESTINO[1]} por UDP")
    t0 = time.time()
    i = 0
    fallidos = 0
    while True:
        espera = t0 + i / HZ - time.time()
        if espera > 0:
            time.sleep(espera)
        datos = json.dumps({"seq": i, "t": time.time()}).encode()
        try:
            s.sendto(datos, DESTINO)
        except OSError:
            fallidos += 1  # la red se esta reiniciando, el paquete simplemente se pierde
        i += 1
        if i % int(HZ * 10) == 0:
            log(f"enviados {i} paquetes ({fallidos} sin ruta mientras la red se reiniciaba)")


if __name__ == "__main__":
    main()
