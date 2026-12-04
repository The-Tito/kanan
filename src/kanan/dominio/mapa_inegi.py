"""Mapa de una zona de Chiapas armado con datos públicos de INEGI.

Consultas por rectángulo, sin descargar archivos completos:

- Elevación: Continuo de Elevaciones Mexicano 3.0 a 30 m, por WCS (GeoTIFF).
- Uso del suelo y vegetación: polígonos con su clase, por WFS (GeoJSON).
- Localidades (polígonos), red vial y caminos (líneas) y corrientes de agua (líneas), por WFS.
- Servicios del Marco Geoestadístico (puntos y áreas), estaciones de combustible y
  establecimientos de agua y energía del DENUE (puntos), por WFS, para la infraestructura.

Las respuestas se guardan en una carpeta de caché; con ella el mismo mapa se reconstruye sin
red y sin que cambie. Los poblados salen de las localidades y de las clases "asentamientos
humanos" y "zona urbana" de la vegetación; el agua, de los cuerpos de agua y de las corrientes
perennes; los caminos, de la red vial y los caminos de terracería; la infraestructura, de los
servicios públicos (escuelas, centros de salud, instalaciones de gobierno, de comunicación y
de agua), las gasolineras y los establecimientos de agua y energía; la zona núcleo, de los
polígonos de CONANP (INEGI publica las áreas protegidas solo como puntos y no sirven para
delimitar una zona; los polígonos van en el paquete, en ``datos/zonas_nucleo_chiapas.geojson``).
Cada celda tiene una sola zona de valor y gana la de mayor peso: poblado, infraestructura, zona
núcleo y cultivo.
"""

from __future__ import annotations

import io
import json
import ssl
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import warnings
from collections import deque
from collections.abc import Callable
from functools import lru_cache
from hashlib import sha1
from pathlib import Path
from typing import TypeVar

import numpy as np
from PIL import Image, ImageDraw

from kanan.config import ConfigMapa, limites_zona
from kanan.dominio import catalogos as cat
from kanan.dominio.capas import probabilidad_ignicion
from kanan.dominio.mapa import ErrorDeMapa, Mapa

URL_WCS = "https://gaia.inegi.org.mx/geoserver/wcs"
CAPA_ELEVACION = "cem30_workespace:cem3_r30"
"""Escritura de INEGI: el espacio de trabajo se llama así."""
RESOLUCION_GRADOS = 0.0002777778
"""30 m en grados: tamaño nativo de la capa de elevación."""
URL_WFS = "https://mapas.inegi.org.mx/geoserver/Sitio_Inegi/ows"
CAPA_VEGETACION = "Sitio_Inegi:union_d_polygon"
MAX_POLIGONOS = 20_000
CAPAS_VIALES = ("Sitio_Inegi:red_vial", "Sitio_Inegi:caminos")
CAPA_LOCALIDADES = "Sitio_Inegi:Localidades"
CAPA_CORRIENTES = "Sitio_Inegi:corriente_de_agua_250k"
CORRIENTES_COMO_AGUA = ("PERENNE",)
"""Tipos de corriente que se pintan como agua; las intermitentes se secan y no frenan el fuego."""
CAPAS_SERVICIOS = ("Sitio_Inegi:mg_Servicio_punto", "Sitio_Inegi:mg_Servicio_area")
SERVICIOS_INFRAESTRUCTURA = (
    "ESCUELA",
    "CENTRO DE ASISTENCIA MEDICA",
    "INSTALACION GUBERNAMENTAL",
    "INSTALACION DE COMUNICACION",
    "INSTALACION DE SERVICIOS",
    "TANQUE DE AGUA",
    "POZO",
    "MERCADO",
)
"""Valores de ``GEOGRAFICO`` que cuentan como infraestructura. Quedan fuera templos, plazas,
cementerios, camellones e instalaciones deportivas."""
CAPAS_INFRAESTRUCTURA = ("Sitio_Inegi:Estaciones_de_servicio", "Sitio_Inegi:denue_EnergiaElectrica")
"""Capas que cuentan completas: gasolineras y gaseras, y establecimientos de agua y energía."""
ZONAS_NUCLEO = Path(__file__).parent / "datos" / "zonas_nucleo_chiapas.geojson"
FRACCION_NUCLEO = 0.5
"""Parte mínima de una celda dentro de una zona núcleo para contarla como tal."""
FRACCION_LOCALIDAD = 0.2
"""Parte mínima de una celda cubierta por una localidad para contarla como poblado."""
SUPERMUESTREO = 8
"""Subceldas por lado al dibujar los polígonos, para decidir cada celda por mayoría."""
ELEVACION_VALIDA = (-100.0, 5000.0)
"""Metros; fuera de este rango la respuesta trae celdas sin dato."""
MAX_SIN_DATO = 0.05
"""Parte máxima de celdas sin dato de elevación que se rellena; más allá se rechaza la zona."""
INTENTOS = 3

