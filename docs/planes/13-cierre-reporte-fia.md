# Plan 13 · Cierre del reporte de Fundamentos de IA

**Objetivo.** Entregar un PDF que explique dónde se puede aplicar Kanan en Chiapas, qué se comprobó en los tres escenarios estudiados y cómo consultar los resultados en la interfaz actual.

| Orden | Trabajo | Criterio de cierre |
| --- | --- | --- |
| 1 | Revisar la problemática, el resumen en español, el abstract, la introducción a los resultados y las conclusiones. Explicar qué aporta cada escenario a la comparación. | Ambas versiones del resumen coinciden en alcance y cifras. El texto distingue la cobertura geográfica de la app de la evidencia obtenida en el mapa sintético, Tres Picos y la Frailesca. Incluye el sobreajuste observado en la Frailesca. |
| 2 | Abrir la app en la versión de entrega. Usar el escenario sintético con el preajuste «Completa» para capturar el flujo y Tres Picos para la vista de INEGI. Actualizar imágenes, pies y referencias en Resultados y Anexos. | Las figuras se leen al tamaño del PDF, muestran Zona, Parámetros, Planes y Análisis, e indican hacia dónde sopla el viento. Las cifras visibles concuerdan con el escenario que identifica cada pie. |
| 3 | Ejecutar pytest y Ruff sobre la versión de entrega. Actualizar el conteo y la tabla de pruebas en Anexos. Revisar los nombres y la carrera en portada y atribuir a la bitácora el ejemplo histórico de sobreajuste con 30 escenarios. | El anexo coincide con la ejecución final, explica cualquier omisión y permite rastrear el origen de la cifra histórica. |
| 4 | Compilar desde Reporte.tex con bibliografía y referencias cruzadas. Revisar la portada, el índice, las tablas, las figuras y los saltos de página. | Reporte.pdf abre correctamente, contiene el título estatal y las capturas actuales, y todas las citas y referencias se resuelven. |
| 5 | Actualizar PENDIENTES.md y la bitácora con el resultado de la revisión. Comprobar que las fuentes, las imágenes y el PDF correspondan a la misma entrega. | El repositorio identifica qué se entregó y qué ampliaciones quedaron abiertas. |

**Ampliación opcional.** La comparación de las nueve zonas puede incorporarse antes de la compilación final si el equipo decide incluirla. Primero hay que recuperar o reconstruir los scripts y comprobar si se conservan los datos de Sierra Madre. Para publicar la tabla y la figura se necesitan resultados reproducibles de las nueve zonas con la misma configuración. El cierre del reporte se puede completar con los tres escenarios ya documentados.

**Publicación.** Al preparar la entrega, revisar la diferencia entre develop y origin/develop. Al elaborar este plan había 17 commits locales adicionales. La publicación en el remoto queda como una acción posterior a la revisión del PDF.
