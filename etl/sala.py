"""Paso 1.8 · Año en curso desde la sala situacional semanal del CDC (PDF). Opción A (D-013).

El CDC publica cada semana `/portal/docs/vigilancia/sala/<año>/SE<nn>/dengue.pdf`, pero su formato cambia:
algunas semanas las tablas vienen como texto y otras como imagen. Por eso:

1. Resumen nacional (casos acumulados, casos de la semana, fallecidos): se lee de las frases del PDF.
2. Tabla por departamento (formas clínicas y fallecidos): solo si viene como texto Y pasa la validación:
   - la suma de departamentos = fila «Perú» (casos y fallecidos);
   - sin alarma + con alarma + grave = casos, en cada fila;
   - la fila «Perú» = el total de la frase del resumen.
3. Si la tabla no es legible o no valida, se conserva la última tabla válida con su semana, y se informa.
   Nunca se publica un número que no pasó la validación.

Uso:
  python -m etl.sala                 # busca y procesa la última semana publicada
  python -m etl.sala --pdf a.pdf ... # procesa PDFs ya descargados (para reconstruir semanas anteriores)
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import UTC, date, datetime
from pathlib import Path

import requests
from pypdf import PdfReader

from etl.config import PUBLIC, RAW, USER_AGENT

BASE = "https://www.dge.gob.pe/portal/docs/vigilancia/sala/{anio}/SE{se:02d}/dengue.pdf"
SALIDA = PUBLIC / "oro" / "sala_actual.json"
HISTORIAL = PUBLIC / "oro" / "sala_historial.json"
CABECERAS = {"User-Agent": USER_AGENT}

FRASE_RESUMEN = re.compile(
    r"Hasta la SE (\d+) del (\d{4}), se han notificado (\d+) casos de dengue en el pa[ií]s, "
    r"se report\S* (\d+) defunciones \((\d+) relacionad\S* a dengue y (\d+) en investigaci")
FRASE_SEMANA = re.compile(r"En la SE (\d+) - (\d{4}) se han reportado en el Per[uú] (\d+) casos siendo el acumulado (\d+)")
NUM = r"(\d+)"
DEC = r"([\d.]+,\d+|\d+)"
FILA = re.compile(
    rf"^([A-ZÁÉÍÓÚÑ ]+?|Perú) {NUM} {NUM} {DEC} {NUM} {DEC} {NUM} {DEC} {NUM} {DEC} {NUM} {NUM} {NUM} {DEC}$", re.M)


def _normal(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().upper().strip()


def _paginas(ruta: Path) -> list[str]:
    # Se quita la marca de agua («MINSA», «CDC») y se compactan espacios.
    return [re.sub(r"[ \t]+", " ", re.sub(r"\b(MINSA|CDC)\b", "", p.extract_text() or "")) for p in PdfReader(ruta).pages]


def ultima_semana(anio: int) -> int | None:
    """La semana existe si responde 200; si no existe, el servidor redirige (302)."""
    for se in range(53, 0, -1):
        r = requests.head(BASE.format(anio=anio, se=se), headers=CABECERAS, allow_redirects=False, timeout=60)
        if r.status_code == 200:
            return se
    return None


def descargar(anio: int, se: int) -> Path:
    ruta = RAW / f"sala_{anio}_SE{se:02d}.pdf"
    if not ruta.exists():
        temporal = ruta.with_suffix(".part")
        with requests.get(BASE.format(anio=anio, se=se), headers=CABECERAS, stream=True, timeout=900) as r:
            r.raise_for_status()
            with open(temporal, "wb") as f:
                f.writelines(r.iter_content(1 << 20))
        temporal.replace(ruta)
    return ruta


def _codigos() -> dict[str, str]:
    """Nombre normalizado del departamento → código de 2 dígitos (desde el mapa del IGN)."""
    codigos = {}
    for linea in (PUBLIC / "territorio.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ubigeo, nivel, nombre = linea.split(",")[:3]
        if nivel == "departamento":
            codigos[_normal(nombre)] = ubigeo[:2]
    return codigos


def leer(ruta: Path) -> dict:
    paginas = _paginas(ruta)
    plano = re.sub(r"\s+", " ", " ".join(paginas))
    resultado: dict = {"archivo": ruta.name, "resumen": None, "departamentos": None, "avisos": []}

    m = FRASE_RESUMEN.search(plano)
    s = FRASE_SEMANA.search(plano)
    if m:
        se, anio, casos, fall, rel, inv = map(int, m.groups())
        resultado["resumen"] = {"anio": anio, "semana": se, "casos_acumulados": casos, "defunciones": fall,
                                "defunciones_relacionadas": rel, "defunciones_en_investigacion": inv}
    if s:
        se, anio, semana_casos, acumulado = map(int, s.groups())
        resultado["resumen"] = resultado["resumen"] or {"anio": anio, "semana": se, "casos_acumulados": acumulado}
        resultado["resumen"]["casos_semana"] = semana_casos
        if resultado["resumen"]["casos_acumulados"] != acumulado:
            resultado["avisos"].append("las dos frases del resumen no coinciden")
    if not resultado["resumen"]:
        resultado["avisos"].append("resumen nacional no legible")

    tabla = next((p for p in paginas if "formas clínicas, tasas y fallecidos" in p), None)
    filas = FILA.findall(tabla or "")
    if not filas:
        resultado["avisos"].append("tabla por departamento no legible (imagen o formato distinto)")
        return resultado

    codigos = _codigos()
    def entero(x: str) -> int: return int(x)
    def decimal(x: str) -> float: return float(x.replace(".", "").replace(",", "."))
    deps, peru = [], None
    for f in filas:
        nombre = f[0].strip()
        registro = {
            "casos": entero(f[1]), "casos_semana": entero(f[2]), "incidencia": decimal(f[3]),
            "sin_alarma": entero(f[4]), "con_alarma": entero(f[6]), "graves": entero(f[8]),
            "defunciones_relacionadas": entero(f[10]), "defunciones_en_investigacion": entero(f[11]),
            "defunciones": entero(f[12]), "letalidad": decimal(f[13]),
        }
        if nombre == "Perú":
            peru = registro
        else:
            registro = {"ubigeo_dep": codigos.get(_normal(nombre)), "departamento": nombre.title(), **registro}
            deps.append(registro)

    errores = []
    if peru is None:
        errores.append("falta la fila Perú")
    else:
        for campo in ("casos", "casos_semana", "defunciones", "graves"):
            if sum(d[campo] for d in deps) != peru[campo]:
                errores.append(f"la suma de departamentos no da el total de Perú en «{campo}»")
        if resultado["resumen"] and peru["casos"] != resultado["resumen"]["casos_acumulados"]:
            errores.append("el total de la tabla no coincide con el resumen")
    errores += [f"formas clínicas no suman los casos en {d['departamento']}"
                for d in deps if d["sin_alarma"] + d["con_alarma"] + d["graves"] != d["casos"]]
    errores += [f"departamento sin código: {d['departamento']}" for d in deps if not d["ubigeo_dep"]]
    if errores:
        resultado["avisos"] += ["tabla descartada: " + e for e in errores]
    else:
        resultado["departamentos"] = deps
        resultado["peru"] = peru
    return resultado


def _cargar(ruta: Path, defecto):
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def publicar(leido: dict, url: str | None) -> dict:
    previo = _cargar(SALIDA, {})
    historial = _cargar(HISTORIAL, {"columnas": ["anio", "semana", "casos_acumulados", "casos_semana", "defunciones",
                                                 "defunciones_relacionadas", "defunciones_en_investigacion"], "filas": []})
    r = leido["resumen"]
    if r:
        clave = (r["anio"], r["semana"])
        filas = {(f[0], f[1]): f for f in historial["filas"]}
        filas[clave] = [r.get(c) for c in historial["columnas"]]
        historial["filas"] = [filas[k] for k in sorted(filas)]

    actual = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "fuente": "Sala situacional de dengue, CDC-MINSA",
        "url": url,
        "resumen": r or previo.get("resumen"),
        "resumen_es_de_esta_semana": bool(r),
        "departamentos": leido["departamentos"] or previo.get("departamentos"),
        "departamentos_semana": (r["semana"] if leido["departamentos"] and r else previo.get("departamentos_semana")),
        "avisos": leido["avisos"],
    }
    # No retroceder: si ya hay una semana más nueva publicada, no se pisa con una vieja.
    nuevo = (r["anio"], r["semana"]) if r else (0, 0)
    viejo = (previo.get("resumen") or {}).get("anio", 0), (previo.get("resumen") or {}).get("semana", 0)
    if nuevo >= viejo:
        SALIDA.write_text(json.dumps(actual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif leido["departamentos"] and (previo.get("departamentos_semana") or 0) < r["semana"]:
        previo.update(departamentos=leido["departamentos"], departamentos_semana=r["semana"])
        SALIDA.write_text(json.dumps(previo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    HISTORIAL.write_text(json.dumps(historial, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return actual


def _informe(leido: dict) -> str:
    r = leido["resumen"] or {}
    dep = f"{len(leido['departamentos'])} departamentos validados" if leido["departamentos"] else "sin tabla válida"
    avisos = "".join(f"\n  · {a}" for a in leido["avisos"])
    return f"{leido['archivo']}: SE {r.get('semana', '?')}-{r.get('anio', '?')} · {r.get('casos_acumulados', '?')} casos · " \
           f"{r.get('defunciones', '?')} fallecidos · {dep}{avisos}"


if __name__ == "__main__":
    if "--pdf" in sys.argv:
        for ruta in sys.argv[sys.argv.index("--pdf") + 1:]:
            leido = leer(Path(ruta))
            publicar(leido, None)
            print(_informe(leido))
    else:
        anio = date.today().year
        se = ultima_semana(anio) or ultima_semana(anio - 1)
        if se is None:
            raise SystemExit("No se encontró ninguna sala situacional publicada.")
        anio = anio if ultima_semana(anio) else anio - 1
        ruta = descargar(anio, se)
        leido = leer(ruta)
        publicar(leido, BASE.format(anio=anio, se=se))
        print(_informe(leido))