ZONAS_CHIAPAS: dict[str, tuple[float, float]] = {
    "La Sepultura (zona núcleo Tres Picos)": (-93.71, 16.29),
    "Sierra Madre (límite de La Sepultura)": (-93.464, 16.236),
    "Frailesca (Villaflores)": (-93.27, 16.23),
    "Depresión Central (Chiapa de Corzo)": (-93.00, 16.65),
    "Altos de Chiapas (San Cristóbal)": (-92.64, 16.75),
    "Selva Lacandona (Montes Azules)": (-91.20, 16.20),
    "Costa (Tonalá)": (-93.80, 16.10),
    "Soconusco (Tapachula)": (-92.30, 15.10),
    "Norte (Palenque)": (-92.00, 17.45),
}
"""Zonas de ejemplo con datos de INEGI; el centro es (longitud, latitud). La de La Sepultura
se eligió para que la mayor parte posible de la zona caiga dentro de la zona núcleo Tres Picos
(las pruebas lo comprueban con los polígonos de CONANP)."""

T = TypeVar("T")


# --- Consulta y caché ---------------------------------------------------------------------


@lru_cache(maxsize=1)
def _contexto_tls() -> ssl.SSLContext:
    """Verifica HTTPS con los certificados raíz de ``certifi``.

    El Python de python.org en macOS no trae certificados raíz (hasta que se corre su
    «Install Certificates.command») y entonces toda conexión HTTPS falla. ``certifi`` los trae
    consigo; si no está instalado se usa la configuración de Python.
    """
    try:
        import certifi
    except ImportError:
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def _pedir(url: str) -> bytes:
    """GET con reintentos. Es el único punto que usa la red (las pruebas lo sustituyen)."""
    ultimo: Exception | None = None
    for intento in range(INTENTOS):
        try:
            peticion = urllib.request.Request(url, headers={"User-Agent": "kanan-prototipo"})
            with urllib.request.urlopen(peticion, timeout=60, context=_contexto_tls()) as respuesta:
                return respuesta.read()
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            ultimo = error
            if isinstance(getattr(error, "reason", None), ssl.SSLCertVerificationError):
                break  # reintentar no arregla un certificado que no se puede verificar
            time.sleep(1.5 * (intento + 1))
    servicio = url.split("?")[0]
    if isinstance(getattr(ultimo, "reason", None), ssl.SSLCertVerificationError):
        raise ErrorDeMapa(
            f"no se pudo verificar el certificado de INEGI ({servicio}): {ultimo}. Puede ser un "
            "proxy o antivirus que intercepta HTTPS; las zonas ya consultadas se pueden volver a "
            "abrir sin internet."
        ) from ultimo
    raise ErrorDeMapa(
        f"no se pudo consultar INEGI ({servicio}): {ultimo}. Revisa tu conexión; las zonas ya "
        "consultadas se pueden volver a abrir sin internet."
    ) from ultimo


