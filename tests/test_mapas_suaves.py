"""La vista «Suave» solo cambia cómo se pinta: las celdas y las cifras son las mismas."""

import numpy as np
import pytest
from matplotlib import pyplot as plt

from kanan.salidas import mapas, mapas_suaves


def test_la_vegetacion_suave_es_una_imagen_ampliada_de_las_mismas_celdas(mapa):
    imagen = mapas_suaves.vegetacion_suave(mapa)
    f = mapas_suaves.SOBREMUESTREO
    assert imagen.shape == (mapa.forma[0] * f, mapa.forma[1] * f, 3)
    assert imagen.min() >= 0 and imagen.max() <= 1
    # Se guarda para no recalcularla en cada cuadro de la animación.
    assert mapas_suaves.vegetacion_suave(mapa) is imagen


def test_el_fuego_suave_cubre_lo_quemado_y_nada_mas(mapa):
    t = np.full(mapa.forma, -1, dtype=np.int32)
    t[10:16, 10:16] = np.add.outer(np.arange(6), np.arange(6))
    antes = mapas_suaves.capa_fuego_suave(t, -1)
    assert antes[..., 3].max() == 0
    capa = mapas_suaves.capa_fuego_suave(t, 10)
    f = mapas_suaves.SOBREMUESTREO
    assert capa.shape == (mapa.forma[0] * f, mapa.forma[1] * f, 4)
    alfa = capa[..., 3]
    assert alfa[: 8 * f, : 8 * f].max() < 0.05  # lejos del fuego no hay nada
    assert alfa.max() > 0.5
    # Más pasos, más superficie cubierta.
    menos = mapas_suaves.capa_fuego_suave(t, 3)[..., 3].sum()
    assert menos < alfa.sum()


def test_la_cuadricula_sigue_siendo_el_dibujo_de_siempre():
    t = np.full((6, 6), -1, dtype=np.int32)
    t[2, 2], t[2, 3] = 0, 1
    capa = mapas._capa_fuego(t, 1)
    assert capa.shape == (6, 6, 4)  # una celda, un píxel
    assert np.array_equal(capa, mapas._capa_fuego(t, 1, False))
    assert capa[0, 0, 3] == 0 and capa[2, 2, 3] > 0
    assert mapas._interpolacion(False) == "nearest"
    assert mapas._interpolacion(True) == "bilinear"


@pytest.mark.parametrize("suave", [False, True])
def test_las_figuras_aceptan_ambas_vistas(mapa, suave):
    figuras = [
        mapas.figura_mapa(mapa, None, None, "t", suave=suave),
        mapas.figura_riesgo(mapa, suave=suave),
    ]
    prob = np.zeros(mapa.forma)
    figuras.append(mapas.figura_probabilidad(mapa, prob, prob, np.zeros((0, 4)), "t", suave=suave))
    for figura in figuras:
        assert figura is not None
        plt.close(figura)
