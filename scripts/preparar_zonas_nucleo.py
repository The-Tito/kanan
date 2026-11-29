"""Genera ``zonas_nucleo_chiapas.geojson`` a partir del shapefile de CONANP.

Es un paso previo y de una sola vez: el mapa de Kanan lee el GeoJSON ya generado y no necesita
este script ni sus dependencias (``pyshp`` y ``shapely``, que no son del proyecto).

Uso::

    pip install pyshp shapely
    # Descargar SHAPE_ANPS_ZN.zip de https://sig.conanp.gob.mx/shape y descomprimirlo
    python scripts/preparar_zonas_nucleo.py ZP_ANPS_22042024.shp

Conserva las zonas núcleo de las reservas que tocan Chiapas, simplifica los bordes a unos 20 m
(la celda del mapa mide 100 m) y redondea las coordenadas a 5 decimales (1 m).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import shapefile
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "src/kanan/dominio/datos/zonas_nucleo_chiapas.geojson"
TOLERANCIA_GRADOS = 0.0002


def redondear(coordenadas, decimales: int = 5):
    if isinstance(coordenadas[0], (int, float)):
        return [round(c, decimales) for c in coordenadas[:2]]
    return [redondear(c, decimales) for c in coordenadas]


def main(ruta: str) -> None:
    lector = shapefile.Reader(ruta, encoding="utf-8")
    objetos = []
    for registro in lector.shapeRecords():
        datos = registro.record.as_dict()
        if "chiapas" not in datos["ESTADOS"].lower():
            continue
        figura = shape(registro.shape.__geo_interface__).buffer(0)
        figura = figura.simplify(TOLERANCIA_GRADOS, preserve_topology=True)
        if figura.is_empty:
            continue
        objetos.append({
            "type": "Feature",
            "properties": {"reserva": datos["NOMBRE"].title(), "zona": datos["NOMBRE_ZN"].title()},
            "geometry": {"type": figura.geom_type,
                         "coordinates": redondear(mapping(figura)["coordinates"])},
        })
    coleccion = {
        "type": "FeatureCollection",
        "fuente": "CONANP, zonas núcleo de las áreas naturales protegidas federales "
                  "(SHAPE_ANPS_ZN, 2024), recortadas a las reservas que tocan Chiapas",
        "features": objetos,
    }
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(coleccion, ensure_ascii=False, separators=(",", ":")),
                      encoding="utf-8")
    union = unary_union([shape(o["geometry"]) for o in objetos])
    print(f"{len(objetos)} zonas núcleo, {SALIDA.stat().st_size / 1024:.0f} KB, "
          f"{union.area:.4f} grados²")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
