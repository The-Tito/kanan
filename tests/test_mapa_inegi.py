"""Fuente de mapa con datos de INEGI, sin red: las respuestas del servicio se simulan."""

import io
import json
import os
import urllib.error
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from kanan.aplicacion import corrida
from kanan.config import (
    LIMITES_CHIAPAS,
    Config,
    ConfigAG,
    ConfigEscenarios,
    ConfigMapa,
    ConfigValidacion,
    limites_zona,
)
from kanan.dominio import capas, mapa_inegi
from kanan.dominio import catalogos as cat
from kanan.dominio.fuentes import construir_mapa
from kanan.dominio.mapa import ErrorDeMapa


@pytest.fixture
def zona(tmp_path):
    return ConfigMapa(tipo="inegi", filas=40, columnas=40, cache=str(tmp_path / "cache"))


def _tiff(elevacion: np.ndarray) -> bytes:
    salida = io.BytesIO()
    Image.fromarray(elevacion.astype(np.uint16)).save(salida, format="TIFF")
    return salida.getvalue()


def _respuestas(zona: ConfigMapa, *, poblado: bool = True, vegetacion: bool = True):
    """Elevación que sube hacia el este; mitad oeste de coníferas y mitad este agrícola."""
    oeste, sur, este, norte = limites_zona(zona)
    medio = (oeste + este) / 2

    def caja(x0, y0, x1, y1):
        return [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]

    def poligono(nombre, anillos):
        return {
            "type": "Feature",
            "properties": {"GRDS_GRPOS": nombre},
            "geometry": {"type": "MultiPolygon", "coordinates": [anillos]},
        }

    poligonos = [
        poligono("BOSQUE DE CONIFERAS", caja(oeste - 0.01, sur - 0.01, medio, norte + 0.01)),
        poligono("AGRICULTURA DE TEMPORAL", caja(medio, sur - 0.01, este + 0.01, norte + 0.01)),
    ]
    if poblado:
        ancho = (este - oeste) / 8
        poligonos.append(
            poligono(
                "ASENTAMIENTOS HUMANOS",
                caja(medio + ancho, sur + ancho, medio + 3 * ancho, sur + 3 * ancho),
            )
        )
    columnas = np.linspace(600, 1400, 160)
    elevacion = np.tile(columnas, (160, 1))
    return _tiff(elevacion), json.dumps({"features": poligonos if vegetacion else []}).encode()


def _coleccion(objetos: list[dict]) -> bytes:
    return json.dumps({"features": objetos}).encode()


def _linea(puntos, **propiedades) -> dict:
    return {
        "type": "Feature",
        "properties": propiedades,
        "geometry": {"type": "MultiLineString", "coordinates": [puntos]},
    }


def _otras_capas(zona: ConfigMapa) -> dict[str, bytes]:
    """Un camino horizontal, un río perenne vertical, uno intermitente y una localidad."""
    oeste, sur, este, norte = limites_zona(zona)
    ancho, alto = este - oeste, norte - sur
    lejos = oeste + 0.1 * ancho
    caja = [[
        [oeste + 0.1 * ancho, sur + 0.1 * alto], [oeste + 0.3 * ancho, sur + 0.1 * alto],
        [oeste + 0.3 * ancho, sur + 0.3 * alto], [oeste + 0.1 * ancho, sur + 0.3 * alto],
        [oeste + 0.1 * ancho, sur + 0.1 * alto],
    ]]  # fmt: skip
    return {
        "red_vial": _coleccion(
            [_linea([[oeste, sur + 0.6 * alto], [este, sur + 0.6 * alto]], TIPO_VIAL="Carretera")]
        ),
        "caminos": _coleccion([]),
        "corriente": _coleccion([
            _linea([[oeste + 0.5 * ancho, sur], [oeste + 0.5 * ancho, norte]], TIPO="PERENNE"),
            _linea([[lejos, sur], [lejos, norte]], TIPO="INTERMITENTE"),
        ]),  # fmt: skip
        "Localidades": _coleccion(
            [{"type": "Feature", "properties": {},
              "geometry": {"type": "MultiPolygon", "coordinates": [caja]}}]
        ),  # fmt: skip
    }


