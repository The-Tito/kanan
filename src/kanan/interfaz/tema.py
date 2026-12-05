"""Aspecto de la aplicación: paleta, tipografía, logo, hoja de estilos y piezas de HTML.

Lenguaje de herramienta operativa (ADR 022): fondo neutro frío, barra de mando oscura, un solo
acento verde para las acciones, IBM Plex Sans para el texto y IBM Plex Mono para las cifras.
Los colores de los tres planes vienen de ``salidas.estilo`` y son los mismos en todas partes.

Streamlit recibe los colores base por las opciones con las que ``kanan app`` lo lanza
(``opciones_streamlit``); lo demás lo pone la hoja de estilos de ``css()``, que ``aplicar``
inyecta en cada carga. Este módulo no importa Streamlit al cargarse: ``kanan app`` lee de aquí
las opciones del tema antes de que Streamlit esté en marcha.
"""

from __future__ import annotations

import math
from functools import lru_cache
from html import escape

from kanan.salidas import estilo

# --- Paleta ------------------------------------------------------------------------------
PAPEL = "#EEF1EF"
SUPERFICIE = "#FBFCFB"
LINEA = "#D3D9D5"
LINEA_SUAVE = "#E3E8E4"
TINTA = "#14201A"
TINTA_2 = "#46524B"
TENUE = "#5F6B64"

# Barra de mando (oscura) y su texto.
MANDO = "#13211A"
MANDO_LINEA = "#2A3A31"
MANDO_TEXTO = "#E8EFEB"
MANDO_TENUE = "#A3B3AA"

# Acento único: verde forestal para acciones y selección.
BOSQUE = "#1D6A48"
BOSQUE_HOVER = "#165338"
BOSQUE_500 = "#3E8A63"
BOSQUE_100 = "#DCEDE3"

# Fuego: solo para el logo, la rosa de los vientos y las figuras del incendio.
BRASA = "#C2410C"
LLAMA = "#E8431F"

INFO = "#245F94"
INFO_FONDO = "#E3EDF6"
AVISO = "#7A5200"
AVISO_FONDO = "#FBF0D2"
ERROR = "#A8261D"
ERROR_FONDO = "#F9E1DE"
CORRECTO = "#2F7D5B"

COLORES_PLANES = estilo.COLORES_PLANES
REFERENCIA = estilo.REFERENCIA
QUEMADO = estilo.COLOR_QUEMADO

# --- Tipografía --------------------------------------------------------------------------
FUENTES_GOOGLE = (
    "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700"
    "&family=IBM+Plex+Mono:wght@400;500;600&display=swap"
)
# Sin internet las fuentes de Google no cargan y el navegador usa estas de reserva.
TEXTO = "'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
NUMEROS = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

