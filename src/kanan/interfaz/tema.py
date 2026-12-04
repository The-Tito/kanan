"""Aspecto de la aplicación: paleta «Bosque y brasa», tipografía, logo y hoja de estilos.

Solo cambia cómo se ve la app. Streamlit recibe los colores base por las opciones con las que
``kanan app`` lo lanza (``OPCIONES_STREAMLIT``); lo que el tema de Streamlit no alcanza (tipografía,
tarjetas, píldoras, la barra lateral) lo pone la hoja de estilos de ``css()``, que ``aplicar``
inyecta en cada carga de la página.

Este módulo no importa Streamlit al cargarse: el comando ``kanan app`` lee de aquí las opciones del
tema antes de que Streamlit esté en marcha.
"""

from __future__ import annotations

import math
from functools import lru_cache
from html import escape

from kanan.salidas import estilo

# --- Paleta ------------------------------------------------------------------------------
PAPEL = "#F6F3EA"
SUPERFICIE = "#FCFBF7"
LINEA = "#DDD8C8"
TINTA = "#17231C"
TINTA_2 = "#4B5A50"
TENUE = "#8B948A"

BOSQUE = "#1F5A41"
BOSQUE_HOVER = "#174632"
BOSQUE_500 = "#3E8A63"
BOSQUE_100 = "#DCEBDD"
BRASA = "#C2410C"
BRASA_100 = "#FBE3D6"
LLAMA = "#E8431F"

INFO = "#2B6CA3"
AVISO = "#8A5A00"
AVISO_FONDO = "#FBEFCF"
CORRECTO = "#2F7D5B"
ERROR = "#B3261E"

# Un color por plan elegido, en el orden de ``ResultadoCorrida.elegidos`` (menor área, menor
# costo e impacto, más equilibrado). Azul, ámbar y cielo se distinguen también con daltonismo.
# Son los mismos de las figuras (``salidas.estilo``), para que un plan se vea igual en todo.
COLORES_PLANES = estilo.COLORES_PLANES
REFERENCIA = estilo.REFERENCIA
QUEMADO = estilo.COLOR_QUEMADO

# --- Tipografía --------------------------------------------------------------------------
FUENTES_GOOGLE = (
    "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600"
    "&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap"
)
# Sin internet las fuentes de Google no cargan y el navegador usa estas de reserva.
TITULOS = "Fraunces, Georgia, 'Times New Roman', serif"
TEXTO = "Inter, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
NUMEROS = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# --- Tema de Streamlit -------------------------------------------------------------------
# Los pasa ``kanan app`` al lanzar Streamlit. Se pasan como opciones y no con un archivo
# ``.streamlit/config.toml`` porque ese archivo solo se lee cuando se lanza desde la carpeta del
# repositorio, y la app se abre desde cualquier carpeta.
TEMA_STREAMLIT = {
    "base": "light",
    "primaryColor": BOSQUE,
    "backgroundColor": PAPEL,
    "secondaryBackgroundColor": SUPERFICIE,
    "textColor": TINTA,
    "linkColor": BOSQUE,
    "borderColor": LINEA,
    "baseRadius": "10px",
}


def opciones_streamlit() -> list[str]:
    """Opciones de línea de comandos que fijan el tema base de Streamlit."""
    return [arg for k, v in TEMA_STREAMLIT.items() for arg in (f"--theme.{k}", v)]


# --- Logo --------------------------------------------------------------------------------
# El pino partido por una brecha: la mitad izquierda sigue verde, la derecha arde.
_PINO = (
    '<polygon points="48,8 66,38 30,38"/><polygon points="48,22 72,56 24,56"/>'
    '<polygon points="48,38 80,78 16,78"/><rect x="43" y="76" width="10" height="12" rx="1"/>'
)
_RECORTE_IZQ = "-10,-10 55,-10 41,106 -10,106"
_RECORTE_DER = "61,-10 110,-10 110,106 47,106"


