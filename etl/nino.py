"""Paso 2.0 · Índice semanal Niño 1+2 (NOAA): temperatura del mar frente a la costa norte del Perú.

La región Niño 1+2 (0–10° S, 90–80° O) es el mar frente a Tumbes, Piura y Lambayeque: cuando se calienta
(«Niño costero»), llueve en la costa norte y aumentan los criaderos del zancudo Aedes aegypti.

El archivo de NOAA trae una fila por semana centrada en miércoles; cada bloque es SST (°C) y SSTA
(anomalía, °C sobre el promedio 1991–2020). El miércoles coincide con el centro de la semana
epidemiológica (domingo a sábado), así que la semana se ubica restando 3 días.

Salida: data/public/oro/nino12_semanal.json (desde 2000). Uso: python -m etl.nino
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

import duckdb

from etl.config import FUENTES, PUBLIC, RAW
from etl.limpiar import PASOS

FILA = re.compile(r"^\s*(\d{2}[A-Z]{3}\d{4})\s+(-?\d+\.\d)\s*(-?\d+\.\d)")


def leer() -> list[tuple]:
    filas = []
    for linea in (RAW / FUENTES["noaa_nino"]["archivo"]).read_text(encoding="utf-8").splitlines():
        m = FILA.match(linea)
        if m:
            miercoles = datetime.strptime(m.group(1).title(), "%d%b%Y").date()
            filas.append((miercoles - timedelta(days=3), float(m.group(2)), float(m.group(3))))
    return filas


def construir() -> dict:
    con = duckdb.connect()
    con.execute(PASOS[0])  # macro inicio_se1
    con.execute("CREATE TABLE n (inicio DATE, sst DOUBLE, anomalia DOUBLE)")
    con.executemany("INSERT INTO n VALUES (?, ?, ?)", leer())  # ~2 300 filas: aquí executemany basta
    rel = con.sql("""
        SELECT year(inicio + 3) AS anio,
               CAST((inicio - inicio_se1(year(inicio + 3))) / 7 + 1 AS TINYINT) AS semana,
               sst AS nino12_sst, anomalia AS nino12_anomalia
        FROM n WHERE year(inicio + 3) >= 2000 ORDER BY inicio""")
    salida = PUBLIC / "oro" / "nino12_semanal.json"
    filas = rel.fetchall()
    salida.write_text(json.dumps({"columnas": rel.columns, "filas": filas}, separators=(",", ":")), encoding="utf-8")
    return {"semanas": len(filas), "ultima": filas[-1]}


if __name__ == "__main__":
    r = construir()
    anio, se, sst, anom = r["ultima"]
    print(f"Niño 1+2: {r['semanas']:,} semanas desde 2000 · última SE {se}-{anio}: {sst} °C (anomalía {anom:+.1f} °C)")
