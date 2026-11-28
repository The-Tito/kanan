"""Selector de zona sobre un mapa (Leaflet con OpenStreetMap).

Es un componente de Streamlit sin compilar: el HTML y Leaflet están en ``mapa_web/`` y
se sirven tal cual. El navegador pide los mosaicos del mapa a OpenStreetMap, así que
necesita internet; los datos del mapa de Kanan siguen viniendo de INEGI.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
from typing import Any

import streamlit.components.v1 as componentes

from kanan.config import LIMITES_CHIAPAS, ConfigMapa, limites_zona

MARGEN = 1e-4
"""Grados de holgura al borde de Chiapas: el redondeo a 4 decimales no debe sacar la zona."""

_componente = componentes.declare_component(
    "selector_zona", path=str(Path(__file__).parent / "mapa_web")
)


def ajustar_al_estado(
    longitud: float, latitud: float, mapa: ConfigMapa
) -> tuple[float, float]:
    """Mueve el centro lo mínimo para que la zona completa quede dentro de Chiapas."""
    oeste, sur, este, norte = LIMITES_CHIAPAS
    for _ in range(3):  # el ancho en grados depende de la latitud; converge en dos pasos
        zona = limites_zona(_con_centro(mapa, longitud, latitud))
        medio_ancho = (zona[2] - zona[0]) / 2
        medio_alto = (zona[3] - zona[1]) / 2
        longitud = min(max(longitud, oeste + medio_ancho + MARGEN), este - medio_ancho - MARGEN)
        latitud = min(max(latitud, sur + medio_alto + MARGEN), norte - medio_alto - MARGEN)
    return round(longitud, 4), round(latitud, 4)


def _con_centro(mapa: ConfigMapa, longitud: float, latitud: float) -> ConfigMapa:
    return replace(mapa, longitud=longitud, latitud=latitud)


def leer_eleccion(valor: Any, mapa: ConfigMapa) -> tuple[float, float, str | None] | None:
    """(longitud, latitud, nombre de la zona de ejemplo o ``None``) de lo que envía el mapa.

    Devuelve ``None`` si el valor no es una elección válida (nada elegido o datos extraños).
    """
    if not isinstance(valor, dict):
        return None
    try:
        longitud, latitud = float(valor["lon"]), float(valor["lat"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (math.isfinite(longitud) and math.isfinite(latitud)):
        return None
    zona = valor.get("zona")
    longitud, latitud = ajustar_al_estado(longitud, latitud, mapa)
    return longitud, latitud, zona if isinstance(zona, str) else None


def selector_zona(
    mapa: ConfigMapa, zonas: dict[str, tuple[float, float]], *, key: str, on_change=None
) -> Any:
    """Dibuja el mapa con la zona actual; devuelve la última elección del usuario (o ``None``)."""
    oeste, sur, este, norte = limites_zona(mapa)
    return _componente(
        lon=mapa.longitud,
        lat=mapa.latitud,
        medio_alto=(norte - sur) / 2,
        medio_ancho=(este - oeste) / 2,
        limites=list(LIMITES_CHIAPAS),
        zonas=[{"nombre": n, "lon": lo, "lat": la} for n, (lo, la) in zonas.items()],
        key=key,
        on_change=on_change,
        default=None,
    )