def _con_cache(
    directorio: Path, nombre: str, url: str, decodificar: Callable[[bytes], T]
) -> T:
    """Decodifica la respuesta guardada o, si no existe, la pide, valida y guarda."""
    ruta = directorio / nombre
    if ruta.exists():
        return decodificar(ruta.read_bytes())
    crudo = _pedir(url)
    resultado = decodificar(crudo)  # solo se guarda lo que se pudo interpretar
    try:
        directorio.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(crudo)
    except OSError:
        pass  # sin caché el mapa sale igual; solo se vuelve a pedir la próxima vez
    return resultado


def _huella(*partes: object) -> str:
    return sha1(repr(partes).encode()).hexdigest()[:12]


def directorio_cache(config: ConfigMapa) -> Path:
    return Path(config.cache) if config.cache else Path.home() / ".cache" / "kanan" / "inegi"


# --- Elevación ----------------------------------------------------------------------------


def _decodificar_elevacion(crudo: bytes) -> np.ndarray:
    if crudo[:4] not in (b"MM\x00*", b"II*\x00"):
        detalle = crudo[:200].decode("utf-8", "replace").strip()
        raise ErrorDeMapa(f"INEGI no devolvió una imagen de elevación: {detalle}")
    imagen = np.array(Image.open(io.BytesIO(crudo)), dtype=np.float64)
    bajo, alto = ELEVACION_VALIDA
    if imagen.ndim != 2:
        raise ErrorDeMapa("INEGI no devolvió una imagen de elevación de una sola banda")
    sin_dato = (imagen < bajo) | (imagen > alto)  # el servicio marca los huecos con 32767
    if sin_dato.mean() > MAX_SIN_DATO:
        raise ErrorDeMapa("la zona tiene muchas celdas sin dato de elevación; prueba otro centro")
    if sin_dato.any():  # el borde de un mosaico puede venir vacío: se rellena con lo más cercano
        imagen[sin_dato] = np.nan
        imagen = _rellenar_con_vecinas(imagen)
    return imagen


def _rellenar_con_vecinas(imagen: np.ndarray) -> np.ndarray:
    """Cambia cada ``nan`` por el promedio de sus vecinas con dato, hasta que no queden."""
    imagen = imagen.copy()
    while np.isnan(imagen).any():
        relleno = np.pad(imagen, 1, constant_values=np.nan)
        vecinas = np.stack([relleno[:-2, 1:-1], relleno[2:, 1:-1],
                            relleno[1:-1, :-2], relleno[1:-1, 2:]])  # fmt: skip
        con_dato = ~np.isnan(vecinas)
        suma = np.where(con_dato, vecinas, 0.0).sum(axis=0)
        cuenta = con_dato.sum(axis=0)
        nuevas = np.isnan(imagen) & (cuenta > 0)
        imagen[nuevas] = suma[nuevas] / cuenta[nuevas]
    return imagen


def _a_cuadricula(valores: np.ndarray, filas: int, columnas: int) -> np.ndarray:
    """Promedia por área una imagen a ``filas × columnas`` (fila 0 al norte)."""
    imagen = Image.fromarray(valores.astype(np.float32), mode="F")
    return np.asarray(imagen.resize((columnas, filas), Image.Resampling.BOX), dtype=np.float32)


def obtener_elevacion(config: ConfigMapa) -> np.ndarray:
    oeste, sur, este, norte = limites_zona(config)
    consulta = {
        "request": "GetCoverage",
        "service": "WCS",
        "version": "1.0.0",
        "coverage": CAPA_ELEVACION,
        "crs": "epsg:4326",
        "bbox": f"{oeste:.6f},{sur:.6f},{este:.6f},{norte:.6f}",
        "resx": RESOLUCION_GRADOS,
        "resy": RESOLUCION_GRADOS,
        "format": "GeoTIFF",
    }
    url = f"{URL_WCS}?{urllib.parse.urlencode(consulta, safe=':,')}"
    nombre = f"elevacion_{_huella(consulta)}.tif"
    cruda = _con_cache(directorio_cache(config), nombre, url, _decodificar_elevacion)
    return _a_cuadricula(cruda, config.filas, config.columnas)


# --- Vegetación ---------------------------------------------------------------------------


