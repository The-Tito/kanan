"""Aplicación interactiva de Kanan.

Se abre con ``kanan app``. Guía la corrida en cuatro pasos (ver ADR 022):

1. **Zona**: dónde se trabaja y cómo es el terreno.
2. **Parámetros**: recursos, condiciones de incendio y ajustes del algoritmo, con una revisión
   de lo elegido antes de ejecutar.
3. **Planes**: lo que hace falta para decidir entre los tres planes de Kanan (comparación, mapa,
   ficha de brechas, prueba con un incendio y probabilidad de quema).
4. **Análisis**: lo que explica al algoritmo (frente de Pareto, evolución, validación y datos).

Esta capa no calcula nada propio: llama a ``aplicacion.corrida``, dibuja con ``salidas`` y
traduce a lenguaje de campo con ``interfaz.lectura``. Lo elegido vive en el estado de la sesión
y ``interfaz.estado`` lo convierte en ``Config``. Los identificadores internos de los pasos
(``zona``, ``configurar``, ``resultado`` y ``explorar``) no cambiaron con los nombres visibles.
"""

from __future__ import annotations

import csv
import io
import time

import altair as alt
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from kanan.aplicacion.corrida import (
    AL_AZAR,
    SIN_BRECHAS,
    ResultadoCorrida,
    ejecutar,
    filas_planes_elegidos,
    nombre_kanan,
)
from kanan.config import Config, ConfigMapa, limites_zona
from kanan.dominio.capas import aviso_poco_valor
from kanan.dominio.fuentes import construir_mapa
from kanan.dominio.mapa import ErrorDeMapa
from kanan.dominio.mapa_inegi import ZONAS_CHIAPAS
from kanan.dominio.plan import TrazadorBrechas
from kanan.interfaz import estado, lectura, tema
from kanan.interfaz.estado import (
    ESTILOS_MAPA,
    FUENTES_MAPA,
    OTRA_ZONA,
    PREAJUSTES,
    VISTAS_EXPLORAR,
)
from kanan.interfaz.selector_zona import leer_eleccion, selector_zona
from kanan.optimizacion.aptitud import AREA, COSTO, ETIQUETAS, OBJETIVOS
from kanan.optimizacion.seleccion import EQUILIBRADO, MENOR_AREA, MENOR_COSTO
from kanan.salidas import estilo, graficas, mapas, tablas
from kanan.salidas.reporte import vista_de_zona

# Velocidades de la reproducción de un incendio: (pausa en segundos después de cada cuadro,
# múltiplo de pasos que avanza cada cuadro). (Comentario y no cadena suelta: Streamlit muestra
# en la página las cadenas sueltas del guion.)
VELOCIDADES = {"Lenta": (0.8, 1), "Normal": (0.3, 2), "Rápida": (0.1, 4),
               "Muy rápida": (0.0, 8)}  # fmt: skip
MAX_CUADROS_REPRODUCCION = 60
MAX_CORRIDAS_GUARDADAS = 6
OTRO_PLAN = "Otro plan del frente"
SELECCIONADO = "Seleccionado"

PASOS = (("zona", "Zona"), ("configurar", "Parámetros"),
         ("resultado", "Planes"), ("explorar", "Análisis"))  # fmt: skip

# Los tres planes de Kanan con el nombre y la frase que la persona ve (en el orden de las
# tarjetas). Las claves y los nombres técnicos siguen siendo los del algoritmo.
NOMBRES_VISTA = {MENOR_AREA: "Más protección", EQUILIBRADO: "Más equilibrado",
                 MENOR_COSTO: "Más barato"}  # fmt: skip
FRASES_PLAN = {
    MENOR_AREA: "Cuando proteger el bosque importa más que cuánto se gasta.",
    EQUILIBRADO: "Un punto medio: protege lo importante sin llegar al gasto máximo.",
    MENOR_COSTO: "Cuando importa gastar y desmontar lo menos posible.",
}
ORDEN_TARJETAS = (MENOR_AREA, EQUILIBRADO, MENOR_COSTO)
ETAPAS_CORRIDA = (
    "Mapa de la zona listo",
    "Incendios de entrenamiento generados",
    "Evolucionando los planes de brechas",
    "Probando contra incendios nuevos y comparando con otros métodos",
)
# Encabezados de la ficha de brechas en pantalla (el CSV conserva los nombres cortos).
COLUMNAS_FICHA = {
    "brecha": "Brecha", "inicio_este_km": "Inicio · este (km)",
    "inicio_sur_km": "Inicio · sur (km)", "fin_este_km": "Fin · este (km)",
    "fin_sur_km": "Fin · sur (km)", "rumbo_grados": "Rumbo (°)", "rumbo": "Rumbo",
    "longitud_m": "Longitud (m)", "celdas": "Celdas", "costo": "Costo ($)",
    "inicio_latitud": "Inicio · lat", "inicio_longitud": "Inicio · lon",
    "fin_latitud": "Fin · lat", "fin_longitud": "Fin · lon",
}  # fmt: skip


def mostrar(figura) -> None:
    """Muestra una figura de matplotlib y la libera."""
    st.pyplot(figura, width="stretch")
    plt.close(figura)


def png_de(figura) -> bytes:
    """La figura como PNG, con los mismos ajustes con los que Streamlit dibuja una figura."""
    salida = io.BytesIO()
    figura.savefig(salida, format="png", dpi=200, bbox_inches="tight")
    plt.close(figura)
    return salida.getvalue()


def a_csv(filas: list[tablas.Fila]) -> str:
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, fieldnames=list(filas[0]))
    escritor.writeheader()
    escritor.writerows(filas)
    return salida.getvalue()


def html(texto: str) -> None:
    st.markdown(texto, unsafe_allow_html=True)


def clave_de_plan(nombre_metodo: str, resultado: ResultadoCorrida) -> str | None:
    """Clave del plan de Kanan que lleva ese nombre en la comparación (None si es otro método)."""
    return next((c for c in resultado.elegidos if nombre_kanan(c) == nombre_metodo), None)


def nombre_visible(nombre_metodo: str, resultado: ResultadoCorrida) -> str:
    """El nombre de un método en la comparación, con los planes de Kanan en lenguaje de la app."""
    clave = clave_de_plan(nombre_metodo, resultado)
    return nombre_metodo if clave is None else f"Kanan · {NOMBRES_VISTA[clave].lower()}"


def colores_de_planes(resultado: ResultadoCorrida) -> dict[str, str]:
    return dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))


def nombre_de_plan(resultado: ResultadoCorrida, plan: int) -> str:
    """«Más protección» para los planes que elige Kanan; «Plan 12» para los demás del frente."""
    clave = next((c for c, i in resultado.elegidos.items() if i == plan), None)
    return NOMBRES_VISTA[clave] if clave else f"Plan {plan} del frente"


def nombre_de_zona(config: Config) -> str:
    if config.mapa.tipo != "inegi":
        return f"Mapa sintético · semilla {config.mapa.semilla}"
    zona = st.session_state.get("zona", "")
    if zona == OTRA_ZONA:
        return f"Chiapas · {config.mapa.latitud:.3f}, {config.mapa.longitud:.3f}"
    return f"Chiapas · {zona}"


def viento_corto(config: Config) -> str:
    e = config.escenarios
    viento = lectura.describir_viento(e.viento_dir_min, e.viento_dir_max, e.viento_vel_min,
                                      e.viento_vel_max)  # fmt: skip
    velocidad = (f"{e.viento_vel_min:g} m/s" if e.viento_vel_min == e.viento_vel_max
                 else f"{e.viento_vel_min:g}–{e.viento_vel_max:g} m/s")  # fmt: skip
    rumbo = "en cualquier dirección" if viento.abertura >= 360 else f"hacia el {viento.hacia}"
    return f"{rumbo} · {velocidad}"


# --- Navegación y estado ----------------------------------------------------------------


def ir_a(paso: str) -> None:
    st.session_state["paso"] = paso


def pedir_ejecucion() -> None:
    st.session_state["ejecutando"] = True
    st.session_state["error_corrida"] = None


def olvidar_corrida_mostrada() -> None:
    for clave in ("plan_elegido", "plan_pendiente", "ultimo_clic", "reproduciendo"):
        st.session_state.pop(clave, None)
    st.session_state["cache"] = {}