def logo_svg(tamano: int = 32, prefijo: str = "k") -> str:
    """SVG del logo. ``prefijo`` evita que dos logos en la misma página repitan identificadores."""
    return (
        f'<svg viewBox="0 0 96 96" width="{tamano}" height="{tamano}" role="img" '
        f'aria-label="Kanan" xmlns="http://www.w3.org/2000/svg"><defs>'
        f'<g id="{prefijo}-pino">{_PINO}</g>'
        f'<clipPath id="{prefijo}-izq"><polygon points="{_RECORTE_IZQ}"/></clipPath>'
        f'<clipPath id="{prefijo}-der"><polygon points="{_RECORTE_DER}"/></clipPath></defs>'
        f'<g clip-path="url(#{prefijo}-izq)" fill="{BOSQUE}"><use href="#{prefijo}-pino"/></g>'
        f'<g clip-path="url(#{prefijo}-der)" fill="{LLAMA}"><use href="#{prefijo}-pino"/></g>'
        "</svg>"
    )


@lru_cache(maxsize=1)
def icono_pagina():
    """El logo como imagen, para la pestaña del navegador (se dibuja al vuelo, sin archivo)."""
    from PIL import Image, ImageChops, ImageDraw

    lado, sobre = 128, 4  # se dibuja al cuádruple y se reduce para suavizar los bordes
    k = lado * sobre / 96

    def poligono(imagen, puntos):
        ImageDraw.Draw(imagen).polygon([(x * k, y * k) for x, y in puntos], fill=255)

    pino = Image.new("L", (lado * sobre,) * 2, 0)
    for puntos in (
        [(48, 8), (66, 38), (30, 38)],
        [(48, 22), (72, 56), (24, 56)],
        [(48, 38), (80, 78), (16, 78)],
    ):
        poligono(pino, puntos)
    ImageDraw.Draw(pino).rounded_rectangle([43 * k, 76 * k, 53 * k, 88 * k], radius=k, fill=255)
    lienzo = Image.new("RGBA", pino.size, (0, 0, 0, 0))
    for recorte, color in (
        ([(-10, -10), (55, -10), (41, 106), (-10, 106)], BOSQUE),
        ([(61, -10), (110, -10), (110, 106), (47, 106)], LLAMA),
    ):
        banda = Image.new("L", pino.size, 0)
        poligono(banda, recorte)
        mascara = ImageChops.multiply(pino, banda)
        lienzo.paste(Image.new("RGBA", pino.size, color), (0, 0), mascara)
    return lienzo.resize((lado, lado), Image.LANCZOS)


# --- Hoja de estilos ---------------------------------------------------------------------


