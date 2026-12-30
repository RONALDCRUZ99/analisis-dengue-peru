"""Paso 1.9 · Clima histórico por provincia (NASA POWER) en semanas epidemiológicas.

Por qué provincia y no departamento: un departamento puede tener costa, sierra y selva; promediar su
clima no tiene sentido. Se usa el punto central de cada provincia del mapa del IGN (196 puntos).

Por qué NASA POWER y no Open-Meteo para la historia: 196 puntos × 26 años de datos diarios superan el
límite gratuito diario de Open-Meteo; NASA POWER entrega cada punto completo en una sola consulta.
(Open-Meteo se usa en el tablero para el clima actual, desde el navegador.)

Variables (diarias → semanales): lluvia (PRECTOTCORR, mm; suma), temperatura media/máxima/mínima
(T2M, T2M_MAX, T2M_MIN, °C; promedio) y humedad relativa (RH2M, %; promedio). -999 = sin dato.

Incremental: la primera vez descarga 2000→hoy (~12 min); después solo las últimas 5 semanas de cada
provincia, y reemplaza esas semanas (NASA POWER completa los días recientes con unos días de retraso).

Salida: data/public/clima_semanal_provincia.parquet (todo) y data/public/oro/clima_semanal_provincia.json
(desde 2018, para el tablero). Uso: python -m etl.clima [--provincias 2001,2002]
"""
from __future__ import annotations

import csv
import json
import sys
import time
from datetime import date, timedelta

import duckdb
import requests

from etl.config import INTERIM, PUBLIC, USER_AGENT
from etl.limpiar import PASOS

API = "https://power.larc.nasa.gov/api/temporal/daily/point"
VARIABLES = {"PRECTOTCORR": "lluvia_mm", "T2M": "temp_media", "T2M_MAX": "temp_max", "T2M_MIN": "temp_min", "RH2M": "humedad"}
PARQUET = PUBLIC / "clima_semanal_provincia.parquet"
JSON_WEB = PUBLIC / "oro" / "clima_semanal_provincia.json"
INICIO = date(2000, 1, 1)
PAUSA = 1.0  # segundos entre consultas: uso respetuoso de un servicio público gratuito


def provincias(con) -> list[tuple[str, float, float]]:
    return con.execute(f"""SELECT ubigeo, lon, lat FROM read_csv('{(PUBLIC / 'territorio.csv').as_posix()}',
                           types={{'ubigeo': 'VARCHAR'}}) WHERE nivel = 'provincia' ORDER BY ubigeo""").fetchall()


def consultar(lon: float, lat: float, desde: date, hasta: date) -> list[tuple]:
    params = {"parameters": ",".join(VARIABLES), "community": "AG", "longitude": lon, "latitude": lat,
              "start": desde.strftime("%Y%m%d"), "end": hasta.strftime("%Y%m%d"), "format": "JSON"}
    for intento in range(3):
        r = requests.get(API, params=params, headers={"User-Agent": USER_AGENT}, timeout=300)
        if r.status_code == 200:
            break
        time.sleep(10 * (intento + 1))  # reintento con espera creciente
    r.raise_for_status()
    datos = r.json()["properties"]["parameter"]
    fechas = datos["T2M"].keys()

    def valor(var, dia):
        v = datos[var].get(dia)
        return None if v is None or v <= -999 else v

    return [(date(int(d[:4]), int(d[4:6]), int(d[6:])), *(valor(v, d) for v in VARIABLES)) for d in fechas]


SEMANAL = """
    WITH d AS (
        SELECT ubigeo_prov, fecha, lluvia_mm, temp_media, temp_max, temp_min, humedad,
               fecha - CAST(dayofweek(fecha) AS INTEGER) AS inicio,                        -- domingo de esa semana
               year(fecha - CAST(dayofweek(fecha) AS INTEGER) + 3) AS anio                 -- año del miércoles
        FROM diario
    )
    SELECT ubigeo_prov, anio, CAST((inicio - inicio_se1(anio)) / 7 + 1 AS TINYINT) AS semana, inicio,
           round(sum(lluvia_mm), 1) AS lluvia_mm, round(avg(temp_media), 1) AS temp_media,
           round(avg(temp_max), 1) AS temp_max, round(avg(temp_min), 1) AS temp_min,
           round(avg(humedad), 1) AS humedad, count(lluvia_mm) AS dias_con_dato
    FROM d WHERE anio >= 2000  -- el 1 de enero de 2000 (sábado) cae en la SE 52 de 1999
    GROUP BY ubigeo_prov, anio, inicio ORDER BY ubigeo_prov, inicio
"""