def borrar_resultados() -> None:
    """Olvida la corrida mostrada, para empezar de cero con otra zona o configuración."""
    olvidar_corrida_mostrada()
    for clave in ("resultado", "cache", "corrida_actual"):
        st.session_state.pop(clave, None)
    st.session_state["paso"] = "zona"


def elegir_plan(indice: int) -> None:
    st.session_state["plan_elegido"] = indice


def ver_en_planes(indice: int) -> None:
    """Lleva un plan del frente a «Planes» (se ejecuta antes de dibujar la página)."""
    st.session_state["plan_elegido"] = indice
    st.session_state["paso"] = "resultado"


def plan_elegido(resultado: ResultadoCorrida) -> int:
    """El plan que se está viendo; al abrir una corrida, el de más protección."""
    return int(st.session_state.setdefault("plan_elegido", resultado.elegidos[MENOR_AREA]))


def guardar_corrida(resultado: ResultadoCorrida) -> None:
    """La corrida queda en el historial de la sesión y pasa a ser la que se muestra."""
    historial = st.session_state.setdefault("historial", [])
    numero = st.session_state.get("siguiente_corrida", 0) + 1
    st.session_state["siguiente_corrida"] = numero
    historial.append({"id": numero, "nombre": f"Corrida {numero}", "resultado": resultado})
    del historial[:-MAX_CORRIDAS_GUARDADAS]
    olvidar_corrida_mostrada()
    st.session_state["corrida_actual"] = numero
    st.session_state["resultado"] = resultado


def abrir_corrida(numero: int) -> None:
    for corrida in st.session_state.get("historial", []):
        if corrida["id"] == numero:
            olvidar_corrida_mostrada()
            st.session_state["resultado"] = corrida["resultado"]
            st.session_state["corrida_actual"] = numero
            st.session_state["paso"] = "resultado"


# --- Barra de mando, franja de contexto y avisos ------------------------------------------


def cabecera(paso: str, hay_resultado: bool, n_corridas: int, bloqueada: bool = False) -> None:
    """Logo, los cuatro pasos y el acceso a las corridas; queda fija al bajar por la página."""
    ids = [p for p, _ in PASOS]
    activo = ids.index(paso) if paso in ids else None
    with st.container(key="cabecera"):
        columnas = st.columns([1.95, 0.85, 1.1, 0.85, 0.95, 0.08, 1.02], vertical_alignment="center")
        with columnas[0]:
            html(tema.marca_html())
        for columna, (i, (id_paso, nombre)) in zip(columnas[1:5], enumerate(PASOS), strict=True):
            hecho = (activo is not None and i < activo) or (hay_resultado and i < 2 and i != activo)
            situacion = "activo" if i == activo else "hecho" if hecho else "pendiente"
            # El número o la palomita del círculo los pone la hoja de estilos según la clave.
            columna.button(nombre, key=f"nav-{situacion}-{id_paso}",
                           on_click=ir_a, args=(id_paso,), width="stretch",
                           disabled=bloqueada or (i >= 2 and not hay_resultado))  # fmt: skip
        etiqueta = f"Corridas · {n_corridas}" if n_corridas else "Corridas"
        columnas[6].button(etiqueta, key="nav-corridas", on_click=ir_a, args=("corridas",),
                           width="stretch", disabled=bloqueada or not n_corridas)  # fmt: skip


def franja(config: Config, resultado: ResultadoCorrida | None, ejecutando: bool) -> None:
    """Qué se eligió y si la corrida que se ve sigue al día; está en todas las páginas."""
    b = config.brechas
    datos = [
        ("Zona", nombre_de_zona(config)),
        ("Presupuesto", f"${b.presupuesto:,.0f}"),
        ("Brechas", f"{b.k} de {b.longitud_min_m:,.0f} a {b.longitud_max_m:,.0f} m"),
        ("Viento", viento_corto(config)),
    ]
    numero = st.session_state.get("corrida_actual")
    if ejecutando:
        situacion = ("neutro", "Ejecutando…")
    elif resultado is None:
        situacion = ("neutro", "Sin corrida")
    elif estado.cambios_pendientes(resultado.sistema.config, config):
        situacion = ("aviso", f"Corrida {numero} · cambios sin ejecutar")
    else:
        situacion = ("ok", f"Corrida {numero} · al día")
    html(tema.franja_html(datos, situacion))


def aviso_de_cambios(resultado: ResultadoCorrida, config: Config) -> None:
    """Avisa cuando lo elegido ya no corresponde a la corrida que se está viendo."""
    frases = estado.cambios_pendientes(resultado.sistema.config, config)
    if not frases:
        return
    texto = "**Cambios sin ejecutar.** "
    if resultado.sistema.config.mapa != config.mapa:
        texto += "Estos resultados son de otro mapa que el elegido ahora. "
    texto += f"Cambiaste {', '.join(frases)}. Lo que ves corresponde a la corrida anterior."
    with st.container(key="aviso-cambios"):
        st.warning(texto)
        st.button("Actualizar resultado", key="actualizar", on_click=pedir_ejecucion,
                  type="primary")  # fmt: skip


def selector_estilo_mapa() -> bool:
    """Cuadrícula (el dibujo de siempre) o Suave (la misma información, más estética).

    Devuelve ``True`` si se eligió Suave. Solo cambia cómo se pinta: las cifras salen de celdas.
    """
    st.radio("Vista del mapa", ESTILOS_MAPA, key="estilo_mapa", horizontal=True)
    suave = st.session_state["estilo_mapa"] == "Suave"
    if suave:
        st.caption("Vista ilustrativa de las mismas celdas: el cálculo usa celdas de 100 m.")
    return suave


# --- Paso 1: zona -----------------------------------------------------------------------


@st.cache_resource(show_spinner="Cargando el mapa…")
def mapa_de(config_mapa: ConfigMapa):
    """El mapa se arma una vez por configuración; con INEGI evita repetir las consultas."""
    return construir_mapa(config_mapa)


def elegir_zona_en_el_mapa() -> None:
    """Pasa lo elegido en el mapa a los campos de la zona (se ejecuta antes de dibujar)."""
    eleccion = leer_eleccion(st.session_state.get("selector_zona"), Config().mapa)
    if eleccion is None:
        return
    longitud, latitud, zona = eleccion
    if zona not in ZONAS_CHIAPAS:
        zona = OTRA_ZONA
    else:
        longitud, latitud = ZONAS_CHIAPAS[zona]
    st.session_state["zona"] = zona
    st.session_state[f"longitud-{zona}"] = longitud
    st.session_state[f"latitud-{zona}"] = latitud


def controles_de_zona(config: Config) -> None:
    """Fuente del mapa y, con INEGI, la zona de Chiapas y sus coordenadas."""
    st.radio("Fuente del mapa", list(FUENTES_MAPA), key="fuente_mapa", horizontal=True)
    if config.mapa.tipo != "inegi":
        st.number_input("Semilla del mapa", 0, 999_999, key="semilla_mapa",
                        help="Cambia el mapa sintético que se genera.")  # fmt: skip
        return
    zona = st.selectbox("Zona de Chiapas", [*ZONAS_CHIAPAS, OTRA_ZONA], key="zona")
    izquierda, derecha = st.columns(2)
    izquierda.number_input("Longitud (centro)", -94.14, -90.37, step=0.01, format="%.4f",
                           key=f"longitud-{zona}")  # fmt: skip
    derecha.number_input("Latitud (centro)", 14.53, 17.98, step=0.01, format="%.4f",
                         key=f"latitud-{zona}")  # fmt: skip
    st.caption("Datos de INEGI de una zona de 8 × 8 km. Los tipos de vegetación son una "
               "asignación aproximada a los del catálogo; los ríos son las corrientes perennes "
               "de escala 1:250 000. La primera consulta de cada zona necesita internet.")  # fmt: skip


