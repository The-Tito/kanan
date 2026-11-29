# 019. Zonas núcleo de CONANP, densidad en tres niveles y aviso de zona sin valor

- Estado: Aceptada
- Fecha: 2026-11-28
- Complementa: [015](015-datos-de-inegi-por-rectangulo.md), [016](016-caminos-rios-y-localidades-de-inegi.md)
  y [018](018-infraestructura-de-inegi.md)

## Contexto

La revisión de `feature/inegi-map-evaluation` señaló que el mapa de INEGI solo generaba zonas de
valor de poblado y cultivo: no había zona núcleo, y en zonas como Selva Lacandona casi ningún
escenario quemaba algo de valor, así que el objetivo "valor afectado" distinguía poco entre
planes. También que la densidad de la vegetación solo tomaba dos de sus tres niveles y que el
ejemplo de La Sepultura caía en el límite de la reserva.

## Decisión

- **Zona núcleo con los polígonos reales de CONANP.** INEGI publica las áreas protegidas solo
  como puntos aproximados (no sirven para delimitar celdas). CONANP publica en
  <https://sig.conanp.gob.mx/shape> el shapefile `SHAPE_ANPS_ZN` con las zonas núcleo de las
  reservas. `scripts/preparar_zonas_nucleo.py` (de una sola vez) conserva las de las reservas
  que tocan Chiapas, simplifica los bordes a unos 20 m y las guarda en
  `dominio/datos/zonas_nucleo_chiapas.geojson` (26 polígonos, 23 KB). El mapa las lee del
  paquete, así que no necesita red para esto y no cambia entre corridas. Una celda es zona
  núcleo si al menos la mitad queda dentro de un polígono y no es agua.
- **Un solo valor por celda, gana el de mayor peso:** poblado (10), infraestructura (6), zona
  núcleo (4) y cultivo (2).
- **Densidad en tres niveles:** vegetación leñosa primaria densa, "secundaria" normal, y rala
  solo el pastizal, la vegetación inducida y la agricultura. INEGI no distingue si lo
  secundario es arbóreo, arbustivo o herbáceo, así que no se puede afinar más con esta capa.
- **Aviso de zona sin valor.** Si menos del 2 % de las celdas tiene valor, la app y el reporte
  avisan que el objetivo "valor afectado" casi no distingue entre planes. No se quita el
  objetivo, para que todas las corridas sigan comparando los mismos cuatro.
- **La Sepultura como zona de ejemplo**, con el centro (-93.71, 16.29) elegido para que la mayor
  parte posible de la zona de 8 × 8 km (36 %) caiga en la zona núcleo Tres Picos. Una prueba lo
  comprueba con los polígonos. La zona anterior se queda como "Sierra Madre (límite)".
- **Huecos de elevación.** El servicio devuelve 32767 en el borde de algunos mosaicos del CEM
  (pasaba en la zona de La Sepultura). Si faltan menos del 5 % de las celdas se rellenan con el
  promedio de las vecinas; más allá se rechaza la zona.

## Alternativas

- **Tomar como zona núcleo el bosque primario.** Funciona en cualquier zona sin datos nuevos,
  pero es un sustituto del valor de conservación y no tiene sentido legal. Se descartó al
  conseguir los polígonos reales.
- **Usar el polígono completo de cada reserva.** Mezclaría zona núcleo con zona de
  amortiguamiento, donde sí hay poblados y cultivos.
- **Quitar el objetivo de valor cuando la zona no tiene.** Haría que las corridas no fueran
  comparables entre sí; se prefirió avisar.

## Consecuencias

- La zona núcleo solo existe en las cinco reservas con zonificación publicada: El Ocote, La
  Sepultura, El Triunfo, La Encrucijada y Humedales de Montaña. Otras, como Montes Azules,
  no la tienen en estos datos: Selva Lacandona y Norte (Palenque) siguen casi sin valor y
  muestran el aviso.
- Los polígonos son datos de CONANP (datos abiertos del gobierno de México, 2024); si CONANP
  publica una zonificación nueva se vuelve a correr el script.
- Cambiar la densidad de lo secundario a "normal" modifica el combustible de las zonas con
  vegetación secundaria: los resultados de INEGI de versiones anteriores no son comparables.
