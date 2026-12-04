"""Configuración de la corrida a partir del estado de la sesión.

La app muestra cada paso en su propia pantalla, así que los controles de uno ya no están en
pantalla cuando se ejecuta otro. Para no depender de qué controles se dibujaron, la configuración
se arma aquí leyendo el estado (con los valores por omisión donde un control aún no existe) y las
pantallas solo dibujan los controles. Nada de este módulo importa Streamlit: recibe el estado como
un diccionario, por eso se prueba sin navegador.
"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from dataclasses import replace

from kanan.config import Config
from kanan.dominio.mapa_inegi import ZONAS_CHIAPAS

PREAJUSTES = {
    "Rápida (unos 10 s)": {"poblacion": 40, "generaciones": 40, "entrenamiento": 100,
                           "prueba": 200, "azar": 10, "busqueda": False},
    "Completa (cerca de 1 min)": {"poblacion": 100, "generaciones": 200, "entrenamiento": 300,
                                  "prueba": 500, "azar": 30, "busqueda": True},
}  # fmt: skip
FUENTES_MAPA = {"Sintético": "sintetico", "INEGI (Chiapas)": "inegi"}
OTRA_ZONA = "Otra (coordenadas)"
ESTILOS_MAPA = ("Cuadrícula", "Suave")
VISTAS_EXPLORAR = ("Frente de Pareto", "Evolución", "Validación", "Datos")

# Claves de los controles que guardan lo que la persona eligió, y prefijos de las que llevan un
# sufijo (el tamaño de la corrida o la zona).
CLAVES_FIJAS = (
    "preajuste", "fuente_mapa", "zona", "semilla_mapa", "presupuesto", "k", "longitud",
    "viento_vel", "dir_min", "dir_max", "duracion", "semilla", "estilo_mapa", "velocidad",
    "explorar_vista",
)  # fmt: skip
PREFIJOS = ("longitud-", "latitud-", "poblacion-", "generaciones-", "entrenamiento-", "prueba-",
            "busqueda-")  # fmt: skip


def indice_preajuste(estado: Mapping) -> int:
    nombre = estado.get("preajuste", next(iter(PREAJUSTES)))
    return list(PREAJUSTES).index(nombre) if nombre in PREAJUSTES else 0


def valores_por_omision(estado: Mapping) -> dict:
    """Valor inicial de cada control que depende del tamaño de la corrida o de la zona."""
    base = Config()
    n = indice_preajuste(estado)
    pre = list(PREAJUSTES.values())[n]
    zona = estado.get("zona", next(iter(ZONAS_CHIAPAS)))
    lon, lat = ZONAS_CHIAPAS.get(zona, (base.mapa.longitud, base.mapa.latitud))
    return {
        "preajuste": next(iter(PREAJUSTES)),
        "fuente_mapa": next(iter(FUENTES_MAPA)),
        "zona": next(iter(ZONAS_CHIAPAS)),
        "semilla_mapa": base.mapa.semilla,
        f"longitud-{zona}": lon,
        f"latitud-{zona}": lat,
        "presupuesto": int(base.brechas.presupuesto),
        "k": base.brechas.k,
        "longitud": (int(base.brechas.longitud_min_m), int(base.brechas.longitud_max_m)),
        "viento_vel": (base.escenarios.viento_vel_min, base.escenarios.viento_vel_max),
        "dir_min": int(base.escenarios.viento_dir_min),
        "dir_max": int(base.escenarios.viento_dir_max),
        "duracion": base.fuego.duracion_max,
        "semilla": base.ag.semilla,
        "estilo_mapa": ESTILOS_MAPA[0],
        "velocidad": "Normal",
        "explorar_vista": VISTAS_EXPLORAR[0],
        f"poblacion-{n}": pre["poblacion"],
        f"generaciones-{n}": pre["generaciones"],
        f"entrenamiento-{n}": pre["entrenamiento"],
        f"prueba-{n}": pre["prueba"],
        f"busqueda-{n}": pre["busqueda"],
    }


def iniciar(estado: MutableMapping) -> None:
    """Pone en el estado el valor inicial de los controles que todavía no existen."""
    for clave, valor in valores_por_omision(estado).items():
        estado.setdefault(clave, valor)


def claves_conservables(estado: Mapping) -> list[str]:
    """Claves de controles que hay que reescribir en cada ejecución para que Streamlit no las
    olvide cuando la pantalla que las dibuja no está a la vista."""
    return [c for c in estado if c in CLAVES_FIJAS or str(c).startswith(PREFIJOS)]


def config_desde_estado(estado: Mapping) -> Config:
    """La configuración de la corrida con lo elegido hasta ahora."""
    valores = {**valores_por_omision(estado), **{c: estado[c] for c in estado}}
    base = Config()
    n = indice_preajuste(estado)
    pre = list(PREAJUSTES.values())[n]
    if FUENTES_MAPA.get(valores["fuente_mapa"]) == "inegi":
        zona = valores["zona"]
        lon0, lat0 = ZONAS_CHIAPAS.get(zona, (base.mapa.longitud, base.mapa.latitud))
        mapa = replace(base.mapa, tipo="inegi",
                       longitud=float(valores.get(f"longitud-{zona}", lon0)),
                       latitud=float(valores.get(f"latitud-{zona}", lat0)))  # fmt: skip
    else:
        mapa = replace(base.mapa, semilla=int(valores["semilla_mapa"]))
    lon_min, lon_max = valores["longitud"]
    vel_min, vel_max = valores["viento_vel"]
    return replace(
        base,
        mapa=mapa,
        brechas=replace(base.brechas, presupuesto=float(valores["presupuesto"]),
                        k=int(valores["k"]), longitud_min_m=float(lon_min),
                        longitud_max_m=float(lon_max)),
        fuego=replace(base.fuego, duracion_max=int(valores["duracion"])),
        escenarios=replace(base.escenarios, viento_vel_min=vel_min, viento_vel_max=vel_max,
                           viento_dir_min=float(valores["dir_min"]),
                           viento_dir_max=float(valores["dir_max"]),
                           n_entrenamiento=int(valores[f"entrenamiento-{n}"]),
                           n_prueba=int(valores[f"prueba-{n}"])),
        ag=replace(base.ag, poblacion=int(valores[f"poblacion-{n}"]),
                   generaciones=int(valores[f"generaciones-{n}"]),
                   semilla=int(valores["semilla"])),
        validacion=replace(base.validacion, n_planes_azar=pre["azar"],
                           busqueda_aleatoria=bool(valores[f"busqueda-{n}"])),
    )  # fmt: skip


def _pesos(valor: float) -> str:
    return f"${valor:,.0f}"


def cambios_pendientes(corrida: Config, ahora: Config) -> list[str]:
    """Frases que dicen qué cambió entre la configuración de la corrida mostrada y la actual."""
    frases = []
    if corrida.mapa != ahora.mapa:
        frases.append("la zona o el mapa")
    if corrida.brechas.presupuesto != ahora.brechas.presupuesto:
        frases.append(f"el presupuesto de {_pesos(corrida.brechas.presupuesto)} a "
                      f"{_pesos(ahora.brechas.presupuesto)}")  # fmt: skip
    if corrida.brechas != replace(ahora.brechas, presupuesto=corrida.brechas.presupuesto):
        frases.append("las brechas")
    if corrida.escenarios != ahora.escenarios or corrida.fuego != ahora.fuego:
        frases.append("el viento o el fuego")
    if corrida.ag != ahora.ag or corrida.validacion != ahora.validacion:
        frases.append("los ajustes del algoritmo")
    if corrida.pesos_zonas != ahora.pesos_zonas:
        frases.append("los pesos de las zonas")
    return frases
