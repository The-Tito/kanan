"""Pruebas de la aplicación interactiva, sin navegador.

La app guía la corrida en pasos (Zona, Parámetros, Planes y Análisis; internamente zona,
configurar, resultado y explorar) y deja las corridas anteriores en una lista. Estas pruebas
recorren ese flujo con ``AppTest`` y una corrida diminuta.
"""

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

import kanan.interfaz  # noqa: E402
from kanan.config import Config  # noqa: E402
from kanan.optimizacion.seleccion import EQUILIBRADO, MENOR_AREA, MENOR_COSTO  # noqa: E402

APP = str(Path(kanan.interfaz.__file__).parent / "app.py")


def nueva_app() -> AppTest:
    app = AppTest.from_file(APP, default_timeout=120).run()
    assert not app.exception
    return app


def ir(app: AppTest, paso: str) -> AppTest:
    """Hace clic en el botón del paso en la cabecera (su clave lleva el estado del paso)."""
    boton = next(b for b in app.button if b.key.startswith("nav-") and b.key.endswith(f"-{paso}"))
    assert not boton.disabled, paso
    app = boton.click().run()
    assert not app.exception, paso
    return app


def corrida_diminuta(app: AppTest) -> AppTest:
    """Pasa por Configurar con valores mínimos y ejecuta; termina en el resultado."""
    app = app.button(key="continuar-configurar").click().run()
    assert not app.exception
    app.number_input(key="poblacion-0").set_value(12)
    app.number_input(key="generaciones-0").set_value(4)
    app.number_input(key="entrenamiento-0").set_value(12)
    app.number_input(key="prueba-0").set_value(15)
    app = app.button(key="ejecutar").click().run()
    assert not app.exception
    return app


def avisos_de_cambios(app: AppTest) -> list[str]:
    return [w.value for w in app.warning if "Cambios sin ejecutar" in w.value]


@pytest.fixture
def con_resultado() -> AppTest:
    return corrida_diminuta(nueva_app())


def test_empieza_en_la_zona_y_los_pasos_con_resultado_estan_cerrados():
    app = nueva_app()
    assert app.session_state["paso"] == "zona"
    assert app.session_state["estilo_mapa"] == "Cuadrícula"
    claves = {b.key: b for b in app.button}
    assert claves["nav-activo-zona"].disabled is False
    assert claves["nav-pendiente-configurar"].disabled is False
    assert claves["nav-pendiente-resultado"].disabled
    assert claves["nav-pendiente-explorar"].disabled
    assert claves["nav-corridas"].disabled
    assert not any(b.key == "nav-hecho-zona" for b in app.button)


def test_la_zona_se_dibuja_con_las_dos_vistas_del_mapa():
    app = nueva_app()
    assert app.session_state["estilo_mapa"] == "Cuadrícula"
    app.radio(key="estilo_mapa").set_value("Suave").run()
    assert not app.exception
    assert any("ilustrativa" in c.value for c in app.caption)
    app.radio(key="estilo_mapa").set_value("Cuadrícula").run()
    assert not app.exception
    assert not any("ilustrativa" in c.value for c in app.caption)


def test_la_configuracion_se_conserva_al_cambiar_de_paso():
    app = nueva_app().button(key="continuar-configurar").click().run()
    assert app.session_state["paso"] == "configurar"
    app.number_input(key="presupuesto").set_value(300_000).run()
    app.slider(key="k").set_value(9).run()
    app = ir(app, "zona")
    app = ir(app, "configurar")
    assert app.number_input(key="presupuesto").value == 300_000
    assert app.slider(key="k").value == 9


def test_el_flujo_completo_termina_en_los_planes(con_resultado):
    app = con_resultado
    assert app.session_state["paso"] == "resultado"
    assert app.session_state["corrida_actual"] == 1
    assert not app.session_state["ejecutando"]
    assert "ha" in app.metric[0].value
    assert not avisos_de_cambios(app)
    assert any("Corrida 1 · al día" in m.value for m in app.markdown)

    # La cabecera marca como hechos los dos primeros pasos y abre todos.
    claves = {b.key: b for b in app.button}
    assert "nav-hecho-zona" in claves and "nav-hecho-configurar" in claves
    assert "nav-activo-resultado" in claves and "nav-pendiente-explorar" in claves
    assert not claves["nav-pendiente-explorar"].disabled
    assert claves["nav-corridas"].label == "Corridas · 1"

    # Se abre en el plan de más protección; las tarjetas eligen otro sin salir de «Planes».
    resultado = app.session_state["resultado"]
    assert app.session_state["plan_elegido"] == resultado.elegidos[MENOR_AREA]
    assert app.button(key=f"elegir-{MENOR_AREA}").disabled
    for clave in (EQUILIBRADO, MENOR_COSTO, MENOR_AREA):
        app.button(key=f"elegir-{clave}").click().run()
        assert not app.exception, clave
        assert app.session_state["paso"] == "resultado"
        assert app.session_state["plan_elegido"] == resultado.elegidos[clave]
        assert app.button(key=f"elegir-{clave}").disabled


