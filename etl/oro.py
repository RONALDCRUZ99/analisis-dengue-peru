"""Paso 1.7 · Capa oro: agregados públicos que lee el tablero (sin datos personales).

Archivos en data/public/oro/ (JSON compacto: {"columnas": [...], "filas": [[...], ...]}):

| Archivo                      | Grano                                   | Para qué en el tablero                     |
|------------------------------|-----------------------------------------|--------------------------------------------|
| anual.json                   | territorio (dep/prov/dist) × año        | mapa, hover, cuadro de distritos, ranking  |
| semanal_departamento.json    | Perú y departamento × año × semana      | curva epidémica, canal endémico, rezago    |
| semanal_provincia.json       | provincia × año × semana (desde 2018)   | curva al hacer clic en un departamento     |
| perfil_departamento.json     | departamento × año × curso de vida × sexo | quién se enferma (con supresión < 5)     |
| metadatos.json               | —                                        | fecha de corte de cada fuente, versión     |

Reglas de privacidad (PLAN-0 §6): distrito × semana se publica (el CDC ya lo publica); edad y sexo solo
por departamento y año; en ese cruce, de 1 a 4 casos se publica como null con la marca «<5».
Semana 53 de 2009 (año de 52 semanas) se suma a la SE 52 en las series semanales (D-007).

Uso: python -m etl.oro
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

import duckdb

from etl.config import INTERIM, PUBLIC, RAIZ

ORO = PUBLIC / "oro"
UMBRAL = 5  # celdas de 1 a 4 casos se suprimen en cruces finos (edad × sexo)

CONTEOS = """
    count(*)                                              AS casos,
    count(*) FILTER (WHERE tipo_dx = 'confirmado')        AS confirmados,
    count(*) FILTER (WHERE tipo_dx = 'probable')          AS probables,
    count(*) FILTER (WHERE forma_clinica = 'sin_alarma')  AS sin_alarma,
    count(*) FILTER (WHERE forma_clinica = 'con_alarma')  AS con_alarma,
    count(*) FILTER (WHERE forma_clinica = 'grave')       AS graves
"""


def _preparar(con: duckdb.DuckDBPyConnection) -> None:
    # «ALTO TRUJILLO» → «Alto Trujillo» (nombre del INEI para distritos sin polígono en el mapa)
    con.execute("""CREATE MACRO titulo(x) AS array_to_string(
                     list_transform(string_split(lower(x), ' '), lambda w: upper(w[1]) || w[2:]), ' ')""")
    con.execute(f"""
        CREATE VIEW c AS
        SELECT *,
               -- polígono del mapa (D-010) y semana corregida para series (D-007)
               CASE ubigeo WHEN '120604' THEN '120699' WHEN '120606' THEN '120699' ELSE ubigeo END AS ubigeo_mapa,
               CASE WHEN semana = 53 AND year(inicio_semana + 3) <> anio THEN 52 ELSE semana END AS se
        FROM '{(INTERIM / 'casos.parquet').as_posix()}'""")
    con.execute(f"CREATE VIEW pob AS SELECT * FROM read_csv('{(PUBLIC / 'poblacion.csv').as_posix()}', "
                "types={'ubigeo': 'VARCHAR'})")
    con.execute(f"CREATE VIEW terr AS SELECT * FROM read_csv('{(PUBLIC / 'territorio.csv').as_posix()}', "
                "types={'ubigeo': 'VARCHAR', 'ubigeo_padre': 'VARCHAR'})")


def _anual(con) -> str:
    # Población por año para cada territorio; el polígono 120699 suma Mazamari y Pangoa.
    return f"""
    WITH base AS (
        SELECT 'departamento' nivel, ubigeo_dep || '0000' clave, ubigeo_dep codigo, anio, {CONTEOS} FROM c GROUP BY ALL
        UNION ALL
        SELECT 'provincia', ubigeo_prov || '00', ubigeo_prov, anio, {CONTEOS} FROM c GROUP BY ALL
        UNION ALL
        SELECT 'distrito', ubigeo, ubigeo_mapa, anio, {CONTEOS} FROM c GROUP BY ALL
    ),
    pob_mapa AS (
        SELECT ubigeo, anio, poblacion FROM pob
        UNION ALL
        SELECT '120699', anio, sum(poblacion) FROM pob WHERE ubigeo IN ('120604', '120606') GROUP BY anio
    )
    SELECT b.nivel, b.clave AS ubigeo, b.codigo AS ubigeo_mapa,
           coalesce(t.nombre, titulo(p.nombre)) AS nombre, b.anio,
           b.casos, b.confirmados, b.probables, b.sin_alarma, b.con_alarma, b.graves,
           p.poblacion,
           round(b.casos * 100000.0 / p.poblacion, 2) AS incidencia
    FROM base b
    LEFT JOIN pob p ON p.ubigeo = b.clave AND p.anio = b.anio
    LEFT JOIN terr t ON t.ubigeo = b.codigo
    ORDER BY b.nivel, b.clave, b.anio
    """


SEMANAL_DEP = f"""
    SELECT '00' AS ubigeo_dep, anio, se AS semana, min(inicio_semana) AS inicio, {CONTEOS} FROM c GROUP BY ALL
    UNION ALL
    SELECT ubigeo_dep, anio, se, min(inicio_semana), {CONTEOS} FROM c GROUP BY ALL
    ORDER BY 1, 2, 3