def _decodificar_objetos(crudo: bytes, que: str = "polígonos de vegetación") -> list[dict]:
    try:
        datos = json.loads(crudo)
        objetos = datos["features"]
    except (ValueError, KeyError, TypeError) as error:
        detalle = crudo[:200].decode("utf-8", "replace").strip()
        raise ErrorDeMapa(f"INEGI no devolvió {que}: {detalle}") from error
    if len(objetos) > MAX_POLIGONOS:
        raise ErrorDeMapa("la zona tiene demasiados objetos; elige una zona más pequeña")
    return objetos


def _obtener_capa(config: ConfigMapa, capa: str, que: str) -> list[dict]:
    """Objetos de una capa WFS dentro del rectángulo de la zona (con caché en disco)."""
    oeste, sur, este, norte = limites_zona(config)
    consulta = {
        "service": "WFS",
        "version": "1.0.0",
        "request": "GetFeature",
        "typeName": capa,
        "outputFormat": "application/json",
        "maxFeatures": MAX_POLIGONOS + 1,
        "bbox": f"{oeste:.6f},{sur:.6f},{este:.6f},{norte:.6f}",
    }
    url = f"{URL_WFS}?{urllib.parse.urlencode(consulta, safe=':,')}"
    prefijo = capa.split(":")[-1].lower()
    nombre = f"{prefijo}_{_huella(consulta)}.json"
    return _con_cache(
        directorio_cache(config), nombre, url, lambda crudo: _decodificar_objetos(crudo, que)
    )


def obtener_vegetacion(config: ConfigMapa) -> list[dict]:
    return _obtener_capa(config, CAPA_VEGETACION, "polígonos de vegetación")


def obtener_localidades(config: ConfigMapa) -> list[dict]:
    return _obtener_capa(config, CAPA_LOCALIDADES, "localidades")


def obtener_caminos(config: ConfigMapa) -> list[dict]:
    return [
        objeto
        for capa in CAPAS_VIALES
        for objeto in _obtener_capa(config, capa, "caminos")
    ]


def obtener_corrientes(config: ConfigMapa) -> list[dict]:
    return _obtener_capa(config, CAPA_CORRIENTES, "corrientes de agua")


def obtener_infraestructura(config: ConfigMapa) -> list[dict]:
    """Objetos de infraestructura: servicios públicos elegidos y capas que cuentan completas."""
    servicios = [
        objeto
        for capa in CAPAS_SERVICIOS
        for objeto in _obtener_capa(config, capa, "servicios")
        if _normalizar(str(objeto["properties"].get("GEOGRAFICO", "")))
        in SERVICIOS_INFRAESTRUCTURA
    ]
    return servicios + [
        objeto
        for capa in CAPAS_INFRAESTRUCTURA
        for objeto in _obtener_capa(config, capa, "infraestructura")
    ]


@lru_cache(maxsize=1)
def zonas_nucleo() -> tuple[dict, ...]:
    """Polígonos de las zonas núcleo de CONANP que tocan Chiapas (datos del paquete)."""
    try:
        return tuple(json.loads(ZONAS_NUCLEO.read_text(encoding="utf-8"))["features"])
    except (OSError, ValueError, KeyError) as error:
        raise ErrorDeMapa(
            f"no se pudieron leer las zonas núcleo ({ZONAS_NUCLEO}): {error}"
        ) from error


def _normalizar(texto: str) -> str:
    sin_acentos = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn").upper()


