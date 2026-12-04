# Semana 14 · Observaciones del laboratorio

**Equipo SD-Jaune-Asencio** · Diego Jaune y Sebastián Asencio

**Dominio** · Mensajería instantánea

**Ejecución** · 3 de diciembre de 2026 (hora de Chile). El CSV usa la hora UTC del contenedor.

## Paso 1. Preparación

Docker Compose validó la configuración y RabbitMQ alcanzó el estado `healthy`. El laboratorio reutiliza el servicio RabbitMQ de la semana 13. Los eventos representan operaciones del protocolo del chat. En la clave `chat.<operacion>.<buzón>`, el último segmento identifica el buzón que recibe el envío o del que se lee un mensaje.

## Paso 2. Filtrado por tópico

| Suscriptor | Clave de enlace | Cola |
|---|---|---|
| `auditoria` | `#` | Durable, llamada `auditoria` |
| `envios` | `chat.enviar.*` | Temporal |
| `buzon-ana` | `chat.*.ana` | Temporal |

Antes de conectar los suscriptores, publicamos `chat.enviar.ana`. El publicador informó `0 entregado(s)` y `1 descartado(s)`. El exchange existía, pero aún no tenía una cola enlazada para esa clave.

Con los tres suscriptores activos, publicamos un evento por fila. Cada celda indica **predicción / recepción observada**.

| Clave publicada | Auditoría | Envíos | Buzón de Ana |
|---|---|---|---|
| `chat.enviar.ana` | Sí / Sí | Sí / Sí | Sí / Sí |
| `chat.enviar.beto` | Sí / Sí | Sí / Sí | No / No |
| `chat.leer.ana` | Sí / Sí | No / No | Sí / Sí |
| `chat.leer.beto` | Sí / Sí | No / No | No / No |

[Captura del exchange `eventos` con los tres enlaces](evidencia_exchange.png)

## Paso 3. Suscriptores desconectados

Detuvimos `auditoria` y `envios` y publicamos tres eventos `chat.enviar.ana`. Antes de reconectar, RabbitMQ mostraba **3 mensajes listos y 0 consumidores** en `auditoria`. La cola temporal de `envios` había desaparecido. `buzon-ana` permaneció conectado y recibió los tres en vivo.

| Suscriptor | Tipo de cola | Eventos recibidos al volver |
|---|---|---:|
| `auditoria` | Durable | 3 de 3 (IDs 1, 2 y 3) |
| `envios` | Temporal | 0 de 3 |

La comunicación **persistente** permitió que el broker guardara los envíos para auditoría mientras estaba desconectada. En la suscripción **transiente**, RabbitMQ eliminó la cola exclusiva al cerrarse la conexión. Al volver, `envios` obtuvo una cola nueva.

## Paso 4. Flujo continuo

El sensor publicó el indicador simulado «Ana está escribiendo» con la clave `chat.escribiendo.ana` en el exchange `telemetria`. En cada corrida envió 600 actualizaciones en 30 segundos (20 Hz). El monitor midió la latencia desde la publicación hasta la recepción, estimó el jitter según RFC 3550 y contó las secuencias faltantes.

| Escenario | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Jitter final (ms) |
|---|---:|---:|---:|---:|---:|
| base | 600 | 0 | 1,0 | 1,4 | 0,1 |

## Paso 5. Monitor pausado durante cinco segundos

En ambas corridas congelamos el monitor a los 10 segundos. El sensor siguió transmitiendo durante la pausa.

| Escenario | Frescura (ms) | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Latencia máx. (ms) | Jitter máx. (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| pausa | 0 | 600 | 0 | 455,5 | 3739,6 | 5182,5 | 324,0 |
| pausa_frescura | 500 | 507 | 93 | 15,9 | 1,4 | 5164,8 | 596,3 |

Sin caducidad, el monitor procesó las actualizaciones acumuladas al reanudarse. Con una caducidad de 500 ms, el broker descartó las que llevaban demasiado tiempo en cola. Eso redujo la media y el p95. El máximo siguió cerca de cinco segundos porque, con `prefetch_count=1`, una actualización podía estar ya entregada y pendiente de confirmación al congelarse el monitor. El límite de frescura solo se aplica mientras el mensaje espera en la cola.

[Mediciones originales de las tres corridas](mediciones/flujo.csv)

## Preguntas de cierre

1. **¿Qué datos son mensajes y cuáles forman un flujo?** Cada texto que Beto envía al buzón de Ana debe conservarse hasta su lectura. En cambio, el indicador «Ana está escribiendo» se reemplaza con cada actualización. Mostrar un estado antiguo puede hacer creer que Ana sigue escribiendo después de que terminó.
2. **¿Qué cambia en el publicador al agregar un consumidor?** Puede seguir publicando en `eventos` con las mismas claves. El nuevo consumidor declara su cola y la enlaza con el patrón que le interesa. RabbitMQ entrega una copia a cada cola que coincide.
3. **¿Qué mostrar en la presentación?** Desconectar auditoría y el suscriptor de envíos, publicar tres eventos dirigidos a Ana y reconectar ambos. El recuento de tres frente a cero muestra por qué el historial del chat necesita una cola durable.
