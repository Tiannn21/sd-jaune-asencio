"""Pruebas reales de S13. Ejecutar en el host con Python y Docker Desktop.

python pruebas_semana13.py laboratorio
python pruebas_semana13.py mediciones
No borra volúmenes. Usa usuarios nuevos para no consumir mensajes ajenos.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time
from uuid import uuid4

BASE = Path(__file__).resolve().parent
EVIDENCIA = BASE / "evidencia"
EVIDENCIA.mkdir(exist_ok=True)
REGISTRO = None


def ejecutar(args, entorno=None, guardar=True):
    env = dict(os.environ, **(entorno or {}))
    env["COMPOSE_ANSI"] = "never"
    resultado = subprocess.run(args, cwd=BASE, env=env, text=True,
                               encoding="utf-8", errors="replace", stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=240)
    if guardar:
        texto = "$ " + " ".join(args) + "\n" + resultado.stdout
        print(texto, flush=True)
        if REGISTRO:
            with REGISTRO.open("a", encoding="utf-8") as f:
                f.write(texto + "\n")
    if resultado.returncode:
        raise RuntimeError(resultado.stdout)
    return resultado.stdout


def compose(*args, entorno=None, guardar=True):
    return ejecutar(["docker", "compose", *args], entorno, guardar)


def rpc(expresion, guardar=True):
    codigo = ("import json; from cliente_pyro import directorio; "
              "s=directorio(); print('__RESULT__'+json.dumps(" + expresion + "))")
    salida = compose("exec", "-T", "cliente", "python", "-c", codigo, guardar=guardar)
    return json.loads(salida.split("__RESULT__")[-1])


def esperar(funcion, limite=100):
    inicio = time.monotonic()
    while time.monotonic() - inicio < limite:
        resultado = funcion()
        if resultado:
            return resultado
        time.sleep(0.5)
    raise AssertionError("Tiempo agotado esperando la condición de la prueba")


def logs():
    return compose("logs", "--no-color", "procesador", guardar=False)


def guardar_logs(nombre):
    salida = logs()
    (EVIDENCIA / nombre).write_text(salida, encoding="utf-8")
    return salida


def procesadores(n, **env):
    compose("up", "-d", "--no-deps", "--force-recreate", "--scale", f"procesador={n}",
            "procesador", entorno={"AUTO_ACK": "0", "TRABAJO_SEG": "0", "PAUSA_ACK": "0", **env})
    esperar(lambda: logs().count("esperando en") >= n)


def matar_en(marca):
    ids = compose("ps", "-q", "procesador", guardar=False).split()
    def encontrar():
        for identificador in ids:
            texto = ejecutar(["docker", "logs", identificador], guardar=False)
            encontrados = re.findall(marca + r" id=([^ ]+)", texto)
            if encontrados:
                return identificador, encontrados[-1].strip()
        return None
    contenedor, mensaje = esperar(encontrar)
    ejecutar(["docker", "kill", contenedor])
    return {"contenedor": contenedor, "mensaje": mensaje}


def laboratorio():
    global REGISTRO
    REGISTRO = EVIDENCIA / "pruebas_laboratorio.txt"
    REGISTRO.write_text("Ejecución real de pruebas S13\n", encoding="utf-8")
    compose("config", "-q")
    compose("up", "-d", "rabbitmq", "nombres", "servidor", "cliente")
    # El servidor puede necesitar un segundo para registrar su nombre.
    def listo():
        try:
            return rpc("s.usuarios()", guardar=False)
        except RuntimeError:
            return False
    esperar(listo)
    compose("stop", "procesador")
    usuario = "s13_" + uuid4().hex[:8]
    rpc(f"s.registrar('{usuario}')")
    resumen = {"usuario": usuario}
    compose("run", "--rm", "publicador", "--n", "20", "ENVIAR", "ana", usuario, "persistencia")
    cola = compose("exec", "-T", "rabbitmq", "rabbitmqctl", "list_queues", "name", "messages_ready")
    assert re.search(r"operaciones\s+20\b", cola), cola
    compose("restart", "rabbitmq")
    compose("up", "-d", "--wait", "rabbitmq")
    cola = compose("exec", "-T", "rabbitmq", "rabbitmqctl", "list_queues", "name", "messages_ready")
    assert re.search(r"operaciones\s+20\b", cola), cola
    procesadores(1)
    esperar(lambda: rpc(f"s.usuarios()['{usuario}']", guardar=False) == 20)
    esperar(lambda: logs().count("terminado id=") == 20)
    recibidos = rpc(f"s.leer('{usuario}', 20)")
    assert recibidos["mensajes"] == ["ana:persistencia"] * 20
    guardar_logs("persistencia.txt")
    resumen["persistencia"] = {"publicados": 20, "tras_restart": 20, "entregados": 20}

    procesadores(3, TRABAJO_SEG="3")
    compose("run", "--rm", "publicador", "--n", "12", "ENVIAR", "ana", usuario, "manual")
    falla = matar_en("procesando")
    esperar(lambda: rpc(f"s.usuarios()['{usuario}']", guardar=False) == 12)
    esperar(lambda: logs().count("terminado id=") == 12)
    evidencia = guardar_logs("ack_manual.txt")
    assert re.search(re.escape(falla["mensaje"]) + r".*REENTREGADO", evidencia)
    rpc(f"s.leer('{usuario}', 12)")
    resumen["ack_manual"] = {**falla, "terminados": 12}

    procesadores(3, TRABAJO_SEG="3", AUTO_ACK="1")
    compose("run", "--rm", "publicador", "--n", "12", "ENVIAR", "ana", usuario, "automatico")
    falla = matar_en("procesando")
    # Con auto_ack cada réplica recibe cuatro mensajes; los supervivientes tardan 12 s.
    time.sleep(18)
    evidencia = guardar_logs("ack_automatico.txt")
    terminados = evidencia.count("terminado id=")
    pendientes = rpc(f"s.usuarios()['{usuario}']")
    assert 0 < terminados < 12 and pendientes == terminados
    rpc(f"s.leer('{usuario}', {pendientes})")
    resumen["ack_automatico"] = {**falla, "terminados": terminados, "perdidos": 12-terminados}

    # Falla después de aplicar en el servidor, antes del ACK.
    procesadores(2, PAUSA_ACK="20")
    aceptado = rpc(f"s.enviar('ana', '{usuario}', 'integracion')")
    assert aceptado["estado"] == "aceptado"
    falla = matar_en("aplicado")
    esperar(lambda: "'duplicado': True" in logs())
    esperar(lambda: "terminado id=" in logs())
    guardar_logs("integracion_reentrega.txt")
    assert rpc(f"s.usuarios()['{usuario}']") == 1
    assert rpc(f"s.leer('{usuario}', 1)")["mensajes"] == ["ana:integracion"]
    resumen["integracion"] = {**falla, "aceptado": aceptado, "copias": 1}
    procesadores(2)

    # Se mantiene el ciclo de vida del borrador remoto de S12.
    codigo = f'''
from cliente_pyro import directorio
from Pyro5.errors import DaemonError
with directorio() as s:
    n = s.conversaciones_vivas()
    c = s.abrir_conversacion('ana', '{usuario}')
    c.agregar('borrador cancelado')
    c.cancelar()
    assert s.conversaciones_vivas() == n
    c = s.abrir_conversacion('ana', '{usuario}')
    c.agregar('conversacion con cola')
    assert c.confirmar()['estado'] == 'aceptado'
    assert s.conversaciones_vivas() == n
    try:
        c.ver()
    except DaemonError:
        pass
    else:
        raise AssertionError('la referencia debió quedar inválida')
print('Conversación: confirmar, cancelar y referencia inválida OK')
'''
    compose("exec", "-T", "cliente", "python", "-c", codigo)
    esperar(lambda: rpc(f"s.usuarios()['{usuario}']", guardar=False) == 1)
    assert rpc(f"s.leer('{usuario}', 1)")["mensajes"] == ["ana:conversacion con cola"]
    compose("run", "--rm", "publicador", "DESCONOCIDA")
    esperar(lambda: "descartado sin reintentar" in logs())
    guardar_logs("integracion_final.txt")
    resumen["conversacion"] = "confirmar, cancelar y referencia inválida OK"
    resumen["operacion_invalida"] = "descartada sin reintentar"
    (EVIDENCIA / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    print("PRUEBAS DEL LABORATORIO E INTEGRACIÓN: OK", flush=True)


def mediciones():
    global REGISTRO
    REGISTRO = EVIDENCIA / "master_worker.txt"
    REGISTRO.write_text("Mediciones reales S13; N=5000000\n", encoding="utf-8")
    compose("stop", "procesador")
    for p in range(1, 5):
        compose("up", "-d", "--scale", f"worker={p}", "worker")
        salida = compose("run", "--rm", "master")
        assert f"workers={p} " in salida and "ok=True" in salida
    salida = compose("run", "--rm", "graficar")
    (EVIDENCIA / "tabla_speedup.txt").write_text(salida, encoding="utf-8")
    # Una variable modificada: TROZOS. CSV aparte para no mezclar cargas distintas.
    salida = compose("run", "--rm", "-e", "TROZOS=8", "-e",
                     "ARCHIVO_MEDICIONES=mediciones/experimento_trozos8.csv", "master")
    assert "workers=4 " in salida and "ok=True" in salida
    compose("stop", "worker")
    procesadores(2)
    print("MEDICIONES Y EXPERIMENTO: OK", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fase", choices=["laboratorio", "mediciones"])
    args = parser.parse_args()
    {"laboratorio": laboratorio, "mediciones": mediciones}[args.fase]()
