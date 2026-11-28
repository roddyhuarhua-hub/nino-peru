"""
PASO 0. Preparar el mapa de provincias para los gráficos y la web.

Toma el mapa provincial del Perú (datos/geo/provincias.geojson, del repositorio
abierto github.com/juaneladio/peru-geojson), corrige dos provincias que venían
partidas en dos pedazos con nombres mal escritos, lo simplifica para que la web
cargue rápido y calcula el punto central de cada provincia (ahí se pide el
pronóstico de lluvia).

Nota: este mapa es anterior a la creación de la provincia de Putumayo (Loreto, 2014),
que aparece dentro de Maynas.

Cómo correrlo:   python scripts/00_preparar_mapa.py
"""
from pathlib import Path
import geopandas as gpd

RAIZ = Path(__file__).resolve().parents[1]
CORRECCIONES = {"PUIRA": "PIURA", "VICTOR FAFARDO": "VICTOR FAJARDO"}

g = gpd.read_file(RAIZ / "datos" / "geo" / "provincias.geojson")
g = g.rename(columns={"FIRST_IDPR": "ubigeo", "NOMBPROV": "provincia", "FIRST_NOMB": "departamento"})
g["provincia"] = g["provincia"].replace(CORRECCIONES)
g = g[["ubigeo", "provincia", "departamento", "geometry"]].dissolve(by=["ubigeo", "provincia", "departamento"]).reset_index()
g["geometry"] = g.geometry.simplify(0.01, preserve_topology=True)
centro = g.to_crs(32718).geometry.representative_point().to_crs(4326)
g["lat"], g["lon"] = centro.y.round(3), centro.x.round(3)
salida = RAIZ / "docs" / "data" / "provincias.geojson"
g.to_file(salida, driver="GeoJSON", COORDINATE_PRECISION=3)
print(len(g), "provincias ->", salida)
