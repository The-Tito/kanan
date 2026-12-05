"""Aplicación interactiva de Kanan.

Se abre con ``kanan app``. Guía la corrida en cuatro pasos (zona, configurar, resultado y
explorar), corre el algoritmo con lo elegido y deja explorar el resultado sin generar archivos:
comparación con los métodos de referencia, cada plan del frente de Pareto sobre el mapa, incendios
simulados paso a paso y la evolución del algoritmo.

Esta capa no calcula nada propio: llama a ``aplicacion.corrida`` y dibuja con ``salidas``. Lo que
la persona elige vive en el estado de la sesión y ``interfaz.estado`` lo convierte en ``Config``.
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
from kanan.config import Config, ConfigMapa
from kanan.dominio.capas import aviso_poco_valor
from kanan.dominio.fuentes import construir_mapa
from kanan.dominio.mapa import ErrorDeMapa
from kanan.dominio.mapa_inegi import ZONAS_CHIAPAS
from kanan.interfaz import estado, tema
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

# Pausa en segundos entre cuadros al reproducir un incendio. (Comentario y no cadena suelta:
# Streamlit muestra en la página las cadenas sueltas del guion.)
# La velocidad es cuántos pasos avanza cada cuadro y cuánto se espera después de mostrarlo.
# Cada valor es (pausa en segundos, múltiplo de pasos por cuadro).
VELOCIDADES = {"Lenta": (0.8, 1), "Normal": (0.3, 2), "Rápida": (0.1, 4),
               "Muy rápida": (0.0, 8)}  # fmt: skip
MAX_CUADROS_REPRODUCCION = 60
MAX_CORRIDAS_GUARDADAS = 6
OTRO_PLAN = "Otro plan del frente"
SELECCIONADO = "Seleccionado"

PASOS = (("zona", "Zona"), ("configurar", "Configurar"),
         ("resultado", "Resultado"), ("explorar", "Explorar"))  # fmt: skip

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


def clave_de_plan(nombre_metodo: str, resultado: ResultadoCorrida) -> str | None:
    """Clave del plan de Kanan que lleva ese nombre en la comparación (None si es otro método)."""
    return next((c for c in resultado.elegidos if nombre_kanan(c) == nombre_metodo), None)


def nombre_visible(nombre_metodo: str, resultado: ResultadoCorrida) -> str:
    """El nombre de un método en la comparación, con los planes de Kanan en lenguaje de la app."""
    clave = clave_de_plan(nombre_metodo, resultado)
    return nombre_metodo if clave is None else f"Kanan · {NOMBRES_VISTA[clave].lower()}"


def colores_de_planes(resultado: ResultadoCorrida) -> dict[str, str]:
    return dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))


# --- Navegación y estado ----------------------------------------------------------------


def ir_a(paso: str) -> None:
    st.session_state["paso"] = paso


def pedir_ejecucion() -> None:
    st.session_state["ejecutando"] = True
    st.session_state["error_corrida"] = None


def olvidar_corrida_mostrada() -> None:
    for clave in ("plan", "plan_pendiente", "ultimo_clic", "reproduciendo"):
        st.session_state.pop(clave, None)
    st.session_state["cache"] = {}


def borrar_resultados() -> None:
    """Olvida la corrida mostrada, para empezar de cero con otra zona o configuración."""
    olvidar_corrida_mostrada()
    for clave in ("resultado", "cache", "corrida_actual"):
        st.session_state.pop(clave, None)
    st.session_state["paso"] = "zona"


def ir_al_plan(indice: int) -> None:
    """Abre un plan en «Explorar» (se ejecuta antes de dibujar la página)."""
    st.session_state["plan"] = indice
    st.session_state["explorar_vista"] = VISTAS_EXPLORAR[0]
    st.session_state["paso"] = "explorar"


def elegir_plan(indice: int) -> None:
    st.session_state["plan"] = indice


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


def cabecera(paso: str, hay_resultado: bool, n_corridas: int, bloqueada: bool = False) -> None:
    """Logo, los cuatro pasos y el acceso a las corridas; queda fija al bajar por la página."""
    ids = [p for p, _ in PASOS]
    activo = ids.index(paso) if paso in ids else None
    with st.container(key="cabecera"):
        columnas = st.columns([1.3, 1, 1.15, 1.1, 1.05, 0.25, 1.25], vertical_alignment="center")
        columnas[0].markdown(tema.marca_html(), unsafe_allow_html=True)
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
    """Fuente del mapa y, con INEGI, el mapa de Chiapas donde se elige la zona con un clic."""
    st.radio("Fuente del mapa", list(FUENTES_MAPA), key="fuente_mapa", horizontal=True)
    if config.mapa.tipo != "inegi":
        st.columns([1, 3])[0].number_input("Semilla del mapa", 0, 999_999, key="semilla_mapa",
                                           help="Cambia el mapa sintético que se genera.")  # fmt: skip
        return
    selector_zona(config.mapa, ZONAS_CHIAPAS, key="selector_zona",
                  on_change=elegir_zona_en_el_mapa)  # fmt: skip
    st.caption("El rectángulo rojo es la zona de estudio (8 × 8 km). Haz clic en el mapa o en una "
               "zona de ejemplo (círculos azules) para moverla; el contorno verde es el límite de "
               "Chiapas. El mapa de fondo es de OpenStreetMap y necesita internet.")  # fmt: skip
    izquierda, centro, derecha = st.columns([2, 1, 1])
    zona = izquierda.selectbox("Zona de Chiapas", [*ZONAS_CHIAPAS, OTRA_ZONA], key="zona")
    centro.number_input("Longitud (centro)", -94.14, -90.37, step=0.01, format="%.4f",
                        key=f"longitud-{zona}")  # fmt: skip
    derecha.number_input("Latitud (centro)", 14.53, 17.98, step=0.01, format="%.4f",
                         key=f"latitud-{zona}")  # fmt: skip
    st.caption("Datos de INEGI de una zona de 8 × 8 km; la primera consulta de cada zona "
               "necesita internet.")  # fmt: skip


def vista_de_la_zona(config: Config) -> None:
    """El mapa de la zona elegida, su riesgo de ignición y la imagen satelital."""
    try:
        mapa = mapa_de(config.mapa)
    except (ErrorDeMapa, ValueError) as error:
        st.error(f"No se pudo preparar el mapa: {error}")
        return
    suave = selector_estilo_mapa()
    if mapa.origen == "inegi":
        st.caption("El algoritmo trabaja sobre esta zona de Chiapas con datos de INEGI. Los "
                   "tipos de vegetación son una asignación aproximada a los del catálogo; los "
                   "ríos son solo las corrientes perennes de escala 1:250 000.")  # fmt: skip
        aviso = aviso_poco_valor(mapa.zona_valor)
        if aviso:
            st.warning(aviso)
    else:
        st.caption("El algoritmo trabaja sobre este mapa sintético, con los rasgos de "
                   "La Sepultura.")  # fmt: skip
    izquierda, derecha = st.columns(2)
    with izquierda:
        mostrar(mapas.figura_mapa(mapa, None, suave=suave))
    with derecha:
        mostrar(mapas.figura_riesgo(mapa, suave=suave))
    nombre, vista, enlace, calcula_sobre_ella = vista_de_zona(config.mapa)
    st.subheader("La zona real")
    st.caption(f"{nombre}, en Google Maps. "
               + ("Es la misma zona sobre la que se calcula. " if calcula_sobre_ella
                  else "Solo es referencia visual: no se calcula sobre este terreno. ")
               + f"Requiere internet; [abrir en Google Maps]({enlace}).")  # fmt: skip
    st.iframe(vista, height=460)


def pagina_zona(config: Config) -> None:
    st.markdown(tema.portada_html(
        "Paso 1 de 4 · Zona", "Dónde abrir las brechas cortafuego",
        "Kanan propone dónde abrir brechas con un presupuesto limitado y las prueba contra "
        "cientos de incendios simulados. Empieza eligiendo la zona que quieres proteger.",
    ), unsafe_allow_html=True)  # fmt: skip
    controles_de_zona(config)
    st.button("Continuar a Configurar →", key="continuar-configurar", type="primary",
              on_click=ir_a, args=("configurar",))  # fmt: skip
    vista_de_la_zona(config)


# --- Paso 2: configurar -----------------------------------------------------------------


def resumen_de_corrida(config: Config) -> list[tuple[str, str]]:
    zona = (st.session_state["zona"] if config.mapa.tipo == "inegi"
            else f"Mapa sintético (semilla {config.mapa.semilla})")  # fmt: skip
    b, e = config.brechas, config.escenarios
    return [
        ("Zona", zona),
        ("Presupuesto", f"${b.presupuesto:,.0f}"),
        ("Brechas", f"{b.k} · {b.longitud_min_m:,.0f}–{b.longitud_max_m:,.0f} m"),
        ("Viento", f"{e.viento_vel_min:g}–{e.viento_vel_max:g} m/s · "
                   f"{e.viento_dir_min:.0f}–{e.viento_dir_max:.0f}°"),
    ]  # fmt: skip


def pagina_configurar(config: Config) -> None:
    n = estado.indice_preajuste(st.session_state)
    st.markdown(tema.portada_html(
        "Paso 2 de 4 · Configurar", "Configura la corrida",
        "Lo básico está a la vista. Los ajustes del algoritmo están plegados: los valores por "
        "omisión funcionan bien.",
    ), unsafe_allow_html=True)  # fmt: skip
    if st.session_state.get("error_corrida"):
        st.error(st.session_state["error_corrida"])
    principal, lateral = st.columns([2, 1])
    with principal:
        with st.container(key="tarjeta-presupuesto"):
            st.subheader("Presupuesto y brechas")
            st.caption("Cuánto puedes gastar y de qué tamaño pueden ser las brechas.")
            st.number_input("Presupuesto (pesos)", 50_000, 2_000_000, step=25_000,
                            key="presupuesto")  # fmt: skip
            st.slider("Número de brechas (K)", 2, 16, key="k")
            st.slider("Longitud de cada brecha (m)", 100, 5000, step=100, key="longitud")
        with st.container(key="tarjeta-viento"):
            controles, rosa = st.columns([3, 2], vertical_alignment="center")
            with controles:
                st.subheader("Viento y fuego")
                st.caption("Kanan simula incendios con viento dentro de este rango.")
                st.slider("Velocidad del viento (m/s)", 0.0, 20.0, step=0.5, key="viento_vel",
                          help="Rango de la velocidad del viento en los incendios simulados.")  # fmt: skip
                desde, hasta = st.columns(2)
                desde.number_input("Sopla desde (° azimut)", 0, 360, step=5, key="dir_min",
                                   help="El azimut cuenta los grados desde el norte: 0° es norte, "
                                   "90° es este, 180° sur y 270° oeste.")  # fmt: skip
                hasta.number_input("Hasta (° azimut)", 0, 360, step=5, key="dir_max")
                st.slider("Duración máxima del incendio (pasos)", 10, 120, key="duracion")
            with rosa:
                st.markdown(tema.rosa_de_vientos_html(config.escenarios.viento_dir_min,
                                                      config.escenarios.viento_dir_max),
                            unsafe_allow_html=True)  # fmt: skip
                st.caption("0° es norte y 90° es este. El rango puede cruzar el norte.")
        with st.expander("Avanzado: algoritmo genético"):
            st.caption("El algoritmo genético va mejorando un conjunto de planes de brechas. Los "
                       "valores por omisión funcionan bien.")  # fmt: skip
            st.number_input("Población (par)", 4, 400, step=2, key=f"poblacion-{n}",
                            help="Cuántos planes compiten en cada generación.")  # fmt: skip
            st.number_input("Generaciones", 1, 1000, step=10, key=f"generaciones-{n}",
                            help="Cuántas veces se renueva el conjunto de planes.")  # fmt: skip
            st.number_input("Escenarios de entrenamiento", 5, 1000, step=10,
                            key=f"entrenamiento-{n}",
                            help="Incendios simulados con los que el algoritmo aprende.")  # fmt: skip
            st.number_input("Escenarios de prueba", 5, 2000, step=50, key=f"prueba-{n}",
                            help="Incendios que el algoritmo nunca vio, para medir cada plan.")  # fmt: skip
            st.number_input("Semilla", 0, 999_999, key="semilla",
                            help="Con la misma semilla se repite la misma corrida.")  # fmt: skip
    with lateral, st.container(key="tarjeta-tu-corrida"):
        st.subheader("Tu corrida")
        st.radio("Tamaño de la corrida", list(PREAJUSTES), key="preajuste", horizontal=True)
        st.markdown(tema.resumen_html(resumen_de_corrida(config)), unsafe_allow_html=True)
        e = config.escenarios
        st.caption(f"Kanan aprende con {e.n_entrenamiento} incendios y se examina con "
                   f"{e.n_prueba} que nunca vio.")  # fmt: skip
        st.checkbox("Comparar también con búsqueda aleatoria", key=f"busqueda-{n}",
                    help="Repite todas las evaluaciones del algoritmo con planes al azar; "
                    "duplica el tiempo.")  # fmt: skip
        st.button("Ejecutar", type="primary", width="stretch", key="ejecutar",
                  on_click=pedir_ejecucion)  # fmt: skip
        tiempo = list(PREAJUSTES)[n].split("(", 1)[-1].rstrip(")")
        st.caption(f"Tiempo estimado: {tiempo}. Es un prototipo de apoyo a la decisión, no una "
                   "recomendación operativa.")  # fmt: skip


# --- Ejecución --------------------------------------------------------------------------


def pantalla_ejecutando(config: Config) -> None:
    """Corre el algoritmo mostrando en qué etapa va. Al terminar abre el resultado."""
    try:
        config.validar()
    except ValueError as error:
        st.session_state.update(ejecutando=False, paso="configurar",
                                error_corrida=f"Configuración no válida: {error}")  # fmt: skip
        st.rerun()
    tamano = list(PREAJUSTES)[estado.indice_preajuste(st.session_state)].lower()
    st.markdown(tema.portada_html(
        "Ejecutando", "Kanan está buscando los mejores planes",
        f"Cada plan se prueba contra cientos de incendios simulados. Corrida {tamano}.",
    ), unsafe_allow_html=True)  # fmt: skip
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


# --- Paso 3: resultado ------------------------------------------------------------------


def pagina_resultado(resultado: ResultadoCorrida, config: Config) -> None:
    corrida = resultado.sistema.config
    base = resultado.metodo(SIN_BRECHAS)
    azar = resultado.metodo(AL_AZAR)
    mejor = resultado.metodo(nombre_kanan(MENOR_AREA))
    entrenamiento = resultado.frente_objetivos[resultado.elegidos[MENOR_AREA], AREA]
    colores = colores_de_planes(resultado)
    aviso_de_cambios(resultado, config)

    numero = st.session_state.get("corrida_actual")
    origen = "INEGI · Chiapas" if corrida.mapa.tipo == "inegi" else "Mapa sintético"
    contexto = (f"{f'Corrida {numero} · ' if numero else ''}{origen} · "
                f"${corrida.brechas.presupuesto:,.0f} · {corrida.brechas.k} brechas")  # fmt: skip
    reduccion = mejor.reduccion_frente_a(base)
    n_prueba = len(resultado.sistema.prueba)
    if reduccion > 0:
        titular = (f"Con el plan de más protección, arden {mejor.area_media:,.0f} ha en lugar "
                   f"de {base.area_media:,.0f}")  # fmt: skip
        texto = (f"Una reducción de {reduccion:.0%}, medida en {n_prueba} incendios que el "
                 "algoritmo nunca vio y con el mismo presupuesto para todos los métodos.")  # fmt: skip
    else:
        titular = "En esta corrida las brechas no redujeron el área quemada"
        texto = f"Se midió en {n_prueba} incendios que el algoritmo nunca vio."
    cuerpo, acciones = st.columns([3, 1], vertical_alignment="bottom")
    cuerpo.markdown(tema.portada_html(f"Paso 3 de 4 · {contexto}", titular, texto),
                    unsafe_allow_html=True)  # fmt: skip
    filas_comparacion = tablas.filas_comparacion(resultado.comparacion, base)
    with acciones:
        st.download_button("Descargar CSV", a_csv(filas_comparacion), "comparacion.csv",
                           "text/csv", width="stretch")  # fmt: skip
        st.button("Borrar resultados", width="stretch", key="borrar", on_click=borrar_resultados)
    if mejor.area_media >= azar.area_media:
        st.warning("En esta corrida Kanan no superó a las brechas al azar. Prueba con más "
                   "generaciones o más escenarios de entrenamiento.")  # fmt: skip

    for columna, clave in zip(st.columns(len(ORDEN_TARJETAS)), ORDEN_TARJETAS, strict=True):
        indice = resultado.elegidos[clave]
        plan = resultado.metodo(nombre_kanan(clave))
        destacada = clave == MENOR_AREA
        with columna, st.container(key=f"tarjeta-{'destacada-' if destacada else ''}{clave}"):
            st.markdown(tema.tarjeta_plan_html(
                NOMBRES_VISTA[clave], colores[clave], FRASES_PLAN[clave], plan.area_media,
                plan.reduccion_frente_a(base), plan.costo_medio,
                "Recomendado" if destacada else None,
            ), unsafe_allow_html=True)  # fmt: skip
            st.button("Ver este plan →", key=f"ver-{clave}", on_click=ir_al_plan,
                      args=(indice,), type="primary" if destacada else "secondary",
                      width="stretch")  # fmt: skip

    # Primero los métodos de referencia y después los tres planes de Kanan, en el orden de las
    # tarjetas.
    orden = {nombre_kanan(c): i for i, c in enumerate(ORDEN_TARJETAS)}
    comparados = sorted(resultado.comparacion, key=lambda r: orden.get(r.nombre, -1))
    filas = [(nombre_visible(r.nombre, resultado), r.area_media,
              colores.get(clave_de_plan(r.nombre, resultado), estilo.REFERENCIA))
             for r in comparados]  # fmt: skip
    nota = ("«Búsqueda aleatoria» prueba tantos planes al azar como evaluó Kanan. "
            if any(r.nombre == "Búsqueda aleatoria" for r in resultado.comparacion) else "")
    st.markdown(tema.barras_html(
        "Área quemada por método",
        f"Hectáreas que arden en promedio en los incendios de prueba. Menos es mejor. {nota}",
        filas), unsafe_allow_html=True)  # fmt: skip

    st.subheader("Dónde van las brechas")
    suave = selector_estilo_mapa()
    plan_mapa = resultado.frente_planes[resultado.elegidos[MENOR_AREA]][None]
    brechas = resultado.sistema.trazador.brechas(plan_mapa)[0]
    izquierda, derecha = st.columns([1.4, 1], vertical_alignment="center")
    with izquierda:
        mostrar(mapas.figura_mapa(resultado.sistema.mapa, None, brechas,
                                  "Plan de más protección", suave=suave))  # fmt: skip
    with derecha:
        st.button("Explorar este plan →", key="explorar-recomendado", type="primary",
                  on_click=ir_al_plan, args=(resultado.elegidos[MENOR_AREA],))  # fmt: skip

    with st.expander("Cifras de la corrida, tabla y dispersión por escenario"):
        a, b, c, d = st.columns(4)
        a.metric("Kanan (menor área)", f"{mejor.area_media:,.0f} ha",
                 f"{-mejor.reduccion_frente_a(base):.0%} vs. sin brechas", delta_color="inverse")  # fmt: skip
        b.metric("Brechas al azar", f"{azar.area_media:,.0f} ha",
                 f"{-azar.reduccion_frente_a(base):.0%} vs. sin brechas", delta_color="inverse")  # fmt: skip
        c.metric("Planes en el frente", len(resultado.frente_planes))
        d.metric("Optimización", f"{resultado.segundos['optimizacion']:.1f} s")
        d.caption(f"{resultado.ag.evaluaciones:,} planes evaluados")
        st.dataframe(filas_comparacion, width="stretch", hide_index=True)
        mostrar(graficas.figura_comparacion(resultado.comparacion))
        mostrar(graficas.figura_cajas(resultado.comparacion))
    st.caption(
        f"Todos los métodos usan el mismo presupuesto y se miden en {n_prueba} incendios que el "
        f"algoritmo nunca vio. En los de entrenamiento, el mejor plan obtuvo "
        f"{entrenamiento:,.0f} ha: la diferencia mide cuánto se ajustó a los incendios que vio."
    )


# --- Paso 4: explorar -------------------------------------------------------------------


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


def vista_planes(resultado: ResultadoCorrida) -> None:
    sistema = resultado.sistema
    mapa, trazador, simulador = sistema.mapa, sistema.trazador, sistema.simulador
    cache = st.session_state["cache"]
    n = len(resultado.frente_planes)
    st.session_state.setdefault("plan", resultado.elegidos[MENOR_AREA])
    base = resultado.metodo(SIN_BRECHAS)
    colores = colores_de_planes(resultado)

    st.markdown("**Elige un plan** con las tarjetas, con el selector o haciendo clic en un punto "
                "de la gráfica.")
    columnas = st.columns([1, 1, 1, 0.8])
    for columna, clave in zip(columnas, ORDEN_TARJETAS, strict=False):
        indice = resultado.elegidos[clave]
        plan_k = resultado.metodo(nombre_kanan(clave))
        elegido = int(st.session_state["plan"]) == indice
        with columna, st.container(key=f"tarjeta-{'destacada-' if elegido else ''}{clave}"):
            st.markdown(tema.tarjeta_plan_html(
                NOMBRES_VISTA[clave], colores[clave], "", plan_k.area_media,
                plan_k.reduccion_frente_a(base), plan_k.costo_medio,
                "Elegido" if elegido else None, compacta=True,
            ), unsafe_allow_html=True)  # fmt: skip
            st.button("Ver este plan", key=f"elegir-{clave}", on_click=elegir_plan,
                      args=(indice,), type="primary" if elegido else "secondary",
                      width="stretch")  # fmt: skip
    columnas[-1].number_input("Otro plan del frente", 0, n - 1, key="plan")
    plan = int(st.session_state["plan"])

    izquierda, derecha = st.columns([1.15, 1])
    with izquierda:
        st.subheader("Todos los planes posibles")
        st.caption("Cada punto es un plan del frente de Pareto. Haz clic en uno para verlo en "
                   "el mapa.")  # fmt: skip
        ejes = st.columns(2)
        eje_x = ejes[0].selectbox("Eje horizontal", OBJETIVOS, 0, format_func=ETIQUETAS.get)
        eje_y = ejes[1].selectbox("Eje vertical", OBJETIVOS, 2, format_func=ETIQUETAS.get)
        evento = grafica_frente(resultado, plan, eje_x, eje_y)
        puntos = evento.selection.get("clic", []) if evento else []
        if puntos and puntos != st.session_state.get("ultimo_clic"):
            st.session_state["ultimo_clic"] = puntos
            st.session_state["plan_pendiente"] = int(puntos[0]["plan"])
            st.rerun()

    cromosoma = resultado.frente_planes[plan : plan + 1]
    brechas = trazador.brechas(cromosoma)[0]
    trazado = trazador.trazar(cromosoma)
    mascara = trazado.mascaras[0]
    if plan not in cache:
        cache[plan] = sistema.evaluador.medir(cromosoma, sistema.prueba)
    medicion = cache[plan]
    if "sin" not in cache:
        cache["sin"] = sistema.evaluador.medir_sin_brechas(sistema.prueba)
    sin = cache["sin"]

    with derecha:
        st.subheader(f"Plan {plan} en el mapa")
        suave = selector_estilo_mapa()
        mostrar(mapas.figura_mapa(mapa, None, brechas, f"Plan {plan} de {n - 1}", suave=suave))

    en_prueba = medicion.objetivos()[0]
    reduccion = 1 - en_prueba[AREA] / sin.objetivos()[0][AREA]
    a, b, c, d = st.columns(4)
    a.metric("Área quemada (prueba)", f"{en_prueba[AREA]:,.0f} ha", f"{-reduccion:.0%}",
             delta_color="inverse")  # fmt: skip
    b.metric("Valor afectado (prueba)", f"{en_prueba[1]:,.0f}")
    c.metric("Costo", f"${en_prueba[COSTO]:,.0f}")
    c.caption(f"{en_prueba[COSTO] / trazador.config.presupuesto:.0%} del presupuesto")
    d.metric("Impacto ecológico", f"{en_prueba[3]:.2f} ha eq.",
             help="Hectáreas equivalentes de vegetación que se desmontan al abrir las brechas.")  # fmt: skip
    with st.expander("Ver genes de las brechas de este plan"):
        st.dataframe(tablas.filas_brechas(f"Plan {plan}", brechas), width="stretch",
                     hide_index=True)  # fmt: skip

    st.subheader("Mira un incendio, sin y con el plan")
    st.caption("Los incendios van de los que más ayuda el plan a los que menos.")
    diferencia = sin.area_ha[0] - medicion.area_ha[0]
    orden = np.argsort(-diferencia)
    escenario = st.selectbox(
        "Escenario de prueba",
        orden.tolist(),
        format_func=lambda i: (
            f"#{i} · viento {sistema.prueba.viento_vel[i]:.0f} m/s hacia "
            f"{sistema.prueba.viento_dir[i]:.0f}° · sin brechas {sin.area_ha[0][i]:,.0f} ha · "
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

    st.subheader("Probabilidad de quema")
    st.caption("Fracción de los escenarios de prueba en que arde cada celda.")
    if "prob_sin" not in cache:
        cache["prob_sin"] = simulador.probabilidad_quema(None, sistema.prueba)
    mostrar(mapas.figura_probabilidad(
        mapa, cache["prob_sin"], simulador.probabilidad_quema(mascara, sistema.prueba), brechas,
        f"Plan {plan}", suave=suave,
    ))  # fmt: skip


def vista_evolucion(resultado: ResultadoCorrida) -> None:
    colores = colores_de_planes(resultado)
    st.markdown(tema.portada_html(
        "Evolución", "Cómo fue mejorando el algoritmo, generación por generación",
        "Valores sobre los escenarios de entrenamiento: los incendios que el algoritmo sí vio.",
    ), unsafe_allow_html=True)  # fmt: skip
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


def vista_datos(resultado: ResultadoCorrida) -> None:
    st.markdown(tema.portada_html(
        "Datos", "Descarga lo que necesites",
        "Nada se guarda en disco: los archivos se generan al descargarlos.",
    ), unsafe_allow_html=True)  # fmt: skip
    base = resultado.metodo(SIN_BRECHAS)
    descargas = {
        "comparacion.csv": (tablas.filas_comparacion(resultado.comparacion, base),
                            "Los métodos comparados: área, valor, costo e impacto."),
        "frente_pareto.csv": (tablas.filas_frente(resultado.frente_planes,
                                                  resultado.frente_objetivos),
                              "Los planes del frente de Pareto con sus cuatro objetivos."),
        "planes_brechas.csv": (filas_planes_elegidos(resultado),
                               "Las brechas de los tres planes que elige Kanan."),
    }  # fmt: skip
    for columna, (nombre, (filas, detalle)) in zip(st.columns(len(descargas)),
                                                   descargas.items(), strict=True):  # fmt: skip
        with columna, st.container(key=f"tarjeta-descarga-{nombre.removesuffix('.csv')}"):
            st.caption(detalle)
            st.download_button(nombre, a_csv(filas), nombre, "text/csv", width="stretch")
    st.subheader("Configuración de esta corrida")
    st.json(resultado.sistema.config.a_dict(), expanded=1)
    st.caption("Para el reporte HTML con animaciones: `kanan ejecutar --reporte`.")


def pagina_explorar(resultado: ResultadoCorrida, config: Config) -> None:
    aviso_de_cambios(resultado, config)
    st.markdown(tema.portada_html(
        "Paso 4 de 4 · Explorar", "Explora los planes de Kanan",
        "Compara los planes, mira cómo avanza un incendio con y sin brechas y descarga los datos.",
    ), unsafe_allow_html=True)  # fmt: skip
    # Un selector con estado en lugar de st.tabs: la vista sobrevive a cada recarga (un clic en
    # la gráfica recarga la página) y solo se dibuja la que está a la vista.
    st.radio("Vista", VISTAS_EXPLORAR, key="explorar_vista", horizontal=True,
             label_visibility="collapsed")  # fmt: skip
    vistas = {"Planes": vista_planes, "Evolución": vista_evolucion, "Datos": vista_datos}
    vistas[st.session_state["explorar_vista"]](resultado)


# --- Corridas guardadas -----------------------------------------------------------------


def describir_corrida(resultado: ResultadoCorrida) -> str:
    c = resultado.sistema.config
    origen = "INEGI" if c.mapa.tipo == "inegi" else "Sintético"
    tamano = "completa" if c.ag.generaciones >= 200 else "rápida"
    return f"{origen} · {c.brechas.k} brechas · {tamano}"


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
    st.markdown(tema.portada_html(
        "Corridas", "Tus corridas",
        "Cada corrida queda guardada en esta sesión. Compara dos para ver qué cambió al mover "
        "el presupuesto o la zona.",
    ), unsafe_allow_html=True)  # fmt: skip
    st.button("+ Nueva corrida", key="nueva-corrida", on_click=ir_a, args=("configurar",))
    for corrida in reversed(historial):
        cifras = cifras_de_corrida(corrida["resultado"])
        with st.container(key=f"tarjeta-corrida-{corrida['id']}"):
            izquierda, centro, derecha = st.columns([3, 2, 1], vertical_alignment="center")
            marca = " · actual" if corrida["id"] == actual else ""
            izquierda.markdown(f"**{corrida['nombre']}{marca}**  \n"
                               f"{describir_corrida(corrida['resultado'])}")  # fmt: skip
            centro.markdown(f"**{cifras['area']:,.0f} ha**  \n−{cifras['reduccion']:.1%} "
                            "frente a sin brechas")  # fmt: skip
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
    filas = [
        {"": "Presupuesto", na: f"${ra['presupuesto']:,.0f}", nb: f"${rb['presupuesto']:,.0f}"},
        {"": "Área quemada (plan de más protección)", na: f"{ra['area']:,.0f} ha",
         nb: f"{rb['area']:,.0f} ha"},
        {"": "Reducción frente a sin brechas", na: f"{ra['reduccion']:.1%}",
         nb: f"{rb['reduccion']:.1%}"},
        {"": "Costo del plan más barato", na: f"${ra['costo_barato']:,.0f}",
         nb: f"${rb['costo_barato']:,.0f}"},
    ]  # fmt: skip
    st.dataframe(filas, width="stretch", hide_index=True)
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
        sesion["plan"] = sesion.pop("plan_pendiente")

    resultado: ResultadoCorrida | None = sesion.get("resultado")
    paso = sesion.setdefault("paso", "zona")
    if resultado is None and paso in ("resultado", "explorar"):
        paso = sesion["paso"] = "zona"
    config = estado.config_desde_estado(sesion)
    n_corridas = len(sesion.get("historial", []))

    if sesion.get("ejecutando"):
        cabecera(paso, resultado is not None, n_corridas, bloqueada=True)
        pantalla_ejecutando(config)
        return
    cabecera(paso, resultado is not None, n_corridas)
    if paso == "zona":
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
