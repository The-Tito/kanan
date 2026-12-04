# 020 · Rediseño visual del frontend dentro de Streamlit

Fecha: 2026-12-03 · Estado: aceptada · Ampliada por la [021](021-flujo-por-pasos-del-frontend.md)

## Contexto

La app usa el tema por omisión de Streamlit, un emoji como logo y figuras de matplotlib con
otra paleta y otra tipografía. Hay un diseño aprobado (paleta, tipografía, logo, pantallas y
flujo). El cambio debe ser visual: el algoritmo, el simulador y la lógica de mapas no se tocan,
y las pruebas de la app deben seguir pasando.

## Decisión

- Se rediseña dentro de Streamlit: tema por las opciones de `kanan app`, CSS inyectado desde
  `interfaz/tema.py` y componentes propios de HTML para tarjetas, píldoras y cabecera. No se
  cambia de framework (sigue lo decidido en el [012](012-app-interactiva.md)).
- La barra lateral sigue siendo el panel de configuración, con lo básico a la vista y lo
  técnico en «Avanzado». Las cinco secciones y las claves de los controles se conservan.
- Las figuras toman la paleta y la tipografía nuevas desde `salidas/estilo.py`; el dibujo de los
  mapas (cuadrícula de celdas) no cambia.
- Fuera de esta decisión: historial de corridas, cancelar o pausar, asistente por pasos, estilo
  de mapa «Suave» y tema oscuro. La 021 incorpora casi todo esto.

## Alternativas

- **Frontend propio (Dash, React).** Libertad total de diseño, a cambio de reescribir la app y
  sus pruebas; ya se descartó en el 012.
- **Asistente por pasos que muestre una pantalla a la vez.** Es lo que dibuja el diseño, pero
  obligaría a cambiar claves de controles y secciones que hoy cubren las pruebas, y a mover la
  configuración fuera de la barra lateral.
- **Solo cambiar el tema de Streamlit.** Es lo más barato, pero no alcanza para el logo, las
  tarjetas de plan ni la cabecera con pasos.

## Consecuencias

- Una hoja de estilos a mantener y atada a la estructura interna de Streamlit; una actualización
  de Streamlit puede pedir ajustes en sus selectores.
- Las fuentes se piden a Google Fonts: sin internet la app usa tipografías del sistema.
- El resultado se parece al diseño, sin ser idéntico, donde Streamlit no permite el mismo
  control (por ejemplo, la barra lateral es una sola columna).
