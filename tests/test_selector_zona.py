"""Selector de zona: la lógica de Python; el mapa en sí lo dibuja el navegador."""

import math

import pytest

from kanan.config import LIMITES_CHIAPAS, ConfigMapa, limites_zona
from kanan.interfaz import selector_zona as selector

MAPA = ConfigMapa(tipo="inegi")


def _dentro_de_chiapas(longitud: float, latitud: float) -> bool:
    oeste, sur, este, norte = limites_zona(
        ConfigMapa(tipo="inegi", longitud=longitud, latitud=latitud)
    )
    c_oeste, c_sur, c_este, c_norte = LIMITES_CHIAPAS
    return c_oeste <= oeste and c_sur <= sur and este <= c_este and norte <= c_norte


def test_un_centro_valido_no_se_mueve():
    assert selector.ajustar_al_estado(-93.0, 16.5, MAPA) == (-93.0, 16.5)


@pytest.mark.parametrize(
    ("longitud", "latitud"),
    [(-99.0, 16.0), (-80.0, 16.0), (-92.0, 10.0), (-92.0, 25.0), (-94.14, 14.53), (-90.37, 17.98)],
)
def test_un_centro_fuera_o_en_el_borde_se_acerca_hasta_que_la_zona_cabe(longitud, latitud):
    nueva_longitud, nueva_latitud = selector.ajustar_al_estado(longitud, latitud, MAPA)
    assert _dentro_de_chiapas(nueva_longitud, nueva_latitud)


def test_la_eleccion_del_mapa_se_valida():
    ok = {"lon": -92.64, "lat": 16.75, "zona": "Altos", "n": 1}
    assert selector.leer_eleccion(ok, MAPA) == (-92.64, 16.75, "Altos")
    assert selector.leer_eleccion({**ok, "zona": None}, MAPA) == (-92.64, 16.75, None)
    assert selector.leer_eleccion(None, MAPA) is None
    assert selector.leer_eleccion({"lon": -92.0}, MAPA) is None
    assert selector.leer_eleccion({"lon": "x", "lat": 16.0}, MAPA) is None
    assert selector.leer_eleccion({"lon": math.nan, "lat": 16.0}, MAPA) is None
    assert selector.leer_eleccion({"lon": -99.0, "lat": 16.0}, MAPA)[0] > -94.14


def test_los_archivos_del_componente_estan_en_el_paquete():
    carpeta = selector.Path(selector.__file__).parent / "mapa_web"
    for nombre in ("index.html", "leaflet/leaflet.js", "leaflet/leaflet.css", "leaflet/LICENSE"):
        assert (carpeta / nombre).is_file(), nombre
