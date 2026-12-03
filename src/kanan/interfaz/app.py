"""Aplicación interactiva de Kanan.

Se abre con ``kanan app``. Corre el algoritmo con los parámetros de la barra lateral y deja
explorar el resultado sin generar archivos: comparación con los métodos de referencia, cada
plan del frente de Pareto sobre el mapa, incendios simulados paso a paso y la evolución.

Esta capa no calcula nada propio: llama a ``aplicacion.corrida`` y dibuja con ``salidas``.
"""

from __future__ import annotations

import csv
import io
import time
from dataclasses import replace

import altair as alt
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from kanan.aplicacion.corrida import (
    AL_AZAR,
    DESCRIPCIONES,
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
from kanan.interfaz import tema
from kanan.interfaz.selector_zona import leer_eleccion, selector_zona
from kanan.optimizacion.aptitud import AREA, COSTO, ETIQUETAS, OBJETIVOS
from kanan.optimizacion.seleccion import MENOR_AREA, NOMBRES
from kanan.salidas import estilo, graficas, mapas, tablas
from kanan.salidas.reporte import vista_de_zona

PREAJUSTES = {
    "Rápida (unos 10 s)": {"poblacion": 40, "generaciones": 40, "entrenamiento": 100,
                           "prueba": 200, "azar": 10, "busqueda": False},
    "Completa (cerca de 1 min)": {"poblacion": 100, "generaciones": 200, "entrenamiento": 300,
                                  "prueba": 500, "azar": 30, "busqueda": True},
}  # fmt: skip
# Pausa en segundos entre cuadros al reproducir un incendio. (Comentario y no cadena suelta:
# Streamlit muestra en la página las cadenas sueltas del guion.)
VELOCIDADES = {"Lenta": 0.35, "Normal": 0.12, "Rápida": 0.0}
MAX_CUADROS_REPRODUCCION = 60
FUENTES_MAPA = {"Sintético": "sintetico", "INEGI (Chiapas)": "inegi"}
OTRA_ZONA = "Otra (coordenadas)"
OTRO_PLAN = "Otro plan del frente"
SELECCIONADO = "Seleccionado"


def mostrar(figura) -> None:
    """Muestra una figura de matplotlib y la libera."""
    st.pyplot(figura, width="stretch")
    plt.close(figura)


def a_csv(filas: list[tablas.Fila]) -> str:
    salida = io.StringIO()
    escritor = csv.DictWriter(salida, fieldnames=list(filas[0]))
    escritor.writeheader()
    escritor.writerows(filas)
    return salida.getvalue()


def borrar_resultados() -> None:
    """Olvida la corrida mostrada, para empezar de cero con otra zona o configuración."""
    for clave in ("resultado", "cache", "plan", "plan_pendiente", "ultimo_clic", "seccion"):
        st.session_state.pop(clave, None)


# --- Barra lateral ----------------------------------------------------------------------


def barra_lateral() -> tuple[Config, bool]:
    """Entradas del sistema. Devuelve la configuración y si se pidió ejecutar."""
    base = Config()
    with st.sidebar:
        st.markdown('<p class="k-panel-titulo">Tu corrida</p>', unsafe_allow_html=True)
        st.caption("Lo básico está a la vista; los ajustes del algoritmo, en «Avanzado».")
        nombre = st.radio("Tamaño de la corrida", list(PREAJUSTES), key="preajuste")
        pre = PREAJUSTES[nombre]
        n = list(PREAJUSTES).index(nombre)  # cambia las claves para reiniciar los campos
        pulsado = st.button("Ejecutar", type="primary", width="stretch", key="ejecutar")
        if "resultado" in st.session_state:
            st.button("Borrar resultados", width="stretch", key="borrar",
                      on_click=borrar_resultados)  # fmt: skip

        with st.expander("Mapa", expanded=True):
            fuente = FUENTES_MAPA[st.radio("Fuente del mapa", list(FUENTES_MAPA),
                                           key="fuente_mapa")]  # fmt: skip
            mapa_config = base.mapa
            if fuente == "inegi":
                zona = st.selectbox("Zona de Chiapas", [*ZONAS_CHIAPAS, OTRA_ZONA], key="zona")
                lon0, lat0 = ZONAS_CHIAPAS.get(zona, (base.mapa.longitud, base.mapa.latitud))
                # El valor inicial va en el estado y no en ``value``: el mapa también lo cambia.
                st.session_state.setdefault(f"longitud-{zona}", lon0)
                st.session_state.setdefault(f"latitud-{zona}", lat0)
                longitud = st.number_input("Longitud (centro)", -94.14, -90.37, step=0.01,
                                           format="%.4f", key=f"longitud-{zona}")  # fmt: skip
                latitud = st.number_input("Latitud (centro)", 14.53, 17.98, step=0.01,
                                          format="%.4f", key=f"latitud-{zona}")  # fmt: skip
                st.caption("Datos de INEGI de una zona de 8 × 8 km; la primera consulta de "
                           "cada zona necesita internet.")  # fmt: skip
                mapa_config = replace(base.mapa, tipo="inegi", longitud=float(longitud),
                                      latitud=float(latitud))  # fmt: skip
            else:
                semilla_mapa = st.number_input("Semilla del mapa", 0, 999_999, base.mapa.semilla,
                                               key="semilla_mapa")  # fmt: skip
                mapa_config = replace(base.mapa, semilla=int(semilla_mapa))

        with st.expander("Brechas y presupuesto", expanded=True):
            presupuesto = st.number_input("Presupuesto (pesos)", 50_000, 2_000_000,
                                          int(base.brechas.presupuesto), 25_000,
                                          key="presupuesto")  # fmt: skip
            k = st.slider("Número de brechas (K)", 2, 16, base.brechas.k, key="k")
            lon_min, lon_max = st.slider(
                "Longitud de cada brecha (m)", 100, 5000,
                (int(base.brechas.longitud_min_m), int(base.brechas.longitud_max_m)), 100,
                key="longitud",
            )  # fmt: skip
        with st.expander("Viento y fuego", expanded=True):
            vel_min, vel_max = st.slider(
                "Velocidad del viento (m/s)", 0.0, 20.0,
                (base.escenarios.viento_vel_min, base.escenarios.viento_vel_max), 0.5,
                key="viento_vel",
            )  # fmt: skip
            dir_min = st.slider("Viento hacia: desde (azimut °)", 0, 360,
                                int(base.escenarios.viento_dir_min), 5, key="dir_min")  # fmt: skip
            dir_max = st.slider("Viento hacia: hasta (azimut °)", 0, 360,
                                int(base.escenarios.viento_dir_max), 5, key="dir_max")  # fmt: skip
            st.caption("0° es norte y 90° es este. El rango puede cruzar el norte.")
        with st.expander("Avanzado"):
            st.markdown("**Simulación**")
            duracion = st.slider("Duración máxima del incendio (pasos)", 10, 120,
                                 base.fuego.duracion_max, key="duracion")  # fmt: skip
            st.markdown("**Algoritmo genético**")
            poblacion = st.number_input("Población (par)", 4, 400, pre["poblacion"], 2,
                                        key=f"poblacion-{n}")  # fmt: skip
            generaciones = st.number_input("Generaciones", 1, 1000, pre["generaciones"], 10,
                                           key=f"generaciones-{n}")  # fmt: skip
            entrenamiento = st.number_input("Escenarios de entrenamiento", 5, 1000,
                                            pre["entrenamiento"], 10,
                                            key=f"entrenamiento-{n}")  # fmt: skip
            prueba = st.number_input("Escenarios de prueba", 5, 2000, pre["prueba"], 50,
                                     key=f"prueba-{n}")  # fmt: skip
            semilla = st.number_input("Semilla", 0, 999_999, base.ag.semilla, key="semilla")
            busqueda = st.checkbox(
                "Comparar con búsqueda aleatoria", pre["busqueda"], key=f"busqueda-{n}",
                help="Repite todas las evaluaciones del algoritmo con planes al azar; "
                "duplica el tiempo.",
            )

    config = replace(
        base,
        mapa=mapa_config,
        brechas=replace(base.brechas, presupuesto=float(presupuesto), k=int(k),
                        longitud_min_m=float(lon_min), longitud_max_m=float(lon_max)),
        fuego=replace(base.fuego, duracion_max=int(duracion)),
        escenarios=replace(base.escenarios, viento_vel_min=vel_min, viento_vel_max=vel_max,
                           viento_dir_min=float(dir_min), viento_dir_max=float(dir_max),
                           n_entrenamiento=int(entrenamiento), n_prueba=int(prueba)),
        ag=replace(base.ag, poblacion=int(poblacion), generaciones=int(generaciones),
                   semilla=int(semilla)),
        validacion=replace(base.validacion, n_planes_azar=pre["azar"],
                           busqueda_aleatoria=busqueda),
    )  # fmt: skip
    return config, pulsado


def correr(config: Config) -> ResultadoCorrida | None:
    try:
        config.validar()
    except ValueError as error:
        st.error(f"Configuración no válida: {error}")
        return None
    barra = st.progress(0.0, text="Preparando el simulador…")

    def progreso(generacion: int, total: int) -> None:
        barra.progress(0.8 * generacion / total, text=f"Generación {generacion} de {total}")

    def avisar(mensaje: str) -> None:
        if mensaje.startswith("Validando"):
            barra.progress(0.85, text=f"{mensaje}…")

    try:
        resultado = ejecutar(config, avisar, progreso)
    except (ErrorDeMapa, ValueError) as error:
        barra.empty()
        st.error(f"No se pudo preparar el mapa: {error}")
        return None
    barra.empty()
    return resultado


# --- Pestañas ---------------------------------------------------------------------------


def ir_al_plan(indice: int) -> None:
    """Abre un plan en «Explorar planes» (se ejecuta antes de dibujar la página)."""
    st.session_state["plan"] = indice
    st.session_state["seccion"] = "Explorar planes"


def pestana_resultado(resultado: ResultadoCorrida) -> None:
    config = resultado.sistema.config
    base = resultado.metodo(SIN_BRECHAS)
    azar = resultado.metodo(AL_AZAR)
    mejor = resultado.metodo(nombre_kanan(MENOR_AREA))
    entrenamiento = resultado.frente_objetivos[resultado.elegidos[MENOR_AREA], AREA]
    colores = dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))
    origen = "INEGI · Chiapas" if config.mapa.tipo == "inegi" else "Mapa sintético"
    contexto = (f"{origen} · ${config.brechas.presupuesto:,.0f} · "
                f"{config.brechas.k} brechas")  # fmt: skip
    reduccion = mejor.reduccion_frente_a(base)
    if reduccion > 0:
        titular = (f"Con el plan de menor área, arden {mejor.area_media:,.0f} ha en lugar de "
                   f"{base.area_media:,.0f}")  # fmt: skip
        texto = (f"Una reducción de {reduccion:.0%}, medida en {len(resultado.sistema.prueba)} "
                 "incendios que el algoritmo nunca vio y con el mismo presupuesto para todos "
                 "los métodos.")  # fmt: skip
    else:
        titular = "En esta corrida las brechas no redujeron el área quemada"
        texto = (f"Se midió en {len(resultado.sistema.prueba)} incendios que el algoritmo "
                 "nunca vio.")  # fmt: skip
    st.markdown(tema.portada_html(contexto, titular, texto), unsafe_allow_html=True)
    if mejor.area_media >= azar.area_media:
        st.warning("En esta corrida Kanan no superó a las brechas al azar. Prueba con más "
                   "generaciones o más escenarios de entrenamiento.")  # fmt: skip

    # Los tres planes que elige Kanan; cada tarjeta abre ese plan en «Explorar planes».
    for columna, (clave, indice) in zip(st.columns(len(resultado.elegidos)),
                                        resultado.elegidos.items(), strict=True):  # fmt: skip
        plan = resultado.metodo(nombre_kanan(clave))
        destacada = clave == MENOR_AREA
        with columna, st.container(key=f"tarjeta-{'destacada-' if destacada else ''}{clave}"):
            st.markdown(tema.tarjeta_plan_html(
                NOMBRES[clave], colores[clave], DESCRIPCIONES[clave], plan.area_media,
                plan.reduccion_frente_a(base), plan.costo_medio,
                "Destacado" if destacada else None,
            ), unsafe_allow_html=True)  # fmt: skip
            st.button("Ver este plan →", key=f"ver-{clave}", on_click=ir_al_plan,
                      args=(indice,), type="primary" if destacada else "secondary",
                      width="stretch")  # fmt: skip

    filas = [(r.nombre, r.area_media, colores.get(clave_de(r.nombre, resultado), estilo.REFERENCIA))
             for r in resultado.comparacion]  # fmt: skip
    st.markdown(tema.barras_html("Área quemada por método",
                                 "Hectáreas que arden en promedio en los incendios de prueba. "
                                 "Menos es mejor.", filas), unsafe_allow_html=True)  # fmt: skip

    a, b, c, d = st.columns(4)
    a.metric("Kanan (menor área)", f"{mejor.area_media:,.0f} ha",
             f"{-mejor.reduccion_frente_a(base):.0%} vs. sin brechas", delta_color="inverse")  # fmt: skip
    b.metric("Brechas al azar", f"{azar.area_media:,.0f} ha",
             f"{-azar.reduccion_frente_a(base):.0%} vs. sin brechas", delta_color="inverse")  # fmt: skip
    c.metric("Planes en el frente", len(resultado.frente_planes))
    d.metric("Optimización", f"{resultado.segundos['optimizacion']:.1f} s")
    d.caption(f"{resultado.ag.evaluaciones:,} planes evaluados")
    st.caption(
        f"Todos los métodos usan el mismo presupuesto y se miden en "
        f"{len(resultado.sistema.prueba)} incendios que el algoritmo nunca vio. En los de "
        f"entrenamiento, el mejor plan obtuvo {entrenamiento:,.0f} ha: la diferencia mide cuánto "
        f"se ajustó a los incendios que vio."
    )
    with st.expander("Tabla y dispersión por escenario"):
        st.dataframe(tablas.filas_comparacion(resultado.comparacion, base), width="stretch",
                     hide_index=True)  # fmt: skip
        mostrar(graficas.figura_comparacion(resultado.comparacion))
        mostrar(graficas.figura_cajas(resultado.comparacion))


