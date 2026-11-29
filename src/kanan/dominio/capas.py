"""Capas derivadas que cualquier fuente de mapa necesita y que no vienen en los datos.

Una fuente de datos reales (o de un generador) entrega relieve, vegetación y, si los tiene,
caminos y zonas de valor. La probabilidad de ignición no es un dato medido: se deduce de
ellos, y aquí vive la regla para que todas las fuentes la apliquen igual.
"""

from __future__ import annotations

import numpy as np

from kanan.dominio import catalogos as cat


def distancia_a(mascara: np.ndarray) -> np.ndarray:
    """Distancia en celdas (Chebyshev) a la celda marcada más cercana."""
    dist = np.where(mascara, 0.0, np.inf)
    for _ in range(max(mascara.shape)):
        relleno = np.pad(dist, 1, constant_values=np.inf)
        vecinos = np.min(
            [
                relleno[1 + df : 1 + df + dist.shape[0], 1 + dc : 1 + dc + dist.shape[1]]
                for df in (-1, 0, 1)
                for dc in (-1, 0, 1)
            ],
            axis=0,
        )
        nueva = np.minimum(dist, vecinos + 1)
        if np.array_equal(nueva, dist):
            break
        dist = nueva
    return dist


def probabilidad_ignicion(
    vegetacion: np.ndarray, caminos: np.ndarray, zona_valor: np.ndarray
) -> np.ndarray:
    """Probabilidad de que un incendio inicie en cada celda; suma 1.

    Casi todos los incendios son de origen humano, así que el riesgo es mayor cerca de
    caminos y parcelas y decae con la distancia. No hay ignición donde no hay combustible ni
    dentro de los poblados.
    """
    combustible = cat.tabla_vegetacion("combustible")[vegetacion]
    actividad = caminos | (zona_valor == cat.Z_CULTIVO)
    riesgo = 0.15 + np.exp(-distancia_a(actividad) / 3.0)
    riesgo[~combustible] = 0.0
    riesgo[vegetacion == cat.POBLADO] = 0.0
    if riesgo.sum() <= 0:
        raise ValueError("el mapa no tiene ninguna celda con combustible donde iniciar fuego")
    return riesgo / riesgo.sum()
