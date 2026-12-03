"""Vista «Suave» del mapa: las mismas celdas, dibujadas con bordes suaves y relieve sombreado.

Es solo otra forma de pintar las matrices que ya existen. No cambia ningún cálculo: el simulador,
el optimizador y las cifras (área, costo, impacto) siguen trabajando sobre celdas, y el contador de
hectáreas sale de las celdas. La vista de «Cuadrícula» (``salidas.mapas``) es el dibujo de siempre.
"""

from __future__ import annotations

import numpy as np
from matplotlib.colors import to_rgb
from PIL import Image

from kanan.dominio import catalogos as cat
from kanan.dominio.mapa import Mapa
from kanan.salidas import estilo

SOBREMUESTREO = 6
"""Píxeles por lado de celda en la imagen suave."""

_CACHE: dict[int, tuple[np.ndarray, np.ndarray]] = {}
_MAX_CACHE = 4


def _matriz_gauss(n: int, sigma: float) -> np.ndarray:
    """Matriz que desenfoca un eje de ``n`` puntos; los bordes se reparten entre los vecinos."""
    x = np.arange(n)
    pesos = np.exp(-((x[:, None] - x[None, :]) ** 2) / (2 * sigma**2))
    return pesos / pesos.sum(axis=1, keepdims=True)


def _desenfocar(a: np.ndarray, sigma: float) -> np.ndarray:
    return _matriz_gauss(a.shape[0], sigma) @ a @ _matriz_gauss(a.shape[1], sigma).T


def _ampliar(a: np.ndarray, factor: int) -> np.ndarray:
    """Sobremuestreo bilineal de una matriz 2D."""
    imagen = Image.fromarray(a.astype(np.float32), mode="F")
    ancho, alto = a.shape[1] * factor, a.shape[0] * factor
    return np.asarray(imagen.resize((ancho, alto), Image.BILINEAR), dtype=float)


def _paso_de_fuego(valor: np.ndarray, desde: float, hasta: float) -> np.ndarray:
    t = np.clip((valor - desde) / (hasta - desde), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vegetacion_suave(mapa: Mapa) -> np.ndarray:
    """Imagen RGB (valores de 0 a 1) de la vegetación con bordes suaves y relieve sombreado."""
    clave = id(mapa.vegetacion)
    guardada = _CACHE.get(clave)
    if guardada is not None and guardada[0] is mapa.vegetacion:
        return guardada[1]
    colores = np.array([to_rgb(v.color) for v in cat.VEGETACION])
    f = SOBREMUESTREO
    clases = np.stack([
        _ampliar(_desenfocar((mapa.vegetacion == c).astype(float), 0.8), f)
        for c in range(len(cat.VEGETACION))
    ])  # fmt: skip
    # Los ríos son de una celda de ancho: sin un peso extra el desenfoque los borraría.
    for i, tipo in enumerate(cat.VEGETACION):
        if tipo.nombre == "Agua":
            clases[i] *= 2.0
    imagen = colores[clases.argmax(axis=0)]
    elevacion = _desenfocar(_ampliar(mapa.elevacion.astype(float), f), 1.5 * f)
    gy, gx = np.gradient(elevacion)
    luz = -gx - gy  # la luz viene del noroeste
    tope = float(np.percentile(np.abs(luz), 99)) or 1.0
    sombra = np.clip(0.5 + 0.5 * luz / tope, 0.0, 1.0)
    imagen = np.clip(imagen * (0.88 + 0.22 * sombra)[..., None], 0.0, 1.0)
    if len(_CACHE) >= _MAX_CACHE:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[clave] = (mapa.vegetacion, imagen)
    return imagen


def capa_fuego_suave(t_ignicion: np.ndarray, paso: int) -> np.ndarray:
    """Imagen RGBA del incendio: lo quemado como una mancha continua y el frente como una franja."""
    f = SOBREMUESTREO
    quemado = ((t_ignicion >= 0) & (t_ignicion <= paso)).astype(float)
    campo = _desenfocar(_ampliar(quemado, f), 3.0 * f / 8)
    activo = (t_ignicion == paso).astype(float)
    brillo = _desenfocar(_ampliar(activo, f), 3.0 * f / 8)
    brillo = np.clip(brillo * 4.0, 0.0, 1.0) * _paso_de_fuego(campo, 0.18, 0.5)
    carbon = np.array(to_rgb(estilo.COLOR_QUEMADO))
    llama = np.array(to_rgb(estilo.COLOR_LLAMAS))
    caliente = np.array([1.0, 0.63, 0.24])
    capa = np.zeros((*campo.shape, 4))
    capa[..., :3] = carbon
    capa[..., 3] = _paso_de_fuego(campo, 0.42, 0.58) * 0.88
    mezcla = brillo[..., None]
    capa[..., :3] = capa[..., :3] * (1 - mezcla) + (llama * 0.7 + caliente * 0.3) * mezcla
    capa[..., 3] = np.maximum(capa[..., 3], brillo)
    return capa
