# Evaluación 5 · Guion de la demo del chat

**Duración:** 8 minutos de demostración y 3 de preguntas. Abran PowerShell en la raíz del repositorio y mantengan la misma terminal durante el ensayo. Los comandos HTTP pasan por Nginx en el puerto 8080. Los comandos de Docker permiten observar y detener nodos.

## Antes de presentar

```powershell
docker compose up -d --build --wait                  # Construye y levanta los seis contenedores del chat.
docker compose ps                                   # Comprueba nginx, api1, api2, grpc, rabbitmq y procesador.
$base = 'http://localhost:8080'                      # Entrada pública del cliente.
$buzon = 'demo_' + (Get-Date -Format 'HHmmssfff')    # Crea un nombre distinto para cada ensayo.
```

Pega estas funciones una vez para que los comandos en vivo quepan en la pantalla.

```powershell
function Solicitar($ruta, $datos) {
    $json = $datos | ConvertTo-Json -Compress       # Codifica los argumentos como JSON.
    $http = Invoke-WebRequest -UseBasicParsing -Method Post -Uri "$base$ruta" -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($json))
    Write-Host ("HTTP {0}" -f $http.StatusCode)     # Muestra 201 al registrar, 202 al encolar y 200 al leer.
    $http.Content | ConvertFrom-Json                # Devuelve los campos de la respuesta al guion.
}

function Mostrar-Entrega {
    for ($i = 0; $i -lt 40; $i++) {
        $lista = Invoke-RestMethod "$base/usuarios"  # Consulta los pendientes sin consumirlos.
        if ($lista.usuarios.$buzon -gt 0) {
            return (Solicitar "/usuarios/$buzon/lecturas" @{cantidad=1})  # Lee y retira exactamente un texto.
        }
        Start-Sleep -Milliseconds 250                # Da tiempo al worker para aplicar el envío.
    }
    throw 'No apareció el envío en 10 s. Revisa docker compose logs --tail 10 procesador.'
}

Solicitar '/usuarios' @{usuario=$buzon}              # Registra un destinatario vacío antes de la demo.
```

El usuario nuevo evita confundir entregas con los 100 pendientes iniciales de Ana y Beto, heredados de la semana 11. Deja abierto el [diagrama editable](../proyecto/arquitectura_ev5.drawio).

## 0:00–1:00 · Arquitectura

**Diego apunta al camino de consulta.** «El cliente solo habla HTTP con Nginx. Las dos réplicas FastAPI consultan los mismos buzones mediante gRPC. Para mostrar quién tiene mensajes pendientes, necesito la respuesta ahora y pongo un plazo de dos segundos».

**Sebastián señala la cola.** «Para enviar un texto, la API valida los usuarios y publica una tarea persistente con UUID. RabbitMQ la dirige por su exchange predeterminado a la cola durable `operaciones`. El worker llama a `Enviar` por gRPC y confirma al broker cuando termina». En el diagrama se ven los puertos internos 8000, 50051 y 5672.

## 1:00–3:00 · Dos recorridos desde el cliente

```powershell
1..4 | ForEach-Object { (Invoke-RestMethod "$base/usuarios").replica }  # Identifica qué API atendió cada consulta.
Invoke-RestMethod "$base/usuarios" | ConvertTo-Json                     # Muestra el resultado de la llamada síncrona Usuarios.
$envio = Solicitar '/mensajes' @{origen='ana'; destino=$buzon; texto='Hola desde la Ev5'}
$envio | Format-List                                                    # Señala estado aceptado, UUID y réplica.
Mostrar-Entrega | ConvertTo-Json                                        # Comprueba en el buzón el texto ana:Hola desde la Ev5.
```

**Qué decir.** «El `POST /mensajes` responde HTTP 202 cuando el broker confirma la publicación. La prueba de que se aplicó es leer el texto desde el buzón. Tanto el worker como las dos réplicas usan el mismo servidor de dominio».

## 3:00–5:00 · Caída del procesador elegida por el equipo

**Antes del primer comando:** «Al detener el procesador, RabbitMQ todavía podrá aceptar un envío. Esperamos un mensaje listo y cero consumidores. Al volver el procesador, esperamos leer ese mismo texto».

```powershell
docker compose stop procesador                                          # Detiene el único consumidor.
$pendiente = Solicitar '/mensajes' @{origen='ana'; destino=$buzon; texto='Estaba en la cola'}
$pendiente | Format-List                                                # Muestra que el sistema aceptó el envío con el worker apagado.
docker compose exec -T rabbitmq rabbitmqctl -q list_queues name durable messages_ready messages_unacknowledged consumers
docker compose start procesador                                         # Vuelve a conectar el consumidor.
Mostrar-Entrega | ConvertTo-Json                                        # Devuelve ana:Estaba en la cola.
docker compose logs --tail 12 procesador | Select-String $pendiente.id_mensaje  # Sigue el mismo UUID hasta el ACK.
```