def _servidor(tiff: bytes, texto: bytes, otras: dict[str, bytes] | None = None):
    """Responde como INEGI según la capa pedida; las no indicadas vienen vacías."""
    otras = otras or {}

    def responder(url: str) -> bytes:
        if "wcs" in url:
            return tiff
        if "union_d_polygon" in url:
            return texto
        for nombre, cuerpo in otras.items():
            if f"Sitio_Inegi:{nombre}" in url:
                return cuerpo
        return _coleccion([])

    return responder


@pytest.fixture
def red(monkeypatch, zona):
    """Sustituye la consulta a INEGI y cuenta cuántas veces se usó."""
    tiff, texto = _respuestas(zona)
    llamadas = []

    servidor = _servidor(tiff, texto, _otras_capas(zona))

    def falsa(url: str) -> bytes:
        llamadas.append(url)
        return servidor(url)

    monkeypatch.setattr(mapa_inegi, "_pedir", falsa)
    return llamadas


def test_construye_el_mapa_con_elevacion_y_clases(zona, red):
    mapa = construir_mapa(zona)
    assert mapa.origen == "inegi" and mapa.forma == (40, 40)
    assert mapa.elevacion[:, 0].mean() < mapa.elevacion[:, -1].mean()  # sube hacia el este
    assert 600 <= mapa.elevacion.min() and mapa.elevacion.max() <= 1400
    assert (mapa.vegetacion[:25, :10] == cat.PINO_ENCINO).all()  # arriba de la localidad
    assert (mapa.vegetacion[:, 30:] == cat.AGRICULTURA).sum() > 0
    assert (mapa.vegetacion == cat.POBLADO).sum() > 0
    assert len(mapa.poblados) == 2  # el de la vegetación y la localidad
    assert (mapa.zona_valor[mapa.vegetacion == cat.POBLADO] == cat.Z_POBLADO).all()
    assert mapa.prob_ignicion.sum() == pytest.approx(1.0)
    assert mapa.prob_ignicion[mapa.vegetacion == cat.POBLADO].sum() == 0


def test_caminos_rios_y_localidades_entran_al_mapa(zona, red):
    mapa = construir_mapa(zona)
    # el camino cruza la zona, salvo donde pasa el río (ahí hay un puente)
    fila = int(np.nonzero(mapa.caminos.sum(axis=1) > 20)[0][0])
    assert mapa.caminos[fila].sum() >= 38
    assert not mapa.caminos[mapa.vegetacion == cat.AGUA].any()
    # solo el río perenne es agua: una columna entera; el intermitente no se pinta
    agua = mapa.vegetacion == cat.AGUA
    assert agua.sum(axis=0).max() == 40 and (agua.sum(axis=0) > 0).sum() <= 2
    assert (mapa.zona_valor[agua] == cat.SIN_ZONA).all()
    # la localidad (esquina suroeste) es poblado aunque la vegetación sea de coníferas
    assert (mapa.vegetacion[-12:-4, 4:12] == cat.POBLADO).all()
    assert len(mapa.poblados) == 2
    assert mapa.prob_ignicion.sum() == pytest.approx(1.0)
    assert mapa.prob_ignicion[agua | (mapa.vegetacion == cat.POBLADO)].sum() == 0


def _punto(x: float, y: float, **propiedades) -> dict:
    return {
        "type": "Feature",
        "properties": propiedades,
        "geometry": {"type": "Point", "coordinates": [x, y]},
    }


