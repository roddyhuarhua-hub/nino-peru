"""
PASO 1. Descargar la base de emergencias del INDECI (SINPAD 2003-2025) y resumirla.

Qué hace, en palabras simples:
  1. Baja el archivo oficial del INDECI desde la Plataforma Nacional de Datos Abiertos
     (una fila por emergencia, a nivel de distrito, con daños a personas, viviendas e
     infraestructura).
  2. Se queda solo con las emergencias por LLUVIAS y sus efectos (lluvia intensa,
     inundación, huayco, deslizamiento, erosión, derrumbe) ocurridas en la
     TEMPORADA DE LLUVIAS (diciembre a mayo).
  3. Suma los daños por provincia y por temporada, y guarda dos tablas:
       datos/procesados/temporadas_nacional.csv  -> total del país por temporada
       datos/procesados/provincias_resumen.csv   -> cada provincia: Niño 2017, Niño 2023
                                                    y el resto de temporadas
       datos/procesados/distritos_temporadas.csv -> el detalle por distrito (para quien
                                                    quiera ir más fino)

Cómo correrlo (desde la carpeta del repo):
    python scripts/01_descargar_sinpad.py

Nota: la "temporada 2017" va de diciembre 2016 a mayo 2017 (Niño Costero) y la
"temporada 2023" de diciembre 2022 a mayo 2023 (ciclón Yaku y Niño costero 2023).
"""
from pathlib import Path
import urllib.request

import pandas as pd

URL = "https://www.datosabiertos.gob.pe/sites/default/files/BD_2003-2025_EMERGENCIAS.csv"
RAIZ = Path(__file__).resolve().parents[1]
CRUDOS = RAIZ / "datos" / "crudos"
SALIDA = RAIZ / "datos" / "procesados"

PELIGROS_LLUVIA = {"LLUVIA INTENSA", "INUNDACION", "DESLIZAMIENTO", "HUAYCO",
                   "EROSION", "DERRUMBE DE CERRO"}
MESES_LLUVIA = {"DICIEMBRE": 12, "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5}

# Columnas de daños que usamos (nombre en la base del INDECI -> nombre corto)
DANOS = {
    "FALLECIDOS": "fallecidos",
    "DAMNIFICADOS": "damnificados",
    "AFECTADOS": "afectados",
    "VIVIENDAS DESTRUIDAS": "viv_destruidas",
    "VIVIENDAS AFECTADAS": "viv_afectadas",
    "CENTROS EDUCATIVOS DESTRUIDOS": "ccee_destruidos",
    "CENTROS EDUCATIVOS AFECTADOS": "ccee_afectados",
    "CENTROS SALUD DESTRUIDOS": "salud_destruidos",
    "CENTROS SALUD AFECTADOS": "salud_afectados",
    "PUENTE DESTRUIDO": "puentes_destruidos",
    "PUENTE AFECTADO": "puentes_afectados",
    "CARRETERA DESTRUIDA KM": "carretera_destruida_km",
    "CARRETERA AFECTADA KM": "carretera_afectada_km",
    "HAS CULTIVO DESTRUIDO": "cultivo_destruido_ha",
    "CANAL DE REGADIO COLAPSADO": "canales_colapsados",
}
EVENTOS = (2017, 2023)


def descargar() -> Path:
    CRUDOS.mkdir(parents=True, exist_ok=True)
    destino = CRUDOS / "BD_2003-2025_EMERGENCIAS.csv"
    if not destino.exists():
        print("Descargando base del INDECI (~27 MB)...")
        urllib.request.urlretrieve(URL, destino)
    return destino


def leer(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, sep=";", encoding="latin-1", dtype=str)
    df.columns = [c.strip() for c in df.columns]
    anio_col = [c for c in df.columns if c.startswith("A") and c.endswith("O") and len(c) == 3][0]
    df = df.rename(columns={anio_col: "ANIO"})
    for col in DANOS:
        df[col] = pd.to_numeric(df[col].str.replace(",", "."), errors="coerce").fillna(0).clip(lower=0)
    return df


def resumir(df: pd.DataFrame) -> None:
    df = df[df["PELIGRO"].isin(PELIGROS_LLUVIA)].copy()
    df["mes"] = df["MES"].str.strip().map(MESES_LLUVIA)
    df = df[df["mes"].notna()]
    # Diciembre se cuenta en la temporada del año siguiente
    df["temporada"] = df["ANIO"].astype(int) + (df["mes"] == 12).astype(int)
    df = df[df["temporada"] <= 2025]
    df["ubigeo"] = df["COD. DISTRITO"].str.zfill(6)
    df["ubigeo_prov"] = df["ubigeo"].str[:4]
    df = df.rename(columns=DANOS)
    cols = list(DANOS.values())

    # 1) Detalle por distrito y temporada
    dist = (df.groupby(["ubigeo", "DPTO.", "PROV.", "DIST.", "temporada"])
              .agg(emergencias=("ubigeo", "size"), **{c: (c, "sum") for c in cols})
              .reset_index()
              .rename(columns={"DPTO.": "departamento", "PROV.": "provincia", "DIST.": "distrito"}))
    dist.to_csv(SALIDA / "distritos_temporadas.csv", index=False)

    # 2) Total nacional por temporada
    nac = df.groupby("temporada").agg(emergencias=("ubigeo", "size"), **{c: (c, "sum") for c in cols})
    nac.round(0).astype(int).to_csv(SALIDA / "temporadas_nacional.csv")

    # 3) Resumen por provincia: Niño 2017, Niño 2023 y "resto de temporadas"
    prov = df.groupby(["ubigeo_prov", "temporada"]).agg(
        emerg=("ubigeo", "size"), **{c: (c, "sum") for c in cols}).reset_index()
    prov["ccee"] = prov["ccee_destruidos"] + prov["ccee_afectados"]
    prov["salud"] = prov["salud_destruidos"] + prov["salud_afectados"]
    prov["puentes"] = prov["puentes_destruidos"] + prov["puentes_afectados"]
    prov["carretera_km"] = prov["carretera_destruida_km"] + prov["carretera_afectada_km"]
    prov["viv_danadas"] = prov["viv_destruidas"] + prov["viv_afectadas"]

    campos = ["emerg", "fallecidos", "damnificados", "viv_destruidas", "viv_afectadas",
              "ccee", "salud", "puentes", "carretera_km"]
    partes = []
    for anio in EVENTOS:
        p = prov[prov["temporada"] == anio].set_index("ubigeo_prov")[campos]
        partes.append(p.add_suffix(f"_{anio}"))
    otras = prov[~prov["temporada"].isin(EVENTOS)]
    resto = otras.groupby("ubigeo_prov").agg(
        emerg_otras=("emerg", "sum"),
        viv_danadas_otras=("viv_danadas", "sum"),
        damnificados_otras=("damnificados", "sum"),
        temporadas_con_viv_danadas=("viv_danadas", lambda s: int((s > 0).sum())),
    )
    res = pd.concat(partes + [resto], axis=1).fillna(0).round(0).astype(int)
    res.index.name = "ubigeo_prov"
    res.sort_index().to_csv(SALIDA / "provincias_resumen.csv")
    print("Listo:", len(res), "provincias,", len(dist), "filas distrito-temporada")


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    resumir(leer(descargar()))
