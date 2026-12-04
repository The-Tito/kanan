"""La configuración de la app a partir del estado de la sesión, sin Streamlit."""

from kanan.config import Config
from kanan.dominio.mapa_inegi import ZONAS_CHIAPAS
from kanan.interfaz import estado


def test_sin_nada_elegido_es_la_configuracion_por_omision():
    base = Config()
    config = estado.config_desde_estado({})
    assert config.mapa == base.mapa
    assert config.brechas == base.brechas
    assert config.fuego == base.fuego
    # El tamaño de la corrida (rápida por omisión) fija solo los escenarios y el algoritmo.
    rapida = estado.PREAJUSTES[next(iter(estado.PREAJUSTES))]
    assert config.escenarios.n_prueba == rapida["prueba"]
    assert config.escenarios.viento_vel_max == base.escenarios.viento_vel_max
    assert config.ag.poblacion == rapida["poblacion"]
    config.validar()


def test_iniciar_pone_solo_lo_que_falta():
    sesion = {"presupuesto": 300_000}
    estado.iniciar(sesion)
    assert sesion["presupuesto"] == 300_000
    assert sesion["k"] == Config().brechas.k
    assert sesion["estilo_mapa"] == "Cuadrícula"
    assert sesion["explorar_vista"] == "Frente de Pareto"
    assert "poblacion-0" in sesion and "busqueda-0" in sesion


def test_lo_elegido_llega_a_la_configuracion():
    sesion = {}
    estado.iniciar(sesion)
    sesion.update(presupuesto=300_000, k=9, longitud=(200, 1500), viento_vel=(2.0, 8.0),
                  dir_min=45, dir_max=135, duracion=60, semilla=7, semilla_mapa=3)
    sesion["poblacion-0"] = 20
    sesion["generaciones-0"] = 6
    config = estado.config_desde_estado(sesion)
    assert config.brechas.presupuesto == 300_000
    assert config.brechas.k == 9
    assert (config.brechas.longitud_min_m, config.brechas.longitud_max_m) == (200, 1500)
    assert (config.escenarios.viento_vel_min, config.escenarios.viento_vel_max) == (2.0, 8.0)
    assert (config.escenarios.viento_dir_min, config.escenarios.viento_dir_max) == (45, 135)
    assert config.fuego.duracion_max == 60
    assert config.ag.semilla == 7 and config.ag.poblacion == 20 and config.ag.generaciones == 6
    assert config.mapa.tipo == "sintetico" and config.mapa.semilla == 3


def test_el_preajuste_cambia_el_tamano_de_la_corrida():
    rapida, completa = list(estado.PREAJUSTES)
    a = estado.config_desde_estado({"preajuste": rapida})
    b = estado.config_desde_estado({"preajuste": completa})
    assert a.ag.poblacion < b.ag.poblacion
    assert a.escenarios.n_prueba < b.escenarios.n_prueba
    assert a.validacion.busqueda_aleatoria is False and b.validacion.busqueda_aleatoria is True
    # Los campos del tamaño elegido tienen su propio valor, por eso su clave lleva el índice.
    assert estado.indice_preajuste({"preajuste": completa}) == 1
    assert estado.indice_preajuste({"preajuste": "desconocido"}) == 0


def test_con_inegi_la_zona_fija_el_centro():
    zona = "Costa (Tonalá)"
    lon, lat = ZONAS_CHIAPAS[zona]
    config = estado.config_desde_estado({"fuente_mapa": "INEGI (Chiapas)", "zona": zona})
    assert config.mapa.tipo == "inegi"
    assert (config.mapa.longitud, config.mapa.latitud) == (lon, lat)
    otra = estado.config_desde_estado({
        "fuente_mapa": "INEGI (Chiapas)", "zona": estado.OTRA_ZONA,
        f"longitud-{estado.OTRA_ZONA}": -92.5, f"latitud-{estado.OTRA_ZONA}": 16.2,
    })  # fmt: skip
    assert (otra.mapa.longitud, otra.mapa.latitud) == (-92.5, 16.2)


def test_claves_conservables_son_las_de_los_controles():
    sesion = {"presupuesto": 1, "poblacion-0": 1, "longitud-Costa": 1, "paso": "zona",
              "resultado": None, "plan": 3, "historial": []}  # fmt: skip
    assert sorted(estado.claves_conservables(sesion)) == ["longitud-Costa", "poblacion-0",
                                                          "presupuesto"]


def test_cambios_pendientes_nombra_lo_que_cambio():
    base = estado.config_desde_estado({})
    assert estado.cambios_pendientes(base, base) == []
    antes = estado.config_desde_estado({"presupuesto": 200_000})
    despues = estado.config_desde_estado({"presupuesto": 300_000})
    frases = estado.cambios_pendientes(antes, despues)
    assert frases == ["el presupuesto de $200,000 a $300,000"]
    otro_mapa = estado.config_desde_estado({"semilla_mapa": 5})
    assert estado.cambios_pendientes(base, otro_mapa) == ["la zona o el mapa"]
    viento = estado.config_desde_estado({"viento_vel": (1.0, 3.0)})
    assert estado.cambios_pendientes(base, viento) == ["el viento o el fuego"]
    ag = estado.config_desde_estado({"semilla": 99})
    assert estado.cambios_pendientes(base, ag) == ["los ajustes del algoritmo"]
    brechas = estado.config_desde_estado({"k": 3})
    assert estado.cambios_pendientes(base, brechas) == ["las brechas"]
