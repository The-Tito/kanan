# Plan 10 · Fuentes de mapa y zonas reales de Chiapas

Ramas: `feature/map-source-interface`, `feature/inegi-map-source` y las que siguen ·
Fecha: 2026-11-28

## Objetivo

Que Kanan corra sobre terrenos distintos del sintético, empezando por zonas reales de Chiapas
con datos de INEGI, sin tocar el simulador ni el algoritmo genético.

## Fases

| Fase | Rama | Contenido |
| --- | --- | --- |
| 1 | `feature/map-source-interface` | Registro de fuentes, capas derivadas compartidas, `Mapa.origen` (ADR 014) |
| 2 | `feature/inegi-map-source` | Elevación (WCS) y vegetación (WFS) de INEGI por rectángulo; caché local; selección de zona en la app actual |
| 3 | por definir | Poblados, caminos y ríos reales (la capa de vegetación no los trae) |
| 4 | por definir | Selector de zona sobre un mapa y rediseño del frontend |

## Fase 1: qué se construye

1. `dominio/capas.py`: `distancia_a` y `probabilidad_ignicion`, extraídas del generador
   sintético sin cambiar su resultado.
2. `dominio/fuentes.py`: `FUENTES` y `construir_mapa`.
3. `config.TIPOS_DE_MAPA` y su validación; `Mapa.origen`.

## Pruebas

- El mapa sintético es idéntico al anterior para varias semillas y formas.
- El registro coincide con los tipos de la configuración; los tipos desconocidos se explican.
- La ignición suma 1, no cae sobre agua ni poblados y crece cerca de caminos.

## Fase 2: qué se construye

1. `dominio/mapa_inegi.py`: consulta de elevación (WCS) y vegetación (WFS), caché, asignación de
   clases al catálogo, poblados por manchas (ADR 015).
2. `ConfigMapa`: `longitud`, `latitud` y `cache`; validación de que la zona esté en Chiapas y la
   celda mida al menos 30 m.
3. La comparación omite "alrededor de poblados" si la zona no tiene; las notas, parámetros y
   avisos del reporte y de la app dependen de `Mapa.origen`.
4. App actual: fuente de mapa, zona de Chiapas (ocho de ejemplo u otra por coordenadas) y vista
   de Google Maps de la zona elegida.
5. `configs/inegi.yaml` de ejemplo.

## Pruebas de la fase 2

- Sin red: las respuestas de INEGI se simulan; se prueban la construcción, la caché, las
  respuestas inválidas, los fallos de red, la zona sin datos y la asignación de clases.
- Una corrida completa y la app funcionan con una zona sin poblados.
- Opcional en línea: `KANAN_PRUEBAS_RED=1 pytest tests/test_mapa_inegi.py`.

## Fase 3: caminos, ríos y localidades

1. `mapa_inegi.py`: consulta de `Localidades`, `red_vial`, `caminos` y `corriente_de_agua_250k`
   con la misma caché; rasterización de líneas y de localidades (ADR 016).
2. Las localidades suman poblados, las corrientes perennes son agua y los caminos no cruzan el
   agua.
3. Notas del reporte y de la app actualizadas.

## Pruebas de la fase 3

- Sin red: camino que cruza el mapa, río perenne que se pinta e intermitente que no, localidad
  sobre coníferas, ignición nula en agua y poblados, y capa ilegible que se explica.
- Las ocho zonas de ejemplo se construyen en línea en 2 a 6 s y todas tienen caminos y poblados.

## Fase 4: selector de zona en el mapa

1. `interfaz/mapa_web/`: componente de Streamlit con Leaflet incluido en el repositorio y
   mosaicos de OpenStreetMap (ADR 017).
2. `interfaz/selector_zona.py`: valida la elección y acerca la zona al estado si se sale.
3. App: sección "Elegir la zona en el mapa" cuando la fuente es INEGI; la elección actualiza
   zona, longitud y latitud de la barra lateral, y los campos mueven el rectángulo.
4. `package-data` para que el instalado incluya los archivos del mapa.

## Pruebas de la fase 4

- Lógica de Python: ajuste al estado (incluidos bordes y redondeo), validación de la elección y
  presencia de los archivos del componente.
- A mano, con un navegador automatizado sobre la app: clic en el mapa y clic en una zona de
  ejemplo actualizan la barra lateral sin avisos en el registro.

## Fase 5: valor del mapa de INEGI

1. Zona núcleo con los polígonos de CONANP, guardados en el paquete; script de una sola vez para
   regenerarlos (ADR 019).
2. Densidad en tres niveles; aviso de zona sin valor en la app y el reporte.
3. La Sepultura como zona de ejemplo; relleno de huecos de elevación.
4. Se suma a la infraestructura de la fase anterior (ADR 018): una celda toma la zona de mayor
   peso.

## Pruebas de la fase 5

- Sin red: núcleo en la zona de La Sepultura (entre 25 y 50 % de celdas), agua y poblado que
  pesan más, polígonos dentro de Chiapas, aviso con y sin valor, densidad por clase y relleno de
  una columna de elevación sin dato.
- En línea: las nueve zonas de ejemplo se construyen en 4 a 7 s.
