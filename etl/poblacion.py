"""Paso 1.6 · Población por distrito (denominador de la incidencia).

Fuente: INEI, «Perú: Población total proyectada al 30 de junio de cada año, según departamento,
provincia y distrito, 2018-2026» (Boletín Especial Nº 27, actualizado en 2026). Incluye los distritos
creados hasta 2025, con la ley de creación en sus notas.

Qué hace:
1. Lee el cuadro (filas con ubigeo de 6 dígitos; columnas 2018…2026) y lo pasa a formato largo:
   ubigeo, nivel, nombre, año, población.
2. Valida la consistencia jerárquica: la suma de distritos = su provincia = su departamento = Perú.
3. Cruza con los casos desde 2018: todo distrito con casos debe tener población.

Incidencia acumulada (IA) = casos / población × 100 000. Antes de 2018 no hay denominador oficial por
distrito en este cuadro: esos años se muestran solo con casos (ver DECISIONES D-011).

Uso: python -m etl.poblacion
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime

import duckdb
import openpyxl

from etl.config import FUENTES, INTERIM, PUBLIC, RAIZ, RAW


def nivel(ubigeo: str) -> str:
    if ubigeo == "000000":
        return "pais"
    if ubigeo.endswith("0000"):
        return "departamento"
    if ubigeo.endswith("00"):
        return "provincia"
    return "distrito"


def leer() -> list[tuple]:
    ws = openpyxl.load_workbook(RAW / FUENTES["inei_poblacion"]["archivo"], read_only=True, data_only=True).active
    anios: list[int] = []
    filas = []
    for fila in ws.iter_rows(values_only=True):
        if not anios and isinstance(fila[2], int):  # fila de encabezado con los años
            anios = [a for a in fila[2:] if isinstance(a, int)]
            continue
        ubigeo = str(fila[0] or "").strip()
        if not re.fullmatch(r"\d{6}", ubigeo) or not anios:
            continue
        nombre = re.sub(r"\s*\d+\s*/\s*$", "", str(fila[1]).strip())  # quita llamadas de nota: «ALTO TRUJILLO 18/»
        for anio, valor in zip(anios, fila[2:2 + len(anios)], strict=False):
            if isinstance(valor, int | float):
                filas.append((ubigeo, nivel(ubigeo), nombre, anio, int(valor)))
    return filas


def validar(filas: list[tuple]) -> dict:
    con = duckdb.connect()
    con.execute("CREATE TABLE pob (ubigeo VARCHAR, nivel VARCHAR, nombre VARCHAR, anio SMALLINT, poblacion INTEGER)")
    con.executemany("INSERT INTO pob VALUES (?, ?, ?, ?, ?)", filas)
    con.execute(f"COPY (SELECT * FROM pob ORDER BY ubigeo, anio) TO '{(PUBLIC / 'poblacion.csv').as_posix()}' (HEADER)")

    # Diferencias entre la suma de los hijos y el padre (deberían ser 0)
    jerarquia = con.execute("""
        WITH hijos AS (
            SELECT anio, poblacion, nivel,
                   CASE nivel WHEN 'distrito' THEN substr(ubigeo,1,4) || '00'
                              WHEN 'provincia' THEN substr(ubigeo,1,2) || '0000'
                              WHEN 'departamento' THEN '000000' END AS padre
            FROM pob WHERE nivel <> 'pais')
        SELECT h.nivel, count(*) FILTER (WHERE s.suma <> p.poblacion) AS diferencias, count(*) AS revisados
        FROM (SELECT padre, anio, nivel, sum(poblacion) suma FROM hijos GROUP BY ALL) s
        JOIN pob p ON p.ubigeo = s.padre AND p.anio = s.anio
        JOIN (SELECT DISTINCT nivel FROM hijos) h ON h.nivel = s.nivel
        GROUP BY h.nivel ORDER BY h.nivel""").fetchall()

    con.execute(f"CREATE VIEW c AS SELECT * FROM '{(INTERIM / 'casos.parquet').as_posix()}' WHERE anio >= 2018")
    sin_poblacion = con.execute("""
        SELECT c.ubigeo, any_value(c.departamento), any_value(c.distrito), count(*) casos, min(c.anio), max(c.anio)
        FROM c LEFT JOIN pob p ON p.ubigeo = c.ubigeo AND p.anio = least(c.anio, 2026)
        WHERE p.ubigeo IS NULL GROUP BY c.ubigeo ORDER BY casos DESC""").fetchall()
    resumen = con.execute("""
        SELECT min(anio), max(anio), count(DISTINCT ubigeo) FILTER (WHERE nivel = 'distrito'),
               max(poblacion) FILTER (WHERE nivel = 'pais' AND anio = 2026)
        FROM pob""").fetchone()
    casos_2018 = con.execute("SELECT count(*) FROM c").fetchone()[0]

    return {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "anios": [resumen[0], resumen[1]],
        "distritos": resumen[2],
        "peru_2026": resumen[3],
        "jerarquia": [{"nivel": n, "diferencias": d, "revisados": r} for n, d, r in jerarquia],
        "casos_desde_2018": casos_2018,
        "sin_poblacion": [
            {"ubigeo": u, "departamento": dep, "distrito": dis, "casos": n, "desde": a, "hasta": b}
            for u, dep, dis, n, a, b in sin_poblacion
        ],
    }


def escribir(informe: dict) -> None:
    (PUBLIC / "poblacion_validacion.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    jer = "\n".join(f"| {x['nivel']} | {x['revisados']:,} | {x['diferencias']} |" for x in informe["jerarquia"])
    sin = "\n".join(
        f"| {x['ubigeo']} | {x['departamento']} | {x['distrito']} | {x['casos']:,} | {x['desde']}–{x['hasta']} |"
        for x in informe["sin_poblacion"]
    ) or "| — | | | | |"
    md = f"""# Población (denominador)

> Generado por `python -m etl.poblacion` · {informe['generado']}
> Fuente: INEI, población total proyectada al 30 de junio, por departamento, provincia y distrito,
> {informe['anios'][0]}–{informe['anios'][1]} (Boletín Especial Nº 27, actualizado en 2026). Carácter referencial.

- {informe['distritos']:,} distritos · Perú 2026: {informe['peru_2026']:,} habitantes.
- Incidencia acumulada = casos ÷ población × 100 000. Antes de {informe['anios'][0]} solo se muestran casos.

## Consistencia jerárquica (suma de los hijos = padre)

| Nivel | Comparaciones | Diferencias |
|---|---|---|
{jer}

## Distritos con casos ({informe['casos_desde_2018']:,} desde 2018) sin población

| Ubigeo | Departamento | Distrito | Casos | Años |
|---|---|---|---|---|
{sin}
"""
    (RAIZ / "docs" / "POBLACION.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    informe = validar(leer())
    escribir(informe)
    desde, hasta = informe["anios"]
    print(f"población {desde}–{hasta} · {informe['distritos']:,} distritos · Perú 2026 {informe['peru_2026']:,}")
    for x in informe["jerarquia"]:
        print(f"  suma de {x['nivel']}s vs su padre: {x['diferencias']} diferencias en {x['revisados']:,}")
    print(f"distritos con casos (2018+) sin población: {len(informe['sin_poblacion'])}")
    for x in informe["sin_poblacion"]:
        print(f"  {x['ubigeo']} {x['departamento']}/{x['distrito']}: {x['casos']:,} casos ({x['desde']}–{x['hasta']})")