"""

SEMANAL_PROV = """
    SELECT ubigeo_prov, anio, se AS semana, count(*) AS casos,
           count(*) FILTER (WHERE forma_clinica = 'grave') AS graves
    FROM c WHERE anio >= 2018 GROUP BY ALL ORDER BY 1, 2, 3
"""

PERFIL = f"""
    SELECT ubigeo_dep, anio, curso_vida, sexo,
           CASE WHEN count(*) < {UMBRAL} THEN NULL ELSE count(*) END AS casos,
           count(*) < {UMBRAL} AS suprimido
    FROM c WHERE curso_vida IS NOT NULL GROUP BY ALL ORDER BY 1, 2, 3, 4
"""


def _json(con, sql: str, nombre: str) -> dict:
    rel = con.sql(sql)
    columnas = rel.columns
    filas = [[v.isoformat() if hasattr(v, "isoformat") else v for v in fila] for fila in rel.fetchall()]
    ruta = ORO / nombre
    ruta.write_text(json.dumps({"columnas": columnas, "filas": filas}, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    return {"archivo": nombre, "filas": len(filas), "kb": round(ruta.stat().st_size / 1024, 1), "columnas": columnas}


def construir() -> list[dict]:
    ORO.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    _preparar(con)
    salidas = [
        _json(con, _anual(con), "anual.json"),
        _json(con, SEMANAL_DEP, "semanal_departamento.json"),
        _json(con, SEMANAL_PROV, "semanal_provincia.json"),
        _json(con, PERFIL, "perfil_departamento.json"),
    ]

    # Conciliación: los totales de cada archivo deben sumar los casos de la capa plata.
    total = con.execute("SELECT count(*) FROM c").fetchone()[0]
    controles = {
        "plata": total,
        "anual_departamentos": con.execute(f"SELECT sum(casos) FROM ({_anual(con)}) WHERE nivel = 'departamento'").fetchone()[0],
        "anual_distritos": con.execute(f"SELECT sum(casos) FROM ({_anual(con)}) WHERE nivel = 'distrito'").fetchone()[0],
        "semanal_peru": con.execute(f"SELECT sum(casos) FROM ({SEMANAL_DEP}) WHERE ubigeo_dep = '00'").fetchone()[0],
        # perfil: lo publicado + lo suprimido (calculado aparte desde la plata) + sin edad = total
        "perfil_publicado_mas_suprimido_mas_sin_edad": con.execute(f"SELECT sum(casos) FROM ({PERFIL})").fetchone()[0]
        + con.execute(f"""SELECT coalesce(sum(n), 0) FROM (SELECT count(*) n FROM c WHERE curso_vida IS NOT NULL
                          GROUP BY ubigeo_dep, anio, curso_vida, sexo HAVING count(*) < {UMBRAL})""").fetchone()[0]
        + con.execute("SELECT count(*) FROM c WHERE curso_vida IS NULL").fetchone()[0],
    }
    if len(set(controles.values())) != 1:
        raise SystemExit(f"Los totales no cuadran: {controles}")

    fuentes = json.loads((PUBLIC / "fuentes.json").read_text(encoding="utf-8"))
    metadatos = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "corte": {
            "casos_historicos": {"desde": 2000, "hasta": con.execute("SELECT max(anio) FROM c").fetchone()[0],
                                 "fuente": fuentes["cdc_dengue"]["nombre"]},
            "poblacion": {"desde": 2018, "hasta": 2026, "fuente": fuentes["inei_poblacion"]["nombre"]},
            "mapa": {"fuente": fuentes["ign_limites"]["nombre"]},
        },
        "privacidad": f"Edad y sexo solo por departamento y año; de 1 a {UMBRAL - 1} casos se publica como null («<{UMBRAL}»).",
        "conciliacion": controles,
        "archivos": salidas,
    }
    (ORO / "metadatos.json").write_text(json.dumps(metadatos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _diccionario(salidas)
    return salidas


DESCRIPCION = {
    "nivel": ("texto", "departamento, provincia o distrito"),
    "ubigeo": ("texto", "código INEI de 6 dígitos (departamento: XX0000, provincia: XXXX00)"),
    "ubigeo_mapa": ("texto", "código del polígono en el mapa (Mazamari y Pangoa → 120699, D-010)"),
    "ubigeo_dep": ("texto", "código de departamento (2 dígitos); '00' = Perú"),
    "ubigeo_prov": ("texto", "código de provincia (4 dígitos)"),
    "nombre": ("texto", "nombre oficial del IGN (o del INEI si el distrito no tiene polígono)"),
    "anio": ("entero", "año epidemiológico"),
    "semana": ("entero", "semana epidemiológica 1–53 (domingo a sábado)"),
    "inicio": ("fecha", "domingo en que empieza la semana epidemiológica"),
    "casos": ("entero", "casos notificados (confirmados + probables); null si está suprimido"),
    "confirmados": ("entero", "casos confirmados (tipo_dx = C)"),
    "probables": ("entero", "casos probables (tipo_dx = P)"),
    "sin_alarma": ("entero", "dengue sin signos de alarma (CIE-10 A97.0)"),
    "con_alarma": ("entero", "dengue con signos de alarma (A97.1)"),
    "graves": ("entero", "dengue grave (A97.2)"),
    "poblacion": ("entero", "población INEI al 30 de junio; null antes de 2018"),
    "incidencia": ("decimal", "casos por 100 000 habitantes; null antes de 2018"),
    "curso_vida": ("texto", "nino (0–11), adolescente (12–17), joven (18–29), adulto (30–59), adulto_mayor (60+)"),
    "sexo": ("texto", "M o F"),
    "suprimido": ("lógico", f"true si había de 1 a {UMBRAL - 1} casos y se ocultó el valor"),
}


def _diccionario(salidas: list[dict]) -> None:
    partes = ["# Diccionario de datos públicos\n",
              "> Generado por `python -m etl.oro`. Archivos en `data/public/oro/` con formato",
              "> `{\"columnas\": [...], \"filas\": [[...]]}`. Fuente de casos: CDC-MINSA; población: INEI; mapa: IGN.\n"]
    for s in salidas:
        partes.append(f"## {s['archivo']} · {s['filas']:,} filas · {s['kb']} KB\n")
        partes.append("| Campo | Tipo | Descripción |\n|---|---|---|")
        partes += [f"| `{c}` | {DESCRIPCION[c][0]} | {DESCRIPCION[c][1]} |" for c in s["columnas"]]
        partes.append("")
    partes.append(OTROS_ARCHIVOS)
    (RAIZ / "docs" / "DICCIONARIO.md").write_text("\n".join(partes), encoding="utf-8")


OTROS_ARCHIVOS = """## Archivos de otros pasos

