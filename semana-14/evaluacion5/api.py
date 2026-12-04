"""Entrada HTTP del chat. Las dos réplicas comparten el servicio de dominio."""
import os
from contextlib import contextmanager
from uuid import uuid4

import grpc
import pika
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import servicio_pb2 as pb
from topico import publicar_topico
from servicio_pb2_grpc import MensajeriaStub
from transporte import EXCHANGE, PLAZO, clave_envio, conectar_broker, conectar_grpc, preparar_topologia

app = FastAPI(title="Chat de mensajería instantánea")
REPLICA = os.environ["REPLICA"]
PATRON_USUARIO = r"^[a-zA-Z0-9_]{1,30}$"


class UsuarioNuevo(BaseModel):
    usuario: str = Field(pattern=PATRON_USUARIO)


class Mensaje(BaseModel):
    origen: str = Field(pattern=PATRON_USUARIO)
    destino: str = Field(pattern=PATRON_USUARIO)
    texto: str = Field(min_length=1)


class Lectura(BaseModel):
    cantidad: int = Field(gt=0, le=2147483647)


@contextmanager
def dominio():
    try:
        with conectar_grpc() as canal:
            yield MensajeriaStub(canal)
    except grpc.RpcError as error:
        estado = {
            grpc.StatusCode.UNAVAILABLE: 503,
            grpc.StatusCode.DEADLINE_EXCEEDED: 504,
            grpc.StatusCode.FAILED_PRECONDITION: 409,
            grpc.StatusCode.INVALID_ARGUMENT: 422,
        }.get(error.code(), 502)
        if error.details() == "USUARIO_NO_EXISTE":
            estado = 404
        raise HTTPException(estado, error.details()) from error


@app.get("/salud")
def salud():
    return {"estado": "ok", "replica": REPLICA}


@app.get("/usuarios")
def usuarios():
    with dominio() as chat:
        respuesta = chat.Usuarios(pb.UsuariosSolicitud(), timeout=PLAZO)
    return {"usuarios": {u.nombre: u.pendientes for u in respuesta.usuarios}, "replica": REPLICA}


@app.post("/usuarios", status_code=201)
def registrar(nuevo: UsuarioNuevo):
    with dominio() as chat:
        respuesta = chat.Registrar(
            pb.RegistrarSolicitud(id_solicitud=str(uuid4()), usuario=nuevo.usuario), timeout=PLAZO
        )
    return {"usuario": respuesta.usuario, "pendientes": respuesta.pendientes, "replica": REPLICA}


@app.post("/mensajes", status_code=202)
def enviar(mensaje: Mensaje):
    if not mensaje.texto.strip():
        raise HTTPException(422, "TEXTO_VACIO")
    origen, destino = mensaje.origen.lower(), mensaje.destino.lower()
    with dominio() as chat:
        respuesta = chat.Usuarios(pb.UsuariosSolicitud(), timeout=PLAZO)
    registrados = {u.nombre for u in respuesta.usuarios}
    if origen not in registrados or destino not in registrados:
        raise HTTPException(404, "USUARIO_NO_EXISTE")

    identificador = str(uuid4())
    tarea = {"id": identificador, "op": "ENVIAR", "args": [origen, destino, mensaje.texto]}
    try:
        with conectar_broker() as conexion:
            canal = conexion.channel()
            preparar_topologia(canal)
            canal.confirm_delivery()
            publicar_topico(canal, EXCHANGE, clave_envio(destino), tarea,
                            persistente=True, obligatorio=True)
    except (pika.exceptions.AMQPError, OSError) as error:
        raise HTTPException(503, "PUBLICACION_NO_CONFIRMADA") from error
    return {"estado": "aceptado", "id_mensaje": identificador, "destino": destino, "replica": REPLICA}


@app.post("/usuarios/{usuario}/lecturas")
def leer(usuario: str, lectura: Lectura):
    with dominio() as chat:
        respuesta = chat.Leer(
            pb.LeerSolicitud(id_solicitud=str(uuid4()), usuario=usuario, cantidad=lectura.cantidad),
            timeout=PLAZO,
        )
    return {"usuario": respuesta.usuario, "pendientes": respuesta.pendientes,
            "mensajes": list(respuesta.mensajes), "replica": REPLICA}
