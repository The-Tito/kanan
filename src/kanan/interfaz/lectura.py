"""Lecturas operativas de una corrida: rumbos, viento, ficha de brechas y alcance del presupuesto.

Traducen lo que usa el algoritmo a lo que necesita quien planea en campo: rumbos en palabras,
coordenadas de inicio y fin de cada brecha y cuánto alcanza el dinero. No calculan nada nuevo
sobre el fuego ni los planes, y no importan Streamlit: se prueban sin navegador.

Convenciones del modelo que aquí se convierten:

- El viento se da como azimut **hacia donde sopla** (0° norte, 90° este, en sentido horario).
  La meteorología nombra el viento por **de dónde viene**: hacia el sur es «viento del norte».
- El ángulo de una brecha se mide desde el este y crece hacia el sur (``dominio.plan``); su
  rumbo en azimut es ese ángulo más 90°.
- ``x`` crece hacia el este e ``y`` hacia el sur, desde la esquina noroeste del mapa.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

RUMBOS = (
    "norte", "nor-noreste", "noreste", "este-noreste", "este", "este-sureste", "sureste",
    "sur-sureste", "sur", "sur-suroeste", "suroeste", "oeste-suroeste", "oeste",
    "oeste-noroeste", "noroeste", "nor-noroeste",
)  # fmt: skip
ABREVIATURAS = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO")  # fmt: skip


def indice_rumbo(azimut: float) -> int:
    return int(((azimut % 360.0) + 11.25) // 22.5) % 16


def rumbo(azimut: float) -> str:
    """El rumbo en palabras, en la rosa de 16 puntos: 120° es «este-sureste»."""
    return RUMBOS[indice_rumbo(azimut)]


def rumbo_corto(azimut: float) -> str:
    return ABREVIATURAS[indice_rumbo(azimut)]


# --- Viento ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Viento:
    hacia: str
    """Rumbo central hacia el que sopla, en palabras (o vacío si sopla en cualquier dirección)."""
    desde: str
    """Rumbo de donde viene (convención meteorológica)."""
    abertura: float
    """Ancho del sector de direcciones, en grados."""
    frase: str
    """Explicación completa para mostrar en la app."""


def abertura_viento(desde: float, hasta: float) -> float:
    """Ancho del sector de ``desde`` a ``hasta`` en sentido horario; puede cruzar el norte."""
    abertura = (hasta - desde) % 360.0
    return 360.0 if abertura == 0.0 and hasta != desde else abertura


def describir_viento(dir_min: float, dir_max: float, vel_min: float, vel_max: float) -> Viento:
    """El sector de direcciones del viento contado en palabras, sin ambigüedad de sentido."""
    abertura = abertura_viento(dir_min, dir_max)
    velocidad = (f"{vel_min:g} m/s" if vel_min == vel_max
                 else f"entre {vel_min:g} y {vel_max:g} m/s")  # fmt: skip
    if abertura >= 360.0:
        frase = f"Sopla en cualquier dirección, {velocidad}."
        return Viento("", "", 360.0, frase)
    centro = (dir_min + abertura / 2) % 360.0
    hacia, desde = rumbo(centro), rumbo(centro + 180.0)
    if abertura == 0.0:
        sector = f"siempre hacia el {hacia} ({dir_min:.0f}°)"
    else:
        sector = f"hacia el {hacia} (de {dir_min:.0f}° a {dir_max:.0f}°)"
    frase = f"Sopla {sector}, {velocidad}: es viento del {desde}."
    return Viento(hacia, desde, abertura, frase)


# --- Ficha de brechas ---------------------------------------------------------------------


def azimut_de_brecha(angulo: float) -> float:
    """Azimut del trazo de una brecha, de su inicio a su fin."""
    return (angulo + 90.0) % 360.0


def longitud_trazada(longitud: float, minima: float, maxima: float) -> float:
    """La longitud con la que el trazado dibuja la brecha (acotada como en ``dominio.plan``)."""
    return min(max(longitud, minima), maxima)


def ficha_de_brechas(
    brechas: np.ndarray, costos: np.ndarray, celdas: np.ndarray, longitud_min: float,
    longitud_max: float, ancho_m: float, alto_m: float,
    limites: tuple[float, float, float, float] | None = None,
) -> list[dict[str, object]]:  # fmt: skip
    """Una fila por brecha: inicio y fin, rumbo, longitud, costo y celdas desmontadas.

    ``brechas`` son las K filas (x, y, ángulo, longitud) de un plan. Con ``limites`` (oeste,
    sur, este, norte en grados) se agregan latitud y longitud de los extremos.
    """
    filas = []
    for k, (x, y, angulo, longitud) in enumerate(np.asarray(brechas, dtype=float)):
        largo = longitud_trazada(longitud, longitud_min, longitud_max)
        t = np.radians(angulo)
        x_fin, y_fin = x + largo * np.cos(t), y + largo * np.sin(t)
        azimut = azimut_de_brecha(angulo)
        fila: dict[str, object] = {
            "brecha": k + 1,
            "inicio_este_km": round(x / 1000, 2),
            "inicio_sur_km": round(y / 1000, 2),
            "fin_este_km": round(x_fin / 1000, 2),
            "fin_sur_km": round(y_fin / 1000, 2),
            "rumbo_grados": round(azimut),
            "rumbo": rumbo(azimut),
            "longitud_m": round(largo),
            "celdas": int(celdas[k]),
            "costo": round(float(costos[k])),
        }
        if limites is not None:
            oeste, sur, este, norte = limites
            for nombre, (px, py) in (("inicio", (x, y)), ("fin", (x_fin, y_fin))):
                fila[f"{nombre}_latitud"] = round(norte - py / alto_m * (norte - sur), 5)
                fila[f"{nombre}_longitud"] = round(oeste + px / ancho_m * (este - oeste), 5)
        filas.append(fila)
    return filas


def sale_del_mapa(fila: dict[str, object], ancho_m: float, alto_m: float) -> bool:
    """Si algún extremo de la brecha queda fuera del mapa (esa parte no se desmonta)."""
    xs = (float(fila["inicio_este_km"]) * 1000, float(fila["fin_este_km"]) * 1000)
    ys = (float(fila["inicio_sur_km"]) * 1000, float(fila["fin_sur_km"]) * 1000)
    return any(not 0 <= v <= ancho_m for v in xs) or any(not 0 <= v <= alto_m for v in ys)


# --- Presupuesto --------------------------------------------------------------------------


@dataclass(frozen=True)
class Alcance:
    presupuesto: float
    costo_medio_m: float
    """Costo medio de desmonte por metro en las celdas donde se puede abrir brecha."""
    km_posibles: float
    """Kilómetros de brecha que paga el presupuesto a ese costo medio."""
    costo_minimo: float
    """Costo aproximado de todas las brechas en su longitud mínima."""
    km_maximos: float
    """Kilómetros si todas las brechas tuvieran la longitud máxima."""

    @property
    def alcanza_el_minimo(self) -> bool:
        return self.costo_minimo <= self.presupuesto


def alcance_del_presupuesto(
    presupuesto: float, costo_por_metro: np.ndarray, construible: np.ndarray, k: int,
    longitud_min: float, longitud_max: float,
) -> Alcance:  # fmt: skip
    """Cuánto alcanza el presupuesto con el costo medio de desmonte de la zona."""
    costos = np.asarray(costo_por_metro)[np.asarray(construible, dtype=bool)]
    medio = float(costos.mean()) if costos.size else 0.0
    km = presupuesto / medio / 1000 if medio > 0 else float("inf")
    return Alcance(
        presupuesto=presupuesto,
        costo_medio_m=medio,
        km_posibles=km,
        costo_minimo=k * longitud_min * medio,
        km_maximos=k * longitud_max / 1000,
    )
