# Evaluación 5: guion de presentación

**Equipo:** Diego Jaune y Sebastián Asencio. **Dominio:** mensajería instantánea.
**Duración:** 8 minutos de demostración y 3 de preguntas.

Esta versión conserva `GUION.md` y reemplaza las funciones `Solicitar` y `Mostrar-Entrega` por comandos directos de PowerShell. Se ejecuta desde la raíz del repositorio, donde está `compose.yaml`, manteniendo la misma terminal. Los resultados indicados son esperados; deben contrastarse durante el ensayo.

## Preparación antes de presentar

Dejar Docker Desktop funcionando y construir antes de iniciar los ocho minutos:

```powershell
docker compose up -d --build --wait
docker compose ps
$base = 'http://localhost:8080'
$buzon = 'demo_' + (Get-Date -Format 'HHmmssfff')
```

Deben estar levantados `nginx`, `api1`, `api2`, `grpc`, `rabbitmq` y `procesador`. Solo Nginx publica la entrada HTTP, en el puerto 8080. Evitar otra pila que esté usando ese puerto.

Registrar un destinatario nuevo, sin los 100 pendientes iniciales de Ana y Beto:

```powershell
$json = @{usuario=$buzon} | ConvertTo-Json -Compress
$registro = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/usuarios" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
$registro.StatusCode
$registro.Content
```

**Comprobar:** HTTP 201, el nombre del destinatario y cero pendientes. Las variables solo guardan direcciones, datos y respuestas; no hay funciones auxiliares.

Dejar abiertos el diagrama draw.io del despliegue actual, este guion y la [medición de la semana 13](../semana-13/laboratorio/observaciones_semana13.md). Ensayar los bloques por separado: las lecturas retiran mensajes y no deben repetirse si ya mostraron el texto esperado.

**Pendiente detectado:** el original menciona `proyecto/arquitectura_ev5.drawio`, pero ese archivo no está en esta copia del repositorio. Hay un [diagrama de Ev4](../docs/informe/arquitectura.drawio) y una [topología de colas](../proyecto/topologia_colas.drawio); antes de presentar se debe disponer de un draw.io que represente los seis contenedores actuales, sus protocolos, puertos y red. No presentar un diagrama anterior como si ya correspondiera a Ev5.

## Distribución del tiempo

| Minuto | Qué se muestra | Quién habla |
|---|---|---|
| 0 a 1 | Diagrama, nodos, protocolos y decisión de diseño | Sebastián |
| 1 a 3 | Consulta síncrona y envío asíncrono desde HTTP | Diego |
| 3 a 5 | Caída del procesador, mensaje pendiente y recuperación | Diego predice; Sebastián ejecuta y explica |
| 5 a 7 | Caída elegida por el docente | Diego predice; Sebastián ejecuta; ambos explican |
| 7 a 8 | Dos mejoras y medición propia | Diego y Sebastián |

## 0:00 a 1:00. Arquitectura

**Pantalla:** diagrama draw.io. Recorrerlo de izquierda a derecha.

**Sebastián dice:**

> Nuestro servicio permite registrar usuarios, enviar mensajes y leer sus buzones. El cliente entra por HTTP al puerto 8080 de Nginx. Nginx reparte las solicitudes entre dos réplicas FastAPI, que escuchan internamente en el puerto 8000. Ninguna API guarda el buzón: ambas usan el mismo servidor gRPC, en el puerto 50051. Los seis contenedores se comunican por la red sd_net.
>
> Para consultar los pendientes necesitamos una respuesta inmediata, por eso la API hace una llamada síncrona a gRPC con un plazo de dos segundos. Para enviar un mensaje podemos aceptar el trabajo y procesarlo después: la API lo publica en RabbitMQ por AMQP, en el puerto 5672. El procesador lo consume y llama al servidor gRPC para guardarlo en el buzón.

**Señalar:** RabbitMQ tiene un volumen; los buzones y los UUID procesados están en memoria del servidor gRPC. La cola usa el exchange predeterminado y se llama `operaciones`. El topic exchange de la semana 14 es opcional en el enunciado y no está implementado en este despliegue.

## 1:00 a 3:00. Recorrido completo desde el cliente

### Consulta síncrona y réplicas

**Diego dice:**

> Primero consultamos los usuarios. Cada petición entra por Nginx y la API espera la respuesta de gRPC. El campo replica permite ver quién atendió cada consulta; los datos vienen del mismo servidor.

