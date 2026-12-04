"""Pruebas del aspecto de la aplicación (paleta, logo, tema de Streamlit)."""

import re

from kanan.interfaz import tema


def _colores(texto: str) -> list[str]:
    return re.findall(r"#[0-9a-fA-F]{6}\b", texto)


def test_la_paleta_son_colores_hexadecimales_validos():
    for nombre in ("PAPEL", "SUPERFICIE", "LINEA", "TINTA", "BOSQUE", "BRASA", "LLAMA", "AVISO"):
        assert re.fullmatch(r"#[0-9A-Fa-f]{6}", getattr(tema, nombre)), nombre
    assert len(set(tema.COLORES_PLANES)) == 3


def test_el_logo_reparte_el_pino_entre_el_verde_y_la_llama():
    svg = tema.logo_svg(40)
    assert svg.startswith("<svg") and 'width="40"' in svg
    assert tema.BOSQUE in svg and tema.LLAMA in svg
    assert svg.count("<polygon") == 3 + 2 and "clipPath" in svg


def test_dos_logos_en_la_misma_pagina_no_repiten_identificadores():
    ids = lambda svg: set(re.findall(r'id="([^"]+)"', svg))  # noqa: E731
    assert not ids(tema.logo_svg(prefijo="a")) & ids(tema.logo_svg(prefijo="b"))


def test_el_icono_de_la_pagina_lleva_las_dos_mitades_del_pino():
    icono = tema.icono_pagina()
    assert icono.size == (128, 128) and icono.mode == "RGBA"
    centro = icono.getpixel((71, 40))
    izquierda, derecha = icono.getpixel((40, 70)), icono.getpixel((88, 70))
    assert centro[3] == 0  # la brecha entre las dos mitades queda transparente
    assert izquierda[:3] == tuple(int(tema.BOSQUE[i : i + 2], 16) for i in (1, 3, 5))
    assert derecha[:3] == tuple(int(tema.LLAMA[i : i + 2], 16) for i in (1, 3, 5))
    assert icono.getpixel((2, 2))[3] == 0


def test_las_opciones_de_streamlit_van_en_pares_y_con_la_paleta():
    opciones = tema.opciones_streamlit()
    pares = dict(zip(opciones[::2], opciones[1::2], strict=True))
    assert pares["--theme.primaryColor"] == tema.BOSQUE
    assert pares["--theme.backgroundColor"] == tema.PAPEL
    assert all(clave.startswith("--theme.") for clave in pares)


def test_la_hoja_de_estilos_solo_usa_colores_de_la_paleta_o_neutros():
    css = tema.css()
    assert "@import url" in css and "Fraunces" in css and "Inter" in css
    permitidos = {c.lower() for c in _colores(open(tema.__file__, encoding="utf-8").read())}
    permitidos |= {"#fff", "#ffffff"}
    ajenos = {c.lower() for c in _colores(css)} - permitidos
    assert ajenos <= {"#ece8db", "#e6eff7", "#163f63", "#5e3e00", "#f8e2e0", "#7a1812", "#17402e"}


def test_las_figuras_usan_la_paleta_y_la_tipografia_de_la_app():
    import matplotlib.pyplot as plt

    from kanan.salidas import estilo

    estilo.aplicar()
    assert plt.rcParams["font.family"][0] in {"Inter", "DejaVu Sans"}
    assert plt.rcParams["figure.facecolor"] == estilo.SUPERFICIE == tema.SUPERFICIE.lower()
    assert estilo.TINTA == tema.TINTA.lower() and estilo.COLOR_LLAMAS == tema.LLAMA.lower()
    assert tema.COLORES_PLANES == estilo.COLORES_PLANES


def test_la_hoja_de_estilos_cubre_los_controles_del_panel_por_su_clave():
    css = tema.css()
    for clave in ("preajuste", "ejecutar", "borrar", "cabecera", "fuente_mapa", "estilo_mapa"):
        assert f".st-key-{clave}" in css, clave
    assert '[class*="st-key-nav-activo-"]' in css


