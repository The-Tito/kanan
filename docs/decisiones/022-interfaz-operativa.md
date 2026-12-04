# 022 · Interfaz operativa: planes para decidir, análisis aparte y viento sin ambigüedad

Fecha: 2026-12-04 · Estado: aceptada · Reemplaza el aspecto de la [020](020-rediseno-visual-del-frontend.md) y reordena los pasos de la [021](021-flujo-por-pasos-del-frontend.md)

## Contexto

Kanan se plantea como una herramienta que podría usar una institución de manejo del fuego, sin
dejar de ser un proyecto de algoritmos genéticos. La versión de la 021 tiene un aspecto
editorial (serif, fondo crema), mezcla el detalle de los planes con el frente de Pareto en
«Explorar» y etiqueta el viento como «Sopla desde» cuando el modelo usa el azimut hacia donde
sopla (`ConfigEscenarios.viento_dir_min`).

## Decisión

- Los pasos quedan como **Zona**, **Parámetros**, **Planes** y **Análisis**; los identificadores
  internos (`zona`, `configurar`, `resultado`, `explorar`) no cambian.
- «Planes» reúne todo lo que hace falta para decidir sobre los tres planes: comparación, mapa,
  ficha de brechas, prueba con un incendio y probabilidad de quema. «Análisis» reúne lo que
  explica el algoritmo: frente de Pareto completo, evolución, validación y datos.
- Una franja de contexto bajo la barra de mando dice siempre qué corrida se ve y si sigue al día.
- El viento se nombra como **dirección hacia la que sopla**, con el rumbo en palabras y su
  equivalente en la convención meteorológica («viento del norte»).
- La ficha de brechas da, por brecha, inicio y fin (en km desde la esquina noroeste y, con INEGI,
  en grados), rumbo en azimut y en palabras, longitud y costo. El costo por brecha sale de una
  lectura nueva de `TrazadorBrechas` que usa el mismo trazado del cálculo.
- Antes de ejecutar se muestra el alcance del presupuesto con el costo medio de desmonte de la
  zona y se avisa si no alcanza para todas las brechas en su longitud mínima.
- Aspecto: fondo neutro frío, IBM Plex Sans y Plex Mono, un acento verde, esquinas de 6 px.

## Alternativas

- **Conservar «Resultado» y «Explorar» como están y solo cambiar el aspecto.** Más barato, pero
  deja el detalle operativo repartido y sin ficha.
- **Una sola página larga con todo.** Fácil de imprimir, pero el análisis del algoritmo taparía
  lo que necesita una brigada.
- **Cambiar el modelo para usar «de dónde viene el viento».** Evitaría la conversión, pero cambia
  el núcleo, la configuración y los resultados guardados; basta con explicarlo bien en la app.

## Consecuencias

- `tests/test_app.py` se ajusta a las claves nuevas (por ejemplo, elegir plan en «Planes» ya no
  salta a otro paso).
- La longitud y el rumbo de la ficha son los del cromosoma ya ajustado al presupuesto; los tramos
  sobre agua o poblados no cuestan y no se desmontan, como en el cálculo.
- La ficha es orientativa: el mapa es una cuadrícula de 100 m y el modelo no está calibrado.
