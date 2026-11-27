# Análisis de speedup - SD-Jaune-Asencio

Diego Jaune y Sebastián Asencio. Ejecución: 27-11-2026.
Docker: 8 CPU lógicas; N=5.000.000; 40 trozos; prefetch=1; una corrida por p.

## 1. Resultados

| p | Corridas | T(p), s | S(p) | E(p) | Karp-Flatt |
|---|---|---|---|---|---|
| 1 | 1 | 28,20 | 1,00 | 1,00 | - |
| 2 | 1 | 16,72 | 1,69 | 0,84 | 0,186 |
| 3 | 1 | 15,27 | 1,85 | 0,62 | 0,312 |
| 4 | 1 | 12,37 | 2,28 | 0,57 | 0,251 |

[Gráfico](mediciones/speedup.svg) y [CSV](mediciones/mediciones.csv).
Todas las corridas verificaron 348.513 primos, `ok=True`.
S(p)=T(1)/T(p); E(p)=S(p)/p. No se observó meseta hasta p=4.

## 2. Tres causas de la aceleración no lineal

1. **Parte serial y comunicación.** El master publica tareas y reúne resultados
   por un único canal; cada trozo implica JSON y tráfico por RabbitMQ. Karp-Flatt
   vale 0,186 / 0,312 / 0,251: hay sobrecostes respecto del ideal, pero su variación
   impide atribuirlos exclusivamente a una fracción serial fija. La criba y la
   espera inicial de workers ocurren fuera del intervalo medido. No se midió
   por separado el coste de red: esta explicación se apoya en el flujo del código.
2. **Recursos compartidos.** Con un worker se acumularon 28,15 s de cálculo;
   con cuatro, 47,68 s entre todos. El mismo trabajo consume más segundos
   agregados al ejecutarse concurrentemente, compatible con contención y
   planificación de CPU. Las 8 CPU disponibles no implican ocho núcleos físicos
   exclusivos: también trabajan el broker, Windows y WSL2. No se aisló su uso,
   por lo que no se puede cuantificar cuánto explica cada componente.
3. **Desbalance y granularidad.** Con cuatro workers y 40 trozos, las ocupaciones
   fueron 11,28 a 12,35 s. Con 8 trozos se ampliaron a 8,66 a 12,83 s: aunque todos
   recibieron dos tareas, su coste fue desigual. `prefetch=1` ayuda a repartir
   tareas disponibles, pero no puede dividir una tarea larga ya asignada.
   La demo previa también bajó de 16,0 a 8,5 s al activar ese reparto justo.

Evidencia: [logs de medición](evidencia/master_worker.txt) y
[demo](evidencia/demo_justo.txt). Son indicios compatibles con estas causas,
no una descomposición experimental exacta de cada sobrecoste.

## 3. Experimento propio

Se cambió solo TROZOS de 40 a 8, manteniendo N y cuatro workers. Esperábamos
menos tráfico, pero peor balance. El tiempo pasó de **12,365 a 12,838 s**
(**3,83% más**), con `ok=True`; la diferencia de ocupación creció de 1,07 a 4,17 s.
El resultado concuerda con peor balance, aunque una corrida no permite separar
ese efecto del ruido del equipo. [CSV independiente](mediciones/experimento_trozos8.csv).

## 4. Conclusión para el integrador

Usaríamos **dos procesadores** para repartir entregas y recuperar el trabajo si
uno cae, con ACK manual y prefetch=1, como se verificó en el chat. Cuatro workers
fueron mejores para primos, pero ese cálculo intensivo en CPU no mide la capacidad
del chat, cuyas entregas llaman al mismo servidor. No justificaríamos cuatro
procesadores del chat únicamente con este benchmark.
