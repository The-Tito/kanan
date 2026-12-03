# 021 · Flujo por pasos y vista «Suave» en el frontend

Fecha: 2026-12-03 · Estado: aceptada · Complementa la [020](020-rediseno-visual-del-frontend.md)

## Contexto

La 020 rediseñó solo el aspecto y dejó fuera lo que el diseño aprobado muestra y la app no hacía:
el flujo por pasos, la pantalla de ejecución, el historial de corridas, el aviso de cambios sin
ejecutar, pausar la animación y el estilo de mapa «Suave». Al probarlo se vio que eso era lo
principal del diseño. La restricción real era no tocar el núcleo (el algoritmo genético, el
simulador, la validación y los mapas); la lógica del frontend sí puede cambiar, con las pruebas
de la app reescritas para el flujo nuevo.

## Decisión

- La app muestra un paso por pantalla: **Zona**, **Configurar**, **Resultado** y **Explorar**,
  más **Corridas**. La cabecera fija lleva el logo y los pasos como botones; Resultado y
  Explorar se abren cuando hay una corrida.
- El estado de la sesión es la fuente de verdad. `interfaz/estado.py` arma la `Config` desde ese
  estado (con valores por omisión donde un control aún no se dibujó) y no importa Streamlit. Como
  Streamlit olvida los controles que una ejecución no dibuja, `main` reescribe sus claves en cada
  ejecución.
- Al ejecutar aparece una pantalla de progreso con las cuatro etapas. Las configuraciones
  inválidas vuelven a Configurar con el error explicado.
- Cada corrida queda en un historial de la sesión (hasta seis) que se abre y se compara. Si lo
  elegido ya no corresponde a la corrida que se ve, un aviso dice qué cambió y ofrece
  «Actualizar resultado».
- Los tres planes se llaman «Más protección», «Más equilibrado» y «Más barato». Las claves y los
  nombres técnicos del algoritmo no cambian.
- La animación del incendio se reproduce y se pausa con un fragmento de Streamlit con
  temporizador, sin bloquear la página.
- **Cuadrícula** (la de siempre, sin cambios) y **Suave** son dos formas de pintar las mismas
  matrices: bordes suaves, relieve sombreado y frente de fuego continuo, en `salidas/mapas_suaves.py`.
  Los cálculos, las hectáreas y los costos salen siempre de las celdas.

## Alternativas

- **Dejar todo en secciones de una sola página.** Conserva las pruebas viejas, pero no es el
  diseño aprobado.
- **Cancelar la corrida.** Streamlit ejecuta la corrida de forma bloqueante y no hay forma limpia
  de interrumpirla sin tocar el núcleo; queda fuera.
- **Interpolar entre las celdas del núcleo para la vista suave.** Cambiaría las cifras. Se
  descartó: «Suave» es solo ilustración.

## Consecuencias

- Las pruebas de la app se reescribieron para el flujo por pasos (claves nuevas de botones y
  pasos); hay pruebas nuevas de `estado.py` y de la vista suave. La salida «Cuadrícula» es
  idéntica a la anterior.
- Las corridas del historial viven en la sesión del navegador: se pierden al cerrar la pestaña.
- Sigue fuera: cancelar o pausar la corrida, la franja «Sin internet» y el tema oscuro.
