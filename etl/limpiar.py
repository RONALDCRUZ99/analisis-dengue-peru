"""Paso 1.3 · Capa plata: del CSV crudo a una tabla limpia y tipada (un registro por caso).

Decisiones (ver docs/DECISIONES.md):
- Se lee todo como texto y se convierte a propósito: así un valor raro no se pierde en silencio.
- Minimización de datos: `localidad` ya se descartó al reparar y aquí no se usa `localcod` (no hacen
  falta para el análisis y son lo que más acerca a identificar a una persona).
- La edad se normaliza a años (`tipo_edad`: A = años, M = meses, D = días).
- Se calcula la fecha de inicio de la semana epidemiológica (SE de domingo a sábado; la SE 1 es la
  que contiene al menos 4 días de enero).

Uso: python -m etl.limpiar
"""
from __future__ import annotations

import duckdb

from etl.config import INTERIM

PASOS = [
"""
CREATE OR REPLACE MACRO inicio_se1(anio) AS (
    -- 1 de enero y su día de la semana (0 = domingo). Si cae de domingo a miércoles, la SE 1 empieza
    -- el domingo anterior (o ese mismo día); si cae de jueves a sábado, empieza el domingo siguiente.
    CASE WHEN dayofweek(make_date(anio, 1, 1)) <= 3
         THEN make_date(anio, 1, 1) - CAST(dayofweek(make_date(anio, 1, 1)) AS INTEGER)
         ELSE make_date(anio, 1, 1) + CAST(7 - dayofweek(make_date(anio, 1, 1)) AS INTEGER)
    END
);

""",
"""
CREATE OR REPLACE TABLE crudo AS
-- Lee el CSV ya reparado (etl/reparar.py): sin `localidad` y con lector estricto.
SELECT * FROM read_csv(?, header = true, all_varchar = true)
""",
"""
CREATE OR REPLACE TABLE casos AS
SELECT
    lpad(trim(ubigeo), 6, '0')                         AS ubigeo,
    substr(lpad(trim(ubigeo), 6, '0'), 1, 2)           AS ubigeo_dep,
    substr(lpad(trim(ubigeo), 6, '0'), 1, 4)           AS ubigeo_prov,
    upper(trim(departamento))                          AS departamento,
    upper(trim(provincia))                             AS provincia,
    upper(trim(distrito))                              AS distrito,
    TRY_CAST(ano AS SMALLINT)                          AS anio,
    TRY_CAST(semana AS TINYINT)                        AS semana,
    inicio_se1(TRY_CAST(ano AS INTEGER)) + 7 * (TRY_CAST(semana AS INTEGER) - 1) AS inicio_semana,
    CASE trim(diagnostic) WHEN 'A97.0' THEN 'sin_alarma'
                          WHEN 'A97.1' THEN 'con_alarma'
                          WHEN 'A97.2' THEN 'grave' END AS forma_clinica,
    trim(diagnostic)                                   AS cie10,
    CASE trim(tipo_dx) WHEN 'C' THEN 'confirmado' WHEN 'P' THEN 'probable' END AS tipo_dx,
    -- edades imposibles (> 110 años: parecen números de documento mal digitados) quedan sin edad
    CASE WHEN e BETWEEN 0 AND 110 THEN e END AS edad_anios,
    CASE upper(trim(sexo)) WHEN 'M' THEN 'M' WHEN 'F' THEN 'F' END AS sexo,
    trim(diresa)                                       AS diresa,
    -- columnas originales que la calidad necesita revisar (no se publican)
    trim(enfermedad) AS _enfermedad, trim(tipo_edad) AS _tipo_edad, trim(edad) AS _edad
FROM (
    SELECT *, CASE upper(trim(tipo_edad))
                   WHEN 'A' THEN TRY_CAST(edad AS DOUBLE)
                   WHEN 'M' THEN TRY_CAST(edad AS DOUBLE) / 12
                   WHEN 'D' THEN TRY_CAST(edad AS DOUBLE) / 365.25 END AS e
    FROM crudo
)
""",
]

CURSO_DE_VIDA = ["""
ALTER TABLE casos ADD COLUMN curso_vida VARCHAR""", """
UPDATE casos SET curso_vida = CASE
    WHEN edad_anios IS NULL THEN NULL
    WHEN edad_anios < 12 THEN 'nino'          -- etapas de vida del MINSA
    WHEN edad_anios < 18 THEN 'adolescente'
    WHEN edad_anios < 30 THEN 'joven'
    WHEN edad_anios < 60 THEN 'adulto'
    ELSE 'adulto_mayor' END
"""]


def limpiar() -> int:
    origen = INTERIM / "casos_sin_localidad.csv"
    if not origen.exists():
        raise SystemExit("Falta el CSV reparado: corre primero `python -m etl.reparar`.")
    INTERIM.mkdir(parents=True, exist_ok=True)
    destino = INTERIM / "casos.parquet"
    con = duckdb.connect()
    for paso in PASOS:
        con.execute(paso, [str(origen)] if "?" in paso else None)
    for paso in CURSO_DE_VIDA:
        con.execute(paso)
    con.execute(f"COPY casos TO '{destino.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
    filas = con.execute("SELECT count(*) FROM casos").fetchone()[0]
    print(f"plata: {filas:,} casos → {destino.name} ({destino.stat().st_size / 1e6:.1f} MB)")
    return filas


if __name__ == "__main__":
    limpiar()
