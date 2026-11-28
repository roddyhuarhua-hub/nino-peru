"""
PASO 2. Calcular el índice de exposición a El Niño por provincia y hacer los gráficos.

Idea simple: una provincia está más expuesta si
  (a) sufrió muchos daños en el Niño Costero 2017,
  (b) sufrió muchos daños en el Niño costero / ciclón Yaku 2023,
  (c) mucha gente quedó damnificada en esos dos eventos,
  (d) se dañaron puentes y carreteras (quedó aislada), y
  (e) se le dañan viviendas casi todos los años de lluvia (recurrencia).

Cada factor se convierte en un "puesto" de 0 a 100 frente a las demás provincias
(percentil) y se combinan con estos pesos:
    viviendas 2017 25% | viviendas 2023 25% | damnificados 15% | puentes y vías 15% | recurrencia 20%

Resultado (0-100) y categorías:  >= 80 Muy alta | 60-80 Alta | 40-60 Media | < 40 Baja

Cómo correrlo:   python scripts/02_indice_exposicion.py
"""
from pathlib import Path
import json

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROC = RAIZ / "datos" / "procesados"
FIG = RAIZ / "figuras"
WEB = RAIZ / "docs" / "data"

PESOS = {"viv_2017": 0.25, "viv_2023": 0.25, "damnificados": 0.15, "infra": 0.15, "recurrencia": 0.20}
CATEGORIAS = [(80, "Muy alta"), (60, "Alta"), (40, "Media"), (0, "Baja")]
COLORES = {"Muy alta": "#8a2a0f", "Alta": "#c24a1c", "Media": "#e27340", "Baja": "#f2a274"}
TEMPORADAS_OTRAS = 21  # 2003-2025 sin 2017 ni 2023

TINTA, TINTA2, GRILLA = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRILLA,
                     "axes.labelcolor": TINTA2, "xtick.color": TINTA2, "ytick.color": TINTA2,
                     "axes.spines.top": False, "axes.spines.right": False})


def categoria(v: float) -> str:
    return next(nombre for umbral, nombre in CATEGORIAS if v >= umbral)


def calcular() -> gpd.GeoDataFrame:
    r = pd.read_csv(PROC / "provincias_resumen.csv", dtype={"ubigeo_prov": str})
    r["viv_2017"] = r.viv_destruidas_2017 + r.viv_afectadas_2017
    r["viv_2023"] = r.viv_destruidas_2023 + r.viv_afectadas_2023
    r["damnificados"] = r.damnificados_2017 + r.damnificados_2023
    # Un km de vía dañada pesa igual que un puente: ambos dejan pueblos aislados
    r["infra"] = r.puentes_2017 + r.puentes_2023 + r.carretera_km_2017 + r.carretera_km_2023
    r["recurrencia"] = r.temporadas_con_viv_danadas / TEMPORADAS_OTRAS

    geo = gpd.read_file(WEB / "provincias.geojson")
    g = geo.merge(r, left_on="ubigeo", right_on="ubigeo_prov", how="left")
    cols = list(PESOS)
    g[cols] = g[cols].fillna(0)
    for c in cols:
        g[f"p_{c}"] = g[c].rank(pct=True, method="average") * 100
    g["indice"] = sum(g[f"p_{c}"] * w for c, w in PESOS.items()).round(1)
    g["categoria"] = g["indice"].apply(categoria)
    g["puesto"] = g["indice"].rank(ascending=False, method="min").astype(int)
    return g


def guardar(g: gpd.GeoDataFrame) -> None:
    keep = ["ubigeo", "departamento", "provincia", "indice", "categoria", "puesto",
            "viv_2017", "viv_2023", "damnificados_2017", "damnificados_2023",
            "fallecidos_2017", "fallecidos_2023", "puentes_2017", "puentes_2023",
            "carretera_km_2017", "carretera_km_2023", "temporadas_con_viv_danadas"]
    t = g[keep].copy()
    for c in keep[6:]:
        t[c] = t[c].fillna(0).astype(int)
    t.sort_values("puesto").to_csv(PROC / "indice_exposicion.csv", index=False)
    web = {row.ubigeo: {k: (v if not isinstance(v, float) else round(v, 1))
                        for k, v in row._asdict().items() if k != "Index"}
           for row in t.itertuples()}
    (WEB / "exposicion.json").write_text(json.dumps(web, ensure_ascii=False))
    print(t.sort_values("puesto").head(15)[["departamento", "provincia", "indice", "categoria"]])


