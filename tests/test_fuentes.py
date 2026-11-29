import numpy as np
import pytest

from kanan.config import TIPOS_DE_MAPA, Config, ConfigMapa
from kanan.dominio import catalogos as cat
from kanan.dominio.capas import distancia_a, probabilidad_ignicion
from kanan.dominio.fuentes import FUENTES, construir_mapa


def test_las_fuentes_registradas_son_las_de_la_configuracion():
    assert set(FUENTES) == set(TIPOS_DE_MAPA)


def test_construir_mapa_sintetico_marca_su_origen(mapa):
    construido = construir_mapa(ConfigMapa())
    assert construido.origen == "sintetico"
    assert np.array_equal(construido.vegetacion, mapa.vegetacion)


def test_tipo_desconocido_se_explica():
    with pytest.raises(ValueError, match="sintetico"):
        construir_mapa(ConfigMapa(tipo="marciano"))
    with pytest.raises(ValueError, match="no soportado"):
        Config(mapa=ConfigMapa(tipo="marciano")).validar()


def test_distancia_a_la_celda_marcada_mas_cercana():
    marcada = np.zeros((5, 5), dtype=bool)
    marcada[0, 0] = True
    d = distancia_a(marcada)
    assert d[0, 0] == 0 and d[1, 1] == 1 and d[4, 4] == 4


def test_ignicion_suma_uno_y_respeta_combustible():
    vegetacion = np.full((12, 12), cat.PINO_ENCINO, dtype=np.int8)
    vegetacion[0, :] = cat.AGUA
    vegetacion[5, 5] = cat.POBLADO
    caminos = np.zeros(vegetacion.shape, dtype=bool)
    caminos[:, 10] = True
    zona = np.zeros(vegetacion.shape, dtype=np.int8)
    prob = probabilidad_ignicion(vegetacion, caminos, zona)
    assert prob.sum() == pytest.approx(1.0)
    assert prob[0].sum() == 0 and prob[5, 5] == 0
    assert prob[3, 10] > prob[3, 1]  # más riesgo junto al camino


def test_ignicion_sin_combustible_falla_con_mensaje():
    vegetacion = np.full((6, 6), cat.AGUA, dtype=np.int8)
    sin_caminos = np.zeros(vegetacion.shape, dtype=bool)
    with pytest.raises(ValueError, match="combustible"):
        probabilidad_ignicion(vegetacion, sin_caminos, np.zeros_like(vegetacion))