```powershell
1..4 | ForEach-Object { (Invoke-RestMethod "$base/usuarios").replica }
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
```

**Señalar:** aparecen las dos réplicas cuando ambas están disponibles; no depender de cuál aparece primero. El usuario de prueba tiene cero pendientes.

### Envío asíncrono

```powershell
$json = @{origen='ana'; destino=$buzon; texto='Hola desde la Ev5'} | ConvertTo-Json -Compress
$respuesta = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/mensajes" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
$respuesta.StatusCode
$envio = $respuesta.Content | ConvertFrom-Json
$envio | Format-List
```

**Diego dice:**

> Recibimos HTTP 202, estado aceptado y un UUID. La API validó los usuarios y RabbitMQ confirmó la publicación. Esto todavía no demuestra que el mensaje esté en el buzón. Ahora consultamos el resultado.

```powershell
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
```

**Antes de leer:** comprobar que el destinatario tiene un pendiente. Si aún tiene cero, repetir solo esta consulta después de un momento. No reenviar el mensaje: cada POST nuevo genera otro UUID.

```powershell
Invoke-RestMethod -Method Post -Uri "$base/usuarios/$buzon/lecturas" -ContentType 'application/json; charset=utf-8' -Body '{"cantidad":1}' | ConvertTo-Json
```

**Resultado esperado:** `mensajes` contiene `ana:Hola desde la Ev5` y quedan cero pendientes.

**Diego cierra:**

> Aquí comprobamos la aplicación del envío. La consulta de pendientes no consume mensajes; la lectura sí retira uno. El recorrido fue HTTP, cola, procesador y gRPC; luego volvimos a consultar desde el cliente HTTP.

## 3:00 a 5:00. Caída elegida: procesador

**Diego predice antes de detenerlo:**

> Vamos a detener el único procesador. La API y RabbitMQ seguirán disponibles, así que esperamos que un envío sea aceptado, pero quede esperando en la cola. Al recuperar el procesador esperamos leer ese mismo texto.

```powershell
docker compose stop procesador
$json = @{origen='ana'; destino=$buzon; texto='Estaba en la cola'} | ConvertTo-Json -Compress
$respuesta = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/mensajes" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
$respuesta.StatusCode
$pendiente = $respuesta.Content | ConvertFrom-Json
$pendiente | Format-List
docker compose exec -T rabbitmq rabbitmqctl -q list_queues name durable messages_ready messages_unacknowledged consumers
```

**Resultado esperado en una cola sin trabajo anterior:** `operaciones true 1 0 0`.

**Sebastián explica:**

> Tenemos una cola durable, un mensaje listo, cero mensajes entregados pendientes de ACK y cero consumidores. El 202 confirmó la aceptación aunque el procesador estuviera detenido. La caída ocurrió antes de que el consumidor recibiera el mensaje.

Recuperar y comprobar:

```powershell
docker compose start procesador
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
```

Si todavía hay cero pendientes en el buzón, repetir solo la consulta. Cuando aparezca uno:

```powershell
Invoke-RestMethod -Method Post -Uri "$base/usuarios/$buzon/lecturas" -ContentType 'application/json; charset=utf-8' -Body '{"cantidad":1}' | ConvertTo-Json
docker compose logs --tail 30 procesador | Select-String $pendiente.id_mensaje
```

**Señalar:** `ana:Estaba en la cola` y las líneas `Aplicado` y `ACK` del UUID enviado. Si el log todavía no aparece, repetir la consulta de logs, no la lectura.

**Sebastián explica:**

> El procesador confirma a RabbitMQ después de aplicar el envío. Si muere antes del ACK, puede haber reentrega. Conservamos el UUID para que el servidor reconozca una operación ya aplicada mientras siga vivo. La entrega admite repeticiones: no afirmamos exactamente una vez de extremo a extremo.

**Evidencia breve de configuración para mensajería:** dejar estas líneas ubicadas antes de presentar. La fila de la cola prueba `durable`; el log muestra el ACK. Completar señalando:

- [api.py](api.py): `confirm_delivery()` y publicación con `persistente=True`.
- [cola.py](../semana-13/laboratorio/cola.py): `durable=True` y `delivery_mode=2` para mensajes persistentes.
- [procesador.py](procesador.py): `auto_ack=False` y `basic_ack` después de `chat.Enviar`.
- [compose.yaml](../compose.yaml): volumen `mensajes` del broker y `DEDUP: "1"` en gRPC.

