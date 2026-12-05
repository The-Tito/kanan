# Bitácora

Registro cronológico de lo realizado. Una entrada por fase integrada a `develop`.

## 2026-11-16 · Fase 1 · Base del proyecto (`feature/base-proyecto`)

- Repositorio inicializado con `main` y `develop`; el brief quedó en `docs/brief.md`.
- Paquete `kanan` instalable (`pyproject.toml`), con `ruff` y `pytest` configurados.
- `kanan.config`: entradas del sistema como dataclasses, cargadas desde YAML y validadas.
- Plan maestro, forma de trabajo (gitflow, commits) y primeras tres decisiones registradas.

## 2026-11-16 · Fase 2 · Base de conocimiento (`feature/base-conocimiento`)

- Catálogos de vegetación, densidad y zonas de valor. Los valores de Alexandridis se usan
  donde existen; el resto son supuestos declarados en el propio archivo.
- `Mapa` como estructura de capas independiente del origen de los datos.
- Mapa sintético de 80 × 80: 6 400 ha, elevación de 300 a 1 580 m, pendiente mediana de 8°,
  río, tres poblados, 136 celdas de cultivo y 940 de zona núcleo.
- El desnivel se escala con el tamaño del área para que las pendientes no se disparen en
  mapas pequeños.

## 2026-11-16 · Fase 3 · Simulador del fuego (`feature/simulador-fuego`)

- Autómata de Alexandridis compilado con numba; recorre solo el frente activo.
- Medición: 3 000 incendios (100 planes × 30 escenarios) en 80 × 80 tardan centésimas de
  segundo; el riesgo de velocidad del brief queda cubierto.
- Con `p_h = 0.58` y 45 pasos, un incendio sin brechas quema en promedio 1 280 ha de 6 400,
  con mucha variación (de 24 a 2 770 ha entre los percentiles 10 y 90).
- Las tres pruebas de cordura del brief pasan, más equivalencia lote/individual y monotonía.
- Ajuste: la prueba de la brecha exigía que ardiera todo el lado del fuego; con viento de
  10 m/s el avance contra el viento es casi nulo, así que ahora solo exige que llegue a ella.

## 2026-11-16 · Fase 4 · Plan de brechas (`feature/plan-brechas`)

- `TrazadorBrechas`: cromosoma → máscara, costo e impacto, compilado y en paralelo.
- El presupuesto por omisión (350 000 pesos) alcanza para unos 8.6 km de brechas; 81 % de los
  planes al azar lo exceden, así que la restricción sí aprieta.
- Reparar 2 000 planes toma milisegundos.

## 2026-11-16 · Fase 5 · Aptitud y NSGA-II (`feature/nsga2`)

- `Evaluador` con los 4 objetivos y NSGA-II propio, validado contra ZDT1.
- La corrida del brief (100 × 200 × 30) tarda 3 segundos.
- Hallazgo: con 30 escenarios el AG sobreajusta (545 ha en entrenamiento, 1 165 en prueba,
  contra 1 261 sin brechas). Con 300 la mejora en prueba es de 35 %. Se cambió el valor por
  omisión (ADR 008).
- Hallazgo: el extremo barato del frente es un plan con las brechas fuera del mapa (costo 0).
  Es correcto como punto del frente, pero inútil como "plan de menor costo"; la selección
  ahora exige al menos la mitad de la mejor reducción de área.
- Ajustes de pruebas: el hipervolumen puede bajar un poco al recortar el frente.

## 2026-11-16 · Fase 6 · Validación (`feature/validacion`)

- Cuatro métodos de referencia y `comparar`, que los mide junto a los planes de Kanan.
- Decisión menor: las brechas al azar se escalan hasta agotar el presupuesto. Sin eso
  gastarían menos que Kanan y la comparación las perjudicaría por una razón ajena al método.
- Decisión menor: el plan de poblados protege el lado de barlovento (de donde viene el viento
  medio de la temporada), que es lo que haría una brigada con pocas brechas por poblado.

## 2026-11-16 · Fase 7 · Salidas (`feature/salidas`)