def pagina_zona(config: Config) -> None:
    html(tema.portada_html(
        "", "Zona de trabajo",
        "Elige dónde abrir brechas cortafuego. Kanan propone dónde trazarlas con un presupuesto "
        "limitado y las prueba contra cientos de incendios simulados.",
    ))  # fmt: skip
    mapa, error = None, None
    try:
        mapa = mapa_de(config.mapa)
    except (ErrorDeMapa, ValueError) as e:
        error = str(e)

    controles, vista = st.columns([1, 2.1], gap="medium")
    with controles, st.container(key="panel-zona"):
        html(tema.panel_titulo_html("Fuente y ubicación"))
        controles_de_zona(config)
        suave = selector_estilo_mapa()
        if mapa is not None:
            filas, columnas = mapa.forma
            html(tema.resumen_html([
                ("Superficie", f"{mapa.ancho_m / 1000:g} × {mapa.alto_m / 1000:g} km · "
                               f"{filas * columnas * mapa.area_celda_ha:,.0f} ha"),
                ("Cuadrícula", f"{columnas} × {filas} celdas de {mapa.tam_celda_m:g} m"),
                ("Datos", "INEGI · Chiapas" if mapa.origen == "inegi"
                 else "Sintético, con rasgos de La Sepultura"),
            ]))  # fmt: skip
            if mapa.origen == "inegi":
                aviso = aviso_poco_valor(mapa.zona_valor)
                if aviso:
                    st.warning(aviso)
        st.button("Continuar a Parámetros →", key="continuar-configurar", type="primary",
                  on_click=ir_a, args=("configurar",), width="stretch")  # fmt: skip

    with vista:
        if config.mapa.tipo == "inegi":
            selector_zona(config.mapa, ZONAS_CHIAPAS, key="selector_zona",
                          on_change=elegir_zona_en_el_mapa)  # fmt: skip
            st.caption("El rectángulo rojo es la zona de estudio. Haz clic en el mapa o en una "
                       "zona de ejemplo (círculos azules) para moverla; el contorno verde es el "
                       "límite de Chiapas. El fondo es de OpenStreetMap.")  # fmt: skip
        elif mapa is not None:
            mostrar(mapas.figura_mapa(mapa, None, suave=suave))
    if error is not None:
        st.error(f"No se pudo preparar el mapa: {error}")
        return

    st.subheader("Terreno y riesgo de ignición")
    nombre, vista_real, enlace, calcula_sobre_ella = vista_de_zona(config.mapa)
    nota_real = (f"{nombre}, en Google Maps. "
                 + ("Es la misma zona sobre la que se calcula. " if calcula_sobre_ella
                    else "Solo es referencia visual: no se calcula sobre este terreno. ")
                 + f"Requiere internet; [abrir en Google Maps]({enlace}).")  # fmt: skip
    izquierda, derecha = st.columns(2)
    if mapa.origen == "inegi":
        with izquierda:
            mostrar(mapas.figura_mapa(mapa, None, suave=suave))
        with derecha:
            mostrar(mapas.figura_riesgo(mapa, suave=suave))
        st.subheader("La zona real")
        st.caption(nota_real)
        st.iframe(vista_real, height=460)
    else:
        with izquierda:
            mostrar(mapas.figura_riesgo(mapa, suave=suave))
        with derecha:
            st.caption(nota_real)
            st.iframe(vista_real, height=430)


# --- Paso 2: parámetros -----------------------------------------------------------------


def revision_de_parametros(config: Config) -> list[tuple[str, str, str]]:
    """Lo que conviene saber antes de ejecutar: si la configuración vale y cuánto alcanza."""
    items: list[tuple[str, str, str]] = []
    try:
        config.validar()
    except ValueError as error:
        items.append(("error", "La configuración no es válida", str(error)))
    b, e = config.brechas, config.escenarios
    try:
        mapa = mapa_de(config.mapa)
    except (ErrorDeMapa, ValueError):
        mapa = None
    if mapa is not None:
        trazador = TrazadorBrechas(mapa, b)
        alcance = lectura.alcance_del_presupuesto(
            b.presupuesto, trazador.costo_por_metro, mapa.construible, b.k, b.longitud_min_m,
            b.longitud_max_m,
        )  # fmt: skip
        costo_m = f"a ${alcance.costo_medio_m:,.0f} por metro en promedio en esta zona"
        if not alcance.alcanza_el_minimo:
            items.append((
                "aviso", "El presupuesto no alcanza para todas las brechas",
                f"{b.k} brechas de {b.longitud_min_m:,.0f} m costarían cerca de "
                f"${alcance.costo_minimo:,.0f} ({costo_m}). Sube el presupuesto o pide menos "
                "brechas; si no, muchos planes quedarán fuera de presupuesto.",
            ))  # fmt: skip
        elif alcance.km_posibles >= alcance.km_maximos:
            items.append((
                "info", f"El presupuesto paga más de lo que cabe ({alcance.km_maximos:,.1f} km)",
                f"Con todas las brechas a {b.longitud_max_m:,.0f} m sobra dinero ({costo_m}). "
                "Puedes pedir más brechas o más largas.",
            ))  # fmt: skip
        else:
            items.append((
                "ok", f"Alcanza para unos {alcance.km_posibles:,.1f} km de brecha",
                f"{costo_m.capitalize()}. Kanan ajusta la longitud de cada brecha para "
                "gastar el presupuesto.",
            ))  # fmt: skip
    viento = lectura.describir_viento(e.viento_dir_min, e.viento_dir_max, e.viento_vel_min,
                                      e.viento_vel_max)  # fmt: skip
    items.append(("info", "Viento de los incendios simulados", viento.frase))
    tiempo = list(PREAJUSTES)[estado.indice_preajuste(st.session_state)]
    tiempo = tiempo.split("(", 1)[-1].rstrip(")")
    items.append((
        "info", f"Tiempo estimado: {tiempo}",
        f"Aprende con {e.n_entrenamiento} incendios y se examina con {e.n_prueba} que nunca vio.",
    ))  # fmt: skip
    return items


def pagina_configurar(config: Config) -> None:
    n = estado.indice_preajuste(st.session_state)
    html(tema.portada_html(
        "", "Parámetros de la corrida",
        "Los recursos y las condiciones de incendio a la vista; el algoritmo, plegado. Revisa el "
        "panel de la derecha antes de ejecutar.",
    ))  # fmt: skip
    if st.session_state.get("error_corrida"):
        st.error(st.session_state["error_corrida"])
    principal, lateral = st.columns([1.9, 1], gap="medium")
    with principal:
        with st.container(key="panel-recursos"):
            html(
                tema.panel_titulo_html(
                    "Recursos", "Cuánto se puede gastar y cuántas brechas abrir, y de qué tamaño."
                )
            )
            izquierda, derecha = st.columns(2)
            izquierda.number_input("Presupuesto (pesos)", 50_000, 2_000_000, step=25_000,
                                   key="presupuesto")  # fmt: skip
            derecha.slider("Número de brechas (K)", 2, 16, key="k")
            st.slider("Longitud de cada brecha (m)", 100, 5000, step=100, key="longitud",
                      help="Kanan elige la longitud de cada brecha dentro de este rango.")  # fmt: skip
        with st.container(key="panel-condiciones"):
            controles, rosa = st.columns([3, 2], vertical_alignment="center")
            with controles:
                html(
                    tema.panel_titulo_html(
                        "Condiciones de incendio",
                        "Kanan simula incendios con viento dentro de estos rangos.",
                    )
                )
                st.slider("Velocidad del viento (m/s)", 0.0, 20.0, step=0.5, key="viento_vel",
                          help="Rango de la velocidad del viento en los incendios simulados.")  # fmt: skip
                desde, hasta = st.columns(2)
                ayuda = ("Dirección HACIA la que sopla el viento, en grados desde el norte "
                         "(0° norte, 90° este, 180° sur, 270° oeste). Un viento hacia el sur "
                         "es un «viento del norte».")  # fmt: skip
                desde.number_input("Sopla hacia: desde (°)", 0, 360, step=5, key="dir_min",
                                   help=ayuda)  # fmt: skip
                hasta.number_input("hasta (°)", 0, 360, step=5, key="dir_max", help=ayuda)
                st.slider("Duración máxima del incendio (pasos)", 10, 120, key="duracion")
            with rosa:
                e = config.escenarios
                html(tema.rosa_de_vientos_html(e.viento_dir_min, e.viento_dir_max))
                st.caption(lectura.describir_viento(e.viento_dir_min, e.viento_dir_max,
                                                    e.viento_vel_min, e.viento_vel_max).frase)  # fmt: skip
        with st.expander("Algoritmo genético (avanzado)"):
            st.caption("El algoritmo va mejorando un conjunto de planes de brechas. Los valores "
                       "del tamaño de corrida elegido funcionan bien.")  # fmt: skip
            a, b = st.columns(2)
            a.number_input("Población (par)", 4, 400, step=2, key=f"poblacion-{n}",
                           help="Cuántos planes compiten en cada generación.")  # fmt: skip
            b.number_input("Generaciones", 1, 1000, step=10, key=f"generaciones-{n}",
                           help="Cuántas veces se renueva el conjunto de planes.")  # fmt: skip
            a.number_input("Escenarios de entrenamiento", 5, 1000, step=10,
                           key=f"entrenamiento-{n}",
                           help="Incendios simulados con los que el algoritmo aprende.")  # fmt: skip
            b.number_input("Escenarios de prueba", 5, 2000, step=50, key=f"prueba-{n}",
                           help="Incendios que el algoritmo nunca vio, para medir cada plan.")  # fmt: skip
            a.number_input("Semilla", 0, 999_999, key="semilla",
                           help="Con la misma semilla se repite la misma corrida.")  # fmt: skip
            st.checkbox("Comparar también con búsqueda aleatoria", key=f"busqueda-{n}",
                        help="Repite todas las evaluaciones del algoritmo con planes al azar; "
                        "duplica el tiempo.")  # fmt: skip
    with lateral, st.container(key="panel-revision"):
        html(tema.panel_titulo_html("Antes de ejecutar"))
        st.radio("Tamaño de la corrida", list(PREAJUSTES), key="preajuste", horizontal=True)
        html(tema.revision_html(revision_de_parametros(config)))
        st.button("Ejecutar", type="primary", width="stretch", key="ejecutar",
                  on_click=pedir_ejecucion)  # fmt: skip
        st.caption("Prototipo de apoyo a la decisión con un modelo de fuego no calibrado: no "
                   "sustituye el criterio de campo.")  # fmt: skip


