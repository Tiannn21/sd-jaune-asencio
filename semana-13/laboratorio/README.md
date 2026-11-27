# Semana 13: colas de mensajes y master-worker

Equipo SD-Jaune-Asencio: Diego Jaune y Sebastián Asencio.

Continuación de `semana-12/laboratorio`, con el material de `semana-13/demo`.
Esta carpeta es la entrega ejecutable; `demo/` conserva los ejemplos originales.

## Ejecutar el chat integrado

Con Docker Desktop activo, desde esta carpeta:

```powershell
docker compose build servidor
docker compose up -d --scale procesador=2
docker compose exec cliente python cliente_pyro.py registrar carol
docker compose exec cliente python cliente_pyro.py enviar ana carol "hola con RabbitMQ"
docker compose logs procesador
docker compose exec cliente python cliente_pyro.py leer carol 1
```

Esperar el registro del servidor si el primer comando de cliente coincide con
el arranque. Ejecutar `leer` cuando el log indique `terminado`. Para repetir,
usar otro usuario o reutilizar carol sin registrarla de nuevo.
La consola del broker está en http://localhost:15672 (guest / guest).
El proyecto Compose se llama `sd13chat`; su red `sd_net` queda aislada por proyecto.
No ejecutar simultáneamente la demo que publica el mismo puerto 15672.

## Flujo y estado

1. El cliente llama a `Directorio.enviar` o `Conversacion.confirmar` por Pyro5.
2. El servidor valida el envío, asigna UUID y publica JSON persistente en
   `operaciones`, una cola durable. Espera confirmación del broker y responde
   `estado=aceptado`; eso todavía no significa entregado.
3. Dos réplicas de `procesador` compiten por los mensajes con `prefetch=1`.
4. Cada procesador resuelve Directorio por nombres y llama a
   `procesar_operacion(id, op, args)`. Esta entrada aplica el dominio directamente,
   sin volver a encolar. El estado vive exclusivamente en el servidor.
5. El servidor aplica y registra el UUID bajo el mismo lock. Una reentrega
   devuelve el resultado anterior sin repetir la modificación. El procesador
   emite ACK después de la respuesta del servidor.

`USUARIOS`, `REGISTRAR`, `ENVIAR` y `LEER` son las operaciones admitidas por el
publicador de laboratorio. Para el cliente del chat, solo los envíos se encolan;
las consultas, el registro y la lectura conservan sus llamadas directas.
Un mensaje inválido se descarta sin reintentar; un fallo de comunicación deja
el trabajo pendiente de reentrega cuando se usa ACK manual.

Se conserva el alcance de almacenamiento de semana 12: buzones, usuarios y
UUID procesados viven en memoria. Reiniciar el servidor los pierde. El volumen
de RabbitMQ conserva los trabajos pendientes, no los buzones ya entregados.
Ana y Beto conservan los 100 pendientes iniciales heredados de S12; las pruebas
usan usuarios nuevos con cero pendientes. No se promete FIFO global con varios
procesadores ni entrega exactamente una vez frente al reinicio del servidor.
El Buzón separado y la coordinación distribuida siguen como propuesta futura.

Topología: [proyecto/topologia_colas.drawio](../../proyecto/topologia_colas.drawio).

## Repetir las pruebas del laboratorio

Desde esta carpeta, con Python en el host:

```powershell
python pruebas_semana13.py laboratorio
python pruebas_semana13.py mediciones
```

La primera fase comprueba persistencia (20 mensajes), reentrega con tres
procesadores y ACK manual (12), contraste con AUTO_ACK=1 (12), caída después de
aplicar y antes del ACK, conversación remota y descarte de una operación inválida.
Guarda comandos, logs y resultados en `evidencia/`. Usa usuarios únicos y
restablece dos procesadores con `AUTO_ACK=0`, `TRABAJO_SEG=0` y `PAUSA_ACK=0`.
No ejecutar mientras se usa el chat: las pruebas detienen el broker y consumidores.

La segunda fase ejecuta el cálculo de primos del material docente con 1, 2, 3 y
4 workers (`N=5000000`, `TROZOS=40`), exige `ok=True`, genera CSV y SVG, y repite
con 4 workers y `TROZOS=8` como experimento propio. Su CSV separado impide mezclar
cargas distintas en el promedio. Las nuevas corridas se agregan al CSV existente.
Los `worker` de primos pertenecen al perfil `medicion`; no arrancan con el chat.

Para ejecutarlo manualmente:

```powershell
docker compose stop procesador
docker compose up -d --scale worker=1 worker
docker compose run --rm master
# Repetir con --scale worker=2, 3 y 4.
docker compose run --rm graficar
docker compose run --rm -e TROZOS=8 -e ARCHIVO_MEDICIONES=mediciones/experimento_trozos8.csv master
docker compose stop worker
docker compose up -d --scale procesador=2 procesador
```

Para provocar las fallas manualmente, configurar temporalmente `TRABAJO_SEG=3`
y después `AUTO_ACK=1` en `.env`, recrear los procesadores y seguir los pasos 2 y
3 del PDF usando `ENVIAR ana beto "prueba"` en lugar de `AGREGAR tornillo 1`.
Restaurar ambos valores al terminar. `PAUSA_ACK=20` permite matar una réplica
entre el log `aplicado` y el ACK, como hace la prueba de integración.

## Demo y entregables

La demo A y B se ejecutan siguiendo `../demo/README.md`. Sus salidas originales
están en `evidencia/demo_a.txt`, `demo_rr.txt`, `demo_justo.txt` y `demo_workers.txt`.
Las observaciones conectan esos resultados con las decisiones del chat.

- `docker-compose.yml`, `.env` y código: integración funcional.
- `observaciones_semana13.md`: entorno, persistencia, reentrega y tabla.
- `mediciones/mediciones.csv` y `mediciones/speedup.svg`: medición base.
- `mediciones/experimento_trozos8.csv`: experimento propio.
- `analisis_speedup.md`: tres causas con evidencia y conclusión.
- `../../proyecto/topologia_colas.drawio`: productores, broker, consumidores y protocolos.
- `../../proyecto/bitacora.md`: decisiones y trabajo realizado.

Para detener los servicios conservando el volumen del broker:

```powershell
docker compose --profile medicion down
```

El `down -v` del laboratorio también elimina la cola persistida. Usarlo únicamente
cuando ya no se necesiten sus mensajes. La entrega se publica mediante commit y
push de `semana-13/` y de los dos archivos de `proyecto/` indicados arriba.
