# Plan 12 · Interfaz operativa para brigadas y análisis del algoritmo

Rama: `feature/interfaz-operativa` (sale de `develop` en `8677e54`) · Fecha: 2026-12-04

## Objetivo

Rediseñar la app pensando en quien la usaría en una institución de manejo del fuego (brigadas,
coordinaciones estatales, áreas protegidas) sin perder lo que la hace un proyecto de algoritmos
genéticos: la comparación de los tres planes, el frente de Pareto, la evolución y los ajustes
del algoritmo. Se conservan todas las funciones de hoy.

## Lo que necesita cada público

| Momento | Brigada o coordinación | Revisión académica |
| --- | --- | --- |
| Antes de ejecutar | Qué zona, cuánto dinero alcanza para cuántos km de brecha, de dónde y hacia dónde sopla el viento, cuánto tarda | Población, generaciones, escenarios, semilla, búsqueda aleatoria |
| Después | Qué plan conviene, cuánto protege y cuánto cuesta, dónde va cada brecha (rumbo, longitud, costo) y cómo se comporta un incendio | Frente de Pareto, evolución, hipervolumen, entrenamiento contra prueba, métodos de referencia |
| Siempre | Saber qué corrida se está viendo y si sigue al día con lo elegido | Descargar los datos y la configuración |

## Diagnóstico de la versión actual

- La serif de los titulares y el fondo crema la hacen ver editorial, no como una herramienta.
- **El viento se etiqueta como «Sopla desde», pero el modelo usa el azimut hacia donde sopla.**
  Una brigada lo leería al revés. Es el cambio más importante de este plan.
- El resultado presenta los planes, pero el detalle de cada uno vive en «Explorar», mezclado con
  el frente de Pareto; no hay nada que se pueda llevar a campo.
- Lo académico (frente, evolución, validación) y lo operativo comparten pantalla.
- El contexto de la corrida (zona, presupuesto, viento) solo se ve en «Configurar».

## Estructura nueva

- **Barra de mando** fija y oscura: logo, pasos y corridas. Debajo, una **franja de contexto**
  con la zona, el presupuesto, el viento, la corrida que se ve y su estado (sin ejecutar, al
  día o con cambios sin ejecutar).
- **1 · Zona.** Controles a la izquierda con la superficie de la zona; mapa y riesgo a la derecha.
- **2 · Parámetros.** Recursos, condiciones de incendio y algoritmo (plegado). A la derecha, una
  revisión antes de ejecutar: alcance del presupuesto en km según el costo de desmonte de la zona,
  aviso si no alcanza para las brechas mínimas, el viento explicado en palabras y el tiempo.
- **3 · Planes.** El plan recomendado con su cifra principal; elección entre los tres planes;
  tabla comparativa de los tres (área media y del peor 10 %, reducción, valor afectado, costo, %
  del presupuesto, impacto, km de brecha); mapa y **ficha de brechas** del plan elegido
  (coordenadas de inicio y fin, rumbo, longitud, costo); prueba con un incendio; probabilidad de
  quema; comparación con los métodos de referencia.
- **4 · Análisis.** Vistas «Frente de Pareto» (cualquier plan del frente, con su mapa y genes),
  «Evolución», «Validación» (métodos de referencia, dispersión, entrenamiento contra prueba) y
  «Datos».
- **Corridas.** Igual que hoy, con el nuevo estilo.

## Sistema visual

- Fondo neutro frío, superficies claras, texto casi negro; un solo acento (verde forestal) para
  acciones. Los colores de los tres planes no cambian.
- IBM Plex Sans para el texto y IBM Plex Mono para las cifras; sin serif.
- Esquinas de 6 px en paneles y controles; las píldoras de estado son redondas.
- Sin animaciones decorativas.

## Reglas de la rama

- El núcleo (algoritmo genético, simulador, validación, mapas) no cambia su comportamiento. Se
  agrega solo una lectura en `TrazadorBrechas`: el costo y el impacto de cada brecha de un plan,
  para la ficha.
- La lógica nueva que no dibuja (ficha de brechas, alcance del presupuesto, viento en palabras)
  va en módulos sin Streamlit y con pruebas.
- `tests/test_app.py` se ajusta al flujo nuevo y cubre lo mismo que hoy, más la ficha.
- Un commit por unidad lógica, en español, sin coautor.

## Fuera de este plan

Tema oscuro, impresión de la ficha en PDF, cancelar una corrida en curso.
