# Pendientes del reporte de Kanan

Estado al 4 de diciembre de 2026, 21:45 (hora de Chiapas). Detuve el trabajo a pedido de Luis.

## 1. Lo que está hecho

- `docs/reporte/2026_C3_FIA_AG/Reporte.pdf` (73 páginas) compila con MiKTeX sin errores, sin referencias rotas y sin citas sin resolver. Solo queda una caja de 2.6 pt que se sale del margen: el logo de la portada.
  - **Ojo:** ese PDF es anterior a los cambios del reencuadre (sección 2). Hay que volver a compilarlo.
- Cómo compilar (latexmk no funciona porque falta Perl), desde esa carpeta:

  ```
  pdflatex Reporte.tex
  bibtex Reporte
  pdflatex Reporte.tex
  pdflatex Reporte.tex
  ```

- Contenido del reporte:
  - Portada corregida.
  - Capítulo 1 completo: contexto, problemática, propuesta, variables, individuo, objetivos, base de conocimiento, aptitud por Pareto con su justificación, y operadores con diagramas y el código real.
  - 3 escenarios con el preajuste "Completa": sintético, La Sepultura con datos de INEGI (Tres Picos) y Frailesca con datos de INEGI.
  - 7 capturas de la app.
  - Conclusiones, recomendaciones y anexos.
- Todas las cifras salen de corridas reales y las tres son reproducibles: al volver a correr cada escenario, el frente de Pareto fue idéntico.
- Errores de la plantilla corregidos: geometry, `\frontmatter`, el logo vacío, la ñ dentro de una fórmula, el `.bib` y la línea "FUNDAMENTOS…" que se salía del margen.

## 2. Reencuadre a todo Chiapas (lo pidió Luis): a medias

La Sepultura queda como escenario principal de validación. **Las cifras de los 3 escenarios no cambian.**

### Ya hecho (sin compilar todavía)

- `Reporte.tex`: el título largo ahora es "Kanan: ubicación de brechas cortafuego en zonas forestales de Chiapas con un algoritmo genético multiobjetivo (NSGA-II)".
- `1_Introduccion.tex`:
  - El nombre del proyecto en la Introducción usa el título nuevo.
  - El párrafo 2 dice que el área de estudio es cualquier rectángulo de 8×8 km de Chiapas, que el proyecto empezó en La Sepultura y que la app trae 9 zonas de ejemplo y permite elegir cualquier otra con un clic.
  - En el Contexto, quité la frase de los municipios de la reserva (que citaba `DOFSepultura`) y agregué que los otros 251 incendios, con más de 34 000 ha, fueron en el resto del estado.

### Falta

- `0A_Resumen.tex` y `0B_Abstract.tex`: aún dicen "El caso de estudio es la Reserva de la Biosfera La Sepultura" y "mapa sintético de La Sepultura". Hay que reescribirlos con el enfoque de Chiapas.
- `2_Conclusiones.tex`: la primera línea habla del "mapa sintético de La Sepultura". Hay que mencionar el alcance estatal.
- `1b_Resultados.tex` (introducción a los escenarios): conviene explicar por qué se eligieron esos 3 y que la app tiene más zonas.
- Revisar que el Resumen/Abstract y la Problemática no queden centrados en una sola reserva.
- Opcional, a medio hacer: una tabla de Kanan en las 9 zonas de ejemplo de la app.
  - Solo se terminó la zona "Sierra Madre (límite de La Sepultura)". La detuve en la siguiente, "Depresión Central".
  - Los scripts están en la carpeta temporal `C:\Users\luis3\AppData\Local\Temp\claude\s\524946626198\scratchpad\`: `corridas_zonas.py` corre las zonas que faltan (unos 2 min cada una) y `tabla_zonas.py` arma `resultados/zonas_chiapas.tex` y la figura `imagenes/zonas/reduccion_zonas.png`.
  - Esa carpeta temporal puede borrarse sola. Si se pierde, este punto se hace desde cero o se omite.
- Volver a compilar y revisar el PDF.

## 3. Cambios sin commit (rama `feature/rediseno-frontend`)

Agregué el registro de padres e hijos **antes de la poda**, que la plantilla pide graficar:

- `src/kanan/optimizacion/nsga2.py`: el `Historial` gana los campos `objetivos_antes_poda` y `violacion_antes_poda` y el método `antes_de_poda()`.
- `src/kanan/salidas/graficas.py`: nueva figura, `figura_antes_de_poda`.
- `src/kanan/aplicacion/corrida.py`: guarda `antes_poda.png` y agrega los dos arreglos nuevos a `historial.npz`.
- `src/kanan/salidas/reporte.py`: el reporte HTML muestra la figura.
- `src/kanan/interfaz/app.py`: la pestaña "Evolución" muestra la figura.
- Pruebas: 2 nuevas en `tests/test_nsga2.py` y ajustes en `tests/test_salidas.py` y `tests/test_corrida.py`.
- Resultado: pasan 141 pruebas y se omite 1 (la que descarga datos de INEGI por internet); ruff no marca nada.

Además:

- `docs/reporte/` completa no está en git.
- La rama `feature/rediseno-frontend` está desfasada respecto a `develop`. Conviene pasar este cambio a una rama nueva creada desde `develop`.
- Regla de Luis: en commits y PRs, nada de `Co-Authored-By` ni menciones de Claude o IA.

## 4. Decisiones abiertas para Luis

- Nombres con acentos (León, Ángel, Pérez) o sin ellos. Ahora llevan acentos, en `Reporte.tex`.
- La carrera quedó como "Ingeniería en Software", igual que en la portada original.
- Las imágenes de ejemplo de la plantilla ya no se usan: `imagenes/Binance.png`, `imagenes/gantt-chart.png` y `imagenes/Wireless-propagation-simulation-software.png`. Decidir si se borran.
- El dato de sobreajuste con 30 escenarios (545 ha en entrenamiento contra 1165 ha en prueba) viene de la bitácora del proyecto; no lo volví a medir.
