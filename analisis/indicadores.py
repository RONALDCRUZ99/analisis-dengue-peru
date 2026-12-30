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


# --- 2.6 · Suavizado bayesiano empírico (problema de números pequeños) -------------------------------
def suavizado_bayesiano(desde: int = 2018) -> list[list]:
    """Incidencia por distrito suavizada hacia la de su departamento (Marshall 1991, método de momentos).

    w = φ / (φ + m / población), suavizada = w × tasa + (1 − w) × m, donde m es la tasa del departamento y
    φ la varianza «real» entre distritos (varianza observada menos la que se espera solo por azar).
    Incluye distritos con 0 casos (si se omiten, el promedio sale inflado).
    """
    casos = {(f["ubigeo"], f["anio"]): f["casos"] for f in cargar("anual.json") if f["nivel"] == "distrito"}
    poblacion: dict[tuple[str, int], int] = {}
    ruta = ORO.parent / "poblacion.csv"
    for linea in ruta.read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, _, anio, pob = linea.split(",")
        if nivel == "distrito" and int(anio) >= desde and int(pob) > 0:
            poblacion[(ubigeo, int(anio))] = int(pob)
    grupos: dict[tuple[str, int], list[tuple[str, int, int]]] = {}
    for (ubigeo, anio), pob in poblacion.items():
        if anio <= 2025:
            grupos.setdefault((ubigeo[:2], anio), []).append((ubigeo, casos.get((ubigeo, anio), 0), pob))
    filas = []
    for (_dep, anio), distritos in sorted(grupos.items()):
        total_c = sum(c for _, c, _ in distritos)
        total_p = sum(p for _, _, p in distritos)
        m = total_c / total_p
        s2 = sum(p * (c / p - m) ** 2 for _, c, p in distritos) / total_p
        phi = max(s2 - m / (total_p / len(distritos)), 0.0)
        for ubigeo, c, p in distritos:
            w = phi / (phi + m / p) if phi > 0 else 0.0
            tasa = c / p
            filas.append([ubigeo, anio, c, p, round(tasa * 1e5, 1), round((w * tasa + (1 - w) * m) * 1e5, 1), round(w, 3)])
    return filas


def construir() -> None:
    ultimo = max(f["anio"] for f in cargar("semanal_departamento.json"))
    canal = canal_endemico(ultimo) + canal_endemico(ultimo + 1)  # el último año (evaluación) y el siguiente
    guardar("canal_endemico.json",
            ["ubigeo_dep", "anio", "semana", "q1", "mediana", "q3", "casos", "zona", "anios_base"], canal)
    est = estacionalidad()
    guardar("estacionalidad.json", ["ubigeo_dep", "anios", "se_inicio", "se_mitad", "se_fin", "se_pico"], est)
    rc = rezago_clima()
    guardar("rezago_clima.json", ["ubigeo_prov", "variable", "mejor_rezago", "r", "semanas", "curva_r_0a12", "casos"], rc)
    eb = suavizado_bayesiano()
    guardar("incidencia_suavizada.json",
            ["ubigeo", "anio", "casos", "poblacion", "incidencia", "incidencia_suavizada", "peso_propio"], eb)
    rn = rezago_nino()
    guardar("rezago_nino.json", ["ubigeo_dep", "mejor_rezago", "r", "semanas", "curva_r_0a26"], rn)
    print(f"canal endémico: {len(canal):,} filas (años {ultimo} y {ultimo + 1}) · estacionalidad: {len(est)} territorios"
          f" · rezago clima: {len(rc)} · rezago Niño: {len(rn)}")




# --- 2.4 y 2.5 · Clima, mar y rezago ---------------------------------------------------------------
REZAGOS = range(0, 13)  # semanas