- Figuras de mapa, riesgo, evolución, hipervolumen, Pareto, comparación y cajas; animación
  del incendio; tablas CSV; reporte HTML.
- Las brechas que salen del mapa se dibujan recortadas, igual que las trata el trazado.

## 2026-11-17 · Fase 8 · Caso de uso y CLI (`feature/cli`)

- `kanan ejecutar` hace la corrida completa en cerca de un minuto: 27 s de optimización y
  28 s de validación (la búsqueda aleatoria repite las 20 100 evaluaciones del AG).
- Resultado con la configuración por omisión, en 500 escenarios de prueba: sin brechas
  1 318 ha; al azar 1 216; alrededor de poblados 1 088; búsqueda aleatoria 1 058; Kanan
  (menor área) 855, es decir 35 % menos que sin brechas. Se cumple el criterio de terminado.
- Ajuste a la selección de planes: el "más equilibrado" salía más barato que el de "menor
  costo e impacto". Ahora el de menor costo exige una cuarta parte de la mejor reducción (antes
  la mitad) y el equilibrado nunca puede ser más barato que él. Los tres quedan ordenados:
  350 000, 125 671 y 53 823 pesos.
- Revisión visual del reporte y de las figuras; se movió la leyenda de la gráfica de evolución
  porque tapaba una curva.

## 2026-11-17 · Versión 0.1.0 (`release/0.1.0`)

- Verificación final: 49 pruebas, `ruff` limpio y corrida completa con la configuración por
  omisión.
- `main` recibe la versión con la etiqueta `v0.1.0`; el plan maestro queda cerrado con la
  lista de trabajo futuro.

## 2026-11-17 · Video explicativo (`feature/video-explicativo`)

- `python -m video.generar` produce un video de 6 min 54 s (1080p) en diez escenas, con
  subtítulos, y el guion por escena (1 016 palabras) listo para narrar.
- Para animar la evolución se guarda el mejor plan de cada generación envolviendo la función
  de aptitud, sin tocar el NSGA-II.
- Revisión visual de las diez escenas; se corrigieron mapas encimados, etiquetas sobre puntos
  y subtítulos que cortaban a media frase.
- Sincronía probada en una escena con una voz del sistema: audio de 41.1 s, escena de 41.9 s.
- Pendiente: la narración definitiva. Sin los audios en `video/audio/` el video queda mudo.

## 2026-11-17 · Mapa de la zona real en el reporte (`feature/mapa-zona-real`)

- El reporte incluye una sección con Google Maps (vista satelital) de la Reserva de la
  Biosfera La Sepultura. Es solo referencia visual: los cálculos siguen sobre el mapa
  sintético, y el texto de la sección lo dice.
- Decisión menor: se usa la incrustación sin clave (`output=embed`) buscando la reserva por
  nombre, en lugar de la API de Google Maps. No requiere cuenta ni clave, pero depende de
  internet y de que Google mantenga ese formato; por eso hay un enlace de respaldo.
- Verificado: la sección y el `iframe` están en el reporte y Google responde a la URL como
  mapa incrustable. No se pudo ver el mapa dibujado en el navegador de pruebas, que no cargó
  contenido de terceros dentro del marco.

## 2026-11-17 · Aplicación interactiva (`feature/app-interactiva`)

- `kanan app` abre una aplicación en Streamlit; `kanan ejecutar` ya no genera HTML salvo con
  `--reporte` (ADR 012).
- Probado en el navegador: la corrida rápida tarda menos de un segundo de optimización; el
  clic sobre un punto del frente cambia el plan del mapa; el incendio de ejemplo pasa de
  3 033 ha sin brechas a 120 ha con el plan.
- Corrección durante la prueba: con pestañas, el clic en la gráfica regresaba a la primera;
  se cambiaron por un selector con estado.
- Corrección: Streamlit escuchaba en toda la red local; `kanan app` ahora lo limita a
  `localhost`.
- Efecto colateral confirmado: el mapa de Google Maps sí se dibuja, en el reporte y en la app.

## 2026-11-17 · Versión 0.2.0 (`release/0.2.0`)

