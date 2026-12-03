# Plan 11 · Rediseño visual del frontend

Rama: `feature/rediseno-frontend` (sale de `develop` en `5e4be6b`) · Fecha: 2026-12-03

## Objetivo

Reemplazar el aspecto de la aplicación interactiva por el diseño aprobado (paleta «Bosque y
brasa», Fraunces con Inter y JetBrains Mono, logo del pino cortado por una brecha) sin tocar el
algoritmo, el simulador ni la lógica de mapas. La app debe hacer lo mismo que hoy; cambia cómo
se ve y cómo se agrupan los controles.

## Reglas de la rama

- Solo se modifica la capa `interfaz` y el estilo de las figuras (`salidas/estilo.py`). No se
  tocan `dominio`, `simulacion`, `optimizacion`, `validacion`, `aplicacion` ni la lógica del
  mapa (fuentes, INEGI, selector de zona).
- Se puede cambiar la lógica de botones y acciones del frontend, siempre que el resultado de
  cada acción sea el mismo.
- Un commit por vista. Los commits no llevan coautor ni trailers.
- Todo queda en local. No se sube a GitHub hasta que se valide por completo.
- Las pruebas existentes (`tests/test_app.py`, `tests/test_selector_zona.py`,
  `tests/test_salidas.py`) deben pasar sin cambios. Eso fija lo que no se puede mover: las
  claves de los controles (`ejecutar`, `borrar`, `seccion`, `plan`, `poblacion-0`, …), los
  nombres de las cinco secciones y la barra lateral como lugar de la configuración.

## Correspondencia con el diseño

| Pieza del diseño | Cómo queda en Streamlit |
| --- | --- |
| Sistema visual | `interfaz/tema.py`: tokens, CSS inyectado y logo; tema base por las opciones de `kanan app` |
| Cabecera con logo y pasos | Cabecera propia con el logo y un indicador de pasos que refleja el estado (zona, configurar, resultado, explorar) |
| Configurar | La barra lateral sigue siendo el panel de configuración («Tu corrida»); lo básico a la vista y «Avanzado» plegado |
| Resultado | Plan recomendado primero, tres tarjetas de plan, comparación con los otros métodos |
| Explorar planes | Tarjetas de plan como selector principal, frente de Pareto y mapa lado a lado, simulador debajo |
| Evolución, Zona de estudio, Datos | Mismos contenidos con el nuevo estilo |
| Figuras | `salidas/estilo.py` con la paleta y la tipografía nuevas |

## Lo que queda fuera de esta rama

Se deja para cuando se decida, porque agrega comportamiento y no solo aspecto:

- Historial y comparación de corridas.
- Cancelar una corrida o pausar la animación (Streamlit ejecuta ambas de forma bloqueante).
- Un asistente por pasos que oculte secciones (rompería las pruebas actuales y el uso de la
  barra lateral).
- El estilo de mapa «Suave» y su selector (ver el tablero de estilos de mapa del diseño). El
  estilo «Cuadrícula», que es el de hoy, no cambia.
- Tema oscuro.

## Commits, uno por vista

| # | Commit | Vista |
| --- | --- | --- |
| 1 | `docs: add the frontend redesign plan and ADR 020` | Este plan |
| 2 | `feat(interfaz): add the brand theme and logo` | Base: tokens, CSS, fuentes, logo, tema por `kanan app` |
| 3 | `feat(salidas): restyle the figures with the new palette and type` | Figuras |
| 4 | `feat(interfaz): redesign the header with the logo and the step indicator` | Cabecera |
| 5 | `feat(interfaz): redesign the sidebar as the run configuration panel` | Configurar |
| 6 | `feat(interfaz): redesign the results view` | Resultado |
| 7 | `feat(interfaz): redesign the plan explorer view` | Explorar planes |
| 8 | `feat(interfaz): redesign the evolution view` | Evolución |
| 9 | `feat(interfaz): redesign the study area view` | Zona de estudio |
| 10 | `feat(interfaz): redesign the data view` | Datos |
| 11 | `docs: record the frontend redesign in the changelog and the log` | Cierre |

Antes de cada commit: `ruff check .` y las pruebas de la app y de las figuras.

## Pruebas

- Las existentes, sin cambios, en cada commit.
- Nuevas, solo de lo que se agrega en `interfaz/tema.py` (tokens, logo, indicador de pasos).

## Entrega

El trabajo queda en local en esta rama. Para llevarlo a otra máquina se exporta como parches
(`git format-patch`) en el orden de los commits, con los mismos mensajes y autoría.

## Segunda etapa: el diseño completo (ADR 021)

Las reglas de arriba cambian en dos puntos: «no tocar el núcleo» significa el algoritmo genético,
el simulador, la validación y los mapas (la lógica del frontend sí se puede rehacer), y las
pruebas de la app se reescriben para el flujo por pasos. Los commits 4 a 10 de arriba quedan como
la base visual; la lista «Lo que queda fuera» ya no aplica salvo cancelar la corrida, la franja
«Sin internet» y el tema oscuro.

| # | Commit | Contenido |
| --- | --- | --- |
| 12 | `fix(interfaz): keep the header in view, steady the size picker and drop font warnings` | Correcciones tras la primera prueba |
| 13 | `feat(salidas): add the soft map view` | `mapas_suaves.py` y el parámetro `suave` de las figuras |
| 14 | `feat(interfaz): derive the run configuration from the session state` | `interfaz/estado.py` |
| 15 | `feat(interfaz): rebuild the app as a four-step flow` | Pasos, ejecución, resultado, explorar con Reproducir y Pausar, Corridas, aviso de cambios, y las pruebas de la app |
| 16 | `docs: add ADR 021 and update the plan, changelog and log` | Cierre |