**Qué señalar en la cuarta línea.** La fila `operaciones true 1 0 0` indica una cola durable, un mensaje esperando, cero entregas pendientes de ACK y cero consumidores. Aquí el fallo ocurre **antes de la entrega**. La reentrega después de aplicar y antes del ACK se comprobó aparte, como se indica al final.

## 5:00–7:00 · Caída que elija el docente

Pronuncien primero la predicción correspondiente. Ejecuten solo la opción elegida y recuperen el nodo antes de continuar.

| Nodo | Predicción | Detener | Comprobar desde el cliente | Recuperar |
|---|---|---|---|---|
| Una réplica | Nginx sigue atendiendo las consultas mediante la réplica disponible. | `docker compose stop api1` | `1..4 \| ForEach-Object { (Invoke-RestMethod "$base/usuarios").replica }` muestra cuatro veces `api2`. | `docker compose start api1` |
| RabbitMQ | La consulta gRPC sigue disponible. Un envío nuevo devuelve 503 porque la publicación no fue confirmada. | `docker compose stop rabbitmq` | `Invoke-RestMethod "$base/usuarios"` sigue funcionando. Después ejecuten `Solicitar '/mensajes' @{origen='ana'; destino=$buzon; texto='Sin broker'}` y señalen el error HTTP. | `docker compose up -d --wait rabbitmq`. El procesador se reconecta. |
| Servidor gRPC | La consulta falla con 503 si detecta indisponibilidad o con 504 si vence el plazo de 2 s. Las altas, lecturas y validaciones de nuevos envíos también dependen de ese servidor. | `docker compose stop grpc` | `curl.exe -sS -i "$base/usuarios"` muestra el código HTTP. | `docker compose up -d --wait grpc`. Comprueben `Invoke-RestMethod "$base/usuarios"`. El reinicio restablece los buzones en memoria. |
| Nginx | El cliente pierde la única entrada pública. Los servicios internos pueden seguir trabajando. | `docker compose stop nginx` | `curl.exe --max-time 3 "$base/usuarios"` muestra el fallo de conexión. | `docker compose start nginx` |

Si el docente elige el procesador, usen la secuencia del bloque anterior con otro texto. Si elige `api2`, intercambien los nombres de las réplicas. Tras reiniciar gRPC, vuelvan a registrar el destinatario con `Solicitar '/usuarios' @{usuario=$buzon}` para seguir enviándole mensajes.

## 7:00–8:00 · Cambios desde la Ev4 y evidencia

1. **Del diagrama de gRPC al despliegue completo.** Proyecten el draw.io y usen `docker compose ps` para relacionar los seis contenedores con los dos recorridos que acaba de hacer el cliente.
2. **De describir la caída a seguir un envío real.** Muestren el UUID de la respuesta HTTP, la fila de la cola y el ACK del mismo UUID. Eso permite distinguir aceptación, aplicación y confirmación.
3. **Decisión respaldada por una medición propia.** «En la semana 13 llegaron 12 de 12 envíos con ACK manual y 8 de 12 con ACK automático al caer un consumidor. Por eso confirmamos después de aplicar». [Medición del equipo](../semana-13/laboratorio/observaciones_semana13.md)

Estas mejoras se pueden mostrar en el repositorio. Para atribuirlas a comentarios específicos del docente, compárenlas con la devolución que recibieron.

## Evidencia del ensayo integrado

| Prueba | Resultado observado |
|---|---|
| Consulta y envío normales | Cuatro consultas alternaron entre api1 y api2. Un envío recibió 202 y se leyó el texto original. Un destinatario inexistente recibió 404. |
| Procesador detenido y reinicio del broker | La cola mostró un mensaje listo y cero consumidores antes y después del reinicio de RabbitMQ. Al iniciar el procesador, apareció el texto en el buzón. |
| Una API detenida | Las cuatro consultas siguientes devolvieron 200 desde api2. |
| Caída entre aplicación y ACK | Con `PAUSA_ACK=25` en el worker, RabbitMQ mostró una entrega sin confirmar. Se ejecutó `docker compose kill procesador` y se recreó con la pausa normal de cero. El servidor reconoció el UUID repetido, el worker confirmó la reentrega y el buzón contenía una copia. |
| gRPC sin responder | El cliente recibió HTTP 504 en aproximadamente 2,02 s. Tras reiniciar gRPC se observaron de nuevo solo los usuarios iniciales. |

**Para las preguntas:** la confirmación de publicación la envía RabbitMQ a la API. El ACK de consumo lo envía el worker a RabbitMQ. La cola admite reentrega (*at-least-once*) y el UUID permite deduplicar mientras viva el servidor gRPC. Los mensajes pendientes están en el volumen del broker. Los buzones ya aplicados y la tabla de UUID están en memoria y se pierden si reinicia gRPC.

Al terminar la sesión, `docker compose down` retira los contenedores y conserva el volumen de RabbitMQ.
