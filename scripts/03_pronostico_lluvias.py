"""
PASO 3. Descargar el pronóstico de lluvia de los próximos 7 días para cada provincia.

Este script lo corre SOLO un robot de GitHub (GitHub Actions) todas las mañanas
(ver .github/workflows/pronostico.yml). También puedes correrlo tú:
    python scripts/03_pronostico_lluvias.py

Qué hace:
  1. Lee el punto central de cada provincia (docs/data/provincias.geojson).
  2. Pide a Open-Meteo (servicio gratuito y abierto de pronóstico del tiempo) la lluvia
     esperada por día y la probabilidad de lluvia.
  3. Clasifica cada día en un semáforo y guarda docs/data/pronostico.json, que es lo
     que lee la página web.

Semáforo (mm de lluvia en el día). En la costa, donde casi no llueve, el umbral es
más bajo porque 15 mm ya causan daños (techos de esteras, calles sin drenaje):
                      Verde      Amarillo     Naranja      Rojo
    Costa             < 5 mm     5-15 mm      15-30 mm     30 mm o más
    Sierra y selva    < 10 mm    10-30 mm     30-60 mm     60 mm o más

Es una guía para la gente, NO reemplaza los avisos oficiales del SENAMHI.
Solo usa librerías que vienen con Python (no hay que instalar nada).
"""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import time
import urllib.parse
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "docs" / "data"
API = "https://api.open-meteo.com/v1/forecast"
LOTE = 50  # provincias por consulta

DEPTOS_COSTEROS = {"TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH", "LIMA",
                   "CALLAO", "ICA", "AREQUIPA", "MOQUEGUA", "TACNA"}
UMBRALES = {"costa": (5, 15, 30), "sierra_selva": (10, 30, 60)}


def nivel(mm: float, zona: str) -> int:
    """0 verde, 1 amarillo, 2 naranja, 3 rojo"""
    if mm is None:
        return -1
    a, n, r = UMBRALES[zona]
    return 3 if mm >= r else 2 if mm >= n else 1 if mm >= a else 0


def pedir(lotes: list) -> list:
    params = {
        "latitude": ",".join(str(p["lat"]) for p in lotes),
        "longitude": ",".join(str(p["lon"]) for p in lotes),
        "daily": "precipitation_sum,precipitation_probability_max",
        "timezone": "America/Lima",
        "forecast_days": 7,
    }
    url = API + "?" + urllib.parse.urlencode(params)
    for intento in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                datos = json.load(r)
            return datos if isinstance(datos, list) else [datos]
        except Exception as e:  # red inestable: reintentar
            print("Reintento", intento + 1, e)
            time.sleep(5 * (intento + 1))
    raise RuntimeError("No se pudo descargar el pronóstico")


def main() -> None:
    geo = json.loads((WEB / "provincias.geojson").read_text())
    provs = [f["properties"] for f in geo["features"]]
    salida, dias = {}, None
    for i in range(0, len(provs), LOTE):
        lote = provs[i:i + LOTE]
        for p, d in zip(lote, pedir(lote)):
            zona = "costa" if p["departamento"] in DEPTOS_COSTEROS and d.get("elevation", 9999) < 800 else "sierra_selva"
            mm = [round(x, 1) if x is not None else None for x in d["daily"]["precipitation_sum"]]
            prob = d["daily"]["precipitation_probability_max"]
            dias = d["daily"]["time"]
            salida[p["ubigeo"]] = {"zona": zona, "mm": mm, "prob": prob,
                                   "nivel": [nivel(x, zona) for x in mm]}
        time.sleep(1)
    lima = datetime.now(timezone(timedelta(hours=-5)))
    WEB.joinpath("pronostico.json").write_text(json.dumps({
        "actualizado": lima.strftime("%Y-%m-%d %H:%M"),
        "fuente": "Open-Meteo (open-meteo.com), modelos meteorológicos globales y regionales",
        "dias": dias,
        "umbrales": UMBRALES,
        "provincias": salida,
    }, ensure_ascii=False))
    print("Pronóstico guardado para", len(salida), "provincias, días:", dias[0], "a", dias[-1])


if __name__ == "__main__":
    main()
