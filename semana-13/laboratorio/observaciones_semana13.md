# Observaciones Semana 13 - SD-Jaune-Asencio

Integrantes: Diego Jaune y Sebastián Asencio.
Fecha de ejecución: 27-11-2026. Laboratorio correspondiente al 20-11-2026.
Las horas de los logs y CSV son UTC del contenedor (Chile: UTC-3 en esta fecha).
Se registran resultados ejecutados, no los valores ilustrativos del PDF.

## Entorno

- Windows, Docker Desktop con backend Linux/WSL2.
- CPU lógicas disponibles para Docker: **8**, consultadas mediante `docker info`.
- Docker Engine 29.9.2; kernel 6.18.58.1-microsoft-standard-WSL2.
- Python 3.12 en contenedores; Pyro5 5.17 y pika 1.5.0.
- N=5.000.000, TROZOS=40, prefetch=1; una corrida por cantidad de workers.
- Evidencia: [entorno.txt](evidencia/entorno.txt).

## Demo previa y aplicación al proyecto

**Demo A:** se publicaron 10 mensajes persistentes y 10 transitorios. La cola
mostró 20 en Ready antes del reinicio. Después quedaron 10; el consumidor reportó
`persistentes=10 transientes=0`. [Salida](evidencia/demo_a.txt).

**Demo B:** tres workers con prefetch=0 demoraron **16,0 s**, con ocupaciones
16,0 / 2,0 / 2,0 s. Con prefetch=1 demoraron **8,5 s**, con ocupaciones
8,5 / 5,5 / 6,0 s. El reparto justo evita que una réplica reserve todas las tareas
largas. [Round-robin](evidencia/demo_rr.txt), [reparto justo](evidencia/demo_justo.txt).

Aplicación al chat: cola durable, mensajes persistentes, confirmación de publicación,
prefetch=1 y ACK manual después de aplicar la operación en el servidor Pyro5.
Los consumidores no guardan buzones ni contadores propios.

## Paso 2. Persistencia

- Procesador apagado: **20 envíos** a `s13_8db7d053`.
- Después de reiniciar RabbitMQ: **20 en Ready**.
- Después de iniciar el procesador: **20 terminados y 20 textos leídos**.
- Condiciones: declarar `operaciones` con `durable=True` y publicar con
  `delivery_mode=2`. La durabilidad de la cola por sí sola no conserva mensajes
  transitorios, como mostró la demo A. El Compose también monta un volumen del broker.
- [Comandos y recuentos](evidencia/pruebas_laboratorio.txt),
  [logs del procesador](evidencia/persistencia.txt).

## Paso 3. Reentrega y confirmaciones

**ACK manual (AUTO_ACK=0):** se publicaron 12 envíos con tres procesadores.
Se mató `procesador-1` (`7146e0`) mientras procesaba
`08e03219-445b-45f9-af2a-1237524ce0c3`. Reapareció en `procesador-2` (`ba42b7`)
con la marca `(REENTREGADO)`. Terminaron **12/12**, leídos desde el servidor real.
Semántica **at-least-once**: puede haber más de un intento para el mismo mensaje.
[Logs](evidencia/ack_manual.txt).

**ACK automático (AUTO_ACK=1):** se publicaron otros 12 envíos. Se mató
`procesador-1` (`30aab2`) durante el mensaje
`5d4ca2fe-f754-4d3e-884a-4875c0509796`. Terminaron **8/12** y se perdieron **4**:
ya estaban entregados sin requerir ACK, en memoria del consumidor muerto.
Con auto_ack, prefetch no limita los mensajes pendientes de procesar.
Semántica **at-most-once** en esta prueba, sin recuperación de esos cuatro.
No corresponde a la categoría maybe: conocemos el comportamiento observado del broker.
[Logs](evidencia/ack_automatico.txt). Se restauró **AUTO_ACK=0**.

## Pasos 4 y 5. Speedup

Tabla producida por `graficar.py`:

```text
  p  corridas    T(p) s    S(p)    E(p)  Karp-Flatt
  1         1     28.20    1.00    1.00           -
  2         1     16.72    1.69    0.84       0.186
  3         1     15.27    1.85    0.62       0.312
  4         1     12.37    2.28    0.57       0.251
```

Las cuatro corridas devolvieron **348.513 primos y ok=True**.
El tiempo sigue bajando hasta cuatro workers: no se observó una meseta completa.
La mejora de dos a tres es pequeña, pero vuelve a crecer de tres a cuatro.
No se alcanzaron las 8 CPU disponibles: estos datos no permiten identificar
el punto de saturación por CPU ni afirmar que coincida con cuatro workers.

[CSV](mediciones/mediciones.csv), [gráfico](mediciones/speedup.svg),
[tabla original](evidencia/tabla_speedup.txt), [logs](evidencia/master_worker.txt).

## Integración al proyecto

`Directorio.enviar` y `Conversacion.confirmar` publican; los procesadores llaman
al servidor real mediante `procesar_operacion`. Para probar la ventana entre
aplicación y ACK se usó PAUSA_ACK=20 y dos procesadores:

- UUID: `e097896b-14be-4792-9796-19d905b9ed91`, respuesta al cliente `aceptado`.
- `procesador-2` (`b7fbeb`) aplicó y murió antes del ACK.
- `procesador-1` (`c00a8e`) recibió el mismo UUID y obtuvo `duplicado=True`.
- Buzón: **1 pendiente y una sola copia de `ana:integracion`**.
- Confirmar/cancelar una conversación y la invalidación de su referencia pasaron.
- Una operación desconocida se descartó sin reintentar.

[Reentrega integrada](evidencia/integracion_reentrega.txt),
[resumen verificable](evidencia/resumen.json). Se restauraron PAUSA_ACK=0 y
TRABAJO_SEG=0. La deduplicación y los buzones viven en el servidor en memoria,
como en la base S12; no sobreviven a su reinicio. Esta prueba demuestra
recuperación ante la caída del consumidor mientras el servidor sigue activo.
