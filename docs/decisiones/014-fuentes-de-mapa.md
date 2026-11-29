# 014 · Fuentes de mapa intercambiables

Fecha: 2026-11-28 · Estado: aceptada

## Contexto

El mapa sintético (ADR 003) era la única fuente y `construir_mapa` lo llamaba directamente.
Se quiere correr Kanan sobre terrenos distintos, entre ellos zonas reales de Chiapas con datos
de INEGI. `Mapa` ya es independiente de su origen, pero la regla de ignición vivía dentro del
generador sintético y cualquier otra fuente habría tenido que copiarla.

## Decisión

- Cada fuente es una función `ConfigMapa -> Mapa` registrada por nombre en
  `dominio/fuentes.py`; `construir_mapa` despacha según `ConfigMapa.tipo`.
- Lo que no se mide, sino que se deduce de las otras capas, se calcula en `dominio/capas.py`
  con una sola regla: por ahora la probabilidad de ignición y la distancia a celdas marcadas.
- `Mapa` guarda su `origen` para que los textos del reporte no afirmen que el mapa es sintético
  cuando no lo es.
- Los nombres válidos están en `config.TIPOS_DE_MAPA` y una prueba verifica que coincidan con
  las fuentes registradas.

## Alternativas

- **Clase base abstracta con una subclase por fuente.** Más ceremonia para funciones que no
  guardan estado.
- **Descubrimiento por plugins (entry points).** Resuelve un problema que el proyecto no tiene.

## Consecuencias

- El mapa sintético sale idéntico celda por celda que antes del cambio (se comprobó con tres
  semillas y dos formas).
- Agregar una fuente es escribir una función, registrarla y nombrarla en la configuración.
- `construir_mapa` se importa ahora desde `kanan.dominio.fuentes`.