def css() -> str:
    """Hoja de estilos de la app, atada a la estructura interna de Streamlit (ver ADR 020)."""
    SEG = ":is(.st-key-fuente_mapa, .st-key-estilo_mapa, .st-key-explorar_vista)"  # noqa: N806
    return f"""
@import url('{FUENTES_GOOGLE}');
:root {{
  --papel: {PAPEL}; --sup: {SUPERFICIE}; --linea: {LINEA}; --tinta: {TINTA}; --t2: {TINTA_2};
  --tenue: {TENUE}; --bosque: {BOSQUE}; --bosque-hover: {BOSQUE_HOVER}; --b500: {BOSQUE_500};
  --b100: {BOSQUE_100}; --brasa: {BRASA}; --brasa100: {BRASA_100}; --llama: {LLAMA};
  --info: {INFO}; --aviso: {AVISO}; --aviso-fondo: {AVISO_FONDO}; --ok: {CORRECTO};
  --error: {ERROR};
  --titulos: {TITULOS}; --texto: {TEXTO}; --numeros: {NUMEROS};
}}

/* Base ------------------------------------------------------------------------------- */
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {{
  background: var(--papel); color: var(--tinta);
  font-family: var(--texto);
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1360px; padding-top: 1.5rem; }}
h1, h2, h3, [data-testid="stHeading"] h1, [data-testid="stHeading"] h2,
[data-testid="stHeading"] h3 {{
  font-family: var(--titulos); font-weight: 600; letter-spacing: -0.01em; color: var(--tinta);
  text-wrap: balance;
}}
[data-testid="stCaptionContainer"], .stCaption {{ color: var(--t2); }}
code, pre, [data-testid="stMetricValue"] {{ font-family: var(--numeros); }}
hr {{ border-color: var(--linea); }}
a {{ color: var(--bosque); }}

[data-testid="stMarkdownContainer"] :is(h1, h2, h3) a, [data-testid="stHeaderActionElements"] {{
  display: none !important;
}}

/* Botones ---------------------------------------------------------------------------- */
.stButton > button, .stDownloadButton > button {{
  border-radius: 10px; font-family: var(--texto); font-weight: 600;
  border: 1.5px solid var(--bosque); color: var(--bosque); background: transparent;
  transition: background .12s, color .12s, border-color .12s;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
  background: var(--b100); border-color: var(--bosque); color: var(--bosque);
}}
.stButton > button[kind="primary"] {{
  background: var(--bosque); color: #fff; border-color: var(--bosque);
}}
.stButton > button[kind="primary"]:hover {{
  background: var(--bosque-hover); border-color: var(--bosque-hover); color: #fff;
}}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{
  outline: 3px solid var(--b500); outline-offset: 2px;
}}

/* Entradas --------------------------------------------------------------------------- */
[data-testid="stWidgetLabel"] p {{ font-weight: 500; color: var(--tinta); font-size: 0.9rem; }}
[data-baseweb="input"], [data-baseweb="input"] > div, [data-baseweb="select"] > div,
[data-baseweb="base-input"] {{ border-radius: 10px; background: #fff; }}
[data-testid="stNumberInput"] input, [data-testid="stSelectbox"] div {{
  font-family: var(--texto);
}}
[data-testid="stNumberInput"] input {{ font-family: var(--numeros); font-size: 0.95rem; }}
[data-testid="stSliderThumbValue"], [data-testid="stTickBarMin"], [data-testid="stTickBarMax"] {{
  font-family: var(--numeros);
}}

/* Barra lateral: panel de configuración ------------------------------------------------ */
[data-testid="stSidebar"] {{
  background: var(--sup); border-right: 1px solid var(--linea);
}}
[data-testid="stSidebar"] [data-testid="stExpander"] {{
  background: #fff; border: 1px solid var(--linea); border-radius: 12px;
}}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {{
  font-weight: 600; color: var(--tinta);
}}

/* Tarjetas de Streamlit ---------------------------------------------------------------- */
[data-testid="stExpander"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: 12px;
}}
[data-testid="stMetric"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: 14px;
  padding: 16px 18px;
}}
[data-testid="stMetricLabel"] p {{ color: var(--t2); font-weight: 500; font-size: 0.85rem; }}
[data-testid="stMetricValue"] {{ font-weight: 500; color: var(--tinta); }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--linea); border-radius: 12px; }}

/* Avisos ----------------------------------------------------------------------------- */
[data-testid="stAlert"] {{ border-radius: 10px; border: none; }}
[data-testid="stAlert"][kind="info"], div[data-testid="stAlertContainer"]:has(
  [data-testid="stAlertContentInfo"]) {{ background: #E6EFF7; color: #163F63; }}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {{
  background: var(--aviso-fondo); color: #5E3E00;
}}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {{
  background: #F8E2E0; color: #7A1812;
}}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {{
  background: var(--b100); color: #17402E;
}}

/* Barra de progreso ------------------------------------------------------------------ */
[data-testid="stProgress"] [role="progressbar"] > div {{ background-color: var(--bosque); }}

/* Selectores segmentados (radio horizontal): fuente del mapa, vista del mapa y vistas ------ */
{SEG} [role="radiogroup"] {{
  display: inline-flex; flex-direction: row; gap: 3px; padding: 3px; background: #ECE8DB;
  border-radius: 10px;
  flex-wrap: wrap;
}}
{SEG} [role="radiogroup"] label {{
  padding: 7px 16px; border-radius: 8px; margin: 0; color: var(--t2); cursor: pointer;
}}
{SEG} [role="radiogroup"] label > div > div:first-child {{ display: none; }}
{SEG} [role="radiogroup"] label p {{ font-weight: 500; font-size: 0.9rem; }}
{SEG} [role="radiogroup"] label:has(input:checked) {{
  background: #fff; box-shadow: 0 1px 2px #0002;
}}
{SEG} [role="radiogroup"] label:has(input:checked) p {{
  color: var(--bosque); font-weight: 600;
}}

/* Cabecera ---------------------------------------------------------------------------- */
[data-testid="stLayoutWrapper"]:has(> .st-key-cabecera), .st-key-cabecera {{
  position: sticky; top: 0; z-index: 100; background: var(--papel);
}}
.st-key-cabecera {{
  padding: 0.6rem 0 0.7rem; border-bottom: 1px solid var(--linea); margin-bottom: 0.5rem;
}}
.k-marca {{
  display: flex; align-items: center; gap: 10px; font: 600 28px/1 var(--titulos);
  letter-spacing: -0.02em; color: var(--tinta);
}}
[class*="st-key-nav-"] button {{
  border: none; border-radius: 999px; background: transparent; color: var(--t2);
  font-weight: 500; padding: 0.35rem 0.9rem; min-height: 0; justify-content: flex-start;
}}
[class*="st-key-nav-"] button:hover {{ background: var(--b100); color: var(--bosque); }}
[class*="st-key-nav-activo-"] button {{
  background: var(--b100); color: var(--bosque); font-weight: 600;
}}
[class*="st-key-nav-hecho-"] button {{ color: var(--bosque); }}
/* El número de cada paso va en un círculo propio (no en un carácter), para que el círculo
   tenga aire alrededor del número. */
[class*="st-key-nav-"] button p {{
  display: inline-flex; align-items: center; gap: 0.6rem; font-size: 1.05rem; line-height: 1;
}}
[class*="st-key-nav-"][class*="-zona"] button p::before,
[class*="st-key-nav-"][class*="-configurar"] button p::before,
[class*="st-key-nav-"][class*="-resultado"] button p::before,
[class*="st-key-nav-"][class*="-explorar"] button p::before {{
  display: inline-flex; align-items: center; justify-content: center; box-sizing: border-box;
  flex: none; width: 1.7rem; height: 1.7rem; border: 1.5px solid currentColor;
  border-radius: 50%; font: 600 0.9rem/1 var(--numeros); padding-bottom: 1px;
}}
[class*="st-key-nav-"][class*="-zona"] button p::before {{ content: "1"; }}
[class*="st-key-nav-"][class*="-configurar"] button p::before {{ content: "2"; }}
[class*="st-key-nav-"][class*="-resultado"] button p::before {{ content: "3"; }}
[class*="st-key-nav-"][class*="-explorar"] button p::before {{ content: "4"; }}
[class*="st-key-nav-hecho-"][class*="st-key-nav-"] button p::before {{
  content: "✓"; background: var(--bosque); border-color: var(--bosque); color: #fff;
}}
[class*="st-key-nav-activo-"][class*="st-key-nav-"] button p::before {{
  background: var(--bosque); border-color: var(--bosque); color: #fff;
}}
.st-key-nav-corridas button {{
  border: 1px solid var(--linea); background: #fff; color: var(--tinta); border-radius: 10px;
  justify-content: center;
}}
[class*="st-key-nav-"] button:disabled {{ opacity: 0.45; background: transparent; }}

/* Panel «Tu corrida» -------------------------------------------------------------------- */
.k-panel-titulo {{
  font: 600 24px/1.1 var(--titulos); letter-spacing: -0.01em; color: var(--tinta);
  margin: 0 0 2px;
}}
.st-key-preajuste [role="radiogroup"] {{
  width: 100%; display: grid; grid-template-columns: 1fr 1fr; gap: 3px; padding: 3px;
  background: #ECE8DB;
  border-radius: 10px;
}}
.st-key-preajuste [role="radiogroup"] > div {{ min-width: 0; }}
.st-key-preajuste [role="radiogroup"] label {{
  width: 100%; height: 100%; min-height: 3.1rem; justify-content: center; align-items: center;
  padding: 6px 6px; border-radius: 8px; margin: 0; text-align: center; cursor: pointer;
  box-sizing: border-box;
}}
.st-key-preajuste [role="radiogroup"] label > div > div:first-child {{ display: none; }}
.st-key-preajuste [role="radiogroup"] label p {{
  font-size: 0.82rem; font-weight: 500; color: var(--t2);
}}
.st-key-preajuste [role="radiogroup"] label:has(input:checked) {{
  background: #fff; box-shadow: 0 1px 2px #0002;
}}
.st-key-preajuste [role="radiogroup"] label:has(input:checked) p {{
  color: var(--bosque); font-weight: 600;
}}
.st-key-ejecutar button {{ padding: 0.7rem 1rem; font-size: 1rem; }}
.st-key-borrar button {{ border-color: var(--linea); color: var(--t2); }}

/* Resultado ---------------------------------------------------------------------------- */
.k-eyebrow {{
  font: 600 12px/1.2 var(--texto); letter-spacing: 0.1em; text-transform: uppercase;
  color: var(--t2); margin: 0 0 10px;
}}
.k-hero h1 {{
  font: 600 40px/1.1 var(--titulos); letter-spacing: -0.01em; margin: 0 0 10px;
  max-width: 860px; text-wrap: balance;
}}
.k-hero p {{ color: var(--t2); font-size: 17px; max-width: 760px; margin: 0 0 8px; }}
[class*="st-key-tarjeta-"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: 14px; padding: 20px;
  gap: 0.6rem;
}}
[class*="st-key-tarjeta-"] .stButton {{ margin-top: 14px; }}
[class*="st-key-tarjeta-destacada-"] {{ background: #fff; border: 2px solid var(--bosque); }}
.k-plan-cab {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.k-plan-nombre {{ display: flex; align-items: center; gap: 8px; font-weight: 600; }}
.k-punto {{ width: 12px; height: 12px; border-radius: 50%; display: inline-block; }}
.k-pildora {{
  white-space: nowrap;
  display: inline-block; padding: 3px 10px; border-radius: 99px; font: 600 12px var(--texto);
  background: var(--b100); color: var(--bosque);
}}
.k-plan-texto {{ color: var(--t2); font-size: 14px; min-height: 64px; margin: 6px 0 4px; }}
.k-cifra {{ font: 500 36px/1 var(--numeros); margin: 4px 0 10px; }}
.k-cifra small {{ font-size: 16px; color: var(--t2); }}
.k-dato {{ display: flex; justify-content: space-between; gap: 12px; font-size: 14px; }}
.k-dato span {{ color: var(--t2); }}
.k-dato b {{ font: 500 14px var(--numeros); }}
.k-barras {{ background: var(--sup); border: 1px solid var(--linea); border-radius: 14px;
  padding: 20px 22px; }}
.k-barras h3 {{ font: 600 22px/1.2 var(--titulos); margin: 0; }}
.k-barras p {{ color: var(--t2); font-size: 14px; margin: 2px 0 8px; }}
.k-barra {{
  display: grid; grid-template-columns: minmax(130px, 220px) 1fr 70px; align-items: center;
  gap: 12px; font-size: 14px; margin: 9px 0;
}}
.k-barra i {{ height: 16px; border-radius: 5px; display: block; min-width: 2px; }}
.k-barra b {{ font: 500 14px var(--numeros); text-align: right; }}

/* Avisos de cambios, resumen y etapas de la corrida --------------------------------------- */
.st-key-aviso-cambios {{ gap: 0.4rem; margin-bottom: 0.6rem; }}
.k-resumen {{
  display: flex; flex-direction: column; gap: 6px; margin: 10px 0; padding: 12px 0;
  border-top: 1px solid var(--linea); border-bottom: 1px solid var(--linea);
}}
.k-resumen .k-dato b {{ font: 500 13px var(--texto); text-align: right; }}
.k-etapas {{ margin: 18px 0; }}
.k-etapa {{ display: flex; align-items: center; gap: 12px; font-size: 15px; padding: 7px 0; }}
.k-etapa i {{
  font-style: normal; width: 22px; height: 22px; border-radius: 50%; display: grid;
  place-items: center; font-size: 12px; font-weight: 600; flex: none;
  border: 1.5px solid var(--linea); color: var(--tenue);
}}
.k-etapa.hecha i {{ background: var(--b500); border-color: var(--b500); color: #fff; }}
.k-etapa.activa {{ font-weight: 600; }}
.k-etapa.activa i {{ background: #fff; border: 2px solid var(--bosque); color: var(--bosque); }}
.k-etapa.espera {{ color: var(--tenue); }}

.k-rosa {{ display: flex; justify-content: center; }}

/* Pantallas angostas ----------------------------------------------------------------------- */
@media (max-width: 900px) {{
  .k-hero h1 {{ font-size: 28px; }}
  .k-cifra {{ font-size: 28px; }}
  .k-barra {{ grid-template-columns: minmax(90px, 140px) 1fr 56px; }}
  [data-testid="stMainBlockContainer"] {{ padding-left: 1rem; padding-right: 1rem; }}
}}
/* Con una sola columna la cabecera ocuparía media pantalla: ahí deja de ser fija. */
@media (max-width: 640px) {{
  [data-testid="stLayoutWrapper"]:has(> .st-key-cabecera), .st-key-cabecera {{ position: static; }}
}}
"""


