# Evaluación 5: comandos de la demo

Todo se ejecuta en PowerShell, desde la raíz del repositorio. `cli` = `docker compose exec cliente python cliente_http.py`.

## Antes de empezar (fuera de los 8 minutos)

```powershell
docker compose up -d --build --wait
docker compose restart grpc          # buzones limpios: solo ana y beto
docker compose ps                    # 7 contenedores: cliente, nginx, api1, api2, grpc, rabbitmq, procesador
docker compose exec cliente python cliente_http.py POST /usuarios usuario=carla
```

Esperado: `201` con `carla` y `0` pendientes.

## 0:00 a 1:00. Arquitectura (Sebastián)

Mostrar el diagrama. Cliente → Nginx 8080 → api1/api2 :8000 → gRPC :50051 (síncrono, plazo 2 s) y RabbitMQ :5672 → procesador → gRPC (asíncrono).

```powershell
docker compose exec rabbitmq rabbitmqctl -q list_exchanges name type durable | Select-String chat
docker compose exec rabbitmq rabbitmqctl -q list_bindings source_name routing_key destination_name | Select-String chat
```

Esperado: `chat topic true` y `chat chat.mensaje.# operaciones`.

## 1:00 a 3:00. Recorrido de punta a punta (Diego)

**Síncrono (REST → gRPC):** repetirlo para que aparezcan las dos réplicas.

```powershell
docker compose exec cliente python cliente_http.py GET /usuarios
docker compose exec cliente python cliente_http.py GET /usuarios
```

**Asíncrono (REST → cola → procesador):**

```powershell
docker compose exec cliente python cliente_http.py POST /mensajes origen=ana destino=carla "texto=Hola desde la Ev5"
docker compose exec cliente python cliente_http.py GET /usuarios
docker compose exec cliente python cliente_http.py POST /usuarios/carla/lecturas cantidad=1
```

Esperado: `202` con `id_mensaje`; luego `carla: 1`; luego `["ana:Hola desde la Ev5"]`.

## 3:00 a 5:00. Caída propia: procesador (Diego predice, Sebastián ejecuta)

> Predicción: la API sigue aceptando (202), el mensaje queda en la cola durable y al volver el procesador se entrega.

```powershell
docker compose stop procesador
docker compose exec cliente python cliente_http.py POST /mensajes origen=ana destino=carla "texto=Estaba en la cola"
docker compose exec rabbitmq rabbitmqctl -q list_queues name durable messages_ready messages_unacknowledged consumers
```

Esperado: `operaciones true 1 0 0`.

```powershell
docker compose start procesador
docker compose exec cliente python cliente_http.py GET /usuarios
docker compose exec cliente python cliente_http.py POST /usuarios/carla/lecturas cantidad=1
docker compose logs --tail 10 procesador
```

Esperado: `["ana:Estaba en la cola"]` y en el log `Aplicado` y `ACK` con el mismo `id_mensaje`.

Explicar: ACK manual después de aplicar → al menos una vez; un duplicado conserva el UUID y gRPC lo descarta (`DEDUP=1`).

## 5:00 a 7:00. Caída que elige el docente

Decir la predicción antes de cada `stop`. Recuperar el nodo al terminar.

| Nodo | Predicción | Comandos |
|---|---|---|
| `api1` / `api2` | Nginx atiende con la otra réplica | `docker compose stop api1` → `cli GET /usuarios` (x2) → `docker compose start api1` |
| `rabbitmq` | Consultas OK; envío falla con 503 `PUBLICACION_NO_CONFIRMADA` | `docker compose stop rabbitmq` → `cli GET /usuarios` → `cli POST /mensajes origen=ana destino=carla "texto=Sin broker"` → `docker compose up -d --wait rabbitmq` |
| `grpc` | 503/504 por el plazo de 2 s; al volver se pierden los buzones en memoria | `docker compose stop grpc` → `cli GET /usuarios` → `docker compose up -d --wait grpc` → `cli GET /usuarios` → `cli POST /usuarios usuario=carla` |
| `nginx` | El cliente pierde la única entrada | `docker compose stop nginx` → `cli GET /usuarios` → `docker compose start nginx` → `cli GET /usuarios` |
| `procesador` | Igual que la caída propia | Repetir la sección anterior con `"texto=Segunda prueba"` |

## 7:00 a 8:00. Mejoras y medición

- Ev4 → Ev5: integración completa con Nginx, 2 API, gRPC, RabbitMQ con topic exchange y procesador.
- Medición de la semana 13: 12 de 12 envíos con ACK manual frente a 8 de 12 con ACK automático al caer el consumidor.
- Limitación: los buzones viven en memoria del servidor gRPC.

## Al terminar

```powershell
docker compose down                  # sin -v, para conservar el volumen de RabbitMQ
```
