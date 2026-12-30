"""Paso 1.4 · Calidad de datos (ISO/IEC 25012).

Cada regla dice qué revisa, a qué dimensión de calidad pertenece y su severidad:
- error: el dato no puede usarse así → el proceso se detiene (no se publica nada roto).
- aviso: el dato se usa, pero se informa y se documenta (ej. edades imposibles se dejan sin edad).

Salida: data/public/calidad.json (sin datos personales: solo conteos) y docs/CALIDAD.md.
Uso: python -m etl.calidad
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

import duckdb

from etl.config import INTERIM, PUBLIC, RAIZ

PARQUET = (INTERIM / "casos.parquet").as_posix()

# (id, dimensión ISO 25012, severidad, descripción, SQL que cuenta las filas que FALLAN)
REGLAS = [
    ("R01", "Exactitud sintáctica", "error", "ubigeo de 6 dígitos",
     "SELECT count(*) FROM c WHERE NOT regexp_full_match(ubigeo, '[0-9]{6}')"),
    ("R02", "Consistencia", "error", "ubigeo coherente con sus prefijos de departamento y provincia",
     "SELECT count(*) FROM c WHERE ubigeo_dep <> substr(ubigeo,1,2) OR ubigeo_prov <> substr(ubigeo,1,4)"),
    ("R03", "Exactitud sintáctica", "error", "año entre 2000 y el año actual",
     "SELECT count(*) FROM c WHERE anio IS NULL OR anio < 2000 OR anio > year(current_date)"),
    ("R04", "Exactitud sintáctica", "error", "semana epidemiológica entre 1 y 53",
     "SELECT count(*) FROM c WHERE semana IS NULL OR semana < 1 OR semana > 53"),
    ("R05", "Exactitud semántica", "aviso", "semana 53 solo en años que la tienen",
     # el miércoles de la SE 53 debe caer en ese mismo año
     "SELECT count(*) FROM c WHERE semana = 53 AND year(inicio_semana + 3) <> anio"),
    ("R06", "Completitud", "error", "forma clínica conocida (CIE-10 A97.0 / A97.1 / A97.2)",
     "SELECT count(*) FROM c WHERE forma_clinica IS NULL"),
    ("R07", "Consistencia", "error", "la forma clínica coincide con el nombre de la enfermedad",
     """SELECT count(*) FROM c WHERE NOT (
          (forma_clinica = 'sin_alarma' AND _enfermedad = 'DENGUE SIN SIGNOS DE ALARMA') OR
          (forma_clinica = 'con_alarma' AND _enfermedad = 'DENGUE CON SIGNOS DE ALARMA') OR
          (forma_clinica = 'grave'      AND _enfermedad = 'DENGUE GRAVE'))"""),
    ("R08", "Completitud", "error", "tipo de diagnóstico confirmado o probable",
     "SELECT count(*) FROM c WHERE tipo_dx IS NULL"),
    ("R09", "Completitud", "aviso", "sexo informado (M/F)",
     "SELECT count(*) FROM c WHERE sexo IS NULL"),
    ("R10", "Completitud", "aviso", "edad informada y con unidad conocida (años, meses, días)",
     "SELECT count(*) FROM c WHERE coalesce(_edad, '') = '' OR _tipo_edad NOT IN ('A', 'M', 'D')"),
    ("R11", "Exactitud semántica", "aviso", "edad posible (0 a 110 años); si no, se deja sin edad",
     "SELECT count(*) FROM c WHERE edad_anios IS NULL AND coalesce(_edad, '') <> '' AND _tipo_edad IN ('A', 'M', 'D')"),
    ("R12", "Consistencia", "aviso", "un ubigeo tiene un solo nombre de distrito",
     "SELECT count(*) FROM (SELECT ubigeo FROM c GROUP BY ubigeo HAVING count(DISTINCT distrito) > 1)"),
    ("R13", "Unicidad", "aviso", "filas idénticas (pueden ser personas distintas con mismos datos: se informan, no se borran)",
     "SELECT (SELECT count(*) FROM c) - (SELECT count(*) FROM (SELECT DISTINCT * FROM c))"),
]


def evaluar() -> dict:
    con = duckdb.connect()
    con.execute(f"CREATE VIEW c AS SELECT * FROM '{PARQUET}'")
    total = con.execute("SELECT count(*) FROM c").fetchone()[0]
    reparar = json.loads((INTERIM / "reparar.json").read_text(encoding="utf-8"))

    resultados = [{
        "id": "R00", "dimension": "Completitud", "severidad": "error",
        "regla": "no se pierde ninguna fila entre el CSV oficial y la capa plata",
        "fallan": reparar["filas"] - total, "porcentaje": 0.0,
    }]
    for rid, dimension, severidad, regla, sql in REGLAS:
        fallan = con.execute(sql).fetchone()[0]
        resultados.append({
            "id": rid, "dimension": dimension, "severidad": severidad, "regla": regla,
            "fallan": int(fallan), "porcentaje": round(100 * fallan / total, 4),
        })

    perfil = con.execute("""
        SELECT min(anio), max(anio), count(DISTINCT ubigeo), count(DISTINCT ubigeo_dep),
               count(*) FILTER (WHERE tipo_dx = 'confirmado'), count(*) FILTER (WHERE forma_clinica = 'grave')
        FROM c""").fetchone()
    informe = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "fuente": "cdc_dengue",
        "filas": total,
        "perfil": {
            "anio_min": perfil[0], "anio_max": perfil[1], "distritos": perfil[2], "departamentos": perfil[3],
            "confirmados": perfil[4], "graves": perfil[5],
        },
        "reglas": resultados,
        "aprobado": all(r["fallan"] == 0 for r in resultados if r["severidad"] == "error"),
    }
    return informe


def escribir(informe: dict) -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    (PUBLIC / "calidad.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    filas = "\n".join(
        f"| {r['id']} | {r['dimension']} | {r['severidad']} | {r['regla']} | {r['fallan']:,} | {r['porcentaje']} % | "
        f"{'✅' if r['fallan'] == 0 else ('❌' if r['severidad'] == 'error' else '⚠️')} |"
        for r in informe["reglas"]
    )
    p = informe["perfil"]
    md = f"""# Calidad de datos

> Generado automáticamente por `python -m etl.calidad` · {informe['generado']} · fuente `{informe['fuente']}`
> Marco: ISO/IEC 25012. Las reglas «error» detienen el proceso; los «aviso» se documentan.

**Resultado: {'APROBADO ✅' if informe['aprobado'] else 'RECHAZADO ❌'}** · {informe['filas']:,} casos ·
{p['anio_min']}–{p['anio_max']} · {p['distritos']} distritos · {p['departamentos']} departamentos ·
{p['confirmados']:,} confirmados · {p['graves']:,} graves

| Regla | Dimensión | Severidad | Qué revisa | Fallan | % | |
|---|---|---|---|---|---|---|
{filas}
"""
    (RAIZ / "docs" / "CALIDAD.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    informe = evaluar()
    escribir(informe)
    for r in informe["reglas"]:
        print(f"{r['id']} {r['severidad']:5} {r['fallan']:>9,}  {r['regla']}")
    print("APROBADO" if informe["aprobado"] else "RECHAZADO")
    raise SystemExit(0 if informe["aprobado"] else 1)