- Incluye la aplicación interactiva, el reporte HTML opcional, el mapa de la zona real y el
  video explicativo.
- Verificación: 54 pruebas, `ruff` limpio y `kanan --version` en 0.2.0.

## 2026-11-17 · Justificación del stack (`feature/doc-stack-tecnologico`)

- `docs/stack-tecnologico.md`: por qué cada tecnología, tres stacks alternativos (bibliotecas
  ya hechas, Julia, web con TypeScript y WebAssembly) y una comparación por criterios.
- Las cifras de Kanan son mediciones del proyecto; las alternativas no se implementaron y el
  documento lo dice.

## 2026-11-17 · Reproducir el incendio en la app (`feature/reproducir-incendio`)

- El simulador de la app solo dejaba mover la barra de pasos. Ahora tiene un botón
  "Reproducir" que recorre toda la secuencia, con velocidad lenta, normal o rápida; al terminar
  la barra queda en el último paso.
- La figura se arma una vez y en cada cuadro solo se cambia la capa del fuego: unos 0.15 s por
  cuadro más la pausa elegida. Los incendios largos se limitan a 60 cuadros.
- Probado en el navegador: el fuego avanza en ambos mapas a la vez. Durante la reproducción
  la figura anterior se ve atenuada debajo hasta que termina; es cosmético.
- Corrección durante la prueba: una cadena suelta junto a una constante aparecía como texto en
  la página (Streamlit muestra las cadenas sueltas); se cambió por un comentario.

## 2026-11-17 · Hotfix 0.2.1: la app se caía (`hotfix/0.2.1`)

- Síntoma: el servidor de la app terminó con código 134 tras 13 minutos de uso.
- Causa, tomada del registro del servidor: "Numba workqueue threading layer is terminating:
  Concurrent access has been detected". Streamlit atiende cada recarga de página en un hilo
  distinto; si dos coinciden dentro de una función `parallel=True`, Numba aborta el proceso.
- Corrección: un candado global (`kanan/paralelo.py`) alrededor de las cuatro llamadas a
  núcleos paralelos, en el simulador y en el trazador.
- Prueba nueva: ocho hilos simulando a la vez. Sin el candado tumba el proceso de pruebas; con
  él pasa y da resultados idénticos.
- El defecto venía desde la 0.2.0, por eso sale como hotfix desde `main`.

## 2026-11-17 · Aviso de la barra de pasos (`feature/barra-pasos-sin-aviso`)

- Al pulsar "Reproducir", Streamlit registraba un aviso porque la barra de pasos recibía su
  valor por dos vías (argumento y estado de sesión). Ahora solo usa el estado de sesión.

## 2026-11-17 · Guía de estudio (`feature/guia-de-estudio`)

- `docs/guia-de-estudio.md`: diez módulos en el orden en que se construye el proyecto, cada
  uno con qué estudiar, dónde está en el código, cómo comprobarlo y un ejercicio.
- Incluye la ruta de doce hitos para rehacerlo a mano, los errores ya cometidos, preguntas de
  defensa con respuesta y una hoja de fórmulas.
- Las referencias bibliográficas externas se citaron de memoria y la guía lo advierte.

## 2026-11-17 · Verificación de referencias (`feature/verificar-referencias`)

- Se verificaron en línea las seis referencias externas de la guía de estudio. Cinco
  coinciden en todos sus datos; se agregaron DOI, ISBN y los autores completos del artículo de
  brechas.
- Alexandridis et al. (2008): confirmados autores, título, revista, año y DOI. El volumen y
  las páginas que se habían citado de memoria (204(1), 191–201) no se pudieron confirmar y se
  retiraron.

## 2026-11-28 · Fuentes de mapa (`feature/map-source-interface`)

- `construir_mapa` pasa a `dominio/fuentes.py` y despacha por `ConfigMapa.tipo` entre las
  fuentes registradas; hoy solo existe `sintetico`.
- La distancia a celdas marcadas y la probabilidad de ignición salen del generador sintético a
  `dominio/capas.py` para que otras fuentes apliquen la misma regla.