# --- Ejecución --------------------------------------------------------------------------


def pantalla_ejecutando(config: Config) -> None:
    """Corre el algoritmo mostrando en qué etapa va. Al terminar abre los planes."""
    try:
        config.validar()
    except ValueError as error:
        st.session_state.update(ejecutando=False, paso="configurar",
                                error_corrida=f"Configuración no válida: {error}")  # fmt: skip
        st.rerun()
    tamano = list(PREAJUSTES)[estado.indice_preajuste(st.session_state)].lower()
    html(tema.portada_html(
        "", "Buscando los mejores planes de brechas",
        f"Cada plan se prueba contra cientos de incendios simulados. Corrida {tamano}.",
    ))  # fmt: skip
    barra = st.progress(0.0, text="Preparando el simulador…")
    etapas = st.empty()
    etapa = {"actual": 0}

    def pintar_etapas(nueva: int) -> None:
        etapa["actual"] = nueva
        etapas.markdown(tema.etapas_html(ETAPAS_CORRIDA, nueva), unsafe_allow_html=True)

    pintar_etapas(0)

    def progreso(generacion: int, total: int) -> None:
        if etapa["actual"] < 2:
            pintar_etapas(2)
        barra.progress(0.8 * generacion / total, text=f"Generación {generacion} de {total}")

    def avisar(mensaje: str) -> None:
        if mensaje.startswith("Optimizando"):
            pintar_etapas(1)
        elif mensaje.startswith("Validando"):
            pintar_etapas(3)
            barra.progress(0.85, text=f"{mensaje}…")

    try:
        resultado = ejecutar(config, avisar, progreso)
    except (ErrorDeMapa, ValueError) as error:
        st.session_state.update(ejecutando=False, paso="configurar",
                                error_corrida=f"No se pudo preparar el mapa: {error}")  # fmt: skip
        st.rerun()
    guardar_corrida(resultado)
    st.session_state.update(ejecutando=False, paso="resultado")
    st.rerun()


# --- Lo que se calcula de un plan para mostrarlo ------------------------------------------


def medir_plan(resultado: ResultadoCorrida, plan: int):
    """Brechas, celdas desmontadas y medición en prueba de un plan, y la medición sin brechas."""
    sistema = resultado.sistema
    cache = st.session_state.setdefault("cache", {})
    cromosoma = resultado.frente_planes[plan : plan + 1]
    brechas = sistema.trazador.brechas(cromosoma)[0]
    mascara = sistema.trazador.trazar(cromosoma).mascaras[0]
    if plan not in cache:
        cache[plan] = sistema.evaluador.medir(cromosoma, sistema.prueba)
    if "sin" not in cache:
        cache["sin"] = sistema.evaluador.medir_sin_brechas(sistema.prueba)
    return brechas, mascara, cache[plan], cache["sin"]


def ficha_del_plan(resultado: ResultadoCorrida, plan: int) -> list[dict[str, object]]:
    sistema = resultado.sistema
    c = sistema.config
    costos, _, celdas = sistema.trazador.por_brecha(resultado.frente_planes[plan])
    limites = limites_zona(c.mapa) if c.mapa.tipo == "inegi" else None
    return lectura.ficha_de_brechas(
        sistema.trazador.brechas(resultado.frente_planes[plan])[0], costos, celdas,
        c.brechas.longitud_min_m, c.brechas.longitud_max_m, sistema.mapa.ancho_m,
        sistema.mapa.alto_m, limites,
    )  # fmt: skip


def km_de_brecha(resultado: ResultadoCorrida, plan: int) -> float:
    b = resultado.sistema.config.brechas
    brechas = resultado.sistema.trazador.brechas(resultado.frente_planes[plan])[0]
    return sum(lectura.longitud_trazada(L, b.longitud_min_m, b.longitud_max_m)
               for L in brechas[:, 3]) / 1000  # fmt: skip


# --- Paso 3: planes ---------------------------------------------------------------------


def tabla_comparativa(resultado: ResultadoCorrida, plan: int) -> str:
    """Los tres planes de Kanan, dato por dato, con el mejor de cada fila resaltado."""
    base = resultado.metodo(SIN_BRECHAS)
    presupuesto = resultado.sistema.config.brechas.presupuesto
    colores = colores_de_planes(resultado)
    metodos = [resultado.metodo(nombre_kanan(c)) for c in ORDEN_TARJETAS]
    km = [km_de_brecha(resultado, resultado.elegidos[c]) for c in ORDEN_TARJETAS]

    def fila(dato, nota, valores, texto, mejor=min):
        indice = valores.index(mejor(valores)) if len(set(valores)) > 1 else None
        return (dato, nota, [texto(v) for v in valores], indice)

    filas = [
        fila("Área quemada", "Promedio en los incendios de prueba",
             [m.area_media for m in metodos], lambda v: f"{v:,.0f} ha"),
        fila("Área en los peores incendios", "El 10 % de incendios que más quema",
             [m.area_p90 for m in metodos], lambda v: f"{v:,.0f} ha"),
        fila("Reducción frente a sin brechas", "",
             [m.reduccion_frente_a(base) for m in metodos], lambda v: f"{v:.1%}", max),
        fila("Valor afectado", "Vegetación valiosa, poblados y zonas protegidas",
             [m.valor_medio for m in metodos], lambda v: f"{v:,.0f}"),
        fila("Costo", "", [m.costo_medio for m in metodos], lambda v: f"${v:,.0f}"),
        fila("Uso del presupuesto", f"De ${presupuesto:,.0f}",
             [m.costo_medio / presupuesto for m in metodos], lambda v: f"{v:.0%}"),
        fila("Impacto ecológico", "Vegetación desmontada, en ha equivalentes",
             [m.impacto_medio for m in metodos], lambda v: f"{v:.2f}"),
        fila("Longitud de brechas", "Suma de las longitudes trazadas", km,
             lambda v: f"{v:,.1f} km"),
    ]  # fmt: skip
    columnas = [(NOMBRES_VISTA[c], colores[c]) for c in ORDEN_TARJETAS]
    elegida = next((i for i, c in enumerate(ORDEN_TARJETAS) if resultado.elegidos[c] == plan),
                   None)  # fmt: skip
    return tema.tabla_html(columnas, filas, elegida)


