"""Paso 1.5 · Geografía: límites del IGN (COD-AB, HDX) y cruce con los casos por ubigeo.

Qué hace:
1. Lee los tres niveles (departamento, provincia, distrito) y los puntos centrales del archivo de HDX.
2. Arma la tabla `territorio`: ubigeo INEI, nombre, nivel, ubigeo del padre, área y punto central.
   (El código del IGN es `PE` + ubigeo: `PE200104` → `200104`, Castilla, Piura.)
3. Cruza los ubigeo de los casos con los del mapa y reporta:
   - distritos con casos que NO tienen polígono (creados después de 2015, fecha de los límites);
   - nombres que no coinciden entre el CDC y el IGN (sin tildes ni mayúsculas).

Salida pública (sin datos personales): data/public/territorio.csv, data/public/cruce_geografico.json
y docs/GEOGRAFIA.md. La geometría simplificada para la web se prepara en el plan 3.

Uso: python -m etl.geografia
"""
from __future__ import annotations

import json
import zipfile
from datetime import UTC, datetime

import duckdb

from etl.config import FUENTES, INTERIM, PUBLIC, RAIZ, RAW

NIVELES = {1: "departamento", 2: "provincia", 3: "distrito"}

# El IGN dibuja Mazamari y Pangoa (Satipo, Junín) como un solo polígono «Mazamari - Pangoa» con el
# código 120699: su límite está en controversia. Los casos de ambos distritos se pintan en ese polígono.
EQUIVALENCIAS = {"120604": "120699", "120606": "120699"}


def _ubigeo(srcid: str | None) -> str | None:
    return srcid[2:] if srcid and srcid.startswith("PE") else None


def leer_territorio() -> list[dict]:
    z = zipfile.ZipFile(RAW / FUENTES["ign_limites"]["archivo"])
    puntos = {}
    for f in json.loads(z.read("per_adminpoints.geojson"))["features"]:
        lon, lat = f["geometry"]["coordinates"][:2]
        puntos[f["properties"]["pcode"]] = (round(lon, 5), round(lat, 5))

    filas = []
    for nivel, nombre_nivel in NIVELES.items():
        for f in json.loads(z.read(f"per_admin{nivel}.geojson"))["features"]:
            p = f["properties"]
            lon, lat = puntos.get(p[f"adm{nivel}_pcode"], (None, None))
            filas.append({
                "ubigeo": _ubigeo(p[f"adm{nivel}_srcid"]),
                "nivel": nombre_nivel,
                "nombre": p[f"adm{nivel}_name"],
                "ubigeo_padre": _ubigeo(p.get(f"adm{nivel - 1}_srcid")) if nivel > 1 else None,
                "area_km2": round(p["area_sqkm"], 2),
                "lon": lon,
                "lat": lat,
            })
    return filas


def cruzar(filas: list[dict]) -> dict:
    con = duckdb.connect()
    con.execute("CREATE TABLE territorio (ubigeo VARCHAR, nivel VARCHAR, nombre VARCHAR, ubigeo_padre VARCHAR, "
                "area_km2 DOUBLE, lon DOUBLE, lat DOUBLE)")
    con.executemany("INSERT INTO territorio VALUES (?, ?, ?, ?, ?, ?, ?)", [list(f.values()) for f in filas])
    con.execute("CREATE TABLE equivalencia (ubigeo VARCHAR, ubigeo_mapa VARCHAR)")
    con.executemany("INSERT INTO equivalencia VALUES (?, ?)", list(EQUIVALENCIAS.items()))
    con.execute(f"""CREATE VIEW c AS SELECT p.*, coalesce(e.ubigeo_mapa, p.ubigeo) AS ubigeo_mapa
                    FROM '{(INTERIM / 'casos.parquet').as_posix()}' p LEFT JOIN equivalencia e USING (ubigeo)""")

    salida = PUBLIC / "territorio.csv"
    con.execute(f"COPY (SELECT * FROM territorio ORDER BY ubigeo) TO '{salida.as_posix()}' (HEADER)")

    conteo = dict(con.execute("SELECT nivel, count(*) FROM territorio GROUP BY nivel").fetchall())
    sin_poligono = con.execute("""
        SELECT c.ubigeo, any_value(c.departamento) dep, any_value(c.provincia) prov, any_value(c.distrito) dist,
               count(*) casos, min(c.anio) desde, max(c.anio) hasta,
               (SELECT nombre FROM territorio t WHERE t.ubigeo = c.ubigeo_prov) AS provincia_en_mapa
        FROM c LEFT JOIN territorio t ON t.ubigeo = c.ubigeo_mapa AND t.nivel = 'distrito'
        WHERE t.ubigeo IS NULL
        GROUP BY c.ubigeo, c.ubigeo_prov ORDER BY casos DESC""").fetchall()
    nombres_distintos = con.execute("""
        SELECT DISTINCT c.ubigeo, c.distrito AS cdc, t.nombre AS ign
        FROM c JOIN territorio t ON t.ubigeo = c.ubigeo AND t.nivel = 'distrito'
        WHERE regexp_replace(upper(strip_accents(t.nombre)), '[^A-Z0-9]', '', 'g')
           <> regexp_replace(upper(strip_accents(c.distrito)), '[^A-Z0-9]', '', 'g')
        ORDER BY c.ubigeo""").fetchall()
    totales = con.execute("""
        SELECT count(DISTINCT c.ubigeo), count(*),
               count(*) FILTER (WHERE t.ubigeo IS NOT NULL)
        FROM c LEFT JOIN territorio t ON t.ubigeo = c.ubigeo_mapa AND t.nivel = 'distrito'""").fetchone()

    return {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "mapa": {"departamentos": conteo.get("departamento"), "provincias": conteo.get("provincia"),
                 "distritos": conteo.get("distrito")},
        "distritos_con_casos": totales[0],
        "casos": totales[1],
        "casos_con_poligono": totales[2],
        "porcentaje_casos_con_poligono": round(100 * totales[2] / totales[1], 3),
        "sin_poligono": [
            {"ubigeo": u, "departamento": d, "provincia": p, "distrito": di, "casos": n, "desde": a, "hasta": b,
             "provincia_en_mapa": pm}
            for u, d, p, di, n, a, b, pm in sin_poligono
        ],
        "equivalencias": EQUIVALENCIAS,
        "nombres_distintos": [{"ubigeo": u, "cdc": a, "ign": b} for u, a, b in nombres_distintos],
    }