def test_la_ficha_da_una_fila_por_brecha_con_rumbo_y_costo(con_resultado):
    app = con_resultado
    k = app.session_state["resultado"].sistema.config.brechas.k
    ficha = app.dataframe[0].value
    assert len(ficha) == k
    assert {"Brecha", "Inicio · este (km)", "Fin · sur (km)", "Rumbo", "Costo ($)"} <= set(ficha)
    assert "Inicio · lat" not in ficha  # sin INEGI no hay coordenadas geográficas
    assert any("Descargar ficha" in b.label for b in app.get("download_button"))


def test_el_analisis_dibuja_cada_vista_y_lleva_un_plan_a_planes(con_resultado):
    app = ir(con_resultado, "explorar")
    assert app.session_state["paso"] == "explorar"
    for vista in app.radio(key="explorar_vista").options:
        app.radio(key="explorar_vista").set_value(vista).run()
        assert not app.exception, vista
    app.radio(key="explorar_vista").set_value("Frente de Pareto").run()

    # El campo elige cualquier plan del frente sin cambiar de vista.
    app.number_input(key="plan").set_value(0).run()
    assert not app.exception
    assert app.session_state["plan_elegido"] == 0
    assert app.radio(key="explorar_vista").value == "Frente de Pareto"

    # «Ver en Planes» abre ese plan con su ficha, y al volver sigue elegido.
    app = app.button(key="ver-en-planes").click().run()
    assert not app.exception
    assert app.session_state["paso"] == "resultado"
    assert app.session_state["plan_elegido"] == 0
    app = ir(app, "explorar")
    assert app.number_input(key="plan").value == 0

    # La vista Suave se aplica a todos los mapas de la página, incluida la animación.
    app = ir(app, "resultado")
    app.radio(key="estilo_mapa").set_value("Suave").run()
    assert not app.exception
    assert app.session_state["estilo_mapa"] == "Suave"


def _espiar_cuadros(monkeypatch, clave_posicion: str) -> list[int]:
    """Registra el paso de la barra cada vez que la reproducción espera entre cuadros.

    La espera real se salta para que la prueba sea rápida. Cada llamada ocurre después de
    mostrar un cuadro, así que la lista es la secuencia de pasos que se mostraron.
    """
    import time

    import streamlit as st

    vistos: list[int] = []

    def esperar(segundos: float) -> None:
        # AppTest también espera con time.sleep desde su propio hilo: solo cuenta el del guion.
        if clave_posicion in st.session_state:
            vistos.append(int(st.session_state[clave_posicion]))

    monkeypatch.setattr(time, "sleep", esperar)
    return vistos


def test_reproducir_muestra_cada_cuadro_una_vez_y_en_orden(con_resultado, monkeypatch):
    app = con_resultado
    clave_barra = next(s.key for s in app.slider if s.key.startswith("paso-"))
    ultimo = app.slider(key=clave_barra).max
    vistos = _espiar_cuadros(monkeypatch, clave_barra.replace("paso-", "posicion-"))

    # Con la barra al final, Reproducir empieza de nuevo y recorre todos los pasos hasta el final.
    next(b for b in app.button if b.key.startswith("reproducir-")).click().run()
    assert not app.exception
    assert vistos[0] == 0 and vistos == sorted(set(vistos)), vistos  # sin repetir ni retroceder
    assert app.session_state["reproduciendo"] is False
    assert app.slider(key=clave_barra).value == ultimo  # vuelve la barra, en el último paso
    assert any(b.key.startswith("reproducir-") for b in app.button)
    assert not any(b.key.startswith("pausar-") for b in app.button)


def test_cada_velocidad_avanza_mas_pasos_por_cuadro(con_resultado, monkeypatch):
    app = con_resultado
    clave_barra = next(s.key for s in app.slider if s.key.startswith("paso-"))
    vistos = _espiar_cuadros(monkeypatch, clave_barra.replace("paso-", "posicion-"))
    saltos = {}
    for velocidad in app.selectbox(key="velocidad").options:
        app.selectbox(key="velocidad").set_value(velocidad).run()
        # Se arranca cerca del final para no dibujar toda la animación en cada velocidad.
        posicion = clave_barra.replace("paso-", "posicion-")
        app.session_state[posicion] = app.slider(key=clave_barra).max - 9
        app.session_state["reproduciendo"] = True
        vistos.clear()
        app.run()
        assert not app.exception, velocidad
        assert app.session_state["reproduciendo"] is False
        saltos[velocidad] = vistos[1] - vistos[0] if len(vistos) > 1 else None
    assert list(saltos) == ["Lenta", "Normal", "Rápida", "Muy rápida"]
    assert saltos["Lenta"] == 1 and saltos["Normal"] == 2 and saltos["Rápida"] == 4, saltos
    assert saltos["Muy rápida"] is None or saltos["Muy rápida"] == 8  # un solo cuadro de 8 pasos