def actualizar(solo: set[str] | None = None) -> None:
    con = duckdb.connect()
    con.execute(PASOS[0])  # macro inicio_se1 (semana epidemiológica)
    hoy = date.today()
    previo = PARQUET.exists()
    if previo:
        con.execute(f"CREATE TABLE semanal AS SELECT * FROM '{PARQUET.as_posix()}'")
    ultimo = dict(con.execute("SELECT ubigeo_prov, max(inicio) FROM semanal GROUP BY 1").fetchall()) if previo else {}

    lista = [p for p in provincias(con) if not solo or p[0][:4] in solo]
    # Carga masiva: se juntan los días en un CSV temporal y se cargan de una sola vez
    # (insertar fila por fila en DuckDB era el cuello de botella).
    INTERIM.mkdir(parents=True, exist_ok=True)
    temporal = INTERIM / "clima_diario.csv"
    archivo = open(temporal, "w", encoding="utf-8", newline="")
    escritor = csv.writer(archivo)
    escritor.writerow(["ubigeo_prov", "fecha", *VARIABLES.values()])
    for i, (ubigeo, lon, lat) in enumerate(lista, 1):
        prov = ubigeo[:4]
        desde = (ultimo[prov] - timedelta(weeks=4)) if prov in ultimo else INICIO
        filas = consultar(lon, lat, desde, hoy)
        escritor.writerows((prov, *f) for f in filas)
        print(f"[{i:3}/{len(lista)}] {prov} desde {desde} · {len(filas)} días", flush=True)
        time.sleep(PAUSA)

    archivo.close()
    con.execute(f"""CREATE TABLE diario AS SELECT * FROM read_csv('{temporal.as_posix()}', header = true,
                    types = {{'ubigeo_prov': 'VARCHAR', 'fecha': 'DATE'}})""")
    con.execute(f"CREATE TABLE nuevas AS {SEMANAL}")
    if previo:  # reemplaza las semanas recalculadas de cada provincia
        con.execute("""DELETE FROM semanal s USING (SELECT ubigeo_prov, min(inicio) desde FROM nuevas GROUP BY 1) n
                       WHERE s.ubigeo_prov = n.ubigeo_prov AND s.inicio >= n.desde""")
        con.execute("INSERT INTO semanal SELECT * FROM nuevas")
    else:
        con.execute("CREATE TABLE semanal AS SELECT * FROM nuevas")

    con.execute(f"COPY (SELECT * FROM semanal ORDER BY ubigeo_prov, inicio) TO '{PARQUET.as_posix()}' "
                "(FORMAT parquet, COMPRESSION zstd)")
    rel = con.sql("""SELECT ubigeo_prov, anio, semana, lluvia_mm, temp_media, temp_max, temp_min, humedad, dias_con_dato
                     FROM semanal WHERE anio >= 2018 ORDER BY ubigeo_prov, anio, semana""")
    JSON_WEB.write_text(json.dumps({"columnas": rel.columns, "filas": rel.fetchall()}, separators=(",", ":")),
                        encoding="utf-8")
    total, provs, hasta = con.execute("SELECT count(*), count(DISTINCT ubigeo_prov), max(inicio) FROM semanal").fetchone()
    print(f"clima: {total:,} semanas · {provs} provincias · hasta la semana que empieza el {hasta}")


if __name__ == "__main__":
    solo = set(sys.argv[sys.argv.index("--provincias") + 1].split(",")) if "--provincias" in sys.argv else None
    actualizar(solo)
