# Análisis de speedup, equipo ____________

Trabajo autónomo de la Semana 13. Plazo jueves 26-11-2026 a las 18.00. Máximo una plana.

## 1. Resultados

Tabla de `graficar.py` y el gráfico `mediciones/speedup.svg` enlazado.

## 2. ¿Por qué el speedup no es lineal?

Expliquen con sus datos al menos tres causas. Para cada una digan qué evidencia la respalda.

- Parte serial del master (publicar tareas, juntar resultados). Usen la columna Karp-Flatt.
- Recursos físicos (CPU asignadas a Docker, otros programas abiertos).
- Costo de comunicación (ida y vuelta al broker por cada trozo, serialización JSON).
- Desbalance de carga (los trozos altos cuestan más que los bajos). ¿Ayudó prefetch=1?

## 3. Experimento propio

Cambien una variable y midan de nuevo. Por ejemplo `TROZOS=8` frente a `TROZOS=200`,
o `N` más grande. Expliquen qué esperaban, qué obtuvieron y por qué.

## 4. Conclusión para el proyecto integrador

¿Cuántos workers usarían en su proyecto y por qué?
