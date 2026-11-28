# ¿Dónde golpea más El Niño en el Perú?

**Zonas más expuestas según los daños de los Niños pasados, y un pronóstico de lluvia que se actualiza solo todos los días.**

🌧️ **Web para todos:** https://roddyhuarhua-hub.github.io/nino-peru/
Escribes tu provincia (o usas tu ubicación) y ves cuánto lloverá en los próximos 7 días, en semáforo, junto con lo que pasó allí en los Niños de 2017 y 2023 y qué hacer.

Este repositorio tiene dos partes:

| Parte | Qué responde | Con qué frecuencia cambia |
|---|---|---|
| 1. Historia de daños | ¿Qué provincias sufren más cuando llegan las lluvias de El Niño? | Una vez (se rehace cuando el INDECI publica datos nuevos) |
| 2. Pronóstico de lluvia | ¿Lloverá fuerte en mi provincia esta semana? | Dos veces al día, de forma automática |

---

## Hallazgos principales

1. **Los dos Niños recientes dejaron la mayor cantidad de viviendas dañadas desde 2003.** En la temporada de lluvias del Niño Costero 2017 hubo **320 mil viviendas destruidas o afectadas**, y en la de 2023 (Niño costero y ciclón Yaku) **326 mil**. En la mayoría de los otros años hubo menos de 50 mil, con picos de 120 a 155 mil en 2008, 2012 y 2015.
2. **Piura es el epicentro.** 4 de las 5 provincias más expuestas son piuranas (Morropón, Huancabamba, Piura y Ayabaca). Solo la provincia de Piura tuvo 39 mil viviendas dañadas en 2017 y 55 mil en 2023. El departamento concentró el 25 % de las viviendas dañadas del país en 2017 y el 36 % en 2023.
3. **Cada Niño dibuja un mapa distinto.** Trujillo tuvo 32 mil viviendas dañadas en 2017 y 6 mil en 2023. Sullana, al revés: 4 mil en 2017 y 15 mil en 2023. Por eso el índice no mira un solo evento, sino los dos más la frecuencia de daños en años normales.
4. **No es solo la costa.** Huancabamba y Ayabaca (sierra de Piura), Huaytará (Huancavelica) y Caylloma (Arequipa) están entre las 14 provincias de exposición "muy alta": allí los huaycos y deslizamientos se repiten casi todos los años.

![Mapa de exposición](figuras/01_mapa_exposicion.png)

![Viviendas dañadas por temporada](figuras/02_viviendas_por_temporada.png)

![Top 15 provincias](figuras/03_top15_provincias.png)

### Los cuatro grandes Niños, lado a lado

| Evento | Personas afectadas | Damnificados | Fallecidos | Viviendas destruidas | Viviendas afectadas | Pérdidas (US$ millones) |
|---|---:|---:|---:|---:|---:|---:|
| 1982-83 | 1 267 730 | 587 120 (sin vivienda) | 512 directos | 17 345 deterioradas o destruidas | | ~1 000 |
| 1997-98 | | 549 000 | | | 108 000 | 1 200 a 3 498 según la fuente |
| 2017 Niño Costero | 1 249 793 | 285 964 | 156 | 37 284 | 282 899 | |
| 2023 Niño costero + Yaku | 702 508 | 128 386 | 70 | 50 653 | 275 067 | |

Detalle y fuentes en [`datos/procesados/ninos_historicos.csv`](datos/procesados/ninos_historicos.csv). Las cifras de 1982-83 y 1997-98 vienen de informes publicados (OPS/MINSA, Rocha) y no son del todo comparables con las de 2017 y 2023, que salen del registro del INDECI por distrito. En 1997-98 los departamentos más golpeados fueron Piura (120 637 damnificados), La Libertad (72 306) y Lambayeque (71 756), según cifras del INDECI citadas por Rocha.

---

## ¿Cómo se calculó el índice de exposición?

Con la base de emergencias del INDECI (SINPAD 2003-2025, una fila por emergencia y por distrito) se tomaron solo las emergencias por **lluvia intensa, inundación, huayco, deslizamiento, erosión y derrumbe** ocurridas entre **diciembre y mayo**. Se sumaron por provincia y se combinaron cinco factores. Cada uno se convierte en un puesto de 0 a 100 frente a las demás provincias:

| Factor | Peso |
|---|---:|
| Viviendas destruidas o afectadas en el Niño 2017 | 25 % |
| Viviendas destruidas o afectadas en el Niño 2023 | 25 % |
| Damnificados en 2017 y 2023 | 15 % |
| Puentes y km de carreteras dañados en 2017 y 2023 (pueblos que quedan aislados) | 15 % |
| Recurrencia: en cuántas de las otras 21 temporadas hubo viviendas dañadas | 20 % |

Resultado de 0 a 100: **muy alta** (80 o más), **alta** (60 a 80), **media** (40 a 60), **baja** (menos de 40).

