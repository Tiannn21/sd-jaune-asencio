# Semana 14, laboratorio (Guía N°6), viernes 27-11-2026

Pub/sub con topic exchange y un flujo continuo con medición de jitter.
Se parte de la carpeta `semana13/` del equipo, que ya tiene RabbitMQ, `cola.py`
y `Dockerfile.colas`.

## Qué va dónde

| Archivo | Qué hacer con él |
|---|---|
| `topico.py` | Copiar a `semana14/`. Funciones para publicar y suscribirse con un topic exchange |
| `evento.py` | Copiar a `semana14/`. Publica eventos del dominio del equipo (pasos 2 y 3) |
| `suscriptor.py` | Copiar a `semana14/`. Suscriptor con claves de enlace y cola temporal o durable |
| `sensor.py` | Copiar a `semana14/`. Emite un flujo de lecturas a ritmo fijo (pasos 4 y 5) |
| `monitor.py` | Copiar a `semana14/`. Mide latencia, jitter y pérdidas del flujo |
| `observaciones.md` | Copiar a `semana14/` y completarlo durante el laboratorio |
| `fragmento_compose.yml` | Pegar su contenido dentro de `services:` del `docker-compose.yml` |
| `fragmento_env.txt` | Agregar sus líneas al final de `.env` |
| `cola.py` | Ya lo tienen desde la semana 13. Viene solo por si alguien lo perdió |

## Primeros comandos

```bash
cp -r semana13 semana14          # PowerShell, Copy-Item -Recurse semana13 semana14
cd semana14
# copiar los .py y observaciones.md, pegar el fragmento del compose y del .env
docker compose config -q
docker compose --profile herramientas build
docker compose up -d rabbitmq
```

La consola web de RabbitMQ queda en http://localhost:15672 (usuario y clave guest).

## Entrega

Al cierre del laboratorio, commit y push de `semana14/` con lo avanzado (antes de las 16.00).
La versión final de `observaciones.md`, con las preguntas de cierre, más `mediciones/flujo.csv`
y la bitácora del proyecto integrador, se entregan hasta el jueves 03-12 a las 18.00.