def aplicar() -> None:
    """Inyecta la hoja de estilos en la página. Se llama una vez por carga, al principio."""
    import streamlit as st

    st.markdown(f"<style>{css()}</style>", unsafe_allow_html=True)


# --- Cabecera ----------------------------------------------------------------------------


def marca_html() -> str:
    """El logo con el nombre, a la izquierda de la cabecera."""
    return f'<div class="k-marca">{logo_svg(34, "kc")}<span>Kanan</span></div>'


def rosa_de_vientos_html(desde: float, hasta: float, tamano: int = 210) -> str:
    """Rosa de los vientos con el sector de azimut elegido (0° norte, 90° este, en sentido horario).

    El rango puede cruzar el norte (por ejemplo, de 300° a 60°). Solo dibuja lo elegido.
    """
    centro, radio = 100.0, 80.0

    def punto(azimut: float) -> str:
        t = math.radians(azimut)
        return f"{centro + radio * math.sin(t):.1f} {centro - radio * math.cos(t):.1f}"

    abertura = (hasta - desde) % 360 or (360 if hasta != desde else 0)
    if abertura >= 360:
        sector = (f'<circle cx="100" cy="100" r="80" fill="{BRASA}" fill-opacity=".2" '
                  f'stroke="{BRASA}" stroke-width="2"/>')  # fmt: skip
    elif abertura > 0:
        grande = 1 if abertura > 180 else 0
        sector = (f'<path d="M100 100L{punto(desde).replace(" ", ",")}A80 80 0 {grande} 1 '
                  f'{punto(hasta).replace(" ", ",")}Z" fill="{BRASA}" fill-opacity=".2" '
                  f'stroke="{BRASA}" stroke-width="2" stroke-linejoin="round"/>')  # fmt: skip
    else:
        sector = ""
    descripcion = (f"Rosa de los vientos: el viento sopla en el sector de {desde:.0f} a "
                   f"{hasta:.0f} grados")  # fmt: skip
    return (
        f'<div class="k-rosa"><svg viewBox="0 0 200 200" role="img" '
        f'aria-label="{escape(descripcion)}" '
        f'style="width:{tamano}px;height:{tamano}px;max-width:100%">'
        f'<circle cx="100" cy="100" r="80" fill="#fff" stroke="{LINEA}" stroke-width="1.5"/>'
        f'<circle cx="100" cy="100" r="40" fill="none" stroke="{LINEA}"/>{sector}'
        f'<path d="M100 30V170M30 100H170" stroke="{LINEA}"/>'
        f'<g font-family="Inter,sans-serif" font-size="13" font-weight="600" fill="{TINTA_2}" '
        'text-anchor="middle"><text x="100" y="20">N</text><text x="100" y="190">S</text>'
        '<text x="187" y="105">E</text><text x="13" y="105">O</text></g>'
        f'<circle cx="100" cy="100" r="4" fill="{TINTA}"/></svg></div>'
    )