def _anomalias(serie: dict[tuple[int, int], float]) -> dict[tuple[int, int], float]:
    """Resta a cada valor el promedio de su semana del año (quita la estacionalidad)."""
    por_semana: dict[int, list[float]] = {}
    for (_, se), v in serie.items():
        por_semana.setdefault(se, []).append(v)
    promedio = {se: sum(v) / len(v) for se, v in por_semana.items()}
    return {k: v - promedio[k[1]] for k, v in serie.items()}


def _correlacion(x: list[float], y: list[float]) -> float | None:
    n = len(x)
    if n < 30:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    return sxy / (sxx * syy) ** 0.5 if sxx and syy else None


def _semanas_ordenadas(serie: dict[tuple[int, int], float]) -> list[tuple[int, int]]:
    return sorted(serie)


def correlacion_con_rezago(x: dict, y: dict, rezagos=REZAGOS) -> list[tuple[int, float | None, int]]:
    """corr(x en t − k, y en t) para cada rezago k, con las semanas en orden cronológico."""
    claves = _semanas_ordenadas(y)
    indice = {k: i for i, k in enumerate(sorted(set(x) | set(y)))}
    orden = sorted(indice, key=indice.get)
    resultado = []
    for k in rezagos:
        pares = []
        for clave in claves:
            i = indice[clave] - k
            if i >= 0 and orden[i] in x:
                pares.append((x[orden[i]], y[clave]))
        r = _correlacion([a for a, _ in pares], [b for _, b in pares])
        resultado.append((k, None if r is None else round(r, 3), len(pares)))
    return resultado


def rezago_clima(minimo_casos: int = 500) -> list[list]:
    """Por provincia (2018–2025): rezago con mayor correlación entre anomalías de clima y de log(casos+1)."""
    casos: dict[str, dict[tuple[int, int], float]] = {}
    for f in cargar("semanal_provincia.json"):
        casos.setdefault(f["ubigeo_prov"], {})[(f["anio"], f["semana"])] = f["casos"]
    clima: dict[str, dict[str, dict[tuple[int, int], float]]] = {}
    for f in cargar("clima_semanal_provincia.json"):
        if f["dias_con_dato"] == 7 and f["anio"] <= 2025:
            for var in ("lluvia_mm", "temp_media", "humedad"):
                clima.setdefault(f["ubigeo_prov"], {}).setdefault(var, {})[(f["anio"], f["semana"])] = f[var]

    filas = []
    for prov, serie in casos.items():
        if sum(serie.values()) < minimo_casos or prov not in clima:
            continue
        semanas = [k for k in clima[prov]["lluvia_mm"] if 2018 <= k[0] <= 2025]
        y = _anomalias({k: log(serie.get(k, 0) + 1) for k in semanas})  # semanas sin casos = 0
        for var, valores in clima[prov].items():
            x = _anomalias({k: valores[k] for k in semanas if k in valores})
            curva = correlacion_con_rezago(x, y)
            validos = [c for c in curva if c[1] is not None]
            mejor = max(validos, key=lambda c: c[1])
            filas.append([prov, var, mejor[0], mejor[1], mejor[2], [c[1] for c in curva], sum(serie.values())])
    return filas


def rezago_nino(departamentos=("24", "20", "14", "13"), rezagos=range(0, 27)) -> list[list]:
    """Costa norte (2000–2025): anomalía Niño 1+2 (ya es anomalía) vs anomalía de log(casos+1) del departamento."""
    nino = {(f["anio"], f["semana"]): f["nino12_anomalia"] for f in cargar("nino12_semanal.json")}
    series = series_semanales()
    filas = []
    for dep in departamentos:
        y = _anomalias({(a, se + 1): log(v + 1) for a, s in series[dep].items() for se, v in enumerate(s[:52])})
        curva = correlacion_con_rezago(nino, y, rezagos)
        validos = [c for c in curva if c[1] is not None]
        mejor = max(validos, key=lambda c: c[1])
        filas.append([dep, mejor[0], mejor[1], mejor[2], [c[1] for c in curva]])
    return filas


if __name__ == "__main__":
    construir()