## ¿Cómo funciona el pronóstico diario?

- Un robot de GitHub ([`.github/workflows/pronostico.yml`](.github/workflows/pronostico.yml)) corre a las **6 a. m. y 6 p. m. (hora de Lima)**.
- Descarga de [Open-Meteo](https://open-meteo.com/) (servicio gratuito y abierto) la lluvia esperada para los próximos 7 días en el punto central de cada una de las 195 provincias.
- Clasifica cada día en un semáforo. En la costa el umbral es más bajo, porque allí 15 mm ya causan daños:

| | Verde | Amarillo | Naranja | Rojo |
|---|---|---|---|---|
| Costa | menos de 5 mm | 5 a 15 mm | 15 a 30 mm | 30 mm o más |
| Sierra y selva | menos de 10 mm | 10 a 30 mm | 30 a 60 mm | 60 mm o más |

- La web destaca las provincias que tienen **lluvia fuerte en los próximos 3 días y exposición alta o muy alta**.

> ⚠️ La web es una guía para la población. **No reemplaza los avisos oficiales del SENAMHI ni las indicaciones del INDECI.** El pronóstico es para el centro de cada provincia; en una provincia grande puede llover distinto.

---

## Estructura del repositorio

```
nino-peru/
├── README.md
├── requirements.txt
├── .github/workflows/pronostico.yml   ← robot que actualiza el pronóstico
├── scripts/
│   ├── 00_preparar_mapa.py            ← limpia y simplifica el mapa de provincias
│   ├── 01_descargar_sinpad.py         ← baja la base del INDECI y la resume
│   ├── 02_indice_exposicion.py        ← calcula el índice y hace los gráficos
│   └── 03_pronostico_lluvias.py       ← baja el pronóstico (lo usa el robot)
├── datos/
│   ├── geo/provincias.geojson         ← mapa provincial original
│   └── procesados/                    ← tablas listas para usar
├── figuras/                           ← gráficos del análisis
└── docs/                              ← la página web (GitHub Pages)
    ├── index.html
    └── data/                          ← mapa, índice y pronóstico que lee la web
```

## Cómo reproducirlo en tu computadora (paso a paso)

1. Abre una terminal en la carpeta del repo e instala las librerías:
   ```
   pip install -r requirements.txt
   ```
2. Descarga la base del INDECI y resúmela (baja ~27 MB; además crea `datos/procesados/distritos_temporadas.csv` con el detalle por distrito):
   ```
   python scripts/01_descargar_sinpad.py
   ```
3. Calcula el índice y los gráficos:
   ```
   python scripts/02_indice_exposicion.py
   ```
4. (Opcional) Baja el pronóstico de hoy:
   ```
   python scripts/03_pronostico_lluvias.py
   ```
5. Para ver la web en tu computadora: `cd docs` y luego `python -m http.server`, y abre http://localhost:8000

## Limitaciones

- El registro del INDECI depende de que cada municipalidad reporte; desde 2023 se registran muchas más emergencias, así que parte del aumento reciente es mejor registro y no solo más daño. Por ejemplo, la temporada 2025 llegó a 306 mil viviendas dañadas con el doble de emergencias reportadas que 2023 (10 244 frente a 5 340).
- Desde 2019 la base del INDECI cambió la forma de contar colegios dañados, por eso no se usan en el índice.
- El índice mide **daños pasados**, no pobreza ni tipo de vivienda. Una provincia con poca población puede tener pocos daños aunque sea vulnerable. Un siguiente paso es cruzarlo con el Censo 2017 (material de las viviendas) y el mapa de peligros del CENEPRED.
- El mapa provincial es anterior a la creación de la provincia de Putumayo (2014), que aparece dentro de Maynas.

## Fuentes

- INDECI, *Emergencias y daños a nivel nacional por departamento* (SINPAD 2003-2025), Plataforma Nacional de Datos Abiertos: https://www.datosabiertos.gob.pe/dataset/emergencias-y-da%C3%B1os-nivel-nacional-por-departamento
- Open-Meteo, API de pronóstico: https://open-meteo.com/
- OPS / MINSA, *El Fenómeno El Niño 1997-1998 en Perú* (capítulo 11): https://www.eird.org/esp/cdcapra/pdf/spa/doc12863/doc12863-11.pdf
- Rocha, A., *El Meganiño 1982-83*: https://www.imefen.uni.edu.pe/Temas_interes/ROCHA/FEN_1982-1983.pdf
- Rocha, A., *El Meganiño 1997-98*: https://ponce.sdsu.edu/Rocha_MN_1998.pdf
- Mapa provincial: https://github.com/juaneladio/peru-geojson

---

Elaborado por **Roddy Huarhua**, historiador y especialista en relaciones comunitarias. Datos abiertos, código libre: úsalo citando la fuente.