def clasificar(nombre: str) -> tuple[int, int, bool]:
    """(vegetación, densidad, conocida) del catálogo de Kanan para una clase de INEGI.

    Es una asignación aproximada: el catálogo tiene siete tipos y INEGI distingue muchos más.
    Los tres niveles de densidad se reparten así: la vegetación leñosa primaria es densa, la
    "secundaria" (ya perturbada, pero con leña) es normal, y el pastizal, la vegetación
    inducida y la agricultura son ralos. INEGI no distingue si lo secundario es arbóreo,
    arbustivo o herbáceo, así que no hay más matices. Si el nombre no se reconoce se trata
    como pastizal y se avisa.
    """
    n = _normalizar(nombre)
    if "CUERPO DE AGUA" in n or n.startswith("AGUA"):
        return cat.AGUA, cat.NORMAL, True
    if "ASENTAMIENTO" in n or "URBAN" in n:
        return cat.POBLADO, cat.RALA, True
    if "AGRICULTURA" in n:
        return cat.AGRICULTURA, cat.RALA, True
    if any(k in n for k in ("PASTIZAL", "INDUCIDA", "HALOFILA", "HIDROFILA", "TULAR", "POPAL")):
        return cat.PASTIZAL, cat.RALA, True
    secundaria = "SECUNDARI" in n
    densidad = cat.NORMAL if secundaria else cat.DENSA
    if "MESOFILO" in n or "PERENNIFOLIA" in n:
        return cat.MESOFILO, densidad, True
    if any(k in n for k in ("BOSQUE", "CONIFERAS", "ENCINO", "PINO", "OYAMEL")):
        return cat.PINO_ENCINO, densidad, True
    if any(k in n for k in ("SELVA", "CADUCIFOLIA", "MATORRAL", "MANGLAR", "ESPINOSA")):
        return cat.SELVA_BAJA, densidad, True
    return cat.PASTIZAL, cat.NORMAL, False


def _rasterizar(poligonos: list[dict], limites: tuple[float, ...], filas: int, columnas: int):
    """Clase de INEGI más frecuente en cada celda: (nombres, índices en ``nombres`` o -1)."""
    oeste, sur, este, norte = limites
    nombres = sorted(
        {p["properties"].get("GRDS_GRPOS") for p in poligonos if p["properties"].get("GRDS_GRPOS")}
    )
    indice = {nombre: i for i, nombre in enumerate(nombres)}
    alto, ancho = filas * SUPERMUESTREO, columnas * SUPERMUESTREO
    fino = np.full((alto, ancho), -1, dtype=np.int16)

    def a_pixel(anillo):
        return [((x - oeste) / (este - oeste) * ancho, (norte - y) / (norte - sur) * alto)
                for x, y in anillo]  # fmt: skip

    for poligono in poligonos:
        nombre = poligono["properties"].get("GRDS_GRPOS")
        geometria = poligono.get("geometry")
        if not nombre or not geometria:
            continue
        partes = geometria["coordinates"]
        if geometria["type"] == "Polygon":
            partes = [partes]
        elif geometria["type"] != "MultiPolygon":
            continue
        for anillos in partes:
            mascara = Image.new("1", (ancho, alto), 0)
            dibujo = ImageDraw.Draw(mascara)
            dibujo.polygon(a_pixel(anillos[0]), fill=1)
            for hueco in anillos[1:]:
                dibujo.polygon(a_pixel(hueco), fill=0)
            fino[np.asarray(mascara, dtype=bool)] = indice[nombre]

    if not nombres:
        return nombres, np.full((filas, columnas), -1, dtype=np.int16)
    bloques = fino.reshape(filas, SUPERMUESTREO, columnas, SUPERMUESTREO)
    votos = np.stack([(bloques == i).sum(axis=(1, 3)) for i in range(len(nombres))])
    clase = votos.argmax(axis=0).astype(np.int16)
    clase[votos.sum(axis=0) == 0] = -1
    return nombres, clase


def _partes(geometria: dict | None, tipo: str) -> list:
    """Partes de una geometría simple o ``Multi`` del ``tipo`` (Polygon, LineString, Point)."""
    if not geometria:
        return []
    if geometria["type"] == tipo:
        return [geometria["coordinates"]]
    if geometria["type"] == "Multi" + tipo:
        return list(geometria["coordinates"])
    return []


def _a_pixeles(puntos, limites, ancho: int, alto: int):
    oeste, sur, este, norte = limites
    return [((x - oeste) / (este - oeste) * ancho, (norte - y) / (norte - sur) * alto)
            for x, y, *_ in puntos]  # fmt: skip