# --- Tema de Streamlit -------------------------------------------------------------------
# Se pasan como opciones y no con ``.streamlit/config.toml`` porque ese archivo solo se lee
# cuando se lanza desde la carpeta del repositorio, y la app se abre desde cualquier carpeta.
TEMA_STREAMLIT = {
    "base": "light",
    "primaryColor": BOSQUE,
    "backgroundColor": PAPEL,
    "secondaryBackgroundColor": SUPERFICIE,
    "textColor": TINTA,
    "linkColor": BOSQUE,
    "borderColor": LINEA,
    "baseRadius": "6px",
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


def logo_svg(tamano: int = 32, prefijo: str = "k", verde: str = BOSQUE) -> str:
    """SVG del logo. ``prefijo`` evita que dos logos en la misma página repitan identificadores;
    ``verde`` permite aclarar la mitad verde sobre la barra oscura."""
    return (
        f'<svg viewBox="0 0 96 96" width="{tamano}" height="{tamano}" role="img" '
        f'aria-label="Kanan" xmlns="http://www.w3.org/2000/svg"><defs>'
        f'<g id="{prefijo}-pino">{_PINO}</g>'
        f'<clipPath id="{prefijo}-izq"><polygon points="{_RECORTE_IZQ}"/></clipPath>'
        f'<clipPath id="{prefijo}-der"><polygon points="{_RECORTE_DER}"/></clipPath></defs>'
        f'<g clip-path="url(#{prefijo}-izq)" fill="{verde}"><use href="#{prefijo}-pino"/></g>'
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
    SEG = (":is(.st-key-fuente_mapa, .st-key-estilo_mapa, .st-key-explorar_vista, "  # noqa: N806
           ".st-key-preajuste)")  # fmt: skip
    return f"""
@import url('{FUENTES_GOOGLE}');
:root {{
  --papel: {PAPEL}; --sup: {SUPERFICIE}; --linea: {LINEA}; --linea-suave: {LINEA_SUAVE};
  --tinta: {TINTA}; --t2: {TINTA_2}; --tenue: {TENUE};
  --mando: {MANDO}; --mando-linea: {MANDO_LINEA}; --mando-texto: {MANDO_TEXTO};
  --mando-tenue: {MANDO_TENUE};
  --bosque: {BOSQUE}; --bosque-hover: {BOSQUE_HOVER}; --b500: {BOSQUE_500}; --b100: {BOSQUE_100};
  --brasa: {BRASA}; --info: {INFO}; --info-fondo: {INFO_FONDO}; --aviso: {AVISO};
  --aviso-fondo: {AVISO_FONDO}; --error: {ERROR}; --error-fondo: {ERROR_FONDO}; --ok: {CORRECTO};
  --texto: {TEXTO}; --numeros: {NUMEROS};
  --radio: 6px;
}}

/* Base ------------------------------------------------------------------------------- */
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {{
  background: var(--papel); color: var(--tinta); font-family: var(--texto);
}}
[data-testid="stHeader"] {{ display: none; }}
[data-testid="stMainBlockContainer"] {{ max-width: 1400px; padding-top: 0; padding-bottom: 4rem; }}
h1, h2, h3, h4, [data-testid="stHeading"] :is(h1, h2, h3) {{
  font-family: var(--texto); font-weight: 600; letter-spacing: -0.005em; color: var(--tinta);
  text-wrap: balance;
}}
[data-testid="stHeading"] h2 {{ font-size: 1.35rem; }}
[data-testid="stHeading"] h3 {{ font-size: 1.1rem; }}
[data-testid="stCaptionContainer"], .stCaption {{ color: var(--tenue); }}
code, pre, [data-testid="stMetricValue"] {{ font-family: var(--numeros); }}
hr {{ border-color: var(--linea); }}
a {{ color: var(--bosque); }}
[data-testid="stMarkdownContainer"] :is(h1, h2, h3) a, [data-testid="stHeaderActionElements"] {{
  display: none !important;
}}

/* Botones ---------------------------------------------------------------------------- */
.stButton > button, .stDownloadButton > button {{
  border-radius: var(--radio); font-family: var(--texto); font-weight: 600;
  border: 1px solid var(--linea); color: var(--tinta); background: var(--sup);
  transition: background .12s, color .12s, border-color .12s, transform .06s;
}}
.stButton > button:hover, .stDownloadButton > button:hover {{
  border-color: var(--bosque); color: var(--bosque); background: var(--sup);
}}
.stButton > button:active, .stDownloadButton > button:active {{ transform: translateY(1px); }}
.stButton > button[kind="primary"] {{
  background: var(--bosque); color: #fff; border-color: var(--bosque);
}}
.stButton > button[kind="primary"]:hover {{
  background: var(--bosque-hover); border-color: var(--bosque-hover); color: #fff;
}}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {{
  outline: 3px solid var(--b500); outline-offset: 2px;
}}
.stButton > button:disabled {{ opacity: .5; }}

/* Entradas --------------------------------------------------------------------------- */
[data-testid="stWidgetLabel"] p {{ font-weight: 500; color: var(--tinta); font-size: 0.88rem; }}
[data-baseweb="input"], [data-baseweb="input"] > div, [data-baseweb="select"] > div,
[data-baseweb="base-input"] {{ border-radius: var(--radio); background: #fff; }}
[data-testid="stNumberInput"] input {{ font-family: var(--numeros); font-size: 0.95rem; }}
[data-testid="stSliderThumbValue"], [data-testid="stTickBarMin"], [data-testid="stTickBarMax"] {{
  font-family: var(--numeros);
}}

/* Contenedores de Streamlit ------------------------------------------------------------ */
[data-testid="stExpander"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: var(--radio);
}}
[data-testid="stExpander"] summary p {{ font-weight: 600; }}
[data-testid="stMetric"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: var(--radio);
  padding: 14px 16px;
}}
[data-testid="stMetricLabel"] p {{ color: var(--t2); font-weight: 500; font-size: 0.82rem; }}
[data-testid="stMetricValue"] {{ font-weight: 500; color: var(--tinta); font-size: 1.6rem; }}
[data-testid="stDataFrame"] {{ border: 1px solid var(--linea); border-radius: var(--radio); }}
[data-testid="stProgress"] [role="progressbar"] > div {{ background-color: var(--bosque); }}

/* Avisos ----------------------------------------------------------------------------- */
[data-testid="stAlert"] {{ border-radius: var(--radio); }}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {{
  background: var(--info-fondo); color: var(--info);
}}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {{
  background: var(--aviso-fondo); color: var(--aviso);
}}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {{
  background: var(--error-fondo); color: var(--error);
}}
div[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {{
  background: var(--b100); color: var(--bosque-hover);
}}

/* Selectores segmentados (radio horizontal) ------------------------------------------- */
{SEG} [role="radiogroup"] {{
  display: inline-flex; flex-direction: row; flex-wrap: wrap; gap: 2px; padding: 3px;
  background: var(--linea-suave); border-radius: var(--radio);
}}
{SEG} [role="radiogroup"] label {{
  padding: 6px 14px; border-radius: 4px; margin: 0; cursor: pointer;
}}
{SEG} [role="radiogroup"] label > div > div:first-child {{ display: none; }}
{SEG} [role="radiogroup"] label p {{ font-weight: 500; font-size: 0.88rem; color: var(--t2); }}
{SEG} [role="radiogroup"] label:has(input:checked) {{
  background: #fff; box-shadow: 0 1px 2px rgba(20, 32, 26, .14);
}}
{SEG} [role="radiogroup"] label:has(input:checked) p {{ color: var(--tinta); font-weight: 600; }}
.st-key-preajuste [role="radiogroup"] {{ display: grid; grid-template-columns: 1fr 1fr; }}
.st-key-preajuste [role="radiogroup"] label {{ justify-content: center; text-align: center; }}
.st-key-explorar_vista {{ margin-bottom: .4rem; }}

/* Barra de mando ----------------------------------------------------------------------- */
[data-testid="stLayoutWrapper"]:has(> .st-key-cabecera), .st-key-cabecera {{
  position: sticky; top: 0; z-index: 100;
}}
.st-key-cabecera {{
  background: var(--mando); padding: 0.65rem 0; margin-bottom: 0;
  box-shadow: 0 0 0 100vmax var(--mando); clip-path: inset(0 -100vmax);
}}
.k-marca {{ display: flex; align-items: center; gap: 10px; color: var(--mando-texto); }}
.k-marca svg {{ flex: none; }}
.k-marca b {{ font: 700 21px/1 var(--texto); letter-spacing: -0.01em; }}
.k-marca span {{
  display: block; font: 500 11.5px/1.25 var(--texto); color: var(--mando-tenue);
  white-space: nowrap;
}}
[class*="st-key-nav-"] button {{
  border: none; border-radius: var(--radio); background: transparent; color: var(--mando-tenue);
  font-weight: 500; padding: 0.4rem 0.7rem; min-height: 0; justify-content: flex-start;
}}
[class*="st-key-nav-"] button:hover {{
  background: rgba(255, 255, 255, .07); color: var(--mando-texto); border: none;
}}
[class*="st-key-nav-activo-"] button {{
  background: rgba(255, 255, 255, .11); color: #fff; font-weight: 600;
}}
[class*="st-key-nav-hecho-"] button {{ color: var(--mando-texto); }}
[class*="st-key-nav-"] button p {{
  display: inline-flex; align-items: center; gap: 0.55rem; font-size: 0.98rem; line-height: 1;
}}
[class*="st-key-nav-"]:is([class*="-zona"], [class*="-configurar"], [class*="-resultado"],
  [class*="-explorar"]) button p::before {{
  display: inline-flex; align-items: center; justify-content: center; box-sizing: border-box;
  flex: none; width: 1.55rem; height: 1.55rem; border: 1.5px solid currentColor;
  border-radius: 50%; font: 600 0.8rem/1 var(--numeros);
}}
[class*="st-key-nav-"][class*="-zona"] button p::before {{ content: "1"; }}
[class*="st-key-nav-"][class*="-configurar"] button p::before {{ content: "2"; }}
[class*="st-key-nav-"][class*="-resultado"] button p::before {{ content: "3"; }}
[class*="st-key-nav-"][class*="-explorar"] button p::before {{ content: "4"; }}
[class*="st-key-nav-hecho-"][class*="st-key-nav-"] button p::before {{
  content: "✓"; background: var(--b500); border-color: var(--b500); color: #fff;
}}
[class*="st-key-nav-activo-"][class*="st-key-nav-"] button p::before {{
  background: #fff; border-color: #fff; color: var(--mando);
}}
.st-key-nav-corridas button {{
  border: 1px solid var(--mando-linea); justify-content: center; color: var(--mando-texto);
}}
[class*="st-key-nav-"] button:disabled, [class*="st-key-nav-"] button:disabled p {{
  opacity: 1; background: transparent; color: rgba(163, 179, 170, .5) !important;
}}
[class*="st-key-nav-"] button:disabled {{ border-color: var(--mando-linea); }}

/* Franja de contexto -------------------------------------------------------------------- */
.k-franja {{
  display: flex; flex-wrap: wrap; align-items: center; gap: 6px 28px; padding: 10px 0 12px;
  border-bottom: 1px solid var(--linea); margin-bottom: 18px;
}}
.k-franja div {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
.k-franja small {{ font: 500 11.5px/1.2 var(--texto); color: var(--tenue); }}
.k-franja b {{ font: 500 13.5px/1.25 var(--texto); color: var(--tinta); }}
.k-franja .k-estado {{ margin-left: auto; }}
.k-estado {{
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px; border-radius: 99px;
  font: 600 12.5px/1.2 var(--texto); white-space: nowrap;
}}
.k-estado.ok {{ background: var(--b100); color: var(--bosque-hover); }}
.k-estado.aviso {{ background: var(--aviso-fondo); color: var(--aviso); }}
.k-estado.neutro {{ background: var(--linea-suave); color: var(--t2); }}

/* Titulares de página -------------------------------------------------------------------- */
.k-hero {{ margin: 4px 0 14px; }}
.k-eyebrow {{ font: 600 12px/1.2 var(--texto); color: var(--bosque); margin: 0 0 6px; }}
.k-hero h1 {{
  font: 600 30px/1.15 var(--texto); letter-spacing: -0.01em; margin: 0 0 6px; max-width: 920px;
}}
.k-hero p {{ color: var(--t2); font-size: 16px; max-width: 780px; margin: 0; }}

/* Paneles ---------------------------------------------------------------------------------- */
[class*="st-key-panel-"], [class*="st-key-tarjeta-"] {{
  background: var(--sup); border: 1px solid var(--linea); border-radius: var(--radio);
  padding: 18px 20px; gap: 0.55rem;
}}
.k-panel-cab {{ margin: 0 0 6px; }}
.k-panel-titulo {{ font: 600 17px/1.25 var(--texto); margin: 0; }}
.k-panel-texto {{ color: var(--t2); font-size: 14px; margin: 2px 0 0; }}
[class*="st-key-tarjeta-"] .stButton > button:disabled {{
  opacity: 1; color: var(--bosque); background: var(--b100); border-color: var(--b100);
}}

/* Tarjetas de plan ------------------------------------------------------------------------ */
[class*="st-key-tarjeta-"] .stButton {{ margin-top: 6px; }}
[class*="st-key-tarjeta-destacada-"] {{
  background: #fff; border: 2px solid var(--bosque); padding: 17px 19px;
}}
.k-plan-cab {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; }}
.k-plan-nombre {{ display: flex; align-items: center; gap: 8px; font-weight: 600; }}
.k-punto {{ width: 11px; height: 11px; border-radius: 50%; display: inline-block; flex: none; }}
.k-pildora {{
  white-space: nowrap; display: inline-block; padding: 3px 9px; border-radius: 99px;
  font: 600 11.5px var(--texto); background: var(--b100); color: var(--bosque-hover);
}}
.k-plan-texto {{ color: var(--t2); font-size: 13.5px; min-height: 40px; margin: 4px 0 2px; }}
.k-cifra {{ font: 500 32px/1 var(--numeros); margin: 8px 0 10px; color: var(--tinta); }}
.k-cifra small {{ font: 500 15px var(--texto); color: var(--t2); }}
.k-dato {{ display: flex; justify-content: space-between; gap: 12px; font-size: 13.5px;
  padding: 2px 0; }}
.k-dato span {{ color: var(--t2); }}
.k-dato b {{ font: 500 13.5px var(--numeros); }}

/* Cifras clave ---------------------------------------------------------------------------- */
.k-cifras {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 0; border: 1px solid var(--linea); border-radius: var(--radio); background: var(--sup); }}
.k-cifras > div {{ padding: 14px 18px; border-left: 1px solid var(--linea-suave); }}
.k-cifras > div:first-child {{ border-left: none; }}
.k-cifras small {{ display: block; font: 500 12.5px/1.3 var(--texto); color: var(--t2); }}
.k-cifras b {{ display: block; font: 500 26px/1.15 var(--numeros); margin-top: 4px; }}
.k-cifras b em {{ font: 500 14px var(--texto); font-style: normal; color: var(--t2); }}
.k-cifras .bien b {{ color: var(--bosque); }}

/* Tabla comparativa ----------------------------------------------------------------------- */
.k-tabla {{ width: 100%; border-collapse: collapse; font-size: 14px; background: var(--sup);
  border: 1px solid var(--linea); border-radius: var(--radio); overflow: hidden; }}
.k-tabla th, .k-tabla td {{ padding: 9px 14px; text-align: right; }}
.k-tabla th:first-child, .k-tabla td:first-child {{ text-align: left; }}
.k-tabla thead th {{ font-weight: 600; background: var(--linea-suave); color: var(--tinta); }}
.k-tabla thead th .k-punto {{ margin-right: 6px; }}
.k-tabla tbody tr + tr td {{ border-top: 1px solid var(--linea-suave); }}
.k-tabla td {{ font-family: var(--numeros); font-size: 13.5px; }}
.k-tabla td:first-child {{ font-family: var(--texto); color: var(--t2); }}
.k-tabla td:first-child small {{ display: block; color: var(--tenue); font-size: 12px; }}
.k-tabla td.mejor {{ font-weight: 600; color: var(--bosque); }}
.k-tabla th.elegido, .k-tabla td.elegido {{ background: rgba(29, 106, 72, .06); }}

/* Revisión antes de ejecutar --------------------------------------------------------------- */
.k-revision {{ display: flex; flex-direction: column; gap: 10px; margin: 6px 0 4px; }}
.k-revision > div {{ display: grid; grid-template-columns: 22px 1fr; gap: 10px; }}
.k-revision i {{
  font-style: normal; width: 20px; height: 20px; border-radius: 50%; display: grid;
  place-items: center; font: 700 12px/1 var(--texto); margin-top: 1px;
}}
.k-revision .ok i {{ background: var(--b100); color: var(--bosque); }}
.k-revision .aviso i {{ background: var(--aviso-fondo); color: var(--aviso); }}
.k-revision .error i {{ background: var(--error-fondo); color: var(--error); }}
.k-revision .info i {{ background: var(--info-fondo); color: var(--info); }}
.k-revision b {{ font-weight: 600; font-size: 14px; display: block; }}
.k-revision span {{ color: var(--t2); font-size: 13px; }}

/* Resumen, etapas y barras ----------------------------------------------------------------- */
.k-resumen {{ display: flex; flex-direction: column; gap: 4px; margin: 6px 0; padding: 10px 0;
  border-top: 1px solid var(--linea-suave); border-bottom: 1px solid var(--linea-suave); }}
.k-resumen .k-dato b {{ font: 500 13px var(--texto); text-align: right; }}
.k-etapas {{ margin: 18px 0; }}
.k-etapa {{ display: flex; align-items: center; gap: 12px; font-size: 15px; padding: 7px 0; }}
.k-etapa i {{
  font-style: normal; width: 22px; height: 22px; border-radius: 50%; display: grid;
  place-items: center; font: 600 12px/1 var(--numeros); flex: none;
  border: 1.5px solid var(--linea); color: var(--tenue);
}}
.k-etapa.hecha i {{ background: var(--b500); border-color: var(--b500); color: #fff; }}
.k-etapa.activa {{ font-weight: 600; }}
.k-etapa.activa i {{ background: #fff; border: 2px solid var(--bosque); color: var(--bosque); }}
.k-etapa.espera {{ color: var(--tenue); }}
.k-barras {{ background: var(--sup); border: 1px solid var(--linea); border-radius: var(--radio);
  padding: 18px 20px; }}
.k-barras h3 {{ font: 600 17px/1.25 var(--texto); margin: 0; }}
.k-barras p {{ color: var(--t2); font-size: 13.5px; margin: 2px 0 8px; }}
.k-barra {{
  display: grid; grid-template-columns: minmax(130px, 230px) 1fr 74px; align-items: center;
  gap: 12px; font-size: 14px; margin: 8px 0;
}}
.k-barra i {{ height: 14px; border-radius: 3px; display: block; min-width: 2px; }}
.k-barra b {{ font: 500 13.5px var(--numeros); text-align: right; }}
.k-rosa {{ display: flex; justify-content: center; }}
.st-key-aviso-cambios {{ gap: 0.4rem; margin-bottom: 0.6rem; }}
.st-key-ejecutar button {{ padding: 0.7rem 1rem; font-size: 1rem; }}
.st-key-borrar button {{ color: var(--t2); }}

/* Pantallas angostas ----------------------------------------------------------------------- */
@media (max-width: 900px) {{
  .k-marca span {{ white-space: normal; }}
  .k-hero h1 {{ font-size: 24px; }}
  .k-cifra {{ font-size: 26px; }}
  .k-barra {{ grid-template-columns: minmax(90px, 140px) 1fr 60px; }}
  .k-franja .k-estado {{ margin-left: 0; }}
  [data-testid="stMainBlockContainer"] {{ padding-left: 1rem; padding-right: 1rem; }}
}}
/* Con una sola columna la barra ocuparía media pantalla: ahí deja de ser fija. */
@media (max-width: 640px) {{
  [data-testid="stLayoutWrapper"]:has(> .st-key-cabecera), .st-key-cabecera {{ position: static; }}
}}
@media (prefers-reduced-motion: reduce) {{
  .stButton > button, .stDownloadButton > button {{ transition: none; }}
}}
"""


def aplicar() -> None:
    """Inyecta la hoja de estilos en la página. Se llama una vez por carga, al principio."""
    import streamlit as st

    st.markdown(f"<style>{css()}</style>", unsafe_allow_html=True)


# --- Barra de mando y franja de contexto ---------------------------------------------------


def marca_html() -> str:
    """El logo con el nombre y lo que hace, a la izquierda de la barra de mando."""
    return (
        f'<div class="k-marca">{logo_svg(32, "kc", verde=BOSQUE_500)}'
        "<div><b>Kanan</b><span>Planeación de brechas cortafuego</span></div></div>"
    )


def franja_html(datos: list[tuple[str, str]], estado: tuple[str, str] | None = None) -> str:
    """Contexto que se ve en toda la app: pares (dato, valor) y el estado de la corrida.

    ``estado`` es (clase, texto) con clase ``ok``, ``aviso`` o ``neutro``.
    """
    items = "".join(f"<div><small>{escape(n)}</small><b>{escape(v)}</b></div>" for n, v in datos)
    marca = (f'<span class="k-estado {escape(estado[0])}">{escape(estado[1])}</span>'
             if estado else "")  # fmt: skip
    return f'<div class="k-franja">{items}{marca}</div>'


def rosa_de_vientos_html(desde: float, hasta: float, tamano: int = 210) -> str:
    """Rosa de los vientos con el sector hacia el que sopla el viento y una flecha al centro de él.

    0° es norte y 90° este, en sentido horario. El rango puede cruzar el norte (de 300° a 60°).
    """
    centro, radio = 100.0, 80.0

    def punto(azimut: float, r: float = radio) -> tuple[float, float]:
        t = math.radians(azimut)
        return centro + r * math.sin(t), centro - r * math.cos(t)

    def texto(azimut: float) -> str:
        x, y = punto(azimut)
        return f"{x:.1f},{y:.1f}"

    abertura = (hasta - desde) % 360 or (360 if hasta != desde else 0)
    if abertura >= 360:
        sector = (f'<circle cx="100" cy="100" r="80" fill="{BRASA}" fill-opacity=".18" '
                  f'stroke="{BRASA}" stroke-width="2"/>')  # fmt: skip
    elif abertura > 0:
        grande = 1 if abertura > 180 else 0
        sector = (f'<path d="M100 100L{texto(desde)}A80 80 0 {grande} 1 {texto(hasta)}Z" '
                  f'fill="{BRASA}" fill-opacity=".18" stroke="{BRASA}" stroke-width="2" '
                  'stroke-linejoin="round"/>')  # fmt: skip
    else:
        sector = ""
    flecha = ""
    if 0 < abertura < 360 or abertura == 0:
        medio = (desde + abertura / 2) % 360
        (x1, y1), (x2, y2) = punto(medio + 180, 30), punto(medio, 62)
        flecha = (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                  f'stroke="{BRASA}" stroke-width="4" stroke-linecap="round" '
                  'marker-end="url(#k-punta)"/>')  # fmt: skip
    descripcion = (f"Rosa de los vientos: el viento sopla hacia el sector de {desde:.0f} a "
                   f"{hasta:.0f} grados")  # fmt: skip
    return (
        f'<div class="k-rosa"><svg viewBox="0 0 200 200" role="img" '
        f'aria-label="{escape(descripcion)}" '
        f'style="width:{tamano}px;height:{tamano}px;max-width:100%">'
        f'<defs><marker id="k-punta" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="3.2" '
        f'markerHeight="3.2" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" '
        f'fill="{BRASA}"/></marker></defs>'
        f'<circle cx="100" cy="100" r="80" fill="#fff" stroke="{LINEA}" stroke-width="1.5"/>'
        f'<circle cx="100" cy="100" r="40" fill="none" stroke="{LINEA_SUAVE}"/>{sector}'
        f'<path d="M100 22V178M22 100H178" stroke="{LINEA_SUAVE}"/>{flecha}'
        f'<g font-family="IBM Plex Sans,sans-serif" font-size="13" font-weight="600" '
        f'fill="{TINTA_2}" text-anchor="middle"><text x="100" y="15">N</text>'
        '<text x="100" y="196">S</text><text x="190" y="105">E</text>'
        '<text x="10" y="105">O</text></g></svg></div>'
    )


# --- Piezas de las páginas -------------------------------------------------------------------


def _pesos(valor: float, decimales: int = 0) -> str:
    return f"${valor:,.{decimales}f}"


def portada_html(eyebrow: str, titular: str, texto: str = "") -> str:
    """Titular de una página: una línea de contexto opcional, la conclusión y su explicación."""
    arriba = f'<div class="k-eyebrow">{escape(eyebrow)}</div>' if eyebrow else ""
    abajo = f"<p>{escape(texto)}</p>" if texto else ""
    return f'<div class="k-hero">{arriba}<h1>{escape(titular)}</h1>{abajo}</div>'


def panel_titulo_html(titulo: str, texto: str = "") -> str:
    """Título y frase de un panel (más chicos que los de la página)."""
    abajo = f'<div class="k-panel-texto">{escape(texto)}</div>' if texto else ""
    titulo_html = f'<div class="k-panel-titulo">{escape(titulo)}</div>'
    return f'<div class="k-panel-cab">{titulo_html}{abajo}</div>'


def resumen_html(filas: list[tuple[str, str]]) -> str:
    """Datos en dos columnas: nombre a la izquierda y valor a la derecha."""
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


MARCAS_REVISION = {"ok": "✓", "aviso": "!", "error": "×", "info": "i"}


def revision_html(items: list[tuple[str, str, str]]) -> str:
    """Revisión antes de ejecutar: (nivel, título, detalle), nivel ok, aviso, error o info."""
    filas = "".join(
        f'<div class="{escape(nivel)}"><i>{MARCAS_REVISION.get(nivel, "·")}</i>'
        f"<div><b>{escape(titulo)}</b><span>{escape(detalle)}</span></div></div>"
        for nivel, titulo, detalle in items
    )
    return f'<div class="k-revision">{filas}</div>'


def cifras_html(cifras: list[tuple[str, str, str, bool]]) -> str:
    """Fila de cifras clave: (etiqueta, valor, unidad, resaltar)."""
    celdas = "".join(
        f'<div class="{"bien" if resaltar else ""}"><small>{escape(etiqueta)}</small>'
        f"<b>{escape(valor)} <em>{escape(unidad)}</em></b></div>"
        for etiqueta, valor, unidad, resaltar in cifras
    )
    return f'<div class="k-cifras">{celdas}</div>'


def tarjeta_plan_html(
    nombre: str, color: str, descripcion: str, area_ha: float, reduccion: float, costo: float,
    pildora: str | None = None, compacta: bool = False, presupuesto: float | None = None,
) -> str:  # fmt: skip
    """Contenido de la tarjeta de un plan; el botón que lo elige lo pone Streamlit debajo."""
    marca = f'<span class="k-pildora">{escape(pildora)}</span>' if pildora else ""
    texto = "" if compacta else f'<div class="k-plan-texto">{escape(descripcion)}</div>'
    uso = (f'<div class="k-dato"><span>Del presupuesto</span><b>{costo / presupuesto:.0%}</b>'
           "</div>" if presupuesto else "")  # fmt: skip
    return (
        f'<div class="k-plan-cab"><span class="k-plan-nombre"><i class="k-punto" '
        f'style="background:{color}"></i>{escape(nombre)}</span>{marca}</div>{texto}'
        f'<div class="k-cifra">{area_ha:,.0f} <small>ha</small></div>'
        f'<div class="k-dato"><span>Reducción</span><b>{reduccion:.1%}</b></div>'
        f'<div class="k-dato"><span>Costo</span><b>{_pesos(costo)}</b></div>{uso}'
    )


def tabla_html(
    columnas: list[tuple[str, str]], filas: list[tuple[str, str, list[str], int | None]],
    elegida: int | None = None,
) -> str:  # fmt: skip
    """Tabla comparativa con una columna por plan.

    ``columnas`` son (nombre, color); ``filas`` son (dato, nota, valores, índice del mejor).
    ``elegida`` sombrea la columna del plan elegido.
    """

    def clase(i: int, mejor: int | None) -> str:
        nombres = [n for n, si in (("mejor", i == mejor), ("elegido", i == elegida)) if si]
        return f' class="{" ".join(nombres)}"' if nombres else ""

    cabeza = "".join(
        f'<th{clase(i, None)}><i class="k-punto" style="background:{color}"></i>'
        f"{escape(nombre)}</th>"
        for i, (nombre, color) in enumerate(columnas)
    )
    cuerpo = "".join(
        f"<tr><td>{escape(dato)}{f'<small>{escape(nota)}</small>' if nota else ''}</td>"
        + "".join(f"<td{clase(i, mejor)}>{escape(v)}</td>" for i, v in enumerate(valores))
        + "</tr>"
        for dato, nota, valores, mejor in filas
    )
    return (
        f'<table class="k-tabla"><thead><tr><th></th>{cabeza}</tr></thead>'
        f"<tbody>{cuerpo}</tbody></table>"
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