def tarjetas_de_planes(resultado: ResultadoCorrida, plan: int) -> None:
    base = resultado.metodo(SIN_BRECHAS)
    colores = colores_de_planes(resultado)
    presupuesto = resultado.sistema.config.brechas.presupuesto
    for columna, clave in zip(st.columns(len(ORDEN_TARJETAS)), ORDEN_TARJETAS, strict=True):
        indice = resultado.elegidos[clave]
        metodo = resultado.metodo(nombre_kanan(clave))
        elegido = indice == plan
        pildora = "Elegido" if elegido else "Recomendado" if clave == MENOR_AREA else None
        with columna, st.container(key=f"tarjeta-{'destacada-' if elegido else ''}{clave}"):
            html(tema.tarjeta_plan_html(
                NOMBRES_VISTA[clave], colores[clave], FRASES_PLAN[clave], metodo.area_media,
                metodo.reduccion_frente_a(base), metodo.costo_medio, pildora,
                presupuesto=presupuesto,
            ))  # fmt: skip
            st.button("Plan elegido" if elegido else "Ver este plan", key=f"elegir-{clave}",
                      on_click=elegir_plan, args=(indice,), disabled=elegido,
                      type="secondary", width="stretch")  # fmt: skip


def seccion_ficha(resultado: ResultadoCorrida, plan: int) -> None:
    filas = ficha_del_plan(resultado, plan)
    mapa = resultado.sistema.mapa
    html(tema.panel_titulo_html(
        "Ficha de brechas",
        "Dónde empieza y termina cada brecha, hacia dónde corre y cuánto cuesta. Las distancias "
        "se miden desde la esquina noroeste del mapa"
        + (" y las coordenadas son aproximadas." if "inicio_latitud" in filas[0] else "."),
    ))  # fmt: skip
    datos = pd.DataFrame(filas).rename(columns=COLUMNAS_FICHA)
    st.dataframe(datos, width="stretch", hide_index=True)
    fuera = [str(f["brecha"]) for f in filas if lectura.sale_del_mapa(f, mapa.ancho_m, mapa.alto_m)]
    notas = ["Los tramos sobre agua o poblados no se desmontan ni cuestan."]
    if fuera:
        lista = fuera[0] if len(fuera) == 1 else f"{', '.join(fuera[:-1])} y {fuera[-1]}"
        sujeto = f"La brecha {lista} sale" if len(fuera) == 1 else f"Las brechas {lista} salen"
        notas.insert(0, f"{sujeto} del mapa: solo se abre la parte de dentro.")
    izquierda, derecha = st.columns([3, 1], vertical_alignment="center")
    izquierda.caption(" ".join(notas) + " Es una referencia sobre celdas de 100 m, no un trazo "
                                       "de campo.")  # fmt: skip
    derecha.download_button("Descargar ficha (CSV)", a_csv(filas), f"ficha_plan_{plan}.csv",
                            "text/csv", width="stretch", key="descargar-ficha")  # fmt: skip


