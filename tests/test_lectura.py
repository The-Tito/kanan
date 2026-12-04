"""Lecturas operativas: rumbos, viento, ficha de brechas y alcance del presupuesto."""

import numpy as np
import pytest

from kanan.interfaz import lectura


@pytest.mark.parametrize(("azimut", "esperado"), [
    (0, "norte"), (359, "norte"), (45, "noreste"), (90, "este"), (120, "este-sureste"),
    (180, "sur"), (202.5, "sur-suroeste"), (270, "oeste"), (-90, "oeste"), (720, "norte"),
])  # fmt: skip
def test_rumbo_en_palabras(azimut, esperado):
    assert lectura.rumbo(azimut) == esperado


def test_el_viento_se_nombra_hacia_donde_sopla_y_de_donde_viene():
    viento = lectura.describir_viento(120, 240, 2, 10)
    assert viento.hacia == "sur" and viento.desde == "norte" and viento.abertura == 120
    assert "hacia el sur" in viento.frase and "viento del norte" in viento.frase
    assert "de 120° a 240°" in viento.frase and "entre 2 y 10 m/s" in viento.frase


def test_el_sector_del_viento_puede_cruzar_el_norte():
    viento = lectura.describir_viento(300, 60, 5, 5)
    assert viento.abertura == 120 and viento.hacia == "norte" and viento.desde == "sur"
    assert "5 m/s" in viento.frase


def test_viento_en_todas_direcciones_y_en_una_sola():
    assert lectura.describir_viento(0, 360, 1, 2).abertura == 360
    assert "cualquier dirección" in lectura.describir_viento(0, 360, 1, 2).frase
    fijo = lectura.describir_viento(90, 90, 3, 3)
    assert fijo.abertura == 0 and "siempre hacia el este" in fijo.frase


def test_la_ficha_da_extremos_rumbo_y_costo_de_cada_brecha():
    # Una brecha hacia el este (ángulo 0) y otra hacia el sur (ángulo 90).
    brechas = np.array([[1000.0, 500.0, 0.0, 2000.0], [3000.0, 1000.0, 90.0, 9000.0]])
    filas = lectura.ficha_de_brechas(brechas, np.array([100.4, 250.6]), np.array([20, 50]),
                                     300.0, 5000.0, 8000.0, 8000.0)  # fmt: skip
    primera, segunda = filas
    assert primera["brecha"] == 1 and primera["rumbo"] == "este" and primera["rumbo_grados"] == 90
    assert (primera["inicio_este_km"], primera["fin_este_km"]) == (1.0, 3.0)
    assert primera["inicio_sur_km"] == primera["fin_sur_km"] == 0.5
    assert primera["costo"] == 100 and primera["celdas"] == 20
    # La longitud se acota como en el trazado: 9 km pasa a la máxima de 5 km.
    assert segunda["rumbo"] == "sur" and segunda["longitud_m"] == 5000
    assert segunda["fin_sur_km"] == 6.0
    assert "inicio_latitud" not in primera
    assert not lectura.sale_del_mapa(primera, 8000, 8000)
    assert lectura.sale_del_mapa({**segunda, "fin_sur_km": 9.0}, 8000, 8000)


def test_con_limites_la_ficha_da_coordenadas_geograficas():
    limites = (-94.0, 16.0, -93.9, 16.1)  # oeste, sur, este, norte
    brechas = np.array([[0.0, 0.0, 0.0, 1000.0]])  # desde la esquina noroeste hacia el este
    fila = lectura.ficha_de_brechas(brechas, np.zeros(1), np.zeros(1), 100, 5000, 2000, 2000,
                                    limites)[0]  # fmt: skip
    assert (fila["inicio_latitud"], fila["inicio_longitud"]) == (16.1, -94.0)
    assert fila["fin_longitud"] == pytest.approx(-93.95)
    assert fila["fin_latitud"] == pytest.approx(16.1)


def test_el_alcance_del_presupuesto_usa_el_costo_de_las_celdas_construibles():
    costo = np.array([[10.0, 30.0], [1000.0, 20.0]])
    construible = np.array([[True, True], [False, True]])
    alcance = lectura.alcance_del_presupuesto(60_000, costo, construible, 4, 300, 2500)
    assert alcance.costo_medio_m == pytest.approx(20.0)
    assert alcance.km_posibles == pytest.approx(3.0)
    assert alcance.costo_minimo == pytest.approx(24_000)
    assert alcance.km_maximos == pytest.approx(10.0)
    assert alcance.alcanza_el_minimo
    assert not lectura.alcance_del_presupuesto(20_000, costo, construible, 4, 300, 2500
                                               ).alcanza_el_minimo  # fmt: skip