- `Mapa` gana el campo `origen`. El mapa sintético quedó idéntico celda por celda (tres
  semillas, dos formas). Decisión en el ADR 014 y plan en `docs/planes/10-fuentes-de-mapa.md`.

## 2026-11-28 · Mapa de INEGI para Chiapas (`feature/inegi-map-source`)

- Nueva fuente de mapa `inegi`: elevación (WCS, CEM 3.0 a 30 m) y vegetación (WFS) de una zona
  de Chiapas por rectángulo, con caché local y sin dependencias nuevas (ADR 015).
- Se probó en ocho zonas de Chiapas (Sierra Madre, Frailesca, Depresión Central, Altos, Selva
  Lacandona, Costa, Soconusco y Norte): cada mapa se arma en 1 a 2 s.
- Los poblados salen de las clases de asentamientos de INEGI; una zona sin poblados se corre
  sin el método de referencia "alrededor de poblados".
- La app actual permite elegir la fuente y la zona. Faltan caminos y ríos (fase 3).

## 2026-11-28 · Caminos, ríos y localidades de INEGI (`feature/inegi-roads-rivers`)

- El mapa de INEGI suma localidades, red vial y caminos, y corrientes perennes (ADR 016).
- Las ocho zonas de ejemplo ya traen caminos y poblados; la prueba sin red cubre las tres capas.

## 2026-11-28 · Selector de zona en el mapa (`feature/zone-map-picker`)

- La zona de estudio se elige con un clic sobre un mapa de Chiapas (Leaflet y OpenStreetMap);
  los campos de la barra lateral siguen disponibles (ADR 017).
- Leaflet 1.9.4 va dentro del repositorio; sin dependencias nuevas de Python.
- Botón "Borrar resultados" y aviso de resultados de otro mapa, para cambiar de zona sin
  confundirse con la corrida anterior.

## 2026-11-28 · Infraestructura de INEGI (`feature/inegi-infraestructura`)

- El mapa de INEGI marca infraestructura con los servicios públicos del Marco Geoestadístico,
  las gasolineras y los establecimientos de agua y energía (ADR 018).
- Celdas nuevas en las ocho zonas de ejemplo: Sierra Madre 0, Frailesca 4, Depresión Central
  13, Altos 8, Selva Lacandona 1, Costa 6, Soconusco 15 y Norte 1.
- Responde a una observación de la revisión de `feature/inegi-map-evaluation`; la zona núcleo
  (áreas naturales protegidas) queda pendiente.

## 2026-11-28 · Zonas núcleo y valor del mapa de INEGI (`feature/inegi-value-zones`)

- Zona núcleo con los polígonos de CONANP (26 en las reservas de Chiapas), densidad en tres
  niveles, aviso de zona casi sin valor y La Sepultura como zona de ejemplo (ADR 019).
- La zona de La Sepultura queda con 36 % de celdas de zona núcleo; Selva Lacandona y Norte
  siguen sin valor (sus reservas no tienen zona núcleo publicada) y muestran el aviso.
- Se rellenan los huecos de elevación del borde de los mosaicos del CEM.

## 2026-12-03 · Rediseño visual del frontend (`feature/rediseno-frontend`)

- La app cambia de aspecto sin tocar el algoritmo, el simulador ni los mapas: tema por las
  opciones de `kanan app`, hoja de estilos en `interfaz/tema.py` y figuras con la paleta y la
  tipografía nuevas (ADR 020, plan 11).
- Un commit por vista; las pruebas de la app, del selector de zona y de las figuras pasan sin
  cambios. Queda fuera el historial de corridas, cancelar o pausar, el asistente por pasos, el
  estilo de mapa «Suave» y el tema oscuro.
- La rama se queda en local hasta que se valide; no se ha subido a GitHub.

## 2026-12-03 · Diseño completo del frontend (`feature/rediseno-frontend`, segunda etapa)

- Tras probar la primera etapa se aclaró que «no tocar la lógica» era el núcleo (algoritmo
  genético, simulador, validación, mapas); el frontend se rehízo con el flujo del diseño
  aprobado (ADR 021, plan 11).
