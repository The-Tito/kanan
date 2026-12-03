"""Aspecto de la aplicación: paleta «Bosque y brasa», tipografía, logo y hoja de estilos.

Solo cambia cómo se ve la app. Streamlit recibe los colores base por las opciones con las que
``kanan app`` lo lanza (``OPCIONES_STREAMLIT``); lo que el tema de Streamlit no alcanza (tipografía,
tarjetas, píldoras, la barra lateral) lo pone la hoja de estilos de ``css()``, que ``aplicar``
inyecta en cada carga de la página.

Este módulo no importa Streamlit al cargarse: el comando ``kanan app`` lee de aquí las opciones del
tema antes de que Streamlit esté en marcha.
"""

from __future__ import annotations

from functools import lru_cache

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

/* Selector de secciones (radio horizontal con clave «seccion») ------------------------- */
.st-key-seccion [role="radiogroup"] {{
  display: inline-flex; flex-direction: row; gap: 3px; padding: 3px; background: #ECE8DB;
  border-radius: 10px;
  flex-wrap: wrap;
}}
.st-key-seccion [role="radiogroup"] label {{
  padding: 7px 16px; border-radius: 8px; margin: 0; color: var(--t2); cursor: pointer;
}}
.st-key-seccion [role="radiogroup"] label > div > div:first-child {{ display: none; }}
.st-key-seccion [role="radiogroup"] label p {{ font-weight: 500; font-size: 0.9rem; }}
.st-key-seccion [role="radiogroup"] label:has(input:checked) {{
  background: #fff; box-shadow: 0 1px 2px #0002;
}}
.st-key-seccion [role="radiogroup"] label:has(input:checked) p {{
  color: var(--bosque); font-weight: 600;
}}

/* Cabecera ---------------------------------------------------------------------------- */
.k-cabecera {{
  display: flex; align-items: center; gap: 24px; flex-wrap: wrap; padding: 4px 0 18px;
  border-bottom: 1px solid var(--linea); margin-bottom: 18px;
}}
.k-marca {{
  display: flex; align-items: center; gap: 10px; font: 600 28px/1 var(--titulos);
  letter-spacing: -0.02em; color: var(--tinta);
}}
.k-marca small {{
  font: 400 13px/1.2 var(--texto); letter-spacing: 0; color: var(--t2); margin-left: 4px;
}}
.k-pasos {{ display: flex; gap: 4px; flex: 1; flex-wrap: wrap; }}
.k-paso {{
  display: flex; align-items: center; gap: 8px; padding: 7px 14px; border-radius: 999px;
  font: 500 14px var(--texto); color: var(--t2);
}}
.k-paso i {{
  font-style: normal; width: 22px; height: 22px; border-radius: 50%; background: var(--linea);
  color: var(--tinta); display: grid; place-items: center; font-size: 12px; font-weight: 600;
}}
.k-paso.activo {{ background: var(--b100); color: var(--bosque); font-weight: 600; }}
.k-paso.activo i {{ background: var(--bosque); color: #fff; }}
.k-paso.hecho i {{ background: var(--b500); color: #fff; }}

/* Panel «Tu corrida» -------------------------------------------------------------------- */
.k-panel-titulo {{
  font: 600 24px/1.1 var(--titulos); letter-spacing: -0.01em; color: var(--tinta);
  margin: 0 0 2px;
}}
.st-key-preajuste [role="radiogroup"] {{
  display: flex; flex-direction: row; gap: 3px; padding: 3px; background: #ECE8DB;
  border-radius: 10px;
}}
.st-key-preajuste [role="radiogroup"] > div {{ flex: 1; }}
.st-key-preajuste [role="radiogroup"] label {{
  width: 100%; justify-content: center; padding: 7px 8px; border-radius: 8px; margin: 0;
  text-align: center; cursor: pointer;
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
"""


def aplicar() -> None:
    """Inyecta la hoja de estilos en la página. Se llama una vez por carga, al principio."""
    import streamlit as st

    st.markdown(f"<style>{css()}</style>", unsafe_allow_html=True)


# --- Cabecera ----------------------------------------------------------------------------
PASOS = ("Zona", "Configurar", "Resultado", "Explorar")
# Paso al que pertenece cada sección. «Evolución» y «Datos» completan el resultado.
_PASO_DE_SECCION = {
    "Resultado": 2,
    "Explorar planes": 3,
    "Evolución": 2,
    "Zona de estudio": 0,
    "Datos": 2,
}


def paso_activo(hay_resultado: bool, seccion: str | None) -> int:
    """Índice del paso en curso: sin resultado se está configurando; con él, manda la sección."""
    if not hay_resultado:
        return 1
    return _PASO_DE_SECCION.get(seccion or "Resultado", 2)


def pasos_html(activo: int) -> str:
    """Indicador de pasos: los anteriores al activo van marcados como hechos."""
    piezas = []
    for i, nombre in enumerate(PASOS):
        estado = "activo" if i == activo else "hecho" if i < activo else ""
        marca = "✓" if i < activo else str(i + 1)
        piezas.append(f'<span class="k-paso {estado}"><i>{marca}</i>{nombre}</span>')
    return f'<nav class="k-pasos" aria-label="Pasos">{"".join(piezas)}</nav>'


def cabecera_html(hay_resultado: bool, seccion: str | None) -> str:
    activo = paso_activo(hay_resultado, seccion)
    return (
        '<div class="k-cabecera"><div class="k-marca">'
        f"{logo_svg(34, 'kc')}<span>Kanan</span></div>{pasos_html(activo)}</div>"
    )


def cabecera(hay_resultado: bool, seccion: str | None) -> None:
    import streamlit as st

    st.markdown(cabecera_html(hay_resultado, seccion), unsafe_allow_html=True)