### clima_semanal_provincia.json (`etl.clima`, NASA POWER, desde 2018)

| Campo | Tipo | Descripción |
|---|---|---|
| `ubigeo_prov` | texto | provincia (4 dígitos); clima en su punto central |
| `anio`, `semana` | entero | semana epidemiológica |
| `lluvia_mm` | decimal | lluvia total de la semana (mm) |
| `temp_media`, `temp_max`, `temp_min` | decimal | temperatura a 2 m, promedio semanal de los valores diarios (°C) |
| `humedad` | decimal | humedad relativa a 2 m, promedio semanal (%) |
| `dias_con_dato` | entero | días con dato en la semana (< 7 = semana incompleta) |

El histórico completo 2000→hoy está en `data/public/clima_semanal_provincia.parquet` (incluye `inicio`).

### sala_actual.json (`etl.sala`, sala situacional del CDC, año en curso)

| Campo | Descripción |
|---|---|
| `resumen` | `anio`, `semana`, `casos_acumulados`, `casos_semana`, `defunciones` (`_relacionadas`, `_en_investigacion`) |
| `resumen_es_de_esta_semana` | false si el PDF de la última semana no se pudo leer y se muestra el anterior |
| `departamentos` | por departamento: casos, casos de la semana, incidencia, formas clínicas, defunciones, letalidad (%) |
| `departamentos_semana` | semana de la última tabla por departamento que pasó la validación (D-013) |
| `avisos` | qué no se pudo leer o validar esta semana |

### sala_historial.json

Una fila por semana leída: `anio, semana, casos_acumulados, casos_semana, defunciones,
defunciones_relacionadas, defunciones_en_investigacion` (nacional).
"""


if __name__ == "__main__":
    for s in construir():
        print(f"{s['archivo']:30} {s['filas']:>8,} filas  {s['kb']:>8} KB")
    print("conciliación OK: todos los totales cuadran con la capa plata")
