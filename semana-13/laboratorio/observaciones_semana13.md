# Observaciones Semana 13, equipo ____________

Fecha 20-11-2026. Integrantes ______________________

## Entorno

- CPU asignadas a Docker en el notebook donde se midió ____
- Sistema operativo ____

## Paso 2. Persistencia

- Mensajes publicados con el procesador apagado ____
- Mensajes que llegaron después de reiniciar el broker ____
- ¿Por qué no se perdieron? Nombren las dos condiciones que tuvieron que cumplirse.

## Paso 3. Reentrega

- Réplica que mataron ____ e id del mensaje que tenía a medio procesar ____
- ¿En qué réplica reapareció y con qué marca?
- Con AUTO_ACK=1, de 12 mensajes ¿cuántos terminaron? ____ ¿Dónde quedaron los otros?
- ¿Qué semántica de la semana 11 (maybe, at-least-once, at-most-once) vieron en cada caso?

## Paso 4 y 5. Speedup

Peguen la tabla que imprime `graficar.py`.

```
(pegar aquí)
```

- ¿Con cuántos workers deja de mejorar el tiempo?
- ¿Coincide con la cantidad de CPU de Docker?