La persistencia ante reinicio del broker y la caída entre aplicación y ACK tienen evidencia previa enlazada al final. No describir esas pruebas como ejecutadas hoy si solo se mostró la caída anterior a la entrega.

## 5:00 a 7:00. Caída que elija el docente

Ejecutar solo la alternativa elegida. Pronunciar la predicción primero y recuperar el nodo al terminar.

### Opción A: api1 o api2

**Predicción:** «Al perder una API, Nginx seguirá atendiendo por la otra. Los buzones no cambian porque están en gRPC».

```powershell
docker compose stop api1
1..4 | ForEach-Object { (Invoke-RestMethod "$base/usuarios").replica }
docker compose start api1
```

**Esperado:** las consultas responden desde `api2`; la primera puede tardar mientras Nginx detecta la caída. Si se elige `api2`, intercambiar los nombres. Nginx puede tardar unos segundos en volver a usar la réplica recuperada.

### Opción B: RabbitMQ

**Predicción:** «Las consultas siguen funcionando por gRPC. Un envío nuevo falla con 503 porque la API no obtiene confirmación de publicación».

```powershell
docker compose stop rabbitmq
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
$json = @{origen='ana'; destino=$buzon; texto='Sin broker'} | ConvertTo-Json -Compress
try {
    Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base/mensajes" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
} catch {
    if ($null -ne $_.Exception.Response) { [int]$_.Exception.Response.StatusCode }
    $_.ErrorDetails.Message
}
docker compose up -d --wait rabbitmq
docker compose logs --tail 10 procesador
```

**Explicar:** consulta disponible, envío rechazado con `PUBLICACION_NO_CONFIRMADA`; el worker intenta reconectarse. Una publicación no confirmada no autoriza a afirmar entrega. La cola durable, los mensajes persistentes y el volumen protegen el trabajo pendiente ante un reinicio del broker; no protegen los buzones en memoria de gRPC.

### Opción C: servidor gRPC

**Predicción:** «Las consultas fallarán con 503 por indisponibilidad o 504 al vencer el plazo de dos segundos. También dependen de gRPC el registro, la lectura y la validación de usuarios antes de publicar un envío. Al reiniciarlo se pierden los buzones y los UUID guardados en memoria».

```powershell
docker compose stop grpc
curl.exe --max-time 5 -sS -i "$base/usuarios"
docker compose up -d --wait grpc
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
```

**Señalar:** el usuario de prueba desapareció y vuelven los usuarios iniciales. Registrar nuevamente el destinatario para continuar:

```powershell
$json = @{usuario=$buzon} | ConvertTo-Json -Compress
Invoke-RestMethod -Method Post -Uri "$base/usuarios" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
```

**Explicación:** «El deadline limita la espera, pero no conserva estado. Este servidor sigue siendo un punto único de falla. Para proteger mensajes ya aplicados necesitamos persistir los buzones y la deduplicación de manera atómica».

### Opción D: Nginx

**Predicción:** «El cliente perderá su única entrada pública. Las piezas internas pueden seguir activas, pero el cliente no podrá consultarlas por el puerto 8080».

```powershell
docker compose stop nginx
curl.exe --max-time 3 -sS -i "$base/usuarios"
docker compose start nginx
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json
```

**Esperado:** fallo de conexión mientras Nginx está detenido y respuesta después de recuperarlo. Si todavía no escucha, repetir la consulta. Tener dos API no elimina este punto único de falla.

### Opción E: procesador

Repetir la sección anterior cambiando el texto por `Segunda prueba del procesador`. Usar el nuevo `$pendiente.id_mensaje` para comprobar sus logs. No confundir el resultado con el envío anterior.

## 7:00 a 8:00. Mejoras y evidencia

**Diego, mostrando el informe de Ev4 y el diagrama actual:**

> En la evaluación 4 documentamos un cliente y un servidor gRPC. Ahora integramos la entrada Nginx, dos API, gRPC, RabbitMQ y el procesador. El diagrama actual representa esos seis contenedores y distingue la consulta síncrona del envío asíncrono.

**Sebastián, mostrando el UUID y la medición:**

> También ampliamos la evidencia: seguimos un envío desde el 202 hasta su texto en el buzón y su ACK. En nuestra prueba de la semana 13 se completaron 12 de 12 envíos con ACK manual y 8 de 12 con ACK automático al caer un consumidor. Esa observación respalda confirmar después de aplicar la operación. Seguimos teniendo una limitación: los buzones y la deduplicación se pierden si reinicia gRPC.