def escribir(informe: dict) -> None:
    (PUBLIC / "cruce_geografico.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sin = "\n".join(
        f"| {x['ubigeo']} | {x['departamento']} | {x['provincia']} | {x['distrito']} | {x['casos']:,} | "
        f"{x['desde']}–{x['hasta']} | {x['provincia_en_mapa'] or '—'} |"
        for x in informe["sin_poligono"]
    ) or "| — | | | | | | |"
    nom = "\n".join(f"| {x['ubigeo']} | {x['cdc']} | {x['ign']} |" for x in informe["nombres_distintos"]) or "| — | | |"
    m = informe["mapa"]
    md = f"""# Cruce geográfico

> Generado por `python -m etl.geografia` · {informe['generado']}
> Mapa: COD-AB Perú (OCHA/HDX, fuente IGN, límites de 2015) · CC BY-IGO. Se une **siempre por ubigeo**.

- Mapa: {m['departamentos']} departamentos · {m['provincias']} provincias · {m['distritos']:,} distritos.
- Casos con polígono de distrito: **{informe['casos_con_poligono']:,} de {informe['casos']:,}
  ({informe['porcentaje_casos_con_poligono']} %)**, en {informe['distritos_con_casos']} distritos con casos.

## Distritos con casos sin polígono

Distritos creados después de 2015 (fecha de los límites). Se muestran en el mapa dentro de su
provincia y aparecen con su nombre en el cuadro de distritos. Equivalencias aplicadas: Mazamari
(120604) y Pangoa (120606) → polígono «Mazamari - Pangoa» (120699, límite en controversia).

| Ubigeo | Departamento | Provincia | Distrito (CDC) | Casos | Años | Provincia en el mapa |
|---|---|---|---|---|---|---|
{sin}

## Nombres distintos entre CDC e IGN (mismo ubigeo)

Comparados sin tildes, mayúsculas ni signos. El tablero usa el nombre del IGN.
En el CSV del CDC la «ñ» ya viene dañada (bytes `EF BF BD`, el carácter de reemplazo «�»): se perdió
en la fuente, no en este proceso. Por eso los nombres siempre se toman del IGN.

| Ubigeo | CDC | IGN |
|---|---|---|
{nom}
"""
    (RAIZ / "docs" / "GEOGRAFIA.md").write_text(md, encoding="utf-8")


if __name__ == "__main__":
    informe = cruzar(leer_territorio())
    escribir(informe)
    print(f"mapa: {informe['mapa']}")
    print(f"casos con polígono: {informe['casos_con_poligono']:,} / {informe['casos']:,} "
          f"({informe['porcentaje_casos_con_poligono']} %)")
    print(f"distritos con casos sin polígono: {len(informe['sin_poligono'])}")
    for x in informe["sin_poligono"]:
        print(f"  {x['ubigeo']} {x['departamento']}/{x['provincia']}/{x['distrito']}: {x['casos']:,} casos "
              f"({x['desde']}–{x['hasta']}) · provincia en mapa: {x['provincia_en_mapa']}")
    print(f"nombres distintos: {len(informe['nombres_distintos'])}")
    for x in informe["nombres_distintos"][:15]:
        print(f"  {x['ubigeo']}: CDC «{x['cdc']}» · IGN «{x['ign']}»")
