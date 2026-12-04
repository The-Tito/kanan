"""Estilo común de las figuras.

Paleta de la app (ADR 022) y tipografía IBM Plex Sans, o Inter si no está instalada. Los planes
de Kanan llevan colores categóricos en
orden fijo (azul, ámbar, cielo), distinguibles también con daltonismo. El color sigue a la
entidad: cada plan conserva el suyo en todas las figuras, y los métodos de referencia van en gris.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402

SUPERFICIE = "#fbfcfb"
TINTA = "#14201a"
TINTA_SECUNDARIA = "#46524b"
TINTA_TENUE = "#6f7a73"
REJILLA = "#e3e8e4"
EJE = "#d3d9d5"

SERIE_1, SERIE_2, SERIE_3 = "#2a5fa8", "#e69f00", "#56b4e9"
COLORES_PLANES = (SERIE_1, SERIE_2, SERIE_3)
REFERENCIA = "#b4b2aa"

COLOR_BRECHA = TINTA
COLOR_LLAMAS = "#e8431f"
COLOR_QUEMADO = "#3a3836"
MAPA_PROBABILIDAD = "Oranges"

FUENTES = ["IBM Plex Sans", "Inter", "DejaVu Sans"]


def _familias() -> list[str]:
    """Las fuentes de ``FUENTES`` que existen en este equipo.

    Con una familia ausente en la lista, matplotlib avisa «findfont: Font family not found» en
    cada texto que dibuja; por eso solo se listan las instaladas (DejaVu Sans viene con él).
    """
    from matplotlib import font_manager

    instaladas = {f.name for f in font_manager.fontManager.ttflist}
    return [f for f in FUENTES if f in instaladas] or ["DejaVu Sans"]

DPI = 130


def aplicar() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": SUPERFICIE,
            "axes.facecolor": SUPERFICIE,
            "savefig.facecolor": SUPERFICIE,
            "axes.edgecolor": EJE,
            "axes.labelcolor": TINTA_SECUNDARIA,
            "axes.titlecolor": TINTA,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.color": REJILLA,
            "grid.linewidth": 0.6,
            "xtick.color": TINTA_TENUE,
            "ytick.color": TINTA_TENUE,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.frameon": False,
            "legend.fontsize": 8,
            "font.family": _familias(),
            "font.size": 9,
            "lines.linewidth": 2.0,
        }
    )


def guardar(figura, ruta=None):
    """Escribe la figura en ``ruta`` y la cierra; sin ruta, la devuelve para mostrarla."""
    if ruta is None:
        return figura
    figura.savefig(ruta, dpi=DPI, bbox_inches="tight")
    plt.close(figura)
    return None
