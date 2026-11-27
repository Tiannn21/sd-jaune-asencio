"""
Dominio del servicio, sin nada de red. Semana 11.

Mensajería instantánea del equipo SD-Jaune-Asencio, las mismas reglas que
semana10/rpc.py (enviar y leer) más usuarios (lectura) y registrar, la
operación nueva del trabajo autónomo. Lo usan rpc.py y servidor_grpc.py.
"""
import threading

_lock = threading.RLock()
_procesadas = {}
_estado = {
    "usuarios": {"ana": {"pendientes": 100}, "beto": {"pendientes": 100}},
    "buzon": {"ana": [], "beto": []},
}


class ErrorDominio(Exception):
    """Regla del negocio que no se cumple, por ejemplo usuario duplicado."""


class ErrorParametros(Exception):
    """Parámetros con valor inválido."""


def _usuario(valor, etiqueta):
    if not isinstance(valor, str) or not valor.strip() or any(c.isspace() for c in valor.strip()):
        raise ErrorParametros(f"{etiqueta} debe ser un texto de una sola palabra")
    return valor.strip().lower()


def usuarios():
    with _lock:
        return {nombre: datos["pendientes"] for nombre, datos in sorted(_estado["usuarios"].items())}


def enviar(origen, destino, texto):
    """Guarda el texto en el buzón del destino y suma un pendiente."""
    origen = _usuario(origen, "origen")
    destino = _usuario(destino, "destino")
    if not isinstance(texto, str) or not texto.strip():
        raise ErrorParametros("texto vacío")
    with _lock:
        if origen not in _estado["usuarios"] or destino not in _estado["usuarios"]:
            raise ErrorDominio("USUARIO_NO_EXISTE")
        _estado["usuarios"][destino]["pendientes"] += 1
        _estado["buzon"][destino].append(f"{origen}:{texto}")
        return {"destino": destino, "pendientes": _estado["usuarios"][destino]["pendientes"]}


def leer(usuario, cantidad):
    """Descuenta pendientes y retira hasta cantidad textos, en orden FIFO."""
    usuario = _usuario(usuario, "usuario")
    if type(cantidad) is not int or cantidad <= 0:
        raise ErrorParametros("cantidad debe ser un entero mayor que cero")
    with _lock:
        datos = _estado["usuarios"].get(usuario)
        if datos is None:
            raise ErrorDominio("USUARIO_NO_EXISTE")
        if datos["pendientes"] < cantidad:
            raise ErrorDominio(f"SIN_MENSAJES {datos['pendientes']}")
        datos["pendientes"] -= cantidad
        mensajes = _estado["buzon"][usuario][:cantidad]
        _estado["buzon"][usuario] = _estado["buzon"][usuario][cantidad:]
        return {"usuario": usuario, "pendientes": datos["pendientes"], "mensajes": mensajes}


def registrar(usuario):
    """Crea un usuario con 0 pendientes y buzón vacío. Falla si ya existe."""
    usuario = _usuario(usuario, "usuario")
    with _lock:
        if usuario in _estado["usuarios"]:
            raise ErrorDominio("USUARIO_EXISTE")
        _estado["usuarios"][usuario] = {"pendientes": 0}
        _estado["buzon"][usuario] = []
        return {"usuario": usuario, "pendientes": 0}


def validar_envio(origen, destino, texto):
    origen = _usuario(origen, "origen")
    destino = _usuario(destino, "destino")
    if not isinstance(texto, str) or not texto.strip():
        raise ErrorParametros("texto vacío")
    with _lock:
        if origen not in _estado["usuarios"] or destino not in _estado["usuarios"]:
            raise ErrorDominio("USUARIO_NO_EXISTE")
    return origen, destino


def procesar_operacion(identificador, operacion, argumentos):
    """Deduplicación atómica en el servidor mientras vive este proceso.

    Conserva el almacenamiento en memoria de S12; no promete persistencia
    del buzón ni de los identificadores ante un reinicio del servidor.
    """
    funciones = {"USUARIOS": (usuarios, 0), "REGISTRAR": (registrar, 1),
                 "ENVIAR": (enviar, 3), "LEER": (leer, 2)}
    if not isinstance(identificador, str) or not identificador:
        raise ErrorParametros("id requerido")
    if not isinstance(operacion, str) or operacion not in funciones:
        raise ErrorParametros("operación desconocida")
    funcion, cantidad = funciones[operacion]
    if not isinstance(argumentos, list) or len(argumentos) != cantidad:
        raise ErrorParametros("cantidad de argumentos incorrecta")
    firma = (operacion, tuple(argumentos))
    with _lock:
        if identificador in _procesadas:
            anterior, resultado = _procesadas[identificador]
            if anterior != firma:
                raise ErrorParametros("id reutilizado con otra operación")
            return {"duplicado": True, "resultado": resultado}
        valores = list(argumentos)
        if operacion == "LEER":
            try:
                valores[1] = int(valores[1])
            except (ValueError, TypeError):
                raise ErrorParametros("cantidad debe ser un entero")
        resultado = funcion(*valores)
        _procesadas[identificador] = (firma, resultado)
        return {"duplicado": False, "resultado": resultado}
