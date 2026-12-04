# Semana 14, observaciones del laboratorio (Guía N°6)

Equipo ____________________  Dominio ____________________  Fecha 27-11-2026

Integrantes ______________________________________________________________

## Paso 2. Filtrado por tópico con el dominio propio

Claves de ruteo de nuestro dominio, con la forma `<dominio>.<operacion>.<objeto>`

| Suscriptor | Claves de enlace (CLAVES) | Cola (temporal o durable) |
|---|---|---|
| auditoria | `#` | durable, `auditoria` |
| _______________ | | temporal |
| _______________ | | temporal |

Antes de publicar, anoten qué suscriptor creen que recibe cada evento (sí o no). Después anoten lo que vieron.

| Clave publicada | auditoria (predicción / visto) | ________ (predicción / visto) | ________ (predicción / visto) |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
| | | | |

Evento publicado cuando nadie estaba suscrito. ¿Qué mostró `evento.py` y por qué?

>

## Paso 3. Falla provocada, suscriptores apagados

Publicamos ____ eventos con los dos suscriptores detenidos.

| Suscriptor | Tipo de cola | Eventos recibidos al volver |
|---|---|---|
| auditoria | durable | |
| ________ | temporal | |

Expliquen la diferencia usando las palabras transiente y persistente (Tanenbaum, cap. 4).

>

## Paso 4. Flujo continuo, línea base

| Escenario | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Jitter final (ms) |
|---|---|---|---|---|---|
| base | | | | | |

## Paso 5. Falla provocada en el flujo, monitor pausado 5 segundos

| Escenario | FRESCURA_MS | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Latencia máx (ms) | Jitter máx (ms) |
|---|---|---|---|---|---|---|---|
| pausa | 0 | | | | | | |
| pausa_frescura | 500 | | | | | | |

¿Por qué la latencia máxima casi no cambia entre los dos escenarios, aunque la media y el p95 bajan mucho?

>

## Preguntas de cierre

1. En nuestro dominio, ¿qué datos se comportan como mensajes (cada uno importa) y cuáles como flujo (solo importa el más reciente)? Den un ejemplo de cada uno.

>

2. Si mañana se agrega un nuevo consumidor de nuestros eventos, ¿qué hay que cambiar en el publicador? Justifiquen con el desacoplamiento de pub/sub.

>

3. ¿Qué parte de este laboratorio van a usar en la presentación del 4 de diciembre?

>
