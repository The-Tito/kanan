"""Fuentes de mapa: de la configuración a un ``Mapa``.

Cada fuente es una función ``ConfigMapa -> Mapa``. Todas entregan las mismas capas (ver
``dominio.mapa``) y deducen lo que falta con ``dominio.capas``, de modo que el resto del
sistema no sabe de dónde viene el terreno. Para agregar una fuente: escribir su función,
registrarla en ``FUENTES`` y agregar su nombre a ``config.TIPOS_DE_MAPA``.
"""

from __future__ import annotations

from collections.abc import Callable

from kanan.config import ConfigMapa
from kanan.dominio.mapa import Mapa
from kanan.dominio.mapa_inegi import construir_mapa_inegi
from kanan.dominio.mapa_sintetico import generar_mapa_sintetico

Fuente = Callable[[ConfigMapa], Mapa]

FUENTES: dict[str, Fuente] = {
    "sintetico": generar_mapa_sintetico,
    "inegi": construir_mapa_inegi,
}


def construir_mapa(config: ConfigMapa) -> Mapa:
    """Punto único de construcción del mapa de una corrida."""
    try:
        fuente = FUENTES[config.tipo]
    except KeyError:
        raise ValueError(
            f"tipo de mapa no soportado: {config.tipo!r}; disponibles: {', '.join(FUENTES)}"
        ) from None
    return fuente(config)
