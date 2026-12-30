"""Plan 2 · Indicadores que el tablero usa (se recalculan en cada carga semanal).

Lee solo la capa oro (data/public/oro): cualquiera puede reproducirlo sin microdatos.

- estacionalidad(): semana típica de inicio (10 % de los casos del año), mitad (50 %), fin (90 %) y pico,
  por departamento.
- canal_endemico(): canal endémico de la OPS (método de cuartiles) por departamento y semana.
  Lo «normal» de una semana se calcula con los 7 años previos, sin los años epidémicos.
  Zonas: éxito (< Q1), seguridad (Q1–mediana), alerta (mediana–Q3), epidemia (> Q3).
- años epidémicos: regla de Tukey en escala logarítmica sobre los años previos no epidémicos; en cada
  departamento se excluyen además los años epidémicos nacionales (D-015).

Uso: python -m analisis.indicadores
"""
from __future__ import annotations

import json
from math import log
from pathlib import Path
from statistics import median, quantiles

ORO = Path(__file__).resolve().parent.parent / "data" / "public" / "oro"
VENTANA = 7  # años previos para el canal endémico (recomendación OPS: 5 a 7)


def cargar(nombre: str) -> list[dict]:
    d = json.loads((ORO / nombre).read_text(encoding="utf-8"))
    return [dict(zip(d["columnas"], f, strict=True)) for f in d["filas"]]


def guardar(nombre: str, columnas: list[str], filas: list[list]) -> None:
    (ORO / nombre).write_text(json.dumps({"columnas": columnas, "filas": filas}, ensure_ascii=False,
                                         separators=(",", ":")), encoding="utf-8")


def series_semanales() -> dict[str, dict[int, list[int]]]:
    """{ubigeo_dep: {año: [casos SE1..SE53]}} ('00' = Perú)."""
    series: dict[str, dict[int, list[int]]] = {}
    for f in cargar("semanal_departamento.json"):
        anio = series.setdefault(f["ubigeo_dep"], {}).setdefault(f["anio"], [0] * 53)
        anio[f["semana"] - 1] = f["casos"]
    return series


def cuartiles(valores: list[float]) -> tuple[float, float, float]:
    q1, q2, q3 = quantiles(valores, n=4, method="inclusive")
    return q1, q2, q3


def anios_epidemicos(por_anio: dict[int, list[int]]) -> dict[int, bool]:
    """Para cada año, si fue atípico frente a sus años previos no epidémicos.

    Regla de Tukey en escala logarítmica (los casos cambian de forma multiplicativa): epidémico si
    log(casos+1) > Q3 + 1,5 × RIC de los años previos. Se va año por año y los epidémicos detectados salen
    de la base: si no, una epidemia (2023) vuelve «normal» la siguiente (2024). Ver D-015.
    """
    totales = {a: sum(s) for a, s in por_anio.items()}
    resultado: dict[int, bool] = {}
    for a in sorted(totales):
        previos = [log(totales[p] + 1) for p in range(a - VENTANA, a) if p in totales and not resultado.get(p)]
        if len(previos) < 4:
            resultado[a] = False
            continue
        q1, _, q3 = cuartiles(previos)
        resultado[a] = log(totales[a] + 1) > q3 + 1.5 * (q3 - q1)
    return resultado


def canal_endemico(objetivo: int) -> list[list]:
    """Filas [ubigeo_dep, año objetivo, semana, q1, mediana, q3, casos_observados, zona, años usados].

    Años excluidos de la base: los epidémicos del departamento y los epidémicos nacionales (en series muy
    variables, como Piura, la regla departamental sola no los detecta). Base: 7 años previos; si quedan
    menos de 5, se amplía hasta 10 años atrás.
    """
    series = series_semanales()
    nacionales = {a for a, e in anios_epidemicos(series["00"]).items() if e}
    filas = []
    for dep, por_anio in series.items():
        excluidos = nacionales | {a for a, e in anios_epidemicos(por_anio).items() if e}
        base: list[int] = []
        for atras in range(1, 11):
            a = objetivo - atras
            if a in por_anio and a not in excluidos:
                base.append(a)
            if atras >= VENTANA and len(base) >= 5:
                break
        if len(base) < 4:
            continue
        observado = por_anio.get(objetivo)
        for se in range(52):
            q1, q2, q3 = cuartiles([por_anio[a][se] for a in base])
            obs = observado[se] if observado else None
            zona = None
            if obs is not None:
                zona = "epidemia" if obs > q3 else "alerta" if obs > q2 else "seguridad" if obs > q1 else "exito"
            filas.append([dep, objetivo, se + 1, round(q1, 1), round(q2, 1), round(q3, 1), obs, zona,
                          ",".join(map(str, sorted(base)))])
    return filas


def estacionalidad(desde: int = 2010, hasta: int = 2025, minimo: int = 50) -> list[list]:
    """Mediana entre años de la semana en que se alcanza el 10 %, 50 % y 90 % de los casos, y del pico."""
    filas = []
    for dep, por_anio in series_semanales().items():
        marcas: dict[str, list[int]] = {"inicio": [], "mitad": [], "fin": [], "pico": []}
        for a in range(desde, hasta + 1):
            s = por_anio.get(a)
            if not s or sum(s) < minimo:
                continue
            total, acumulado = sum(s), 0
            hitos = {}
            for se, n in enumerate(s, 1):
                acumulado += n
                for nombre, umbral in (("inicio", 0.1), ("mitad", 0.5), ("fin", 0.9)):
                    if nombre not in hitos and acumulado >= umbral * total:
                        hitos[nombre] = se
            for nombre, se in hitos.items():
                marcas[nombre].append(se)
            marcas["pico"].append(max(range(53), key=lambda i, s=s: s[i]) + 1)
        if len(marcas["pico"]) >= 3:
            filas.append([dep, len(marcas["pico"]), *(round(median(marcas[k])) for k in ("inicio", "mitad", "fin", "pico"))])
    return filas


def construir() -> None:
    ultimo = max(f["anio"] for f in cargar("semanal_departamento.json"))
    canal = canal_endemico(ultimo) + canal_endemico(ultimo + 1)  # el último año (evaluación) y el siguiente
    guardar("canal_endemico.json",
            ["ubigeo_dep", "anio", "semana", "q1", "mediana", "q3", "casos", "zona", "anios_base"], canal)
    est = estacionalidad()
    guardar("estacionalidad.json", ["ubigeo_dep", "anios", "se_inicio", "se_mitad", "se_fin", "se_pico"], est)
    print(f"canal endémico: {len(canal):,} filas (años {ultimo} y {ultimo + 1}) · estacionalidad: {len(est)} territorios")


if __name__ == "__main__":
    construir()
