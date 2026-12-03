# 018. Infraestructura en el mapa de INEGI

- Estado: Aceptada
- Fecha: 2026-11-28
- Complementa: [016](016-caminos-rios-y-localidades-de-inegi.md)

## Contexto

El mapa sintético tiene cuatro tipos de zona de valor: poblado (peso 10), infraestructura (6),
zona núcleo (4) y cultivo (2). El de INEGI solo producía poblado y cultivo, así que el objetivo
"valor afectado" distinguía menos entre planes. La revisión de la rama
`feature/inegi-map-evaluation` lo señaló.

## Decisión

Sumar cuatro capas del mismo servicio WFS (`mapas.inegi.org.mx`), cada una con su propia caché:

- `mg_Servicio_punto` y `mg_Servicio_area` (servicios del Marco Geoestadístico): solo los de
  tipo (`GEOGRAFICO`) escuela, centro de asistencia médica, instalación gubernamental, de
  comunicación o de servicios, tanque de agua, pozo y mercado. Quedan fuera templos, plazas,
  cementerios, camellones e instalaciones deportivas.
- `Estaciones_de_servicio` (gasolineras y gaseras) y `denue_EnergiaElectrica`
  (establecimientos de agua, electricidad y gas del DENUE), completas.

Una celda es infraestructura si contiene uno de esos puntos o la toca una de esas áreas. Las
reglas se aplican en orden y cada una pisa a la anterior: cultivo, infraestructura, poblado. Un
servicio dentro de un poblado sigue pesando 10, y el agua nunca tiene valor. La vegetación de la
celda no cambia.

## Alternativas

- **Contar también templos, plazas y cementerios.** Son puntos de reunión, pero no son
  infraestructura en el sentido del modelo (servicios cuya pérdida afecta a la comunidad).
- **Contar los puentes.** Casi todos caen sobre agua, que no se quema; no agregan valor en
  riesgo.
- **Marcar como infraestructura las celdas de carretera.** Las carreteras ya son la capa
  `caminos` y frenan o encauzan el fuego; darles además peso de valor mezclaría dos papeles.

## Consecuencias

- Una zona de 8 × 8 km hace diez consultas la primera vez (cuatro más que antes) y tarda entre
  1 y 7 s; con caché es inmediata. Las zonas ya guardadas necesitan internet una vez más.
- Casi todos los servicios están dentro de las localidades, así que hay pocas celdas nuevas:
  en las ocho zonas de ejemplo salen de 0 (Sierra Madre) a 15 (Soconusco), 48 en total.
  Ayuda poco a que el objetivo distinga entre planes en zonas como Selva Lacandona (1 celda);
  para eso falta la zona núcleo.
- Los puntos del DENUE y de las estaciones de servicio se actualizan por separado y pueden
  estar desfasados respecto de las localidades.