def test_la_infraestructura_sale_de_servicios_gasolineras_y_energia(monkeypatch, zona):
    """Cuentan los servicios elegidos fuera de los poblados; los templos y el agua no."""
    oeste, sur, este, norte = limites_zona(zona)
    ancho, alto = este - oeste, norte - sur

    def en(columna: float, fila: float) -> tuple[float, float]:
        """Centro de la celda (fila, columna) de la cuadrícula de 40 × 40."""
        return oeste + (columna + 0.5) / 40 * ancho, norte - (fila + 0.5) / 40 * alto

    x0, y0 = en(4.8, 4.8)
    x1, y1 = en(5.2, 5.2)  # un área chica dentro de la celda (5, 5)
    area = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]
    otras = _otras_capas(zona) | {
        "mg_Servicio_punto": _coleccion([
            _punto(*en(3, 3), GEOGRAFICO="Escuela"),
            _punto(*en(3, 15), GEOGRAFICO="Centro de Asistencia Médica"),
            _punto(*en(15, 3), GEOGRAFICO="Templo"),
            _punto(*en(6, 32), GEOGRAFICO="Escuela"),  # dentro de la localidad
            _punto(*en(20, 10), GEOGRAFICO="Pozo"),  # sobre el río perenne
        ]),  # fmt: skip
        "mg_Servicio_area": _coleccion([
            {"type": "Feature", "properties": {"GEOGRAFICO": "Instalación Gubernamental"},
             "geometry": {"type": "MultiPolygon", "coordinates": [area]}},
        ]),  # fmt: skip
        "Estaciones_de_servicio": _coleccion([_punto(*en(35, 3), CLASE="Gasolinera")]),
        "denue_EnergiaElectrica": _coleccion([_punto(*en(35, 15))]),
    }
    tiff, texto = _respuestas(zona)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto, otras))
    mapa = construir_mapa(zona)

    infraestructura = mapa.zona_valor == cat.Z_INFRAESTRUCTURA
    esperadas = {(3, 3), (15, 3), (5, 5), (3, 35), (15, 35)}  # (fila, columna)
    assert set(zip(*np.nonzero(infraestructura), strict=True)) == esperadas
    assert mapa.zona_valor[32, 6] == cat.Z_POBLADO  # el poblado pesa más
    assert mapa.zona_valor[10, 20] == cat.SIN_ZONA  # el agua no tiene valor
    assert mapa.vegetacion[3, 35] == cat.AGRICULTURA  # la vegetación no cambia
    pesos = cat.pesos_zonas()
    assert pesos[mapa.zona_valor[3, 35]] > pesos[cat.Z_CULTIVO]


def test_la_zona_de_la_sepultura_cae_en_su_zona_nucleo(monkeypatch, tmp_path):
    longitud, latitud = mapa_inegi.ZONAS_CHIAPAS["La Sepultura (zona núcleo Tres Picos)"]
    config = ConfigMapa(tipo="inegi", longitud=longitud, latitud=latitud, cache=str(tmp_path))
    tiff, texto = _respuestas(config, poblado=False)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto))
    mapa = construir_mapa(config)
    fraccion = (mapa.zona_valor == cat.Z_NUCLEO).mean()
    assert 0.25 < fraccion < 0.5
    assert capas.aviso_poco_valor(mapa.zona_valor) is None  # el núcleo es valor suficiente


def test_el_agua_no_es_zona_nucleo(monkeypatch, tmp_path):
    longitud, latitud = mapa_inegi.ZONAS_CHIAPAS["La Sepultura (zona núcleo Tres Picos)"]
    config = ConfigMapa(tipo="inegi", longitud=longitud, latitud=latitud, cache=str(tmp_path))
    tiff, texto = _respuestas(config, poblado=False)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto, _otras_capas(config)))
    mapa = construir_mapa(config)
    agua = mapa.vegetacion == cat.AGUA
    assert agua.any() and (mapa.zona_valor[agua] == cat.SIN_ZONA).all()
    poblado = mapa.vegetacion == cat.POBLADO
    assert poblado.any() and (mapa.zona_valor[poblado] == cat.Z_POBLADO).all()  # pesa más


def test_los_poligonos_de_zonas_nucleo_son_los_de_chiapas():
    zonas = mapa_inegi.zonas_nucleo()
    reservas = {z["properties"]["reserva"] for z in zonas}
    assert {"La Sepultura", "El Triunfo", "La Encrucijada", "Selva El Ocote"} <= reservas
    oeste, sur, este, norte = LIMITES_CHIAPAS
    for zona in zonas:
        puntos = np.concatenate([
            np.array(anillo).reshape(-1, 2)
            for parte in (zona["geometry"]["coordinates"]
                          if zona["geometry"]["type"] == "MultiPolygon"
                          else [zona["geometry"]["coordinates"]])
            for anillo in parte
        ])  # fmt: skip
        assert oeste - 0.1 <= puntos[:, 0].min() and puntos[:, 0].max() <= este + 0.1
        assert sur - 0.1 <= puntos[:, 1].min() and puntos[:, 1].max() <= norte + 0.1


def test_aviso_si_casi_no_hay_valor():
    vacio = np.zeros((40, 40), dtype=np.int8)
    aviso = capas.aviso_poco_valor(vacio)
    assert aviso and "valor afectado" in aviso
    con_valor = vacio.copy()
    con_valor[:, :10] = cat.Z_CULTIVO
    assert capas.aviso_poco_valor(con_valor) is None
    sintetico = construir_mapa(ConfigMapa())
    assert capas.aviso_poco_valor(sintetico.zona_valor) is None
    sin_valor = replace(sintetico, zona_valor=np.zeros(sintetico.forma, dtype=np.int8))
    assert aviso in corrida.notas(sin_valor)


