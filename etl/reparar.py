"""Paso 1.3a · Reparar el CSV crudo antes de cargarlo.

Problema encontrado (2026-12-29): 87 de 1 065 274 filas traen comas o comillas mal cerradas dentro de
`localidad` (texto libre, a veces una dirección: «PSJE. VICTORIA N"51»), y el lector estricto se rompe.

Solución: cada caso ocupa exactamente una línea y `localidad` es la única columna de texto libre.
Entonces se leen los campos bien definidos desde los dos extremos de la línea:
- por la derecha, los 11 últimos (enfermedad … sexo), que nunca tienen comas;
- por la izquierda, los 3 primeros (departamento, provincia, distrito);
- lo que queda en medio es `localidad`, que se descarta (minimización de datos).

Se guarda un CSV intermedio de 14 columnas (sin `localidad`) y un resumen de cuántas filas se repararon.
"""
from __future__ import annotations

import csv
import io
import json

from etl.config import FUENTES, INTERIM, RAW

DERECHA = ["enfermedad", "ano", "semana", "diagnostic", "tipo_dx", "diresa", "ubigeo", "localcod", "edad", "tipo_edad", "sexo"]
IZQUIERDA = ["departamento", "provincia", "distrito"]
ESPERADAS = IZQUIERDA + ["localidad"] + DERECHA


def _campos(texto: str) -> list[str]:
    return next(csv.reader(io.StringIO(texto)))


def partir(linea: str) -> tuple[list[str], bool]:
    """Devuelve (fila sin localidad, si el lector CSV normal la habría leído distinto)."""
    cabeza, *cola = linea.rsplit(",", len(DERECHA))
    derecha = [_campos(c)[0] if c else "" for c in cola]
    izquierda = _campos(cabeza)[:3]
    normal = _campos(linea)
    distinta = len(normal) != len(ESPERADAS) or normal[:3] != izquierda or normal[4:] != derecha
    return izquierda + derecha, distinta


def reparar() -> dict:
    origen = RAW / FUENTES["cdc_dengue"]["archivo"]
    destino = INTERIM / "casos_sin_localidad.csv"
    INTERIM.mkdir(parents=True, exist_ok=True)
    filas = reparadas = 0
    with open(origen, encoding="utf-8", newline="") as f, open(destino, "w", encoding="utf-8", newline="") as g:
        encabezado = _campos(f.readline().rstrip("\r\n"))
        if encabezado != ESPERADAS:
            raise SystemExit(f"Cambió la estructura del CSV oficial: {encabezado}")
        w = csv.writer(g)
        w.writerow(IZQUIERDA + DERECHA)
        for linea in f:
            fila, fue_reparada = partir(linea.rstrip("\r\n"))
            w.writerow(fila)
            filas += 1
            reparadas += fue_reparada
    resumen = {"filas": filas, "reparadas": reparadas}
    (INTERIM / "reparar.json").write_text(json.dumps(resumen) + "\n", encoding="utf-8")
    print(f"reparar: {filas:,} filas · {reparadas} donde el lector normal se habría equivocado")
    return resumen


if __name__ == "__main__":
    reparar()