def test_pausar_deja_la_barra_en_el_ultimo_paso_mostrado(con_resultado):
    app = con_resultado
    clave_barra = next(s.key for s in app.slider if s.key.startswith("paso-"))
    # Reproducir con otra velocidad conserva el modo; pausar devuelve la barra donde estaba.
    app.session_state[clave_barra.replace("paso-", "posicion-")] = 7
    app.session_state["reproduciendo"] = False
    app.run()
    assert app.slider(key=clave_barra).value == 7
    assert any(b.key.startswith("reproducir-") for b in app.button)


def test_cambios_sin_ejecutar_se_avisan_y_se_pueden_borrar(con_resultado):
    app = con_resultado
    assert not avisos_de_cambios(app)

    # Con otro mapa elegido, los resultados viejos se avisan en Resultado y en Explorar.
    app = ir(app, "zona")
    app.number_input(key="semilla_mapa").set_value(8).run()
    app = ir(app, "resultado")
    avisos = avisos_de_cambios(app)
    assert avisos and "otro mapa" in avisos[0]
    app = ir(app, "explorar")
    assert avisos_de_cambios(app)

    # Una configuración distinta se explica con lo que cambió.
    app = ir(app, "zona")
    app.number_input(key="semilla_mapa").set_value(Config().mapa.semilla).run()
    app = ir(app, "configurar")
    app.number_input(key="presupuesto").set_value(300_000).run()
    app = ir(app, "resultado")
    avisos = avisos_de_cambios(app)
    assert avisos and "presupuesto" in avisos[0] and "otro mapa" not in avisos[0]

    # Borrar resultados vuelve a la zona y deja los pasos de resultado cerrados.
    app = app.button(key="borrar").click().run()
    assert not app.exception
    assert app.session_state["paso"] == "zona"
    assert not any(b.key == "borrar" for b in app.button)
    assert next(b for b in app.button if b.key.endswith("-explorar")).disabled


def test_actualizar_el_resultado_guarda_otra_corrida_y_se_pueden_comparar(con_resultado):
    app = ir(con_resultado, "configurar")
    app.number_input(key="presupuesto").set_value(300_000).run()
    app = ir(app, "resultado")
    app = app.button(key="actualizar").click().run()
    assert not app.exception
    assert app.session_state["paso"] == "resultado"
    assert app.session_state["corrida_actual"] == 2
    assert not avisos_de_cambios(app)
    assert len(app.session_state["historial"]) == 2

    # La lista de corridas muestra las dos y permite compararlas.
    app = ir(app, "corridas")
    assert {"abrir-1", "abrir-2"} <= {b.key for b in app.button}
    assert app.selectbox(key="comparar-a").value != app.selectbox(key="comparar-b").value
    assert any("de presupuesto" in c.value for c in app.caption)

    # Abrir la primera vuelve a mostrar su resultado y avisa que la configuración cambió.
    app = app.button(key="abrir-1").click().run()
    assert not app.exception
    assert app.session_state["paso"] == "resultado"
    assert app.session_state["corrida_actual"] == 1
    assert avisos_de_cambios(app)


def test_una_configuracion_invalida_se_explica():
    app = nueva_app().button(key="continuar-configurar").click().run()
    app.number_input(key="poblacion-0").set_value(13)
    app = app.button(key="ejecutar").click().run()
    assert not app.exception
    assert app.session_state["paso"] == "configurar"
    assert not app.session_state["ejecutando"]
    assert "par" in app.error[0].value


def test_la_app_corre_con_una_zona_de_inegi(monkeypatch, tmp_path):
    """La zona de Chiapas se elige en el primer paso; INEGI se simula sin red."""
    from kanan.dominio import mapa_inegi
    from tests.test_mapa_inegi import _respuestas, _servidor

    zona = mapa_inegi.ConfigMapa(tipo="inegi", cache=str(tmp_path))
    tiff, texto = _respuestas(zona)
    monkeypatch.setattr(mapa_inegi, "_pedir", _servidor(tiff, texto))
    # la app arma su propia configuración: sin esto escribiría en la caché real del usuario
    monkeypatch.setattr(mapa_inegi, "directorio_cache", lambda config: tmp_path)

    app = nueva_app()
    app.radio(key="fuente_mapa").set_value("INEGI (Chiapas)").run()
    assert not app.exception
    app.selectbox(key="zona").set_value("Costa (Tonalá)").run()
    assert not app.exception
    assert any("INEGI" in c.value for c in app.caption)
    # Con INEGI el resumen de Configurar nombra la zona elegida.
    app = app.button(key="continuar-configurar").click().run()
    assert not app.exception
    assert any("Costa (Tonalá)" in m.value for m in app.markdown)