def resumen_html(filas: list[tuple[str, str]]) -> str:
    """Datos de la corrida en dos columnas: nombre a la izquierda y valor a la derecha."""
    items = "".join(
        f'<div class="k-dato"><span>{escape(nombre)}</span><b>{escape(valor)}</b></div>'
        for nombre, valor in filas
    )
    return f'<div class="k-resumen">{items}</div>'


def etapas_html(etapas: tuple[str, ...] | list[str], actual: int) -> str:
    """Lista de etapas de la corrida: las anteriores a la actual van hechas y las otras esperan."""
    piezas = []
    for i, nombre in enumerate(etapas):
        estado = "hecha" if i < actual else "activa" if i == actual else "espera"
        marca = "✓" if i < actual else str(i + 1)
        piezas.append(f'<div class="k-etapa {estado}"><i>{marca}</i>{escape(nombre)}</div>')
    return f'<div class="k-etapas">{"".join(piezas)}</div>'


# --- Piezas de la vista de resultados -----------------------------------------------------


def _pesos(valor: float, decimales: int = 0) -> str:
    return f"${valor:,.{decimales}f}"


def portada_html(eyebrow: str, titular: str, texto: str) -> str:
    """Titular de una vista: contexto, conclusión en grande y una frase que la explica."""
    return (
        f'<div class="k-hero"><div class="k-eyebrow">{escape(eyebrow)}</div>'
        f"<h1>{escape(titular)}</h1><p>{escape(texto)}</p></div>"
    )


