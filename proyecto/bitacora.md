# Bitácora del proyecto integrador

## Entrada 1, semana 12 (13-11-2026)

**Integrantes:** Diego Jaune y Sebastián Asencio. Asistencia presencial: por confirmar por el equipo.

**Decisiones y motivos:** continuar mensajería; Directorio como entrada y Conversacion
como borrador remoto. Usar single para compartir la entrada y objetos explícitos
para cada conversación; session se probó, pero liga el estado a la conexión.
Conservar dominio.py de S11, incluido el contador inicial heredado, para comparar transportes.

**Trabajo realizado:** adaptación Pyro5, CLI, pruebas de referencia/copia, cancelación,
excepciones, modos de instancia y fallas. Observaciones y calidad en semana-12/laboratorio/.
Propuesta del integrador: separar Buzon y distribuir entregas entre dos workers.

**Problemas y decisiones:** las referencias no sobreviven al reinicio y los datos
actuales son volátiles. El integrador agregará persistencia y deduplicación; no se
reintentan escrituras automáticamente en S12. Los borradores abandonados necesitan TTL.

| Próximo paso | Responsable propuesto, a validar por el equipo | Plazo |
|---|---|---|
| Revisar alcance con docente y registrar decisión real | Ambos | Revisión docente |
| Integrar RabbitMQ con dos workers y ACK manual | Diego Jaune | 26-11-2026, 18:00 |
| Separar Buzon, persistencia y deduplicación | Sebastián Asencio | 26-11-2026, 18:00 |
| Crear diagrama draw.io y actualizar README | Ambos | Hito S13 |
| Implementar y probar coordinación distribuida | Ambos | 11-12-2026 |

Pendientes administrativos: aprobación docente, validación de responsables y publicación
de la entrega en el repositorio remoto. Esta entrada no certifica asistencia ni aprobación.


## Entrada 2, semana 13 (27-11-2026)

**Integrantes del equipo:** Diego Jaune y Sebastián Asencio.
Ejecución técnica asistida; esta entrada no certifica asistencia presencial.

**Trabajo realizado:** ejecutadas las demos originales de persistencia y reparto
sin modificar su código. Integración de RabbitMQ sobre la base Pyro5 de S12 en
`semana-13/laboratorio/`. El cliente y las conversaciones publican envíos; los
procesadores sin estado llaman al servidor real. Se completaron observaciones,
CSV, SVG, análisis con experimento propio y `topologia_colas.drawio`.

**Decisiones:** cola durable y mensajes persistentes según la demo A; prefetch=1
según la demo B (16,0 frente a 8,5 s); confirmación de publicación y ACK manual
al terminar. UUID por envío y deduplicación atómica en el servidor para tolerar
una reentrega después de aplicar. Dos procesadores para el chat; los workers de
primos se ejecutan aparte, solo durante la medición.

**Resultados:** 20/20 mensajes tras reiniciar el broker; 12/12 con ACK manual y
caída de consumidor; 8/12 con AUTO_ACK=1 (cuatro perdidos). Caída después de aplicar
y antes de confirmar: reentrega reconocida y una sola copia en el buzón.
Conversación remota (confirmar/cancelar/referencia inválida) y descarte de una
operación desconocida verificados. Se restauraron AUTO_ACK=0 y pausas de prueba=0.

**Mediciones:** 1/2/3/4 workers: 28,205 / 16,720 / 15,268 / 12,365 s;
N=5.000.000 y 40 trozos, todos con ok=True. Cuatro workers y 8 trozos: 12,838 s,
ok=True. Docker informó 8 CPU. Evidencias y comandos reproducibles en
`semana-13/laboratorio/evidencia/` y `pruebas_semana13.py`.

**Alcance de esta entrega:** el estado sigue en el servidor en memoria, como S12,
para cumplir la integración solicitada sin adelantar otros hitos. La separación
de Buzon, SQLite, deduplicación durable y coordinación distribuida descritas en
ALCANCE.md continúan como propuesta del integrador; no se dan por implementadas.
No hay garantía de conservación del buzón si se reinicia el servidor, aunque
RabbitMQ conserva sus mensajes pendientes. La prueba de falla cubre consumidores.

**Entrega:** archivos preparados localmente el 27-11-2026, posterior al plazo
original del 26-11 a las 18:00. No se atribuye esta ejecución al día de clase.
Aprobación docente y publicación remota no certificadas por esta entrada.

**Cierre de ejecución:** pruebas y mediciones finalizadas; colas sin mensajes
pendientes ni sin confirmar. Se ejecutó la limpieza del laboratorio con
`docker compose --profile medicion down -v`, retirando los contenedores y el
volumen de pruebas creados en esta ejecución. CSV, SVG y evidencias permanecen
en el repositorio. Publicación mediante commit/push pendiente.

## Entrada 3, semana 14 (03-12-2026)

Para la presentación de la Ev5, distinguiremos dos fallas que afectan al chat de forma diferente. En la Ev4, reiniciar el servidor borró los buzones en memoria. En el laboratorio de esta semana, desconectar al consumidor dejó tres envíos listos en la cola de auditoría y se recuperaron los tres al reconectarlo. Delimitaremos la conclusión de la demo a la caída del suscriptor. La persistencia del buzón tras reiniciar el servidor sigue pendiente.

Al presentar la comparación de la Ev4, identificaremos la operación medida (`usuarios`, 200 consultas) y los tamaños de respuesta como bytes de serialización. La corrección propuesta sale del informe del equipo. [Informe de la Ev4](../docs/informe/informe.md) · [Prueba de desconexión de la semana 14](../semana-14/laboratorio/observaciones.md)