def prueba_con_incendio(resultado: ResultadoCorrida, plan: int, mascara, brechas, medicion,
                        sin, suave: bool) -> None:  # fmt: skip
    """Elige un incendio de prueba y míralo avanzar sin brechas y con el plan."""
    sistema = resultado.sistema
    mapa, simulador = sistema.mapa, sistema.simulador
    diferencia = sin.area_ha[0] - medicion.area_ha[0]
    orden = np.argsort(-diferencia)
    escenario = st.selectbox(
        "Incendio de prueba (de los que más ayuda el plan a los que menos)",
        orden.tolist(),
        format_func=lambda i: (
            f"#{i} · viento {sistema.prueba.viento_vel[i]:.0f} m/s hacia el "
            f"{lectura.rumbo(sistema.prueba.viento_dir[i])} "
            f"({sistema.prueba.viento_dir[i]:.0f}°) · sin brechas {sin.area_ha[0][i]:,.0f} ha · "
            f"con el plan {medicion.area_ha[0][i]:,.0f} ha"
        ),
        key=f"escenario-{plan}",
    )
    t_sin = simulador.simular(None, sistema.prueba, escenario).t_ignicion
    t_con = simulador.simular(mascara, sistema.prueba, escenario).t_ignicion
    ultimo = max(int(max(t_sin.max(), t_con.max())), 1)
    # La barra es un control: Streamlit olvida su valor en las ejecuciones que no lo dibujan (la
    # reproducción lo reemplaza por una barra de avance). El paso vive en una clave propia.
    clave_paso = f"paso-{plan}-{escenario}"
    clave_posicion = f"posicion-{plan}-{escenario}"
    st.session_state.setdefault(clave_posicion, ultimo)
    reproduciendo = bool(st.session_state.get("reproduciendo"))

    def al_reproducir() -> None:
        # Si la barra quedó al final, la reproducción empieza de nuevo.
        st.session_state["reproduciendo"] = True
        if st.session_state[clave_posicion] >= ultimo:
            st.session_state[clave_posicion] = 0

    def al_mover_la_barra() -> None:
        st.session_state[clave_posicion] = st.session_state[clave_paso]

    def al_pausar() -> None:
        st.session_state["reproduciendo"] = False

    controles = st.columns([1.5, 1.2, 3.3], vertical_alignment="center")
    if reproduciendo:
        controles[0].button("❚❚ Pausar", key=f"pausar-{plan}-{escenario}", on_click=al_pausar,
                            width="stretch")  # fmt: skip
    else:
        controles[0].button("▶ Reproducir", key=f"reproducir-{plan}-{escenario}",
                            on_click=al_reproducir, width="stretch")  # fmt: skip
    velocidad = controles[1].selectbox("Velocidad", list(VELOCIDADES), key="velocidad",
                                       label_visibility="collapsed")  # fmt: skip
    pausa, multiplo = VELOCIDADES[velocidad]
    salto = max(1, -(-ultimo // MAX_CUADROS_REPRODUCCION)) * multiplo

    def figura_incendio(paso: int):
        figura, ejes_fuego = plt.subplots(1, 2, figsize=(11, 5.2))
        paneles = ((ejes_fuego[0], t_sin, "Sin brechas", None),
                   (ejes_fuego[1], t_con, "Con el plan", brechas))  # fmt: skip
        for ax, tiempos, titulo, plan_brechas in paneles:
            mapas.dibujar_fondo(ax, mapa, alfa=0.75, suave=suave)
            if plan_brechas is not None:
                mapas.dibujar_brechas(ax, plan_brechas, numerar=False)
            ax.imshow(mapas._capa_fuego(tiempos, paso, suave), extent=mapas._extension_km(mapa),
                      interpolation="bilinear" if suave else "nearest", zorder=3)  # fmt: skip
            hectareas = ((tiempos >= 0) & (tiempos <= paso)).sum() * mapa.area_celda_ha
            ax.set_title(f"{titulo} · {hectareas:,.0f} ha")
        return figura

    # Al reproducir, un solo ciclo dibuja un cuadro tras otro: cada uno se termina de dibujar y
    # de mostrar antes de empezar el siguiente, así que ninguno se traslapa con otro por más que
    # tarde. Pausar o cambiar cualquier control interrumpe el ciclo y la barra queda en el último
    # paso mostrado. (Un temporizador no sirve: si el siguiente tick llega antes de que acabe el
    # cuadro, Streamlit lo cancela y la imagen nunca se muestra.)
    @st.fragment
    def reproductor() -> None:
        if st.session_state.get("reproduciendo"):
            marco_barra, marco_figura = st.empty(), st.empty()
            actual = int(st.session_state[clave_posicion])
            while True:
                inicio = time.perf_counter()
                # Primero se dibuja y se codifica el cuadro; la barra de avance y la imagen se
                # mandan juntas, así lo que dice la barra es lo que se ve.
                imagen = png_de(figura_incendio(actual))
                st.session_state[clave_posicion] = actual
                marco_barra.progress(actual / ultimo, text=f"Paso {actual} de {ultimo}")
                marco_figura.image(imagen, width="stretch")
                if actual >= ultimo:
                    break
                time.sleep(max(0.0, pausa - (time.perf_counter() - inicio)))
                actual = min(ultimo, actual + salto)
            st.session_state["reproduciendo"] = False
            st.rerun()
        st.session_state[clave_paso] = st.session_state[clave_posicion]
        paso = st.slider("Paso de la simulación", 0, ultimo, key=clave_paso,
                         on_change=al_mover_la_barra)  # fmt: skip
        mostrar(figura_incendio(paso))

    reproductor()


def pagina_resultado(resultado: ResultadoCorrida, config: Config) -> None:
    sistema = resultado.sistema
    base = resultado.metodo(SIN_BRECHAS)
    azar = resultado.metodo(AL_AZAR)
    mejor = resultado.metodo(nombre_kanan(MENOR_AREA))
    n_prueba = len(sistema.prueba)
    plan = plan_elegido(resultado)
    aviso_de_cambios(resultado, config)

    reduccion = mejor.reduccion_frente_a(base)
    if reduccion > 0:
        titular = (f"El plan de más protección deja arder {mejor.area_media:,.0f} ha en lugar "
                   f"de {base.area_media:,.0f}")  # fmt: skip
        texto = (f"Medido en {n_prueba} incendios que el algoritmo nunca vio, con el mismo "
                 "presupuesto para todos los métodos. Compara los tres planes y elige uno.")  # fmt: skip
    else:
        titular = "En esta corrida las brechas no redujeron el área quemada"
        texto = f"Se midió en {n_prueba} incendios que el algoritmo nunca vio."
    cuerpo, acciones = st.columns([4, 1], vertical_alignment="bottom")
    with cuerpo:
        html(tema.portada_html("", titular, texto))
    filas_comparacion = tablas.filas_comparacion(resultado.comparacion, base)
    with acciones:
        st.download_button("Descargar comparación", a_csv(filas_comparacion), "comparacion.csv",
                           "text/csv", width="stretch")  # fmt: skip
        st.button("Borrar resultados", width="stretch", key="borrar", on_click=borrar_resultados)
    html(tema.cifras_html([
        ("Sin brechas", f"{base.area_media:,.0f}", "ha", False),
        ("Con el plan de más protección", f"{mejor.area_media:,.0f}", "ha", True),
        ("Área que se evita", f"{reduccion:.0%}", "", reduccion > 0),
        ("Brechas al azar, mismo presupuesto", f"{azar.area_media:,.0f}", "ha", False),
        ("Incendios de prueba", f"{n_prueba}", "", False),
    ]))  # fmt: skip
    if mejor.area_media >= azar.area_media:
        st.warning("En esta corrida Kanan no superó a las brechas al azar. Prueba con más "
                   "generaciones o más escenarios de entrenamiento.")  # fmt: skip

    st.subheader("Los tres planes")
    tarjetas_de_planes(resultado, plan)
    if plan not in resultado.elegidos.values():
        st.info(f"Estás viendo el plan {plan} del frente, elegido en Análisis. Elige una tarjeta "
                "para volver a los planes de Kanan.")  # fmt: skip
    html(tabla_comparativa(resultado, plan))

    nombre = nombre_de_plan(resultado, plan)
    st.subheader(f"Plan elegido: {nombre}")
    brechas, mascara, medicion, sin = medir_plan(resultado, plan)
    izquierda, derecha = st.columns([1.35, 1], gap="medium")
    with izquierda:
        suave = selector_estilo_mapa()
        mostrar(mapas.figura_mapa(sistema.mapa, None, brechas, nombre, suave=suave))
    with derecha:
        en_prueba = medicion.objetivos()[0]
        reduccion_plan = 1 - en_prueba[AREA] / sin.objetivos()[0][AREA]
        a, b = st.columns(2)
        a.metric("Área quemada", f"{en_prueba[AREA]:,.0f} ha", f"{-reduccion_plan:.0%}",
                 delta_color="inverse", help="Promedio en los incendios de prueba.")  # fmt: skip
        b.metric("Costo", f"${en_prueba[COSTO]:,.0f}",
                 help=f"{en_prueba[COSTO] / sistema.config.brechas.presupuesto:.0%} del "
                 "presupuesto.")  # fmt: skip
        a.metric("Brechas", f"{km_de_brecha(resultado, plan):,.1f} km",
                 help=f"{len(brechas)} brechas.")  # fmt: skip
        b.metric("Impacto ecológico", f"{en_prueba[3]:.2f} ha eq.",
                 help="Hectáreas equivalentes de vegetación que se desmontan.")  # fmt: skip
        st.caption("Las brechas numeradas en el mapa son las filas de la ficha de abajo.")
    with st.container(key="panel-ficha"):
        seccion_ficha(resultado, plan)

    st.subheader("Prueba con un incendio")
    st.caption("El mismo incendio sin brechas y con el plan elegido, paso a paso.")
    prueba_con_incendio(resultado, plan, mascara, brechas, medicion, sin, suave)

    st.subheader("Probabilidad de quema")
    st.caption("Fracción de los incendios de prueba en que arde cada celda, sin y con el plan.")
    cache = st.session_state["cache"]
    if "prob_sin" not in cache:
        cache["prob_sin"] = sistema.simulador.probabilidad_quema(None, sistema.prueba)
    mostrar(mapas.figura_probabilidad(
        sistema.mapa, cache["prob_sin"],
        sistema.simulador.probabilidad_quema(mascara, sistema.prueba), brechas, nombre,
        suave=suave,
    ))  # fmt: skip

    # Primero los métodos de referencia y después los tres planes de Kanan, en el orden de las
    # tarjetas.
    colores = colores_de_planes(resultado)
    orden = {nombre_kanan(c): i for i, c in enumerate(ORDEN_TARJETAS)}
    comparados = sorted(resultado.comparacion, key=lambda r: orden.get(r.nombre, -1))
    filas = [(nombre_visible(r.nombre, resultado), r.area_media,
              colores.get(clave_de_plan(r.nombre, resultado), estilo.REFERENCIA))
             for r in comparados]  # fmt: skip
    nota = (
        "«Búsqueda aleatoria» prueba tantos planes al azar como evaluó Kanan. "
        if any(r.nombre == "Búsqueda aleatoria" for r in resultado.comparacion)
        else ""
    )
    html(tema.barras_html(
        "Frente a otros métodos",
        f"Hectáreas que arden en promedio en los incendios de prueba, con el mismo presupuesto. "
        f"Menos es mejor. {nota}", filas))  # fmt: skip


# --- Paso 4: análisis -------------------------------------------------------------------


def grafica_frente(resultado: ResultadoCorrida, plan: int, eje_x: str, eje_y: str):
    """Frente de Pareto con selección por clic; devuelve el evento de Streamlit."""
    colores = colores_de_planes(resultado)
    por_indice = {i: NOMBRES_VISTA[c] for c, i in resultado.elegidos.items()}
    datos = pd.DataFrame(resultado.frente_objetivos, columns=[ETIQUETAS[o] for o in OBJETIVOS])
    datos["plan"] = np.arange(len(datos))
    datos["grupo"] = [por_indice.get(i, OTRO_PLAN) for i in datos["plan"]]
    datos.loc[plan, "grupo"] = SELECCIONADO
    dominio = [OTRO_PLAN, *(NOMBRES_VISTA[c] for c in colores), SELECCIONADO]
    rango = [estilo.REFERENCIA, *colores.values(), estilo.TINTA]
    clic = alt.selection_point(name="clic", fields=["plan"], on="click", empty=False)
    grafica = (
        alt.Chart(datos)
        .mark_circle(opacity=1, stroke="white", strokeWidth=1.5)
        .encode(
            x=alt.X(ETIQUETAS[eje_x], scale=alt.Scale(zero=False)),
            y=alt.Y(ETIQUETAS[eje_y], scale=alt.Scale(zero=False)),
            color=alt.Color("grupo", scale=alt.Scale(domain=dominio, range=rango),
                            legend=alt.Legend(title=None, orient="bottom", direction="vertical",
                                              columns=2)),
            size=alt.Size("grupo", legend=None,
                          scale=alt.Scale(domain=dominio, range=[70, 220, 220, 220, 320])),
            tooltip=["plan", *(alt.Tooltip(ETIQUETAS[o], format=",.1f") for o in OBJETIVOS)],
        )
        .add_params(clic)
        .properties(height=430)
        .configure(background=estilo.SUPERFICIE, font=estilo.FUENTES[0])
        .configure_view(stroke=None)
        .configure_axis(labelColor=estilo.TINTA_TENUE, titleColor=estilo.TINTA_SECUNDARIA,
                        gridColor=estilo.REJILLA, domainColor=estilo.EJE, tickColor=estilo.EJE,
                        labelFontSize=11, titleFontSize=12, titleFontWeight=500)
        .configure_legend(labelColor=estilo.TINTA_SECUNDARIA, labelFontSize=11)
    )  # fmt: skip
    return st.altair_chart(grafica, on_select="rerun", key="frente", width="stretch",
                           theme=None)  # fmt: skip


def vista_frente(resultado: ResultadoCorrida) -> None:
    sistema = resultado.sistema
    n = len(resultado.frente_planes)
    plan = plan_elegido(resultado)
    # El campo tiene su propia clave: Streamlit la olvida en las páginas que no lo dibujan, así
    # que se rellena con el plan que se está viendo.
    st.session_state["plan"] = plan

    def al_cambiar_plan() -> None:
        st.session_state["plan_elegido"] = int(st.session_state["plan"])

    izquierda, derecha = st.columns([1.15, 1], gap="medium")
    with izquierda:
        html(tema.panel_titulo_html(
            "Todos los planes del frente de Pareto",
            f"{n} planes que ningún otro mejora en los cuatro objetivos a la vez (en los "
            "incendios de entrenamiento). Haz clic en un punto para verlo.",
        ))  # fmt: skip
        ejes = st.columns(2)
        eje_x = ejes[0].selectbox("Eje horizontal", OBJETIVOS, 0, format_func=ETIQUETAS.get)
        eje_y = ejes[1].selectbox("Eje vertical", OBJETIVOS, 2, format_func=ETIQUETAS.get)
        evento = grafica_frente(resultado, plan, eje_x, eje_y)
        puntos = evento.selection.get("clic", []) if evento else []
        if puntos and puntos != st.session_state.get("ultimo_clic"):
            st.session_state["ultimo_clic"] = puntos
            st.session_state["plan_pendiente"] = int(puntos[0]["plan"])
            st.rerun()

    brechas, _, medicion, sin = medir_plan(resultado, plan)
    with derecha:
        controles = st.columns([1, 1.3], vertical_alignment="bottom")
        controles[0].number_input("Plan del frente", 0, n - 1, key="plan",
                                  on_change=al_cambiar_plan)  # fmt: skip
        controles[1].button("Ver en Planes →", key="ver-en-planes", on_click=ver_en_planes,
                            args=(plan,), type="primary", width="stretch")  # fmt: skip
        suave = selector_estilo_mapa()
        mostrar(mapas.figura_mapa(sistema.mapa, None, brechas,
                                  f"{nombre_de_plan(resultado, plan)} · plan {plan} de {n - 1}",
                                  suave=suave))  # fmt: skip

    en_prueba = medicion.objetivos()[0]
    reduccion = 1 - en_prueba[AREA] / sin.objetivos()[0][AREA]
    a, b, c, d = st.columns(4)
    a.metric("Área quemada (prueba)", f"{en_prueba[AREA]:,.0f} ha", f"{-reduccion:.0%}",
             delta_color="inverse")  # fmt: skip
    b.metric("Valor afectado (prueba)", f"{en_prueba[1]:,.0f}")
    c.metric("Costo", f"${en_prueba[COSTO]:,.0f}")
    c.caption(f"{en_prueba[COSTO] / sistema.config.brechas.presupuesto:.0%} del presupuesto")
    d.metric("Impacto ecológico", f"{en_prueba[3]:.2f} ha eq.",
             help="Hectáreas equivalentes de vegetación que se desmontan al abrir las brechas.")  # fmt: skip
    with st.expander("Genes de las brechas de este plan"):
        st.caption("Cada brecha son cuatro genes reales: x e y de inicio (m), ángulo desde el "
                   "este hacia el sur (°) y longitud (m).")  # fmt: skip
        st.dataframe(tablas.filas_brechas(f"Plan {plan}", brechas), width="stretch",
                     hide_index=True)  # fmt: skip


def vista_evolucion(resultado: ResultadoCorrida) -> None:
    colores = colores_de_planes(resultado)
    html(tema.panel_titulo_html(
        "Cómo fue mejorando el algoritmo, generación por generación",
        "Valores sobre los incendios de entrenamiento: los que el algoritmo sí vio.",
    ))  # fmt: skip
    mostrar(graficas.figura_evolucion(resultado.ag.historial))
    if resultado.ag.historial.objetivos_antes_poda is not None:
        mostrar(graficas.figura_antes_de_poda(resultado.ag.historial))
    izquierda, derecha = st.columns(2)
    with izquierda:
        mostrar(graficas.figura_hipervolumen(resultado.hipervolumen))
    with derecha:
        mostrar(graficas.figura_pareto(
            resultado.frente_objetivos,
            {NOMBRES_VISTA[c]: (i, colores[c]) for c, i in resultado.elegidos.items()},
        ))  # fmt: skip


def vista_validacion(resultado: ResultadoCorrida) -> None:
    base = resultado.metodo(SIN_BRECHAS)
    azar = resultado.metodo(AL_AZAR)
    mejor = resultado.metodo(nombre_kanan(MENOR_AREA))
    n_prueba = len(resultado.sistema.prueba)
    entrenamiento = resultado.frente_objetivos[resultado.elegidos[MENOR_AREA], AREA]
    html(tema.panel_titulo_html(
        "Validación en incendios que el algoritmo nunca vio",
        f"Todos los métodos usan el mismo presupuesto y se miden en los mismos {n_prueba} "
        "incendios de prueba.",
    ))  # fmt: skip
    html(tema.cifras_html([
        ("Kanan, menor área", f"{mejor.area_media:,.0f}", "ha", True),
        ("Brechas al azar", f"{azar.area_media:,.0f}", "ha", False),
        ("En entrenamiento", f"{entrenamiento:,.0f}", "ha", False),
        ("Planes en el frente", f"{len(resultado.frente_planes)}", "", False),
        ("Optimización", f"{resultado.segundos['optimizacion']:.1f}", "s", False),
        ("Planes evaluados", f"{resultado.ag.evaluaciones:,}", "", False),
    ]))  # fmt: skip
    st.caption(f"En los incendios de entrenamiento el mejor plan obtuvo {entrenamiento:,.0f} ha "
               f"y en los de prueba {mejor.area_media:,.0f} ha: la diferencia mide cuánto se "
               "ajustó a los incendios que vio.")  # fmt: skip
    st.dataframe(tablas.filas_comparacion(resultado.comparacion, base), width="stretch",
                 hide_index=True)  # fmt: skip
    izquierda, derecha = st.columns(2)
    with izquierda:
        mostrar(graficas.figura_comparacion(resultado.comparacion))
    with derecha:
        mostrar(graficas.figura_cajas(resultado.comparacion))


def vista_datos(resultado: ResultadoCorrida) -> None:
    html(tema.panel_titulo_html(
        "Descarga lo que necesites",
        "Nada se guarda en disco: los archivos se generan al descargarlos.",
    ))  # fmt: skip
    base = resultado.metodo(SIN_BRECHAS)
    descargas = {
        "comparacion.csv": (tablas.filas_comparacion(resultado.comparacion, base),
                            "Los métodos comparados: área, valor, costo e impacto."),
        "frente_pareto.csv": (tablas.filas_frente(resultado.frente_planes,
                                                  resultado.frente_objetivos),
                              "Los planes del frente de Pareto con sus cuatro objetivos."),
        "planes_brechas.csv": (filas_planes_elegidos(resultado),
                               "Los genes de las brechas de los tres planes que elige Kanan."),
    }  # fmt: skip
    for columna, (nombre, (filas, detalle)) in zip(st.columns(len(descargas)),
                                                   descargas.items(), strict=True):  # fmt: skip
        with columna, st.container(key=f"panel-descarga-{nombre.removesuffix('.csv')}"):
            st.caption(detalle)
            st.download_button(nombre, a_csv(filas), nombre, "text/csv", width="stretch")
    st.subheader("Configuración de esta corrida")
    st.json(resultado.sistema.config.a_dict(), expanded=1)
    st.caption("Para el reporte HTML con animaciones: `kanan ejecutar --reporte`.")


def pagina_explorar(resultado: ResultadoCorrida, config: Config) -> None:
    aviso_de_cambios(resultado, config)
    html(tema.portada_html(
        "", "Análisis del algoritmo genético",
        "Todos los planes que encontró, cómo evolucionó y qué tan bien generaliza a incendios "
        "nuevos.",
    ))  # fmt: skip
    # Un selector con estado en lugar de st.tabs: la vista sobrevive a cada recarga (un clic en
    # la gráfica recarga la página) y solo se dibuja la que está a la vista.
    st.radio("Vista", VISTAS_EXPLORAR, key="explorar_vista", horizontal=True,
             label_visibility="collapsed")  # fmt: skip
    vistas = dict(zip(VISTAS_EXPLORAR, (vista_frente, vista_evolucion, vista_validacion,
                                        vista_datos), strict=True))  # fmt: skip
    vistas[st.session_state["explorar_vista"]](resultado)


# --- Corridas guardadas -----------------------------------------------------------------


def describir_corrida(resultado: ResultadoCorrida) -> str:
    c = resultado.sistema.config
    origen = "INEGI" if c.mapa.tipo == "inegi" else "Sintético"
    tamano = "completa" if c.ag.generaciones >= 200 else "rápida"
    return (f"{origen} · ${c.brechas.presupuesto:,.0f} · {c.brechas.k} brechas · "
            f"corrida {tamano}")  # fmt: skip


def cifras_de_corrida(resultado: ResultadoCorrida) -> dict[str, float]:
    base = resultado.metodo(SIN_BRECHAS)
    mejor = resultado.metodo(nombre_kanan(MENOR_AREA))
    barato = resultado.metodo(nombre_kanan(MENOR_COSTO))
    return {
        "presupuesto": resultado.sistema.config.brechas.presupuesto,
        "area": mejor.area_media,
        "reduccion": mejor.reduccion_frente_a(base),
        "costo_barato": barato.costo_medio,
    }


def pagina_corridas() -> None:
    historial = st.session_state.get("historial", [])
    actual = st.session_state.get("corrida_actual")
    titulo, accion = st.columns([4, 1], vertical_alignment="bottom")
    with titulo:
        html(tema.portada_html(
            "", "Corridas de esta sesión",
            "Compara dos para ver qué cambió al mover el presupuesto, la zona o el viento.",
        ))  # fmt: skip
    accion.button("+ Nueva corrida", key="nueva-corrida", on_click=ir_a, args=("configurar",),
                  width="stretch")  # fmt: skip
    for corrida in reversed(historial):
        cifras = cifras_de_corrida(corrida["resultado"])
        es_actual = corrida["id"] == actual
        with st.container(
            key=f"tarjeta-{'destacada-' if es_actual else ''}corrida-{corrida['id']}"
        ):
            izquierda, centro, derecha = st.columns([3, 2, 1], vertical_alignment="center")
            marca = " · la que se ve" if es_actual else ""
            izquierda.markdown(f"**{corrida['nombre']}{marca}**  \n"
                               f"{describir_corrida(corrida['resultado'])}")  # fmt: skip
            centro.markdown(f"**{cifras['area']:,.0f} ha** con el plan de más protección  \n"
                            f"{cifras['reduccion']:.1%} menos que sin brechas")  # fmt: skip
            derecha.button("Abrir", key=f"abrir-{corrida['id']}", on_click=abrir_corrida,
                           args=(corrida["id"],), width="stretch")  # fmt: skip
    st.caption("Las corridas viven en esta sesión del navegador (se guardan hasta "
               f"{MAX_CORRIDAS_GUARDADAS}). Si cierras la pestaña se pierden; descarga el CSV de "
               "las que quieras conservar.")  # fmt: skip
    if len(historial) < 2:
        return
    nombres = {c["id"]: c["nombre"] for c in historial}
    st.subheader("Comparar dos corridas")
    izquierda, derecha = st.columns(2)
    a = izquierda.selectbox("Corrida", list(nombres), format_func=nombres.get,
                            index=len(nombres) - 1, key="comparar-a")  # fmt: skip
    b = derecha.selectbox("Frente a", list(nombres), format_func=nombres.get, index=0,
                          key="comparar-b")  # fmt: skip
    ra = cifras_de_corrida(next(c["resultado"] for c in historial if c["id"] == a))
    rb = cifras_de_corrida(next(c["resultado"] for c in historial if c["id"] == b))
    na, nb = (nombres[a], nombres[b]) if a != b else (f"{nombres[a]} (A)", f"{nombres[b]} (B)")

    def mejor(x: float, y: float, menor: bool = True) -> int | None:
        if x == y:
            return None
        return 0 if (x < y) == menor else 1

    filas = [
        ("Presupuesto", "", [f"${ra['presupuesto']:,.0f}", f"${rb['presupuesto']:,.0f}"], None),
        ("Área quemada", "Plan de más protección", [f"{ra['area']:,.0f} ha",
         f"{rb['area']:,.0f} ha"], mejor(ra["area"], rb["area"])),
        ("Reducción frente a sin brechas", "", [f"{ra['reduccion']:.1%}",
         f"{rb['reduccion']:.1%}"], mejor(ra["reduccion"], rb["reduccion"], menor=False)),
        ("Costo del plan más barato", "", [f"${ra['costo_barato']:,.0f}",
         f"${rb['costo_barato']:,.0f}"], mejor(ra["costo_barato"], rb["costo_barato"])),
    ]  # fmt: skip
    html(tema.tabla_html([(na, tema.BOSQUE), (nb, tema.REFERENCIA)], filas))
    if a != b and ra["presupuesto"] != rb["presupuesto"]:
        diferencia = rb["area"] - ra["area"]
        extra = ra["presupuesto"] - rb["presupuesto"]
        mas = "más" if extra > 0 else "menos"
        quema = "evita" if diferencia > 0 else "deja quemar"
        st.caption(f"Con ${abs(extra):,.0f} {mas} de presupuesto, el plan de más protección "
                   f"{quema} {abs(diferencia):,.0f} ha en promedio.")  # fmt: skip


# --- Página -----------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(page_title="Kanan", page_icon=tema.icono_pagina(), layout="wide",
                       initial_sidebar_state="collapsed")  # fmt: skip
    estilo.aplicar()
    tema.aplicar()
    sesion = st.session_state
    estado.iniciar(sesion)
    # Streamlit olvida el valor de un control cuando una ejecución no lo dibuja; como cada paso
    # dibuja los suyos, se reescriben para conservar lo elegido.
    for clave in estado.claves_conservables(sesion):
        sesion[clave] = sesion[clave]
    # Un clic en la gráfica cambia el plan antes de que exista el campo que lo muestra.
    if "plan_pendiente" in sesion:
        sesion["plan_elegido"] = sesion.pop("plan_pendiente")

    resultado: ResultadoCorrida | None = sesion.get("resultado")
    paso = sesion.setdefault("paso", "zona")
    if resultado is None and paso in ("resultado", "explorar"):
        paso = sesion["paso"] = "zona"
    config = estado.config_desde_estado(sesion)
    n_corridas = len(sesion.get("historial", []))
    ejecutando = bool(sesion.get("ejecutando"))

    cabecera(paso, resultado is not None, n_corridas, bloqueada=ejecutando)
    franja(config, resultado, ejecutando)
    if ejecutando:
        pantalla_ejecutando(config)
    elif paso == "zona":
        pagina_zona(config)
    elif paso == "configurar":
        pagina_configurar(config)
    elif paso == "resultado":
        pagina_resultado(resultado, config)
    elif paso == "explorar":
        pagina_explorar(resultado, config)
    else:
        pagina_corridas()


main()
