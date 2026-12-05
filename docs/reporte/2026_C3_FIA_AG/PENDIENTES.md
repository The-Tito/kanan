# Estado del cierre del reporte de Kanan

## Entrega del 4 de diciembre de 2026

- El título, la problemática, el resumen, el abstract, los resultados y las conclusiones presentan el alcance estatal. La validación documenta el mapa sintético inspirado en La Sepultura, Tres Picos y la Frailesca. Los resultados de la Frailesca incluyen el sobreajuste observado.
- Las capturas corresponden a la interfaz operativa. Se usó el preajuste «Completa» para el mapa sintético y se abrió el selector de INEGI en Tres Picos. La corrida sintética en la app volvió a mostrar 855 ha frente a 1 318 ha sin brechas, con cifras redondeadas.
- Se verificaron 170 casos de prueba en 19 archivos. Pasaron 169 y se omitió la consulta en vivo a INEGI, que se habilita con `KANAN_PRUEBAS_RED`. Ruff pasó sin hallazgos.
- Los nombres con acentos y la carrera «Ingeniería en Software» se conservaron según la portada de origen. El ejemplo de 30 escenarios se atribuye a la entrada de la bitácora del 16 de noviembre de 2026.
- El registro de padres e hijos antes de la poda está integrado en `develop` desde `05acc25`.

El PDF de entrega tiene 70 páginas, con citas y referencias cruzadas resueltas. Se genera desde esta carpeta con `tectonic -X compile Reporte.tex`. Con una distribución de pdfLaTeX se usa la secuencia `pdflatex Reporte.tex`, `bibtex Reporte` y dos ejecuciones más de `pdflatex Reporte.tex`.

## Ampliaciones opcionales

- Comparar las nueve zonas de ejemplo. El registro anterior documenta que se completó Sierra Madre (límite de La Sepultura) y se detuvo la corrida de Depresión Central. Los scripts originales estaban en una carpeta temporal de otra máquina. Para publicar la tabla y la figura se necesitan resultados reproducibles de las nueve zonas bajo la misma configuración.
