"""Año en curso desde la sala situacional DIARIA del CDC (D-018).

La sala diaria (app Shiny, lunes a viernes, corte 08:00) ofrece tablas en Excel. Cada descarga se guarda en
`data/raw/sala_diaria/<AAAA-MM-DD>/` (fecha de corte), a mano o con `etl.descarga_sala_diaria`.

Tablas que se leen (se reconocen por su cabecera, no por el nombre del archivo):
- indicadores: por DIRESA/GERESA/DIRIS → confirmados, probables, incidencia, fallecidos, letalidad;
- casos por semana: departamento × semana epidemiológica;
- defunciones y hospitalizados por semana (si están): misma forma, se distinguen por el nombre del archivo;
- edad y sexo: curso de vida y sexo, nacional.

Validación (si algo no cuadra NO se publica y se conserva lo último bueno):
- en cada tabla, la fila TOTAL = suma de las filas; en la semanal, cada fila suma su total;
- casos = confirmados + probables; fallecidos = relacionados + en investigación;
- total de indicadores = total semanal = total por edad = total por sexo;
- por departamento (Lima = 4 DIRIS + Lima Región): casos de indicadores = total semanal.

Uso:
  python -m etl.sala_diaria                    # procesa el corte más reciente en data/raw/sala_diaria
  python -m etl.sala_diaria --corte 2026-12-29 # un corte concreto
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import openpyxl

from etl.config import PUBLIC, RAW

ENTRADA = RAW / "sala_diaria"
ORO = PUBLIC / "oro"
SALIDA = ORO / "sala_diaria.json"
SEMANAL = ORO / "sala_diaria_semanal.json"
HISTORIAL = ORO / "sala_diaria_historial.json"
DISTRITAL = ORO / "sala_diaria_distrito.json"
URL = "https://app7.dge.gob.pe/maps2/shiny_sala_diaria_web/?enf=dengue"
SEMANAS_PRELIMINARES = 2  # las últimas semanas siguen creciendo por notificación tardía

# Unidades del CDC que no son departamentos: Lima Metropolitana va en 4 DIRIS y Lima provincias aparte.
# Nombres que el CDC escribe distinto que el IGN (se agregan al encontrarlos; la validación avisa).
ALIAS = {"NAZCA": "NASCA"}
LIMA = {"DIRIS LIMA NORTE", "DIRIS LIMA SUR", "DIRIS LIMA CENTRO", "DIRIS LIMA ESTE", "LIMA REGION"}


class ErrorValidacion(Exception):
    pass


def _normal(texto: str) -> str:
    texto = re.sub(r"\*+", "", str(texto))
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper().strip()


def _codigos() -> dict[str, str]:
    codigos = {}
    for linea in (PUBLIC / "territorio.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, nombre = linea.split(",")[:3]
        if nivel == "departamento":
            codigos[_normal(nombre)] = ubigeo
    for unidad in LIMA:
        codigos[unidad] = codigos["LIMA"]
    return codigos


def _distritos_ign() -> tuple[dict, dict]:
    """(departamento, provincia, distrito) normalizados → ubigeo de distrito; y (dep, prov) → ubigeo de provincia."""
    nombre, padre, nivel = {}, {}, {}
    for linea in (PUBLIC / "territorio.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, niv, nom, pad = linea.split(",")[:4]
        nombre[ubigeo], padre[ubigeo], nivel[ubigeo] = _normal(nom), pad, niv
    dist, prov = {}, {}
    for ub, niv in nivel.items():
        if niv == "distrito":
            p = padre[ub]
            dist[(nombre[padre[p]], nombre[p], nombre[ub])] = ub
        elif niv == "provincia":
            prov[(nombre[padre[ub]], nombre[ub])] = ub
    return dist, prov


def _poblacion(anio: int) -> dict[str, int]:
    pob = {}
    for linea in (PUBLIC / "poblacion.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, _, a, p = linea.split(",")
        if int(a) == anio and nivel in ("pais", "departamento"):
            pob["00" if nivel == "pais" else ubigeo[:2]] = int(p)
    return pob


def inicio_semana(anio: int, semana: int) -> date:
    """Domingo de inicio de la SE (la SE 1 tiene al menos 4 días de enero), igual que `inicio_se1`."""
    enero = date(anio, 1, 1)
    inicio = enero - timedelta(days=(enero.weekday() + 1) % 7)
    if 7 - (enero - inicio).days < 4:
        inicio += timedelta(days=7)
    return inicio + timedelta(weeks=semana - 1)


def _filas(ruta: Path) -> list[tuple]:
    hoja = openpyxl.load_workbook(ruta, read_only=True, data_only=True).worksheets[0]
    return [f for f in hoja.iter_rows(values_only=True) if any(c is not None for c in f)]


def _tipo(ruta: Path, cabecera: tuple) -> str | None:
    nombre = _normal(ruta.stem)
    cab = [_normal(c) for c in cabecera if c is not None]
    if "DIRIS/GERESA/DIRESA" in cab:
        return "indicadores"
    if cab[:1] == ["DIMENSION"]:
        return "edad_sexo"
    if cab[:1] == ["DEPARTAMENTO"] and cab[-1] == "TOTAL" and all(c.isdigit() for c in cab[1:-1]):
        if "DEFUNC" in nombre:
            return "defunciones_semana"
        if "HOSPITAL" in nombre:
            return "hospitalizados_semana"
        return "casos_semana"
    if "DISTRITO" in cab:
        return "distritos"
    return None


def _exigir(condicion: bool, mensaje: str, errores: list[str]) -> None:
    if not condicion:
        errores.append(mensaje)


def _leer_semanal(filas: list[tuple], codigos: dict, etiqueta: str, errores: list[str]) -> dict[str, dict[int, int]]:
    """Devuelve {ubigeo_dep: {semana: valor}} con '00' = fila Total.

    La tabla de casos trae todas las semanas; la de defunciones, solo las semanas con alguna muerte."""
    semanas = [int(c) for c in filas[0][1:-1]]
    if etiqueta == "casos_semana":
        _exigir(semanas == list(range(1, len(semanas) + 1)), f"{etiqueta}: semanas no consecutivas", errores)
    serie: dict[str, dict[int, int]] = {}
    for fila in filas[1:]:
        nombre, valores, total = fila[0], [int(v or 0) for v in fila[1:-1]], int(fila[-1] or 0)
        _exigir(sum(valores) == total, f"{etiqueta}: {nombre} no suma su total", errores)
        clave = "00" if _normal(nombre) == "TOTAL" else codigos.get(_normal(nombre))
        _exigir(clave is not None, f"{etiqueta}: departamento sin código: {nombre}", errores)
        if clave:
            serie[clave] = dict(zip(semanas, valores, strict=True))
    for se in semanas:
        suma = sum(v[se] for k, v in serie.items() if k != "00")
        _exigir(suma == serie.get("00", {}).get(se), f"{etiqueta}: SE {se}, el Total no es la suma de departamentos", errores)
    return serie


def leer(carpeta: Path) -> dict:
    codigos = _codigos()
    tablas, errores, avisos = {}, [], []
    for ruta in sorted(carpeta.glob("*.xlsx")):
        filas = _filas(ruta)
        tipo = _tipo(ruta, filas[0]) if filas else None
        if tipo is None:
            avisos.append(f"tabla no reconocida: {ruta.name}")
        else:
            tablas[tipo] = filas
    for requerida in ("indicadores", "casos_semana"):
        _exigir(requerida in tablas, f"falta la tabla {requerida}", errores)
    if errores:
        raise ErrorValidacion("; ".join(errores))

    # Indicadores por unidad del CDC → por departamento (Lima suma 4 DIRIS + Lima Región).
    cab = [_normal(c) for c in tablas["indicadores"][0]]
    col = {n: cab.index(n) for n in ("DIRIS/GERESA/DIRESA", "CONFIRMADOS", "PROBABLES", "TOTAL DE CASOS",
                                     "EN INVESTIGACION", "RELACIONADOS A DENGUE", "TOTAL DE FALLECIDOS")}
    unidades, total = [], None
    for fila in tablas["indicadores"][1:]:
        nombre = fila[col["DIRIS/GERESA/DIRESA"]]
        u = {"unidad": re.sub(r"\*+", "", str(nombre)).strip(), "marca_cdc": "*" in str(nombre),
             "confirmados": int(fila[col["CONFIRMADOS"]]), "probables": int(fila[col["PROBABLES"]]),
             "casos": int(fila[col["TOTAL DE CASOS"]]),
             "defunciones_relacionadas": int(fila[col["RELACIONADOS A DENGUE"]]),
             "defunciones_en_investigacion": int(fila[col["EN INVESTIGACION"]]),
             "defunciones": int(fila[col["TOTAL DE FALLECIDOS"]])}
        _exigir(u["confirmados"] + u["probables"] == u["casos"], f"{u['unidad']}: confirmados + probables ≠ casos", errores)
        _exigir(u["defunciones_relacionadas"] + u["defunciones_en_investigacion"] == u["defunciones"],
                f"{u['unidad']}: relacionadas + en investigación ≠ fallecidos", errores)
        if _normal(nombre) == "TOTAL":
            total = u
        else:
            u["ubigeo_dep"] = codigos.get(_normal(nombre))
            _exigir(u["ubigeo_dep"] is not None, f"unidad sin código: {nombre}", errores)
            unidades.append(u)
    _exigir(total is not None, "indicadores: falta la fila TOTAL", errores)
    campos = ("confirmados", "probables", "casos", "defunciones_relacionadas", "defunciones_en_investigacion", "defunciones")
    if total:
        for c in campos:
            _exigir(sum(u[c] for u in unidades) == total[c], f"indicadores: la suma de {c} ≠ fila TOTAL", errores)

    deps: dict[str, dict] = defaultdict(lambda: dict.fromkeys(campos, 0))
    for u in unidades:
        if u["ubigeo_dep"]:
            for c in campos:
                deps[u["ubigeo_dep"]][c] += u[c]

    # Series semanales.
    series = {t: _leer_semanal(tablas[t], codigos, t, errores)
              for t in ("casos_semana", "defunciones_semana", "hospitalizados_semana") if t in tablas}
    casos_sem = series["casos_semana"]
    if total:
        _exigir(sum(casos_sem.get("00", {}).values()) == total["casos"], "total semanal ≠ total de indicadores", errores)
    for ub, d in deps.items():
        _exigir(sum(casos_sem.get(ub, {}).values()) == d["casos"], f"departamento {ub}: semanal ≠ indicadores", errores)
    if "defunciones_semana" in series and total:
        _exigir(sum(series["defunciones_semana"]["00"].values()) == total["defunciones"],
                "defunciones semanales ≠ total", errores)

    # Perfil por edad y sexo.
    perfil = []
    if "edad_sexo" in tablas:
        cab = [_normal(c) for c in tablas["edad_sexo"][0]]
        i = {n: cab.index(n) for n in ("DIMENSION", "CATEGORIA", "CONFIRMADOS", "PROBABLES", "TOTAL")}
        por_dimension = defaultdict(int)
        for fila in tablas["edad_sexo"][1:]:
            p = {"dimension": fila[i["DIMENSION"]], "categoria": fila[i["CATEGORIA"]],
                 "confirmados": int(fila[i["CONFIRMADOS"]]), "probables": int(fila[i["PROBABLES"]]),
                 "casos": int(fila[i["TOTAL"]])}
            _exigir(p["confirmados"] + p["probables"] == p["casos"], f"perfil {p['categoria']}: no suma", errores)
            por_dimension[p["dimension"]] += p["casos"]
            perfil.append(p)
        for dim, suma in por_dimension.items():
            _exigir(total is None or suma == total["casos"], f"perfil {dim}: suma {suma} ≠ total", errores)

    # Tabla por distrito (opcional): formas clínicas, casos y fallecidos.
    distritos = []
    if "distritos" in tablas:
        cab = [_normal(c) for c in tablas["distritos"][0]]
        i = {n: cab.index(n) for n in ("DEPARTAMENTO", "PROVINCIA", "DISTRITO", "SIN SIGNOS DE ALARMA",
                                       "CON SIGNOS DE ALARMA", "GRAVE", "CASOS", "FALLECIDOS")}
        mapa_dist, mapa_prov = _distritos_ign()
        for fila in tablas["distritos"][1:]:
            dep, prov, dis = (ALIAS.get(n, n) for n in (_normal(fila[i[k]]) for k in ("DEPARTAMENTO", "PROVINCIA", "DISTRITO")))
            d = {"ubigeo": mapa_dist.get((dep, prov, dis)), "ubigeo_prov": mapa_prov.get((dep, prov)),
                 "departamento": fila[i["DEPARTAMENTO"]], "provincia": fila[i["PROVINCIA"]], "distrito": fila[i["DISTRITO"]],
                 "sin_alarma": int(fila[i["SIN SIGNOS DE ALARMA"]]), "con_alarma": int(fila[i["CON SIGNOS DE ALARMA"]]),
                 "graves": int(fila[i["GRAVE"]]), "casos": int(fila[i["CASOS"]]), "defunciones": int(fila[i["FALLECIDOS"]])}
            _exigir(d["sin_alarma"] + d["con_alarma"] + d["graves"] == d["casos"],
                    f"distrito {dis}: formas clínicas ≠ casos", errores)
            _exigir(d["ubigeo_prov"] is not None, f"distrito {dis}: provincia sin código ({prov})", errores)
            if d["ubigeo"] is None:
                avisos.append(f"distrito sin polígono IGN (se muestra en su provincia): {dep} / {prov} / {dis}")
            distritos.append(d)
        if total:
            _exigir(sum(d["casos"] for d in distritos) == total["casos"], "distritos: la suma de casos ≠ total", errores)
            _exigir(sum(d["defunciones"] for d in distritos) == total["defunciones"],
                    "distritos: la suma de fallecidos ≠ total", errores)

    if errores:
        raise ErrorValidacion("; ".join(errores))
    return {"distritos": distritos, "total": total, "departamentos": dict(deps), "unidades": unidades, "series": series,
            "perfil": perfil, "avisos": avisos, "tablas": sorted(tablas)}


def _cargar(ruta: Path, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def _letalidad(defunciones: int, casos: int) -> float | None:
    return round(100 * defunciones / casos, 2) if casos else None


def publicar(leido: dict, corte: date) -> dict:
    anio = corte.year if corte >= inicio_semana(corte.year, 1) else corte.year - 1
    pob = _poblacion(anio)
    nombres = {}
    for linea in (PUBLIC / "territorio.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, nombre = linea.split(",")[:3]
        if nivel == "departamento":
            nombres[ubigeo] = nombre

    def tasa(casos: int, ubigeo: str) -> float | None:
        return round(100_000 * casos / pob[ubigeo], 2) if pob.get(ubigeo) else None

    t = leido["total"]
    casos_sem = leido["series"]["casos_semana"]
    ultima = max((se for se, v in casos_sem["00"].items() if v), default=None)
    preliminares = list(range(max(1, ultima - SEMANAS_PRELIMINARES + 1), ultima + 1)) if ultima else []

    deps = [{"ubigeo_dep": ub, "departamento": nombres.get(ub, ub), **d,
             "incidencia": tasa(d["casos"], ub), "letalidad": _letalidad(d["defunciones"], d["casos"])}
            for ub, d in sorted(leido["departamentos"].items(), key=lambda x: -x[1]["casos"])]
    salida = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "fuente": "Sala situacional diaria de dengue, CDC-MINSA",
        "url": URL,
        "corte": corte.isoformat(),
        "hora_corte": "08:00",
        "anio": anio,
        "resumen": {**{k: t[k] for k in t if k not in ("unidad", "marca_cdc")},
                    "incidencia": tasa(t["casos"], "00"), "letalidad": _letalidad(t["defunciones"], t["casos"])},
        "ultima_semana": ultima,
        "semanas_preliminares": preliminares,
        "departamentos": deps,
        "lima_por_unidad": [u for u in leido["unidades"] if u["ubigeo_dep"] == "15"],
        "marca_cdc": sorted(u["unidad"] for u in leido["unidades"] if u["marca_cdc"]),
        "perfil_nacional": leido["perfil"],
        "notas": [
            "Casos = confirmados + probables (definición del CDC).",
            "Lima suma las DIRIS Lima Norte, Sur, Centro y Este y Lima Región.",
            f"Incidencia por 100 000 hab. con población INEI {anio}; puede diferir de la del CDC.",
            f"Las semanas {', '.join(map(str, preliminares))} son preliminares: siguen creciendo por notificación tardía.",
            "Fallecidos según vigilancia del CDC (relacionados y en investigación); no es el registro SINADEF.",
            "**** en el nombre de una unidad del CDC = «con casos en investigación» (nota de la sala diaria).",
        ],
        "tablas": leido["tablas"],
        "avisos": leido["avisos"],
    }

    graves = defaultdict(int)
    for d in leido["distritos"]:
        graves[d["ubigeo_prov"][:2]] += d["graves"]
    for d in deps:
        d["graves"] = graves.get(d["ubigeo_dep"]) if leido["distritos"] else None
    salida["resumen"]["graves"] = sum(graves.values()) if leido["distritos"] else None

    pob_dist = {}
    for linea in (PUBLIC / "poblacion.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, _, a, p = linea.split(",")
        if int(a) == anio and nivel == "distrito":
            pob_dist[ubigeo] = int(p)
    col_dis = ["ubigeo", "ubigeo_prov", "departamento", "provincia", "distrito", "sin_alarma", "con_alarma", "graves",
               "casos", "poblacion", "incidencia", "defunciones", "letalidad"]
    filas_dis = [[d["ubigeo"], d["ubigeo_prov"], d["departamento"].title(), d["provincia"].title(), d["distrito"].title(),
                  d["sin_alarma"], d["con_alarma"], d["graves"], d["casos"], pob_dist.get(d["ubigeo"]),
                  round(100_000 * d["casos"] / pob_dist[d["ubigeo"]], 2) if pob_dist.get(d["ubigeo"]) else None,
                  d["defunciones"], _letalidad(d["defunciones"], d["casos"])]
                 for d in sorted(leido["distritos"], key=lambda x: (x["ubigeo_prov"] or "", -x["casos"]))]

    columnas = ["ubigeo_dep", "anio", "semana", "inicio", "casos", "defunciones", "hospitalizados", "preliminar"]
    filas = []
    defs = leido["series"].get("defunciones_semana", {})
    hosp = leido["series"].get("hospitalizados_semana", {})
    for ub, valores in sorted(casos_sem.items()):
        for se, casos in sorted(valores.items()):
            if ultima and se <= ultima:
                filas.append([ub, anio, se, inicio_semana(anio, se).isoformat(), casos,
                              defs.get(ub, {}).get(se, 0) if defs else None,
                              hosp.get(ub, {}).get(se, 0) if hosp else None, se in preliminares])

    historial = _cargar(HISTORIAL, {"columnas": ["corte", "casos", "confirmados", "probables", "defunciones",
                                                 "defunciones_relacionadas", "defunciones_en_investigacion"], "filas": []})
    fila_hist = [corte.isoformat(), t["casos"], t["confirmados"], t["probables"], t["defunciones"],
                 t["defunciones_relacionadas"], t["defunciones_en_investigacion"]]
    historial["filas"] = sorted([f for f in historial["filas"] if f[0] != corte.isoformat()] + [fila_hist])

    previo = _cargar(SALIDA, {})
    if {k: v for k, v in previo.items() if k != "generado"} == {k: v for k, v in salida.items() if k != "generado"}:
        salida["generado"] = previo["generado"]  # mismo corte y mismos datos: no se genera un cambio en git
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    compacto = {"ensure_ascii": False, "separators": (",", ":")}
    SEMANAL.write_text(json.dumps({"columnas": columnas, "filas": filas}, **compacto), encoding="utf-8")
    if filas_dis:
        DISTRITAL.write_text(json.dumps({"corte": corte.isoformat(), "columnas": col_dis, "filas": filas_dis}, **compacto),
                             encoding="utf-8")
    HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return salida


def ultimo_corte() -> Path | None:
    cortes = sorted(p for p in ENTRADA.glob("????-??-??") if p.is_dir() and any(p.glob("*.xlsx")))
    return cortes[-1] if cortes else None


def main(argv: list[str]) -> int:
    carpeta = ENTRADA / argv[argv.index("--corte") + 1] if "--corte" in argv else ultimo_corte()
    if carpeta is None or not carpeta.exists():
        print(f"No hay descargas en {ENTRADA}")
        return 1
    corte = date.fromisoformat(carpeta.name)
    previo = _cargar(SALIDA, {})
    if previo.get("corte", "") > corte.isoformat():
        print(f"El corte {corte} es más antiguo que el publicado ({previo['corte']}): no se reemplaza.")
        return 0
    try:
        leido = leer(carpeta)
    except ErrorValidacion as e:
        print(f"✗ Corte {corte} NO publicado (se conserva el último bueno): {e}")
        return 2
    s = publicar(leido, corte)
    r = s["resumen"]
    print(f"✓ Corte {corte}: {r['casos']:,} casos ({r['confirmados']:,} confirmados), {r['defunciones']} fallecidos "
          f"({r['defunciones_relacionadas']} relacionados, {r['defunciones_en_investigacion']} en investigación), "
          f"letalidad {r['letalidad']} %. Última SE {s['ultima_semana']} (preliminares: {s['semanas_preliminares']}).")
    print(f"  Tablas: {', '.join(s['tablas'])}" + (f" · avisos: {s['avisos']}" if s["avisos"] else ""))
    for d in s["departamentos"][:5]:
        print(f"  {d['departamento']:<14} {d['casos']:>7,} casos · {d['incidencia']:>8} x100k · {d['defunciones']:>3} fallecidos")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