def _rasterizar_lineas(
    objetos: list[dict], limites: tuple[float, ...], filas: int, columnas: int
) -> np.ndarray:
    """Celdas por las que pasa alguna línea."""
    imagen = Image.new("1", (columnas, filas), 0)
    dibujo = ImageDraw.Draw(imagen)
    for objeto in objetos:
        for linea in _partes(objeto.get("geometry"), "LineString"):
            if len(linea) >= 2:
                dibujo.line(_a_pixeles(linea, limites, columnas, filas), fill=1, width=1)
    return np.array(imagen, dtype=bool)


def _rasterizar_poligonos(
    objetos: list[dict], limites: tuple[float, ...], filas: int, columnas: int, fraccion: float
) -> np.ndarray:
    """Celdas cubiertas por algún polígono en al menos la ``fraccion`` de su superficie."""
    alto, ancho = filas * SUPERMUESTREO, columnas * SUPERMUESTREO
    mascara = Image.new("1", (ancho, alto), 0)
    dibujo = ImageDraw.Draw(mascara)
    for objeto in objetos:
        for anillos in _partes(objeto.get("geometry"), "Polygon"):
            dibujo.polygon(_a_pixeles(anillos[0], limites, ancho, alto), fill=1)
            for hueco in anillos[1:]:
                dibujo.polygon(_a_pixeles(hueco, limites, ancho, alto), fill=0)
    fino = np.asarray(mascara, dtype=bool)
    cubierta = fino.reshape(filas, SUPERMUESTREO, columnas, SUPERMUESTREO).mean(axis=(1, 3))
    return cubierta >= fraccion


def _rasterizar_infraestructura(
    objetos: list[dict], limites: tuple[float, ...], filas: int, columnas: int
) -> np.ndarray:
    """Celdas que contienen un punto o que toca un área de infraestructura."""
    oeste, sur, este, norte = limites
    marcadas = np.zeros((filas, columnas), dtype=bool)
    puntos = [
        punto
        for objeto in objetos
        for punto in _partes(objeto.get("geometry"), "Point")
    ]
    for x, y, *_ in puntos:
        fila = int((norte - y) / (norte - sur) * filas)
        columna = int((x - oeste) / (este - oeste) * columnas)
        if 0 <= fila < filas and 0 <= columna < columnas:
            marcadas[fila, columna] = True
    alto, ancho = filas * SUPERMUESTREO, columnas * SUPERMUESTREO
    mascara = Image.new("1", (ancho, alto), 0)
    dibujo = ImageDraw.Draw(mascara)
    for objeto in objetos:
        for anillos in _partes(objeto.get("geometry"), "Polygon"):
            dibujo.polygon(_a_pixeles(anillos[0], limites, ancho, alto), fill=1)
    fino = np.asarray(mascara, dtype=bool)
    return marcadas | fino.reshape(filas, SUPERMUESTREO, columnas, SUPERMUESTREO).any(axis=(1, 3))


def _rellenar_vacios(clase: np.ndarray) -> np.ndarray:
    """Da a las celdas sin polígono la clase de su vecina más cercana."""
    clase = clase.copy()
    if (clase >= 0).sum() == 0:
        raise ErrorDeMapa(
            "INEGI no tiene datos de vegetación en esta zona (¿está fuera de Chiapas?)"
        )
    while (clase < 0).any():
        relleno = np.pad(clase, 1, constant_values=-1)
        vecinas = np.stack([relleno[:-2, 1:-1], relleno[2:, 1:-1],
                            relleno[1:-1, :-2], relleno[1:-1, 2:]])  # fmt: skip
        candidata = vecinas.max(axis=0)
        vacias = (clase < 0) & (candidata >= 0)
        clase[vacias] = candidata[vacias]
    return clase


