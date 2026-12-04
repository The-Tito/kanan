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
    assert "@import url" in css and "IBM+Plex+Sans" in css and "Fraunces" not in css
    permitidos = {c.lower() for c in _colores(open(tema.__file__, encoding="utf-8").read())}
    permitidos |= {"#fff", "#ffffff"}
    ajenos = {c.lower() for c in _colores(css)} - permitidos
    assert not ajenos, ajenos


def test_las_figuras_usan_la_paleta_y_la_tipografia_de_la_app():
    import matplotlib.pyplot as plt

    from kanan.salidas import estilo

    estilo.aplicar()
    assert plt.rcParams["font.family"][0] in {"IBM Plex Sans", "Inter", "DejaVu Sans"}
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
    assert "<b>100</b>" in html and tema.barras_html("t", "s", []).count('k-barra"') == 0


def test_la_tarjeta_compacta_omite_la_descripcion():
    corta = tema.tarjeta_plan_html("P", "#000000", "descripción larga", 1, 0, 1, compacta=True)
    assert "descripción larga" not in corta and "k-plan-texto" not in corta


def test_las_figuras_solo_piden_fuentes_instaladas(monkeypatch):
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
    con_plex = [SimpleNamespace(name="IBM Plex Sans"), *con_inter]
    monkeypatch.setattr(font_manager.fontManager, "ttflist", con_plex)
    assert estilo._familias() == ["IBM Plex Sans", "Inter", "DejaVu Sans"]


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
    assert 'r="80" fill="#C2410C"' in completa and "<line" not in completa
    assert '<path d="M100 100' not in tema.rosa_de_vientos_html(90, 90)  # sin abertura


def test_la_rosa_lleva_una_flecha_hacia_donde_sopla_el_viento():
    # Sector de 120° a 240°: la flecha apunta al sur (abajo), desde arriba del centro.
    html = tema.rosa_de_vientos_html(120, 240)
    assert '<line x1="100.0" y1="70.0" x2="100.0" y2="162.0"' in html
    assert "hacia el sector" in html


def test_la_franja_muestra_los_datos_y_el_estado():
    html = tema.franja_html([("Zona", "<i>Costa</i>"), ("Presupuesto", "$1")], ("aviso", "Cambios"))
    assert html.count("<small>") == 2 and "&lt;i&gt;Costa" in html
    assert 'k-estado aviso">Cambios' in html
    assert "k-estado" not in tema.franja_html([("a", "b")])


def test_la_revision_marca_cada_nivel():
    html = tema.revision_html([("ok", "Zona", "lista"), ("aviso", "Dinero", "<poco>")])
    assert '<div class="ok"><i>✓</i>' in html and '<div class="aviso"><i>!</i>' in html
    assert "&lt;poco&gt;" in html


def test_la_tabla_marca_el_mejor_valor_y_la_columna_elegida():
    html = tema.tabla_html([("A", "#111111"), ("B", "#222222")],
                           [("Área", "ha", ["10", "20"], 0), ("Costo", "", ["5", "3"], None)],
                           elegida=1)  # fmt: skip
    assert '<td class="mejor">10</td>' in html and '<td class="elegido">20</td>' in html
    assert '<th class="elegido">' in html and "<small>ha</small>" in html


def test_las_cifras_resaltan_las_que_se_piden():
    html = tema.cifras_html(
        [("Con el plan", "951", "ha", True), ("Sin brechas", "1,356", "ha", False)]
    )
    assert html.count('class="bien"') == 1 and "951 <em>ha</em>" in html


def test_la_tarjeta_puede_mostrar_el_uso_del_presupuesto():
    html = tema.tarjeta_plan_html("P", "#000000", "t", 1, 0, 175_000, presupuesto=350_000)
    assert "Del presupuesto" in html and "50%" in html
