# Semana 14, demos del jueves 26-11-2026 (uso del docente)

Antes de la clase, con internet, dejar todo construido y descargado.

```bash
docker compose --profile herramientas build
docker compose pull rabbitmq
```

## Demo A, flujo UDP con jitter y buffer de reproducción (bloque 1)

Tres contenedores, `emisor` manda 50 paquetes por segundo, `red` los retiene un tiempo
variable (un tc netem de juguete escrito en Python) y `receptor` los reproduce con un
retardo fijo medido desde la emisión.

```bash
docker compose up -d emisor red receptor
docker compose logs -f receptor                   # dejar abierto en otra terminal
JITTER_MS=30 docker compose up -d red             # falla provocada, la red se vuelve irregular
BUFFER_MS=150 docker compose up -d receptor       # corrección, más buffer
docker compose stop emisor red receptor
```

En PowerShell las variables se fijan antes, por ejemplo
`$env:JITTER_MS="30"; docker compose up -d red`, y se borran con `Remove-Item Env:JITTER_MS`.

Resultado probado (red 40 ms de media)

| Situación | Jitter | Cortes | Se reproduce a |
|---|---|---|---|
| Red pareja, buffer 60 ms | ~0,1 ms | 0% | 60 ms |
| Red con jitter 30 ms, buffer 60 ms | ~25 a 45 ms | ~25% | 60 ms |
| Red con jitter 30 ms, buffer 150 ms | ~25 a 45 ms | 0% | 150 ms |

## Demo B, pub/sub con topic exchange (bloque 2)

```bash
docker compose up -d rabbitmq
# terminal 1, 2 y 3
docker compose run --rm -e NOMBRE=panel     -e CLAVES="pmontt.#"   suscriptor
docker compose run --rm -e NOMBRE=alarmas   -e CLAVES="*.*.oxigeno" suscriptor
docker compose run --rm -e NOMBRE=historico -e CLAVES="#" -e COLA=historico suscriptor
# terminal 4
docker compose run --rm evento pmontt.jaula3.oxigeno 5.1
docker compose run --rm evento chiloe.jaula1.temperatura 11.4
docker compose run --rm evento chiloe.jaula2.oxigeno 4.2
docker compose run --rm evento aysen.jaula1.salinidad 31.0
```

Falla provocada, Ctrl+C en `panel` y en `historico`, publicar tres eventos más y volver a
levantar ambos. `historico` (cola durable) recibe los tres, `panel` (cola temporal) ninguno.

Limpieza `docker compose --profile herramientas down -v`.