def tarjeta_plan_html(
    nombre: str, color: str, descripcion: str, area_ha: float, reduccion: float, costo: float,
    pildora: str | None = None, compacta: bool = False,
) -> str:  # fmt: skip
    """Contenido de la tarjeta de un plan; el botón que lo abre lo pone Streamlit debajo."""
    marca = f'<span class="k-pildora">{escape(pildora)}</span>' if pildora else ""
    texto = "" if compacta else f'<div class="k-plan-texto">{escape(descripcion)}</div>'
    return (
        f'<div class="k-plan-cab"><span class="k-plan-nombre"><i class="k-punto" '
        f'style="background:{color}"></i>{escape(nombre)}</span>{marca}</div>{texto}'
        f'<div class="k-cifra">{area_ha:,.0f} <small>ha</small></div>'
        f'<div class="k-dato"><span>Reducción</span><b>{reduccion:.1%}</b></div>'
        f'<div class="k-dato"><span>Costo</span><b>{_pesos(costo)}</b></div>'
    )


def barras_html(titulo: str, subtitulo: str, filas: list[tuple[str, float, str]]) -> str:
    """Barras horizontales (etiqueta, valor, color) con el valor escrito al final de cada una."""
    mayor = max((valor for _, valor, _ in filas), default=0.0) or 1.0
    barras = "".join(
        f'<div class="k-barra"><span>{escape(etiqueta)}</span>'
        f'<i style="width:{100 * valor / mayor:.1f}%;background:{color}"></i>'
        f"<b>{valor:,.0f}</b></div>"
        for etiqueta, valor, color in filas
    )
    return (
        f'<div class="k-barras"><h3>{escape(titulo)}</h3><p>{escape(subtitulo)}</p>{barras}</div>'
    )
