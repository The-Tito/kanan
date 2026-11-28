# Plan 10 · Fuentes de mapa y zonas reales de Chiapas

Ramas: `feature/map-source-interface`, `feature/inegi-map-source` y las que siguen ·
Fecha: 2026-11-28

## Objetivo

Que Kanan corra sobre terrenos distintos del sintético, empezando por zonas reales de Chiapas
con datos de INEGI, sin tocar el simulador ni el algoritmo genético.

## Fases

| Fase | Rama | Contenido |
| --- | --- | --- |
| 1 | `feature/map-source-interface` | Registro de fuentes, capas derivadas compartidas, `Mapa.origen` (ADR 014) |
| 2 | `feature/inegi-map-source` | Elevación (WCS) y vegetación (WFS) de INEGI por rectángulo; caché local; selección de zona en la app actual |
| 3 | por definir | Poblados, caminos y ríos reales (la capa de vegetación no los trae) |
| 4 | por definir | Selector de zona sobre un mapa y rediseño del frontend |

## Fase 1: qué se construye

1. `dominio/capas.py`: `distancia_a` y `probabilidad_ignicion`, extraídas del generador
   sintético sin cambiar su resultado.
2. `dominio/fuentes.py`: `FUENTES` y `construir_mapa`.
3. `config.TIPOS_DE_MAPA` y su validación; `Mapa.origen`.

## Pruebas

- El mapa sintético es idéntico al anterior para varias semillas y formas.
- El registro coincide con los tipos de la configuración; los tipos desconocidos se explican.
- La ignición suma 1, no cae sobre agua ni poblados y crece cerca de caminos.
