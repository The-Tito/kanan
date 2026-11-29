# 017. Selector de zona sobre un mapa (Leaflet y OpenStreetMap)

- Estado: Aceptada
- Fecha: 2026-11-28

## Contexto

La app pedía la zona de Chiapas por lista o por coordenadas. Lo natural es elegirla con un
clic sobre un mapa. Streamlit no trae un mapa en el que se pueda hacer clic y devolver el punto.

## Decisión

Un componente propio de Streamlit, sin compilar y sin dependencias nuevas de Python:

- `interfaz/mapa_web/index.html` dibuja un mapa con Leaflet (1.9.4, licencia BSD-2, copiado en
  `mapa_web/leaflet/`) y mosaicos de OpenStreetMap. Muestra el límite de Chiapas, las zonas de
  ejemplo y la zona actual como un rectángulo del tamaño real (8 × 8 km por omisión).
- Un clic en el mapa, o en una zona de ejemplo, devuelve el centro. `interfaz/selector_zona.py`
  lo valida y lo acerca lo necesario para que la zona completa quede dentro de Chiapas.
- Un `on_change` pasa la elección a los campos de la barra lateral (zona, longitud y latitud),
  que siguen siendo editables; si se editan, el rectángulo del mapa se mueve.
- Leaflet va dentro del repositorio y no se pide a una CDN, para que el mapa funcione igual en
  cualquier red y con una versión fija.

## Alternativas

- **`streamlit-folium` o `streamlit-leaflet`.** Menos código propio, pero una dependencia más
  que se rompe con las versiones de Streamlit y arrastra folium.
- **Google Maps.** Pide una clave de API y sus términos limitan usar los datos; además el
  cálculo no usa imágenes de Google.
- **`st.map` o gráficas de Altair.** No devuelven el punto en el que se hizo clic.
- **Dibujar el rectángulo arrastrando.** Más flexible, pero el tamaño de la zona es un
  parámetro del modelo (celdas × tamaño de celda), no algo que se elija a mano.

## Consecuencias

- El mapa de fondo necesita internet en el navegador del usuario (mosaicos de OpenStreetMap, con
  su atribución). Sin red el selector sigue funcionando sobre un fondo gris y los campos de la
  barra lateral siguen sirviendo. El uso de los mosaicos es ligero (un prototipo local); un
  despliegue público debería usar su propio proveedor de mosaicos.
- El componente no tiene pruebas automáticas del lado del navegador; la lógica de Python sí
  (`tests/test_selector_zona.py`). Se verificó a mano con un navegador automatizado: un clic
  cambia zona, longitud y latitud, y un clic en una zona de ejemplo selecciona esa zona.
- El tamaño de la zona se sigue fijando por configuración, no desde el mapa.