def mapa(g: gpd.GeoDataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 8.6), dpi=150)
    for cat in ["Baja", "Media", "Alta", "Muy alta"]:
        sub = g[g.categoria == cat]
        sub.plot(ax=ax, color=COLORES[cat], edgecolor="white", linewidth=0.4,
                 label=f"{cat} ({len(sub)})")
    ax.set_axis_off()
    ax.set_title("¿Qué provincias sufren más cuando llueve fuerte?\nÍndice de exposición a El Niño",
                 loc="left", fontsize=14, color=TINTA, fontweight="bold")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.25), frameon=False, title="Exposición (n.º de provincias)",
              title_fontsize=10, fontsize=10)
    # Etiquetas de las 10 más expuestas, en el mar y sin chocar entre sí
    top = g.nsmallest(10, "puesto").sort_values("lat", ascending=False)
    y_lbl = -2.5
    for _, row in top.iterrows():
        y_lbl = min(y_lbl, row.lat) if y_lbl == -2.5 else min(y_lbl - 0.75, row.lat)
        ax.annotate(f"{row.puesto}. {row.provincia.title()}", (row.lon, row.lat),
                    xytext=(-84.2, y_lbl), fontsize=8, color=TINTA, ha="right", va="center",
                    arrowprops=dict(arrowstyle="-", color=TINTA2, lw=0.5))
    b = g.total_bounds
    ax.set_xlim(-89.5, b[2] + 0.3)
    ax.set_ylim(b[1] - 2.8, b[3] + 0.3)
    fig.text(0.02, 0.01, "Fuente: INDECI-SINPAD 2003-2025 (emergencias por lluvias, dic-may). "
             "Elaboración: Roddy Huarhua.", fontsize=7.5, color=TINTA2)
    fig.savefig(FIG / "01_mapa_exposicion.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def temporadas() -> None:
    n = pd.read_csv(PROC / "temporadas_nacional.csv")
    n["viv"] = (n.viv_destruidas + n.viv_afectadas) / 1000
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=150)
    destacar = {2017: "Niño Costero\n2017", 2023: "Niño costero\ny ciclón Yaku 2023"}
    colores = ["#c24a1c" if t in destacar else "#c9c9c9" for t in n.temporada]
    ax.bar(n.temporada, n.viv, color=colores, width=0.8)
    for t, txt in destacar.items():
        v = n.loc[n.temporada == t, "viv"].iloc[0]
        ax.text(t, v + 6, f"{txt}\n{v:,.0f} mil", ha="center", fontsize=8.5, color=TINTA)
    ult = n.iloc[-1]
    ax.text(ult.temporada, ult.viv + 6, f"{ult.viv:,.0f} mil", ha="center", fontsize=8.5, color=TINTA2)
    ax.set_ylabel("Viviendas dañadas (miles)")
    ax.yaxis.grid(True, color=GRILLA); ax.set_axisbelow(True)
    ax.set_xticks(n.temporada[::2])
    ax.set_ylim(0, n.viv.max() * 1.3)
    ax.set_title("Viviendas destruidas o afectadas por lluvias, cada temporada (dic-may)",
                 loc="left", fontsize=13, color=TINTA, fontweight="bold")
    fig.text(0.01, -0.02, "Fuente: INDECI-SINPAD. Lluvia intensa, inundación, huayco, deslizamiento, "
             "erosión y derrumbe. La temporada 2017 va de dic-2016 a may-2017.", fontsize=7.5, color=TINTA2)
    fig.savefig(FIG / "02_viviendas_por_temporada.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def top_provincias(g: gpd.GeoDataFrame) -> None:
    t = g.assign(total=g.viv_2017 + g.viv_2023).nlargest(15, "total").iloc[::-1]
    etiquetas = [f"{p.title()} ({d.title()})" for p, d in zip(t.provincia, t.departamento)]
    fig, ax = plt.subplots(figsize=(9, 6.5), dpi=150)
    y = range(len(t))
    ax.barh([i + 0.2 for i in y], t.viv_2017 / 1000, height=0.38, color="#257de0", label="Niño 2017")
    ax.barh([i - 0.2 for i in y], t.viv_2023 / 1000, height=0.38, color="#f47230", label="Niño 2023")
    ax.set_yticks(list(y)); ax.set_yticklabels(etiquetas)
    ax.xaxis.grid(True, color=GRILLA); ax.set_axisbelow(True)
    ax.set_xlabel("Viviendas destruidas o afectadas (miles)")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Las 15 provincias con más viviendas dañadas en los dos últimos Niños",
                 loc="left", fontsize=13, color=TINTA, fontweight="bold")
    fig.text(0.01, -0.01, "Fuente: INDECI-SINPAD, temporadas de lluvias 2017 y 2023.", fontsize=7.5, color=TINTA2)
    fig.savefig(FIG / "03_top15_provincias.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    g = calcular()
    guardar(g)
    mapa(g)
    temporadas()
    top_provincias(g)
