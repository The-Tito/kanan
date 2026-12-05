# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar]

### Cambiado

- Interfaz operativa (ADR 022, plan 12): los pasos son Zona, Parámetros, Planes y Análisis.
  «Planes» reúne lo necesario para decidir (cifras clave, tres tarjetas, tabla comparativa,
  mapa, ficha de brechas, prueba con un incendio, probabilidad de quema y métodos de referencia)
  y «Análisis» lo del algoritmo (frente de Pareto, evolución, validación y datos). Una franja de
  contexto dice qué corrida se ve y si sigue al día. Aspecto nuevo: fondo neutro, barra de mando
  oscura, IBM Plex Sans y Plex Mono y un solo acento verde.
- El viento se presenta como dirección **hacia** la que sopla, con el rumbo en palabras y su
  nombre meteorológico; antes la app decía «Sopla desde» aunque el modelo usa «hacia».

- La app guía la corrida en cuatro pasos (Zona, Configurar, Resultado, Explorar) con una pantalla
  de progreso al ejecutar, planes llamados «Más protección», «Más equilibrado» y «Más barato»,
  historial y comparación de corridas, aviso de «Cambios sin ejecutar» y animación del incendio
  con Reproducir y Pausar (ADR 021). Las pruebas de la app se reescribieron para este flujo.
- Rediseño visual de la app (ADR 020): paleta «Bosque y brasa», Fraunces, Inter y JetBrains
  Mono, logo del pino cortado por una brecha, cabecera con indicador de pasos, barra lateral
  «Tu corrida» con lo técnico en «Avanzado», tarjetas de plan y las mismas cinco secciones.
  El algoritmo, el simulador y los mapas no cambian; las figuras toman la paleta nueva.
- «Duración máxima del incendio» pasa a «Avanzado» y «Viento y fuego» aparece abierto.
- Las tarjetas de plan de «Resultado» abren ese plan en «Explorar planes».
- La densidad de la vegetación de INEGI usa tres niveles: primaria densa, secundaria normal y
  rala solo el pastizal, la inducida y la agricultura (ADR 019).
- Los huecos de elevación (hasta el 5 % de las celdas) se rellenan con las vecinas en lugar de
  rechazar la zona.
- Si el mapa no tiene poblados, la comparación omite el método "alrededor de poblados" en lugar
  de fallar.
- Las notas y avisos del reporte y de la app dependen de la fuente del mapa.
- `construir_mapa` se importa desde `kanan.dominio.fuentes` y despacha entre fuentes de mapa
  registradas. El mapa sintético no cambia.

### Agregado

- Figura de padres e hijos antes de la poda (mejor, peor y promedio de cada objetivo por
  generación) en el reporte HTML y en la pestaña «Evolución»; `historial.npz` guarda esa
  población en `objetivos_antes_poda` y `violacion_antes_poda`.
- Reporte en LaTeX de Fundamentos de IA sobre el algoritmo genético, en
  `docs/reporte/2026_C3_FIA_AG/`, con alcance estatal, los tres escenarios de validación
  y capturas de la interfaz operativa.
- Ficha de brechas del plan elegido: inicio y fin (km y, con INEGI, latitud y longitud), rumbo,
  longitud, celdas y costo de cada brecha, descargable en CSV (`TrazadorBrechas.por_brecha`).
- Revisión antes de ejecutar: alcance del presupuesto con el costo medio de desmonte de la
  zona, viento descrito en palabras y tiempo estimado.
- `kanan.interfaz.lectura`: rumbos, viento, ficha y alcance del presupuesto, sin Streamlit.
- Vista de mapa «Suave» (bordes suaves y relieve sombreado) junto a «Cuadrícula», que no cambia;
  las cifras siguen saliendo de las celdas (`salidas/mapas_suaves.py`).
- `docs/formulas.md`: todas las fórmulas del sistema (fuego, escenarios, costo, impacto
  ecológico, objetivos, NSGA-II, hipervolumen, elección de planes y comparación) en un solo
  documento.
- Zonas núcleo de las reservas de Chiapas (polígonos de CONANP incluidos en el paquete) como
  zona de valor del mapa de INEGI, con "La Sepultura (zona núcleo Tres Picos)" como zona de
  ejemplo (ADR 019).
- Aviso en la app y en el reporte cuando la zona casi no tiene valor expuesto.
- El mapa de INEGI marca zonas de infraestructura: escuelas, centros de salud, instalaciones
  de gobierno, de comunicación y de agua, gasolineras y establecimientos de agua y energía
  (ADR 018).
- Mapa de una zona de Chiapas con datos de INEGI (`mapa.tipo: inegi`): elevación y vegetación
  por rectángulo, con caché local, y selección de la zona en la app. Ejemplo en
  `configs/inegi.yaml`.
- Botón "Borrar resultados" y aviso cuando los resultados mostrados son de otro mapa que el
  elegido en la barra lateral.
- Selector de zona en un mapa de Chiapas (Leaflet y OpenStreetMap) en la app: un clic elige el
  centro de la zona de estudio (ADR 017).
- El mapa de INEGI incluye localidades (poblados), red vial y caminos, y corrientes perennes de
  agua (ADR 016).
- Registro de fuentes de mapa, módulo de capas derivadas (`dominio/capas.py`) y campo
  `Mapa.origen` como base para usar datos reales.
- Guía de estudio: diez módulos, ruta para rehacer el proyecto y preguntas de defensa.
- Botón "Reproducir" en el simulador de incendios de la app, con tres velocidades.
- Documento de justificación del stack tecnológico, con tres alternativas comparadas.

### Corregido

- Las consultas a INEGI verifican HTTPS con los certificados de `certifi`: con el Python de
  python.org en macOS fallaban con `CERTIFICATE_VERIFY_FAILED`. Un certificado inválido ya no
  se reintenta y el mensaje lo explica.

## [0.2.1] - 2026-11-17

### Corregido

- La aplicación interactiva se cerraba de golpe si dos recargas de página simulaban al mismo
  tiempo (por ejemplo, al tocar un control mientras algo seguía calculando). Las llamadas al
  código paralelo ahora pasan por un candado.

## [0.2.0] - 2026-11-17

### Cambiado

- `kanan ejecutar` ya no genera figuras ni `reporte.html` por omisión: guarda solo las tablas.
  El reporte se pide con `--reporte`.

### Agregado

- Aplicación interactiva (`kanan app`): corre el algoritmo y permite explorar cada plan del
  frente, simular incendios paso a paso y descargar las tablas.
- Sección "La zona real" en el reporte, con la vista satelital de Google Maps de La Sepultura.
- Video explicativo generado por código (`python -m video.generar`) y su guion por escena.

## [0.1.0] - 2026-11-17

Primer MVP funcional.

### Agregado

- Estructura del proyecto, configuración por YAML y documentación de planes y decisiones.
- Base de conocimiento: catálogos de vegetación, densidad y zonas de valor; mapa sintético.
- Simulador de incendios con el autómata celular de Alexandridis et al. (2008).
- Plan de brechas: cromosoma, trazado 4-conexo, costo, impacto y reparación por presupuesto.
- NSGA-II con cuatro objetivos, hipervolumen y selección de tres planes representativos.
- Métodos de referencia y comparación en escenarios de prueba.
- Salidas: mapas, gráficas, animación, tablas CSV y reporte HTML.
- Línea de comandos `kanan ejecutar` y `kanan mapa`.
