# Semana 13, demos del jueves 19-11 (computador del docente)

Levantar antes de la clase (la primera vez descarga la imagen de RabbitMQ y construye la de Python).

    docker compose up -d rabbitmq
    docker compose --profile herramientas build

Consola web http://localhost:15672 con guest / guest, pestaña Queues.

## Demo A, persistencia (bloque 1)

    docker compose run --rm productor
    docker compose run --rm -e PERSISTENTE=0 productor
    # consola: demo_pedidos con 20 mensajes en Ready
    docker compose restart rabbitmq
    # consola (recargar): quedan 10
    docker compose run --rm consumidor
    # resumen, persistentes=10 transientes=0

## Demo B, reparto de trabajo (bloque 2)

    docker compose --env-file reparto_rr.env up -d --scale worker=3 worker
    docker compose run --rm tareas
    # un worker con 16 s ocupado, los otros con 2 s, total cerca de 16 s
    docker compose --env-file reparto_justo.env up -d --scale worker=3 worker
    docker compose run --rm tareas
    # carga pareja, total cerca de 8 s
    docker compose logs worker     # muestra quien tomo cada tarea

Falla provocada opcional, durante la segunda corrida

    docker compose ps worker
    docker kill sd13demo-worker-2

La tarea que tenia vuelve a la cola y la toma otro worker. La corrida termina igual, pero mas tarde.

## Limpieza

    docker compose down -v