def test_una_capa_fallida_se_explica(monkeypatch, zona):
    tiff, texto = _respuestas(zona)
    base = _servidor(tiff, texto)

    def servidor(url: str) -> bytes:
        return b"<error/>" if "Localidades" in url else base(url)

    monkeypatch.setattr(mapa_inegi, "_pedir", servidor)
    with pytest.raises(ErrorDeMapa, match="localidades"):
        construir_mapa(zona)


def test_la_segunda_vez_usa_la_cache(zona, red):
    primero = construir_mapa(zona)
    # elevación, vegetación, localidades, dos de caminos, corrientes y cuatro de infraestructura
    assert len(red) == 10
    segundo = construir_mapa(zona)
    assert len(red) == 10
    assert np.array_equal(primero.vegetacion, segundo.vegetacion)
    assert np.array_equal(primero.elevacion, segundo.elevacion)


def test_una_respuesta_que_no_es_imagen_se_explica_y_no_se_guarda(monkeypatch, zona):
    monkeypatch.setattr(mapa_inegi, "_pedir", lambda url: b"<ServiceExceptionReport>x</Service>")
    with pytest.raises(ErrorDeMapa, match="elevación"):
        construir_mapa(zona)
    assert not list((mapa_inegi.directorio_cache(zona)).glob("*"))


def test_una_columna_de_elevacion_sin_dato_se_rellena(monkeypatch, zona):
    """El borde de un mosaico del CEM puede venir vacío (32767): se rellena con las vecinas."""
    elevacion = np.tile(np.linspace(600, 1400, 160), (160, 1))
    elevacion[:, -1] = 32767
    tiff, texto = _respuestas(zona)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(_tiff(elevacion), texto))
    mapa = construir_mapa(zona)
    assert 600 <= mapa.elevacion.min() and mapa.elevacion.max() <= 1400
    assert abs(mapa.elevacion[:, -1].mean() - mapa.elevacion[:, -2].mean()) < 20


def test_elevacion_con_muchas_celdas_sin_dato_falla(monkeypatch, zona):
    sin_dato = np.full((160, 160), 800.0)
    sin_dato[:, :40] = 32767  # una cuarta parte de la zona
    monkeypatch.setattr(mapa_inegi, "_pedir", lambda url: _tiff(sin_dato))
    with pytest.raises(ErrorDeMapa, match="sin dato"):
        construir_mapa(zona)


def test_zona_sin_poligonos_dice_que_no_hay_datos(monkeypatch, zona):
    tiff, texto = _respuestas(zona, vegetacion=False)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto))
    with pytest.raises(ErrorDeMapa, match="no tiene datos"):
        construir_mapa(zona)


def test_un_fallo_de_red_se_explica(monkeypatch, zona):
    def sin_red(*args, **kwargs):
        raise urllib.error.URLError("sin ruta")

    monkeypatch.setattr(mapa_inegi.urllib.request, "urlopen", sin_red)
    monkeypatch.setattr(mapa_inegi.time, "sleep", lambda s: None)
    with pytest.raises(ErrorDeMapa, match="INEGI"):
        construir_mapa(zona)


@pytest.mark.parametrize(
    ("nombre", "vegetacion", "densidad"),
    [
        ("AGRICULTURA DE RIEGO", cat.AGRICULTURA, cat.RALA),
        ("AGRICULTURA DE TEMPORAL", cat.AGRICULTURA, cat.RALA),
        ("ASENTAMIENTOS HUMANOS", cat.POBLADO, cat.RALA),
        ("ZONA URBANA", cat.POBLADO, cat.RALA),
        ("CUERPO DE AGUA", cat.AGUA, cat.NORMAL),
        ("PASTIZAL CULTIVADO", cat.PASTIZAL, cat.RALA),
        ("VEGETACION INDUCIDA", cat.PASTIZAL, cat.RALA),
        ("BOSQUE DE CONIFERAS", cat.PINO_ENCINO, cat.DENSA),
        ("BOSQUE DE CONIFERAS/SECUNDARIO", cat.PINO_ENCINO, cat.NORMAL),
        ("BOSQUE DE ENCINO", cat.PINO_ENCINO, cat.DENSA),
        ("BOSQUE MESOFILO DE MONTANA/SECUNDARIO", cat.MESOFILO, cat.NORMAL),
        ("SELVA PERENNIFOLIA", cat.MESOFILO, cat.DENSA),
        ("SELVA PERENNIFOLIA/SECUNDARIO", cat.MESOFILO, cat.NORMAL),
        ("SELVA CADUCIFOLIA/SECUNDARIO", cat.SELVA_BAJA, cat.NORMAL),
    ],
)
def test_clases_de_inegi_en_el_catalogo(nombre, vegetacion, densidad):
    assert mapa_inegi.clasificar(nombre) == (vegetacion, densidad, True)


