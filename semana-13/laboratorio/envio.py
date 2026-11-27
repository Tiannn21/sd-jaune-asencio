"""Publicación del chat: aceptar no significa haber entregado al destinatario."""
from uuid import uuid4

import dominio
from cola import conectar, declarar_cola, nombre_cola, publicar


def enviar(origen, destino, texto):
    origen, destino = dominio.validar_envio(origen, destino, texto)
    identificador = str(uuid4())
    conexion = conectar(intentos=2, espera=0.2)
    try:
        canal = conexion.channel()
        cola = nombre_cola("operaciones")
        declarar_cola(canal, cola)
        canal.confirm_delivery()
        publicar(canal, cola, {"id": identificador, "op": "ENVIAR",
                              "args": [origen, destino, texto]})
    finally:
        conexion.close()
    return {"id_mensaje": identificador, "destino": destino, "estado": "aceptado"}