- Pasos Zona, Configurar, Resultado y Explorar, pantalla de progreso, historial y comparación de
  corridas, aviso de cambios sin ejecutar, Reproducir y Pausar, y vista de mapa «Suave».
- `tests/test_app.py` se reescribió para el flujo; nuevas `tests/test_estado.py` y
  `tests/test_mapas_suaves.py`. Se comprobó que las figuras «Cuadrícula» salen byte a byte iguales
  a las de antes.
- Sigue en local; no se ha subido a GitHub.

## 2026-12-04 · Interfaz operativa (`feature/interfaz-operativa`)

- Se pensó la app para una institución de manejo del fuego sin perder lo de algoritmos
  genéticos (ADR 022, plan 12). Pasos Zona, Parámetros, Planes y Análisis; los identificadores
  internos no cambian.
- Se encontró que la app etiquetaba el viento como «Sopla desde» cuando el modelo usa el azimut
  hacia donde sopla; ahora se nombra «hacia», con rumbo en palabras y flecha en la rosa.
- Nuevo `TrazadorBrechas.por_brecha` (solo lectura, mismo trazado) para la ficha de brechas, y
  `interfaz/lectura.py` con rumbos, viento, ficha y alcance del presupuesto.
- `tests/test_app.py` se ajustó a las claves nuevas y suma una prueba de la ficha; nuevas
  `tests/test_lectura.py`. Las capturas de la UI anterior quedan solo en local.
- Se comparó con la interfaz de `feature/rediseno-frontend` y se decidió quedarse con esta tal
  cual; las propuestas de diseño A y B del lienzo de Claude quedan solo como referencia.

## 2026-12-04 · Certificados de INEGI (`feature/certificados-inegi`)

- El mapa de INEGI fallaba con `CERTIFICATE_VERIFY_FAILED`: el Python de python.org en macOS no
  trae certificados raíz. Las consultas usan ahora los de `certifi` y un certificado inválido ya
  no se reintenta.

## 2026-12-04 · Reporte de FIA (`feature/reporte-fia`)

- NSGA-II registra en cada generación a padres e hijos juntos antes de la poda, con su figura en
  el reporte HTML y en la app. La selección y la poda no cambian.
- Fuentes del reporte en LaTeX y su PDF en `docs/reporte/2026_C3_FIA_AG/`; `ruff` omite esa
  carpeta porque los fragmentos citados no son módulos.
- El reporte queda incompleto: el reencuadre a todo Chiapas está a medias y `Reporte.pdf` es
  anterior a esos cambios (ver `PENDIENTES.md` en la misma carpeta).
- La rama se integró a `develop` sin conflictos.

## 2026-12-04 · Cierre del reporte de FIA

- El reporte presenta el alcance estatal de Kanan y documenta la validación en tres escenarios.
  Los resúmenes, en español e inglés, incluyen los resultados del mapa sintético, Tres Picos
  y la Frailesca, incluido el sobreajuste en esta última.
- Se renovaron las capturas con la interfaz operativa. Para la vista de INEGI se usó Tres Picos.
  Para las vistas de la corrida y los resultados se ejecutó el escenario sintético con el
  preajuste «Completa». La app mostró 855 ha frente a 1 318 ha sin brechas, redondeadas.
- Se actualizaron los anexos con la última ejecución de pytest (169 casos aprobados y 1 omitido)
  y Ruff. Se identificó en la bitácora el origen de la prueba histórica con 30 incendios de
  entrenamiento. La comparación de las nueve zonas queda como ampliación opcional.
- El PDF final se compiló con Tectonic y se revisaron sus 70 páginas. Se resolvieron las citas
  y las referencias cruzadas. Se ajustaron los saltos antes de Implementación y Resultados
  para evitar páginas con apenas unas líneas.
- En la revisión para entrega se retiraron tres imágenes de ejemplo sin uso, se ajustaron dos
  tablas y los enlaces de la bibliografía, y se añadió el acceso al PDF desde el README. Se
  volvieron a revisar las 70 páginas y el registro de compilación, sin desbordamientos ni
  referencias sin resolver.
