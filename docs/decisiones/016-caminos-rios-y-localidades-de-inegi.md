# 016. Caminos, ríos y localidades del mapa de INEGI

- Estado: Aceptada
- Fecha: 2026-11-28
- Complementa: [015](015-datos-de-inegi-por-rectangulo.md)

## Contexto

El mapa de INEGI de la fase anterior solo tenía elevación y vegetación. La capa de vegetación
no trae caminos ni ríos y sus poblados son manchas de "asentamientos humanos" que faltan en
muchas zonas; con eso algunas zonas quedaban sin poblados ni caminos y el simulador pierde
las fuentes de ignición y los valores en riesgo que usa el mapa sintético.

## Decisión

Consultar tres capas más del mismo servicio WFS (`mapas.inegi.org.mx`), cada una con su
propia caché:

- `Localidades` (polígonos): las celdas cubiertas al menos en un 20 % se vuelven poblado.
  Se suman a los poblados que ya salían de la vegetación; nunca pisan el agua.
- `red_vial` y `caminos` (líneas): se rasterizan con un ancho de una celda y alimentan la
  capa `caminos`, que a su vez alimenta la probabilidad de ignición.
- `corriente_de_agua_250k` (líneas): solo las de tipo `PERENNE` se pintan como agua, igual que
  el río del mapa sintético. Las intermitentes se secan en la temporada de incendios y no
  frenan el fuego. Donde un camino cruza el agua se quita (puente).

Si una capa no responde o devuelve algo ilegible, se explica el error y no se guarda en caché.

## Alternativas

- **Dejar el mapa sin caminos ni ríos.** Más simple, pero las zonas sin poblados quedaban sin
  referencia de ignición.
- **Pintar también las corrientes intermitentes.** Llena de agua zonas secas y el fuego deja
  de poder cruzarlas, lo que sobrestima el efecto de la hidrografía.
- **Deducir los poblados solo de la vegetación.** Pierde las localidades pequeñas.

## Consecuencias

- Una zona de 8 × 8 km hace seis consultas la primera vez (cuatro de capas vectoriales) y tarda
  entre 2 y 6 s; con caché es inmediata.
- Las corrientes son de escala 1:250 000: los arroyos menores no aparecen.
- Una celda de 100 m es mucho más ancha que un camino real: es una abstracción del modelo, no una
  medida.
- Todas las zonas de ejemplo ya tienen poblados; la comparación solo omite el método
  "alrededor de poblados" si una zona realmente no los tiene.