def test_la_tarjeta_de_un_plan_muestra_area_reduccion_y_costo():
    html = tema.tarjeta_plan_html("Menor área quemada", "#2a5fa8", "Texto", 855.4, 0.351, 350000,
                                  "Destacado")  # fmt: skip
    assert "855 <small>ha</small>" in html and "35.1%" in html and "$350,000" in html
    assert "background:#2a5fa8" in html and "k-pildora" in html
    assert "k-pildora" not in tema.tarjeta_plan_html("Otro", "#000000", "t", 1, 0, 1)
    assert "\n" not in html


def test_los_textos_de_las_piezas_se_escapan():
    assert "<script>" not in tema.portada_html("a", "<script>x</script>", "t")
    assert "&lt;b&gt;" in tema.barras_html("t", "s", [("<b>", 1.0, "#000000")])


def test_las_barras_son_proporcionales_al_mayor_valor():
    html = tema.barras_html("t", "s", [("a", 100.0, "#111111"), ("b", 50.0, "#222222")])
    assert "width:100.0%" in html and "width:50.0%" in html
    assert "<b>100</b>" in html and tema.barras_html("t", "s", []).count("k-barra\"") == 0


def test_la_tarjeta_compacta_omite_la_descripcion():
    corta = tema.tarjeta_plan_html("P", "#000000", "descripción larga", 1, 0, 1, compacta=True)
    assert "descripción larga" not in corta and "k-plan-texto" not in corta


def test_si_inter_no_esta_instalada_las_figuras_no_la_piden(monkeypatch):
    """Pedir una fuente ausente llena la consola de avisos «findfont» (pasaba en Windows)."""
    from types import SimpleNamespace

    from matplotlib import font_manager

    from kanan.salidas import estilo

    solo_dejavu = [SimpleNamespace(name="DejaVu Sans")]
    monkeypatch.setattr(font_manager.fontManager, "ttflist", solo_dejavu)
    assert estilo._familias() == ["DejaVu Sans"]
    con_inter = [SimpleNamespace(name="Inter"), SimpleNamespace(name="DejaVu Sans")]
    monkeypatch.setattr(font_manager.fontManager, "ttflist", con_inter)
    assert estilo._familias() == ["Inter", "DejaVu Sans"]


def test_la_marca_lleva_el_logo_y_el_nombre_en_una_sola_linea():
    html = tema.marca_html()
    assert "<svg" in html and "Kanan" in html and "\n" not in html


def test_el_resumen_escapa_y_alinea_nombre_y_valor():
    html = tema.resumen_html([("Zona", "<b>Sierra</b>"), ("Presupuesto", "$350,000")])
    assert html.count("k-dato") == 2 and "&lt;b&gt;Sierra" in html and "$350,000" in html


def test_las_etapas_marcan_hechas_la_activa_y_las_que_esperan():
    html = tema.etapas_html(["uno", "dos", "tres"], 1)
    assert html.count("k-etapa hecha") == 1 and html.count("k-etapa activa") == 1
    assert html.count("k-etapa espera") == 1 and html.count("✓") == 1


def test_la_rosa_de_vientos_dibuja_el_sector_elegido():
    html = tema.rosa_de_vientos_html(120, 240)
    assert "de 120 a 240 grados" in html
    assert "L169.3,140.0A80 80 0 0 1 30.7,140.0Z" in html  # el sector del sur, arco corto
    cruzando = tema.rosa_de_vientos_html(300, 60)  # cruza el norte: 120° de abertura
    assert "A80 80 0 0 1" in cruzando
    assert "A80 80 0 1 1" in tema.rosa_de_vientos_html(0, 270)  # más de media vuelta
    completa = tema.rosa_de_vientos_html(0, 360)
    assert 'r="80" fill="#C2410C"' in completa
    assert "<path d=\"M100 100" not in tema.rosa_de_vientos_html(90, 90)  # sin abertura
