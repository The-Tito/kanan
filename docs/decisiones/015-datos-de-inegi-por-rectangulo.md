# 015 · Datos de INEGI consultados por rectángulo

Fecha: 2026-11-28 · Estado: aceptada

## Contexto

El ADR 003 dejó el mapa real de INEGI para después porque procesar archivos completos exigía
geopandas o rasterio, reproyección y reclasificación. Se quiere correr Kanan sobre zonas
distintas de Chiapas sin que el usuario descargue ni procese archivos.

## Decisión

- Una fuente nueva, `inegi`, arma el mapa de una zona de `filas × columnas` celdas centrada en
  una longitud y una latitud, siempre dentro de un rectángulo que envuelve a Chiapas.
- **Elevación:** servicio WCS del Continuo de Elevaciones Mexicano 3.0 a 30 m
  (`gaia.inegi.org.mx`), que devuelve un GeoTIFF solo con el rectángulo pedido. Se promedia por
  área a la cuadrícula.
- **Vegetación, agua y poblados:** servicio WFS de la capa de uso del suelo y vegetación
  (`mapas.inegi.org.mx`, capa `Sitio_Inegi:union_d_polygon`), que devuelve los polígonos del
  rectángulo. Se dibujan con Pillow y cada celda toma la clase mayoritaria. Los poblados salen
  de las clases "asentamientos humanos" y "zona urbana".
- Las respuestas se guardan en una carpeta de caché (`~/.cache/kanan/inegi` por omisión): una
  zona ya consultada se reconstruye sin red y sin cambios. Solo se guarda lo que se pudo
  interpretar.
- Sin dependencias nuevas: `urllib` de la biblioteca estándar, Pillow y numpy.
- Las clases de INEGI se asignan a los siete tipos del catálogo con reglas por palabra clave
  (`mapa_inegi.clasificar`). La vegetación secundaria se toma como densidad rala y la leñosa
  primaria como densa. La selva perennifolia, que el catálogo no tiene, se asigna al bosque
  mesófilo (húmedo y de mayor valor ecológico). Una clase desconocida se trata como pastizal y
  se avisa.

## Alternativas

- **Descargar y procesar los archivos nacionales.** Más fiel y sin red al ejecutar, pero pide
  librerías geoespaciales, gigabytes de datos y un paso previo para el usuario.
- **Fuentes globales abiertas** (WorldCover, Copernicus, OpenStreetMap). Sirven para cualquier
  país; se decidió limitar el alcance a Chiapas.
- **Imagen de Google Maps.** No trae elevación ni escala y sus términos restringen extraer
  datos.

## Consecuencias

- La zona de ejemplo (8 × 8 km) se arma en unos dos segundos con red y es instantánea con caché.
- Los servicios de INEGI son públicos pero no están documentados para este uso; pueden cambiar
  de dirección o de capa. Por eso las direcciones son constantes en un solo módulo y hay una
  prueba en línea opcional (`KANAN_PRUEBAS_RED=1`).
- La capa de vegetación no trae caminos ni ríos: por ahora el mapa de INEGI no tiene caminos y
  el agua son solo los cuerpos de agua. Una zona puede no tener poblados; entonces el método de
  referencia "alrededor de poblados" se omite de la comparación.
- Sigue en pie que los parámetros de vegetación del catálogo son supuestos (ADR 003).
