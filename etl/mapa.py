"""Mapas del tablero: límites del IGN simplificados a TopoJSON con mapshaper (plan 3, paso 3.4).

TopoJSON guarda cada frontera compartida una sola vez, así la simplificación no deja huecos ni
superposiciones entre regiones. Salida (en git, cambia solo si cambian los límites):
- data/public/mapa/departamentos.json     25 departamentos (~60 KB)
- data/public/mapa/provincias/<dep>.json  provincias de cada departamento (~20 KB c/u)

Requiere Node (usa `web/node_modules/.bin/mapshaper`) y `data/raw/ign_limites.geojson.zip` (paso 1.4).
Uso: python -m etl.mapa
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import zipfile

from etl.config import PUBLIC, RAIZ, RAW

SALIDA = PUBLIC / "mapa"


def mapshaper(*args: str) -> None:
    ejecutable = shutil.which("mapshaper", path=str(RAIZ / "web" / "node_modules" / ".bin"))
    if not ejecutable:
        raise SystemExit("Falta mapshaper: ejecute `npm install` en web/")
    subprocess.run([ejecutable, *args], check=True)  # noqa: S603 - argumentos fijos, sin entrada externa


def main() -> int:
    (SALIDA / "provincias").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(RAW / "ign_limites.geojson.zip") as z:
        for nombre in ("per_admin1.geojson", "per_admin2.geojson"):
            z.extract(nombre, tmp)
        mapshaper("-i", f"{tmp}/per_admin1.geojson", "-simplify", "3%", "keep-shapes",
                  "-each", "ubigeo=adm1_srcid.slice(2), nombre=adm1_name", "-filter-fields", "ubigeo,nombre",
                  "-rename-layers", "departamentos",
                  "-o", "format=topojson", "quantization=100000", str(SALIDA / "departamentos.json"))
        mapshaper("-i", f"{tmp}/per_admin2.geojson", "-simplify", "8%", "keep-shapes",
                  "-each", "ubigeo=adm2_srcid.slice(2), nombre=adm2_name, dep=adm1_srcid.slice(2)",
                  "-filter-fields", "ubigeo,nombre,dep", "-split", "dep",
                  "-o", "format=topojson", "singles", "quantization=100000", str(SALIDA / "provincias") + "/")
    n = len(list((SALIDA / "provincias").glob("*.json")))
    print(f"✓ {SALIDA.relative_to(RAIZ)}: departamentos.json + {n} archivos de provincias")
    return 0


if __name__ == "__main__":
    sys.exit(main())