def _poblados(vegetacion: np.ndarray) -> tuple[tuple[int, int, int], ...]:
    """Centro y radio (en celdas) de cada mancha de celdas de poblado, de norte a sur."""
    pendiente = vegetacion == cat.POBLADO
    filas, columnas = pendiente.shape
    encontrados: list[tuple[int, int, int]] = []
    for f0 in range(filas):
        for c0 in range(columnas):
            if not pendiente[f0, c0]:
                continue
            celdas = []
            cola = deque([(f0, c0)])
            pendiente[f0, c0] = False
            while cola:
                f, c = cola.popleft()
                celdas.append((f, c))
                for nf, nc in ((f - 1, c), (f + 1, c), (f, c - 1), (f, c + 1)):
                    if 0 <= nf < filas and 0 <= nc < columnas and pendiente[nf, nc]:
                        pendiente[nf, nc] = False
                        cola.append((nf, nc))
            centro = np.mean(celdas, axis=0)
            radio = max(1, int(round(np.sqrt(len(celdas) / np.pi))))
            encontrados.append((int(round(centro[0])), int(round(centro[1])), radio))
    return tuple(encontrados)


def construir_mapa_inegi(config: ConfigMapa) -> Mapa:
    """Mapa de la zona centrada en ``config.longitud, config.latitud``."""
    elevacion = obtener_elevacion(config)
    nombres, clase = _rasterizar(
        obtener_vegetacion(config), limites_zona(config), config.filas, config.columnas
    )
    clase = _rellenar_vacios(clase)

    asignacion = [clasificar(n) for n in nombres]
    desconocidas = [
        n for n, (_, _, conocida) in zip(nombres, asignacion, strict=True) if not conocida
    ]
    if desconocidas:
        warnings.warn(
            "clases de INEGI sin equivalente en el catálogo, tratadas como pastizal: "
            + ", ".join(desconocidas),
            stacklevel=2,
        )
    tipo = np.array([a[0] for a in asignacion], dtype=np.int8)
    densidad_clase = np.array([a[1] for a in asignacion], dtype=np.int8)
    vegetacion = tipo[clase]
    densidad = densidad_clase[clase]

    limites = limites_zona(config)
    filas, columnas = vegetacion.shape
    corrientes = [
        c for c in obtener_corrientes(config)
        if c["properties"].get("TIPO") in CORRIENTES_COMO_AGUA
    ]  # fmt: skip
    rio = _rasterizar_lineas(corrientes, limites, filas, columnas)
    localidad = _rasterizar_poligonos(
        obtener_localidades(config), limites, filas, columnas, FRACCION_LOCALIDAD
    )
    nuevas = localidad & (vegetacion != cat.AGUA)
    vegetacion[nuevas] = cat.POBLADO
    densidad[nuevas] = cat.NORMAL  # las localidades no traen densidad
    vegetacion[rio] = cat.AGUA

    infraestructura = _rasterizar_infraestructura(
        obtener_infraestructura(config), limites, filas, columnas
    )

    nucleo = _rasterizar_poligonos(zonas_nucleo(), limites, filas, columnas, FRACCION_NUCLEO)

    # Cada regla pisa a la anterior: de menor a mayor peso, una celda se queda con la zona de
    # más valor que le toque.
    zona = np.zeros(vegetacion.shape, dtype=np.int8)
    zona[vegetacion == cat.AGRICULTURA] = cat.Z_CULTIVO
    zona[nucleo] = cat.Z_NUCLEO
    zona[infraestructura] = cat.Z_INFRAESTRUCTURA
    zona[vegetacion == cat.POBLADO] = cat.Z_POBLADO
    zona[vegetacion == cat.AGUA] = cat.SIN_ZONA
    caminos = _rasterizar_lineas(obtener_caminos(config), limites, filas, columnas)
    caminos[vegetacion == cat.AGUA] = False  # un camino sobre un río o lago es un puente

    return Mapa(
        vegetacion=vegetacion,
        densidad=densidad,
        elevacion=elevacion,
        zona_valor=zona,
        caminos=caminos,
        prob_ignicion=probabilidad_ignicion(vegetacion, caminos, zona),
        tam_celda_m=config.tam_celda_m,
        poblados=_poblados(vegetacion),
        origen="inegi",
    )