**Preparación necesaria para D5:** la rúbrica pide dos correcciones de la retroalimentación, además de la medición propia. Las dos mejoras anteriores son verificables, pero no se encontró en los archivos revisados una devolución del docente que permita atribuirlas a sus comentarios. Antes de presentar, contrastarlas con la devolución real y explicar «nos indicaron X; lo corregimos en Y». No inventar comentarios ni dar por cumplido ese requisito solo por mencionar mejoras.

## Preguntas probables: respuestas para ambos

| Pregunta | Respuesta breve |
|---|---|
| ¿Por qué gRPC para consultar? | Necesitamos el estado actual para responder al cliente; usamos contrato tipado y deadline de 2 s. |
| ¿Por qué una cola para enviar? | Permite aceptar trabajo mientras el procesador no está disponible, siempre que la API pueda validar por gRPC y publicar en RabbitMQ. |
| ¿Qué significa 202? | RabbitMQ confirmó la publicación; no garantiza que el envío ya esté aplicado. |
| ¿Confirmación de publicación y ACK son lo mismo? | No. RabbitMQ confirma a la API la publicación; el procesador confirma a RabbitMQ después de aplicar. |
| ¿Qué pasa con un duplicado? | La reentrega conserva el UUID y gRPC reconoce solicitudes ya procesadas mientras conserve su tabla en memoria. |
| ¿Repetir un POST es seguro? | La API crea un UUID nuevo en cada envío. La deduplicación de reentregas no evita dos mensajes creados por dos POST separados. |
| ¿Qué sobrevive a un reinicio? | El trabajo pendiente del broker usa cola durable, mensajes persistentes y volumen. Los buzones y UUID de gRPC no sobreviven a su reinicio. |
| ¿Dos API duplican los buzones? | No; ambas consultan el mismo servidor de dominio. |
| ¿La prueba de hoy demuestra la reentrega antes del ACK? | La caída principal ocurre antes de consumir. La ventana después de aplicar y antes del ACK tiene evidencia de un ensayo separado. |
| ¿Qué falta para tolerar la caída de gRPC? | Persistir estado y deduplicación juntos; para disponibilidad, también diseñar replicación y recuperación del servidor. |

## Fuentes del guion y comprobación antes del ensayo

- Enunciado y rúbrica: `Evaluacion_05_Enunciado_Rubrica.pdf`, facilitado por el equipo. Se usa como criterio de preparación; no implica haber ejecutado la demo ni autoriza publicaciones o commits.
- [Evaluación 3](../semana-07/laboratorio/guion_demo.md): reparto de roles, predicción antes de la caída y explicación desde el cliente.
- [Informe de evaluación 4](../docs/informe/informe.md): elección de gRPC, contrato, reintentos y limitaciones del estado en memoria.
- [Demo de semana 12](../semana-12/demo/GUION.md): recuperación de nodos y observación de estado perdido.
- [Demo de semana 13](../semana-13/demo/README.md) y [medición del equipo](../semana-13/laboratorio/observaciones_semana13.md): persistencia, ACK y reentrega. El laboratorio S13 usaba Pyro5; Ev5 aplica esas decisiones usando gRPC.
- [Demo de semana 14](../semana-14/demo/LEEME.md): diferencia entre suscriptor durable y temporal; el topic exchange no se presenta como parte de Ev5.
- [Guion original y evidencia del ensayo integrado](GUION.md#evidencia-del-ensayo-integrado): resultados históricos de Ev5, incluida la caída entre aplicación y ACK.

**Para ensayar:** verificar que cada envío aparece una sola vez, que se recupera cada nodo y que ambos pueden explicar 202, ACK y pérdida de memoria. Si un mensaje no aparece, consultar `docker compose ps` y `docker compose logs --tail 20 procesador`; no ocultar el fallo reenviándolo. Las salidas históricas sirven de respaldo, pero no reemplazan la demostración en vivo requerida por la rúbrica.

**Límite respecto de D4:** la rúbrica valora no perder mensajes confirmados. El despliegue actual pierde mensajes ya aplicados cuando reinicia gRPC. Este guion lo declara; cambiar la narración no resuelve esa limitación técnica ni garantiza el máximo puntaje.

Al terminar, fuera del tiempo de presentación:

```powershell
docker compose down
```

Esto conserva el volumen de RabbitMQ. No añadir `-v` si se quiere conservar el trabajo pendiente del broker.