def test_clase_desconocida_se_trata_como_pastizal_y_se_avisa(monkeypatch, zona):
    assert mapa_inegi.clasificar("ALGO NUEVO") == (cat.PASTIZAL, cat.NORMAL, False)
    tiff, texto = _respuestas(zona)
    texto = texto.replace(b"BOSQUE DE CONIFERAS", b"ALGO NUEVO")
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto))
    with pytest.warns(UserWarning, match="ALGO NUEVO"):
        mapa = construir_mapa(zona)
    assert (mapa.vegetacion[:, :10] == cat.PASTIZAL).all()


def test_la_zona_debe_estar_en_chiapas_y_la_celda_ser_de_al_menos_30_m():
    base = ConfigMapa(tipo="inegi")
    Config(mapa=base).validar()
    with pytest.raises(ValueError, match="Chiapas"):
        Config(mapa=replace(base, longitud=-99.1, latitud=19.4)).validar()
    with pytest.raises(ValueError, match="Chiapas"):
        Config(mapa=replace(base, longitud=-90.38)).validar()  # el borde cae fuera
    with pytest.raises(ValueError, match="30 m"):
        Config(mapa=replace(base, tam_celda_m=10.0)).validar()


def test_las_zonas_de_ejemplo_son_validas():
    for longitud, latitud in mapa_inegi.ZONAS_CHIAPAS.values():
        config = ConfigMapa(tipo="inegi", longitud=longitud, latitud=latitud)
        Config(mapa=config).validar()


def test_una_corrida_funciona_aunque_la_zona_no_tenga_poblados(monkeypatch, zona):
    tiff, texto = _respuestas(zona, poblado=False)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto))
    config = Config(
        mapa=zona,
        ag=ConfigAG(poblacion=8, generaciones=2),
        escenarios=ConfigEscenarios(n_entrenamiento=6, n_prueba=6),
        validacion=ConfigValidacion(n_planes_azar=3, busqueda_aleatoria=False),
    )
    resultado = corrida.ejecutar(config, avisar=lambda mensaje: None)
    assert resultado.sistema.mapa.poblados == ()
    nombres = {r.nombre for r in resultado.comparacion}
    assert corrida.POBLADOS not in nombres and corrida.SIN_BRECHAS in nombres


@pytest.mark.skipif(not os.environ.get("KANAN_PRUEBAS_RED"), reason="consulta INEGI de verdad")
def test_en_linea_una_zona_real_de_chiapas(tmp_path):
    config = ConfigMapa(tipo="inegi", cache=str(tmp_path))
    mapa = construir_mapa(config)
    assert mapa.forma == (80, 80)
    assert 600 < mapa.elevacion.mean() < 1800
    assert (mapa.vegetacion == cat.PINO_ENCINO).any()


def test_https_usa_los_certificados_de_certifi():
    import ssl

    import certifi

    contexto = mapa_inegi._contexto_tls()
    assert contexto.verify_mode == ssl.CERT_REQUIRED
    raices = ssl.create_default_context(cafile=certifi.where()).get_ca_certs()
    assert len(contexto.get_ca_certs()) == len(raices) > 0


def test_un_certificado_invalido_no_se_reintenta_y_se_explica(monkeypatch):
    import ssl
    import urllib.error
    import urllib.request

    llamadas = []

    def falla(*args, **kwargs):
        llamadas.append(kwargs.get("context"))
        raise urllib.error.URLError(ssl.SSLCertVerificationError("self-signed certificate"))

    monkeypatch.setattr(urllib.request, "urlopen", falla)
    with pytest.raises(mapa_inegi.ErrorDeMapa, match="certificado"):
        mapa_inegi._pedir("https://gaia.inegi.org.mx/geoserver/wcs?x=1")
    assert len(llamadas) == 1 and llamadas[0] is not None