def clave_de(nombre_metodo: str, resultado: ResultadoCorrida) -> str | None:
    """Clave del plan de Kanan que lleva ese nombre en la comparación (None si es otro método)."""
    return next((c for c in resultado.elegidos if nombre_kanan(c) == nombre_metodo), None)


def grafica_frente(resultado: ResultadoCorrida, plan: int, eje_x: str, eje_y: str):
    """Frente de Pareto con selección por clic; devuelve el evento de Streamlit."""
    colores = dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))
    por_indice = {i: NOMBRES[c] for c, i in resultado.elegidos.items()}
    datos = pd.DataFrame(resultado.frente_objetivos, columns=[ETIQUETAS[o] for o in OBJETIVOS])
    datos["plan"] = np.arange(len(datos))
    datos["grupo"] = [por_indice.get(i, OTRO_PLAN) for i in datos["plan"]]
    datos.loc[plan, "grupo"] = SELECCIONADO
    dominio = [OTRO_PLAN, *(NOMBRES[c] for c in colores), SELECCIONADO]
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


def elegir_plan(indice: int) -> None:
    st.session_state["plan"] = indice


def pestana_planes(resultado: ResultadoCorrida) -> None:
    sistema = resultado.sistema
    mapa, trazador, simulador = sistema.mapa, sistema.trazador, sistema.simulador
    cache = st.session_state["cache"]
    n = len(resultado.frente_planes)
    st.session_state.setdefault("plan", resultado.elegidos[MENOR_AREA])

    st.markdown(tema.portada_html(
        "Explorar planes", f"Plan {int(st.session_state['plan'])} de {n - 1} del frente",
        "Elige uno de los tres planes de Kanan, escribe otro número o haz clic en un punto de la "
        "gráfica. El mapa, el incendio simulado y las cifras siguen al plan elegido.",
    ), unsafe_allow_html=True)  # fmt: skip
    base = resultado.metodo(SIN_BRECHAS)
    colores = dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))
    columnas = st.columns([1, 1, 1, 0.8])
    for columna, (clave, indice) in zip(columnas, resultado.elegidos.items(), strict=False):
        plan_k = resultado.metodo(nombre_kanan(clave))
        elegido = int(st.session_state["plan"]) == indice
        with columna, st.container(key=f"tarjeta-{'destacada-' if elegido else ''}{clave}"):
            st.markdown(tema.tarjeta_plan_html(
                NOMBRES[clave], colores[clave], "", plan_k.area_media,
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
        mostrar(mapas.figura_mapa(mapa, None, brechas, f"Plan {plan} de {n - 1}"))

    en_prueba = medicion.objetivos()[0]
    reduccion = 1 - en_prueba[AREA] / sin.objetivos()[0][AREA]
    a, b, c, d = st.columns(4)
    a.metric("Área quemada (prueba)", f"{en_prueba[AREA]:,.0f} ha", f"{-reduccion:.0%}",
             delta_color="inverse")  # fmt: skip
    b.metric("Valor afectado (prueba)", f"{en_prueba[1]:,.0f}")
    c.metric("Costo", f"${en_prueba[COSTO]:,.0f}")
    c.caption(f"{en_prueba[COSTO] / trazador.config.presupuesto:.0%} del presupuesto")
    d.metric("Impacto ecológico", f"{en_prueba[3]:.2f} ha eq.")
    with st.expander("Genes de las brechas de este plan"):
        st.dataframe(tablas.filas_brechas(f"Plan {plan}", brechas), width="stretch",
                     hide_index=True)  # fmt: skip

    st.subheader("Simular un incendio")
    diferencia = sin.area_ha[0] - medicion.area_ha[0]
    orden = np.argsort(-diferencia)
    escenario = st.selectbox(
        "Escenario de prueba (ordenados por cuánto ayuda el plan)",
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
    clave_paso = f"paso-{plan}-{escenario}"

    def al_reproducir() -> None:
        # La barra queda al final, donde termina la reproducción.
        st.session_state[clave_paso] = ultimo

    controles = st.columns([1.5, 1.2, 3.3])
    reproducir = controles[0].button("▶ Reproducir", key=f"reproducir-{plan}-{escenario}",
                                     on_click=al_reproducir, width="stretch")  # fmt: skip
    velocidad = controles[1].selectbox("Velocidad", list(VELOCIDADES), 1, key="velocidad",
                                       label_visibility="collapsed")  # fmt: skip
    # El valor inicial va por el estado de sesión (no como argumento) porque el botón
    # Reproducir también lo escribe ahí; Streamlit avisa si se mezclan ambas vías.
    st.session_state.setdefault(clave_paso, ultimo)
    paso = controles[2].slider("Paso de la simulación", 0, ultimo, key=clave_paso,
                               label_visibility="collapsed")  # fmt: skip

    # La figura se arma una sola vez; al reproducir solo cambia la capa del fuego.
    figura, ejes_fuego = plt.subplots(1, 2, figsize=(11, 5.2))
    capas = []
    paneles = ((ejes_fuego[0], t_sin, "Sin brechas", None),
               (ejes_fuego[1], t_con, "Con el plan", brechas))  # fmt: skip
    for ax, tiempos, _, plan_brechas in paneles:
        mapas.dibujar_fondo(ax, mapa, alfa=0.75)
        if plan_brechas is not None:
            mapas.dibujar_brechas(ax, plan_brechas, numerar=False)
        capas.append(ax.imshow(mapas._capa_fuego(tiempos, 0), extent=mapas._extension_km(mapa),
                               interpolation="nearest", zorder=3))  # fmt: skip
    lienzo = st.empty()

    def pintar(momento: int) -> None:
        for capa, (ax, tiempos, titulo, _) in zip(capas, paneles, strict=True):
            capa.set_data(mapas._capa_fuego(tiempos, momento))
            hectareas = ((tiempos >= 0) & (tiempos <= momento)).sum() * mapa.area_celda_ha
            ax.set_title(f"{titulo} · paso {momento} · {hectareas:,.0f} ha")
        lienzo.pyplot(figura, width="stretch")

    if reproducir:
        salto = max(1, -(-ultimo // MAX_CUADROS_REPRODUCCION))
        for momento in range(0, ultimo, salto):
            pintar(momento)
            time.sleep(VELOCIDADES[velocidad])
    pintar(paso)
    plt.close(figura)

    st.subheader("Probabilidad de quema")
    st.caption("Fracción de los escenarios de prueba en que arde cada celda.")
    if "prob_sin" not in cache:
        cache["prob_sin"] = simulador.probabilidad_quema(None, sistema.prueba)
    mostrar(mapas.figura_probabilidad(
        mapa, cache["prob_sin"], simulador.probabilidad_quema(mascara, sistema.prueba), brechas,
        f"Plan {plan}",
    ))  # fmt: skip


def pestana_evolucion(resultado: ResultadoCorrida) -> None:
    colores = dict(zip(resultado.elegidos, estilo.COLORES_PLANES, strict=True))
    st.markdown(tema.portada_html(
        "Evolución", "Cómo fue mejorando el algoritmo, generación por generación",
        "Valores sobre los escenarios de entrenamiento: los incendios que el algoritmo sí vio.",
    ), unsafe_allow_html=True)  # fmt: skip
    mostrar(graficas.figura_evolucion(resultado.ag.historial))
    izquierda, derecha = st.columns(2)
    with izquierda:
        mostrar(graficas.figura_hipervolumen(resultado.hipervolumen))
    with derecha:
        mostrar(graficas.figura_pareto(
            resultado.frente_objetivos,
            {NOMBRES[c]: (i, colores[c]) for c, i in resultado.elegidos.items()},
        ))  # fmt: skip


@st.cache_resource(show_spinner="Cargando el mapa…")
def mapa_de(config_mapa: ConfigMapa):
    """El mapa se arma una vez por configuración; con INEGI evita repetir las consultas."""
    return construir_mapa(config_mapa)


def pestana_zona(config: Config) -> None:
    try:
        mapa = mapa_de(config.mapa)
    except (ErrorDeMapa, ValueError) as error:
        st.error(f"No se pudo preparar el mapa: {error}")
        return
    origen = "Datos de INEGI" if mapa.origen == "inegi" else "Mapa sintético"
    st.markdown(tema.portada_html(
        "Zona de estudio", "La zona sobre la que trabaja el algoritmo", origen,
    ), unsafe_allow_html=True)  # fmt: skip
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
        mostrar(mapas.figura_mapa(mapa, None))
    with derecha:
        mostrar(mapas.figura_riesgo(mapa))
    nombre, vista, enlace, calcula_sobre_ella = vista_de_zona(config.mapa)
    st.subheader("La zona real")
    st.caption(f"{nombre}, en Google Maps. "
               + ("Es la misma zona sobre la que se calcula. " if calcula_sobre_ella
                  else "Solo es referencia visual: no se calcula sobre este terreno. ")
               + f"Requiere internet; [abrir en Google Maps]({enlace}).")  # fmt: skip
    st.iframe(vista, height=460)


def pestana_datos(resultado: ResultadoCorrida) -> None:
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


# --- Selector de zona en el mapa --------------------------------------------------------


def elegir_zona_en_el_mapa() -> None:
    """Pasa lo elegido en el mapa a la barra lateral (se ejecuta antes de dibujar la página)."""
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


def seccion_selector_de_zona(config: Config, abierta: bool) -> None:
    """Mapa de Chiapas donde se elige con un clic el centro de la zona de estudio."""
    if config.mapa.tipo != "inegi":
        return
    with st.expander("Elegir la zona en el mapa", expanded=abierta):
        selector_zona(config.mapa, ZONAS_CHIAPAS, key="selector_zona",
                      on_change=elegir_zona_en_el_mapa)  # fmt: skip
        st.caption("El rectángulo rojo es la zona de estudio (8 × 8 km). Haz clic en el mapa "
                   "o en una zona de ejemplo (círculos azules) para moverla; el contorno verde "
                   "es el límite de Chiapas. El mapa de fondo es de OpenStreetMap y necesita "
                   "internet.")  # fmt: skip


# --- Página -----------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(page_title="Kanan", page_icon=tema.icono_pagina(), layout="wide")
    estilo.aplicar()
    tema.aplicar()
    # Un clic en la gráfica cambia el plan antes de que exista el campo que lo muestra.
    if "plan_pendiente" in st.session_state:
        st.session_state["plan"] = st.session_state.pop("plan_pendiente")

    config, pulsado = barra_lateral()
    if pulsado:
        resultado = correr(config)
        if resultado is not None:
            st.session_state["resultado"] = resultado
            st.session_state["cache"] = {}
            for clave in ("plan", "ultimo_clic"):
                st.session_state.pop(clave, None)

    resultado: ResultadoCorrida | None = st.session_state.get("resultado")
    tema.cabecera(resultado is not None, st.session_state.get("seccion"))
    st.caption("Dónde construir brechas cortafuego, decidido por un algoritmo genético "
               "multiobjetivo. Prototipo de apoyo a la decisión: no es una recomendación "
               "operativa.")  # fmt: skip
    seccion_selector_de_zona(config, abierta=resultado is None)
    if resultado is None:
        st.info("Ajusta los parámetros en la barra lateral y pulsa **Ejecutar**.")
        pestana_zona(config)
        return

    if resultado.sistema.config.mapa != config.mapa:
        st.warning("Estos resultados son de otro mapa que el elegido ahora en la barra lateral. "
                   "Pulsa **Ejecutar** para calcular con el nuevo o **Borrar resultados** para "
                   "limpiar la pantalla.")  # fmt: skip
    # Un selector con estado en lugar de st.tabs: la sección sobrevive a cada recarga (un
    # clic en la gráfica recarga la página) y solo se dibuja la que está a la vista.
    secciones = {
        "Resultado": lambda: pestana_resultado(resultado),
        "Explorar planes": lambda: pestana_planes(resultado),
        "Evolución": lambda: pestana_evolucion(resultado),
        "Zona de estudio": lambda: pestana_zona(resultado.sistema.config),
        "Datos": lambda: pestana_datos(resultado),
    }
    activa = st.radio("Sección", list(secciones), horizontal=True, key="seccion",
                      label_visibility="collapsed")  # fmt: skip
    st.divider()
    secciones[activa]()


main()
