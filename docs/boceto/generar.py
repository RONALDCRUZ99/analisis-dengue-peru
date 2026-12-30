"""Paso 3.3 · Boceto en blanco y negro del tablero (wireframe de baja fidelidad para aprobación).

Usa el mapa real del IGN y las cifras reales de la capa oro (nada inventado): donde aún no hay dato o
gráfico definido se muestra un recuadro rotulado «[ … ]». Genera `boceto.html` y, con `--capturas`, los PNG.

Uso:
  python docs/boceto/generar.py              # boceto.html
  python docs/boceto/generar.py --capturas   # + 01_peru.png, 02_departamento.png, 03_movil.png (Edge)
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ORO = RAIZ / "data" / "public" / "oro"
AQUI = Path(__file__).resolve().parent
DEP_EJEMPLO = "20"  # Piura

# Escala de grises (boceto: el color se define después, con el sistema de diseño)
GRISES = ["#f0f0f0", "#cfcfcf", "#a6a6a6", "#6e6e6e", "#3a3a3a"]
CORTES_INC = [100, 500, 1000, 2000]  # incidencia por 100 000


def cargar(nombre: str) -> dict:
    return json.loads((ORO / nombre).read_text(encoding="utf-8"))


def tabla(nombre: str) -> list[dict]:
    d = cargar(nombre)
    return [dict(zip(d["columnas"], f, strict=True)) for f in d["filas"]]


def miles(n: float | int | None, dec: int = 0) -> str:
    if n is None:
        return "—"
    texto = f"{n:,.{dec}f}".replace(",", " ").replace(".", ",")
    return texto


def clase(inc: float | None) -> str:
    if inc is None:
        return "#ffffff"
    for i, corte in enumerate(CORTES_INC):
        if inc < corte:
            return GRISES[i]
    return GRISES[-1]


# --- Geometría: simplificación Ramer-Douglas-Peucker y proyección simple -----------------------------
def _rdp(puntos: list, tol: float) -> list:
    if len(puntos) < 3:
        return puntos
    (x1, y1), (x2, y2) = puntos[0], puntos[-1]
    dx, dy = x2 - x1, y2 - y1
    norma = (dx * dx + dy * dy) ** 0.5 or 1e-12
    dmax, imax = 0.0, 0
    for i in range(1, len(puntos) - 1):
        x, y = puntos[i]
        d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norma
        if d > dmax:
            dmax, imax = d, i
    if dmax > tol:
        return _rdp(puntos[: imax + 1], tol)[:-1] + _rdp(puntos[imax:], tol)
    return [puntos[0], puntos[-1]]


def _area(anillo: list) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(anillo, anillo[1:], strict=False))) / 2


def geometrias(nivel: str, filtro: str | None, tol: float) -> dict[str, list]:
    with zipfile.ZipFile(RAIZ / "data" / "raw" / "ign_limites.geojson.zip") as z:
        d = json.loads(z.read(f"per_admin{nivel}.geojson"))
    salida = {}
    for f in d["features"]:
        codigo = f["properties"][f"adm{nivel}_srcid"][2:]
        if filtro and not codigo.startswith(filtro):
            continue
        anillos = []
        for poligono in f["geometry"]["coordinates"]:
            exterior = [(x, -y) for x, y in poligono[0]]
            if _area(exterior) < tol * tol * 4:
                continue
            medio = len(exterior) // 2  # anillo cerrado: se simplifica en dos mitades (si no, colapsa)
            simple = _rdp(exterior[: medio + 1], tol)[:-1] + _rdp(exterior[medio:], tol)
            if len(simple) >= 4:
                anillos.append(simple)
        salida[codigo] = anillos
    return salida


def svg_mapa(geo: dict, colores: dict, ancho: int, alto: int, resaltar: str | None = None, nombres: dict | None = None) -> str:
    xs = [x for a in geo.values() for r in a for x, _ in r]
    ys = [y for a in geo.values() for r in a for _, y in r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    esc = min((ancho - 20) / (x1 - x0), (alto - 20) / (y1 - y0))
    dx = (ancho - (x1 - x0) * esc) / 2
    dy = (alto - (y1 - y0) * esc) / 2

    def p(x, y):
        return f"{(x - x0) * esc + dx:.1f},{(y - y0) * esc + dy:.1f}"

    partes = []
    for codigo, anillos in geo.items():
        ruta = " ".join("M" + " L".join(p(x, y) for x, y in r) + "Z" for r in anillos)
        borde = 'stroke="#000" stroke-width="2.5"' if codigo == resaltar else 'stroke="#888" stroke-width="0.6"'
        partes.append(f'<path d="{ruta}" fill="{colores.get(codigo, "#fff")}" {borde}/>')
    if nombres:
        for codigo, anillos in geo.items():
            mayor = max(anillos, key=_area)
            cx = sum(x for x, _ in mayor) / len(mayor)
            cy = sum(y for _, y in mayor) / len(mayor)
            x, y = p(cx, cy).split(",")
            partes.append(f'<text x="{x}" y="{y}" class="etq">{nombres.get(codigo, "")}</text>')
    return f'<svg viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" role="img">{"".join(partes)}</svg>'


def svg_curva(semanas: list[dict], canal: list[dict], ancho: int, alto: int, preliminares: list[int]) -> str:
    """Curva semanal sobre el canal endémico (franjas de gris: éxito, seguridad, alerta; arriba = epidemia)."""
    maximo = max([s["casos"] for s in semanas] + [c["q3"] for c in canal if c["q3"]] + [1]) * 1.08
    izq, abajo = 48, 22

    def x(se):
        return izq + (se - 1) / 51 * (ancho - izq - 10)

    def y(v):
        return alto - abajo - v / maximo * (alto - abajo - 8)

    franjas = []
    for clave, gris in (("q3", "#d9d9d9"), ("mediana", "#e8e8e8"), ("q1", "#f4f4f4")):
        pts = " ".join(f"{x(c['semana']):.1f},{y(c[clave]):.1f}" for c in canal if c[clave] is not None)
        franjas.append(f'<polygon points="{x(1):.1f},{y(0):.1f} {pts} {x(52):.1f},{y(0):.1f}" fill="{gris}"/>')
    firmes = [s for s in semanas if s["semana"] not in preliminares]
    prel = [s for s in semanas if s["semana"] >= min(preliminares or [99]) - 1]
    linea = " ".join(f"{x(s['semana']):.1f},{y(s['casos']):.1f}" for s in firmes)
    linea_p = " ".join(f"{x(s['semana']):.1f},{y(s['casos']):.1f}" for s in prel)
    ejes = [f'<line x1="{izq}" y1="{y(0)}" x2="{ancho - 10}" y2="{y(0)}" stroke="#999"/>']
    for v in (0, maximo / 2, maximo / 1.08):
        ejes.append(f'<text x="{izq - 6}" y="{y(v) + 4:.1f}" class="eje" text-anchor="end">{miles(round(v, -2))}</text>')
    for se in (1, 10, 20, 30, 40, 52):
        ejes.append(f'<text x="{x(se):.1f}" y="{alto - 6}" class="eje" text-anchor="middle">SE {se}</text>')
    return (f'<svg viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" role="img">{"".join(franjas)}{"".join(ejes)}'
            f'<polyline points="{linea}" fill="none" stroke="#000" stroke-width="2"/>'
            f'<polyline points="{linea_p}" fill="none" stroke="#000" stroke-width="2" stroke-dasharray="4 3"/></svg>')


def svg_barras_mar(filas: list[dict], ancho: int, alto: int) -> str:
    maximo = max(abs(f["nino12_anomalia"]) for f in filas) or 1
    medio = alto / 2
    paso = (ancho - 20) / len(filas)
    barras = []
    for i, f in enumerate(filas):
        h = f["nino12_anomalia"] / maximo * (medio - 10)
        y0 = medio - max(h, 0)
        barras.append(f'<rect x="{10 + i * paso:.1f}" y="{y0:.1f}" width="{paso * 0.75:.1f}" height="{abs(h):.1f}" fill="#555"/>')
    return (f'<svg viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}" role="img">'
            f'<line x1="10" y1="{medio}" x2="{ancho - 10}" y2="{medio}" stroke="#999"/>{"".join(barras)}'
            f'<text x="12" y="{medio - 4}" class="eje">0 °C</text>'
            f'<text x="12" y="12" class="eje">+{miles(maximo, 1)} °C</text></svg>')


def nota(n: int) -> str:
    return f'<span class="nota">{n}</span>'


def leyenda() -> str:
    etiquetas = ["&lt; 100", "100–499", "500–999", "1 000–1 999", "≥ 2 000"]
    celdas = "".join(f'<span><i style="background:{g}"></i>{e}</span>' for g, e in zip(GRISES, etiquetas, strict=True))
    return f'<div class="leyenda"><b>Incidencia por 100 000 hab.</b>{celdas}</div>'


def zona(casos: int | None, c: dict) -> str:
    if casos is None or c.get("q3") is None:
        return "[sin canal]"
    if casos > c["q3"]:
        return "▲ EPIDEMIA"
    if casos > c["mediana"]:
        return "● ALERTA"
    if casos > c["q1"]:
        return "■ SEGURIDAD"
    return "▼ ÉXITO"


def construir() -> str:
    sala = cargar("sala_diaria.json")
    r = sala["resumen"]
    semanal = tabla("sala_diaria_semanal.json")
    canal = [c for c in tabla("canal_endemico.json") if c["anio"] == sala["anio"]]
    estac = {e["ubigeo_dep"]: e for e in tabla("estacionalidad.json")}
    mar = tabla("nino12_semanal.json")[-52:]
    distritos = tabla("sala_diaria_distrito.json")
    pob = {}
    for linea in (RAIZ / "data" / "public" / "poblacion.csv").read_text(encoding="utf-8").splitlines()[1:]:
        ub, nivel, nombre, anio, p = linea.split(",")
        if int(anio) == sala["anio"] and nivel == "provincia":
            pob[ub[:4]] = (nombre.title(), int(p))

    prel = sala["semanas_preliminares"]
    ultima_firme = min(prel) - 1
    deps = {d["ubigeo_dep"]: d for d in sala["departamentos"]}
    nac_sem = [s for s in semanal if s["ubigeo_dep"] == "00"]
    canal_nac = [c for c in canal if c["ubigeo_dep"] == "00"]
    casos_ultima = next(s["casos"] for s in nac_sem if s["semana"] == ultima_firme)
    zona_nac = zona(casos_ultima, next(c for c in canal_nac if c["semana"] == ultima_firme))

    geo_dep = geometrias("1", None, 0.03)
    mapa_peru = svg_mapa(geo_dep, {k: clase(deps.get(k, {}).get("incidencia")) for k in geo_dep}, 560, 640, resaltar=DEP_EJEMPLO)

    ej = deps[DEP_EJEMPLO]
    ej_sem = [s for s in semanal if s["ubigeo_dep"] == DEP_EJEMPLO]
    ej_canal = [c for c in canal if c["ubigeo_dep"] == DEP_EJEMPLO]
    ej_ultima = next(s["casos"] for s in ej_sem if s["semana"] == ultima_firme)
    ej_zona = zona(ej_ultima, next((c for c in ej_canal if c["semana"] == ultima_firme), {}))
    e = estac[DEP_EJEMPLO]

    prov_casos: dict[str, int] = {}
    for d in distritos:
        if d["ubigeo_prov"].startswith(DEP_EJEMPLO):
            prov_casos[d["ubigeo_prov"]] = prov_casos.get(d["ubigeo_prov"], 0) + d["casos"]
    prov_inc = {k: 100_000 * v / pob[k][1] for k, v in prov_casos.items() if k in pob}
    geo_prov = geometrias("2", DEP_EJEMPLO, 0.008)
    mapa_dep = svg_mapa(geo_prov, {k: clase(prov_inc.get(k)) for k in geo_prov}, 460, 420,
                        nombres={k: pob[k][0] for k in geo_prov if k in pob})
    graves_ej = sum(d["graves"] for d in distritos if d["ubigeo_prov"].startswith(DEP_EJEMPLO))
    top_dis = sorted((d for d in distritos if d["ubigeo_prov"].startswith(DEP_EJEMPLO)), key=lambda d: -d["casos"])[:8]
    n_dis = sum(1 for d in distritos if d["ubigeo_prov"].startswith(DEP_EJEMPLO))

    ranking = "".join(
        f'<tr><td>{i}</td><td>{d["departamento"]}</td><td class="n">{miles(d["casos"])}</td>'
        f'<td class="n">{miles(d["incidencia"], 1)}</td><td class="n">{d["defunciones"]}</td>'
        f'<td><div class="barra" style="width:{d["casos"] / sala["departamentos"][0]["casos"] * 100:.0f}%"></div></td></tr>'
        for i, d in enumerate(sala["departamentos"][:10], 1))
    filas_dis = "".join(
        f'<tr><td>{d["distrito"]}</td><td>{d["provincia"]}</td><td class="n">{miles(d["casos"])}</td>'
        f'<td class="n">{miles(d["incidencia"], 1)}</td><td class="n">{d["graves"]}</td><td class="n">{d["defunciones"]}</td></tr>'
        for d in top_dis)

    perfil = "<table>" + "".join(
        f'<tr><td>{p["categoria"]}</td><td class="n">{miles(p["casos"])}</td>'
        f'<td style="width:45%"><div class="barra" style="width:{p["casos"] / r["casos"] * 100 / 0.6:.0f}%"></div></td>'
        f'<td class="n">{miles(100 * p["casos"] / r["casos"], 1)} %</td></tr>'
        for p in sala["perfil_nacional"]) + "</table>"
    corte = sala["corte"]
    corte_txt = f"{corte[8:10]}-{corte[5:7]}-{corte[:4]}"
    franja_corte = f"""
      <div class="corte">
        <span class="sel">Año {sala['anio']} ▾</span>
        <span><b>Año en curso:</b> sala diaria CDC · corte {corte_txt}, 08:00</span>
        <span><b>Histórico:</b> base CDC 2000–2025</span>
        <span><b>Mar:</b> NOAA Niño 1+2, SE {mar[-1]['semana']}-{mar[-1]['anio']}</span>
        <span class="aviso">⚠ Datos preliminares · casos notificados</span>{nota(1)}
      </div>"""
    cabecera = """
      <header><div><b>Dengue en el Perú</b><small>Tablero de datos abiertos para autoridades y ciudadanía</small></div>
      <nav>Metodología · Descargas · Acerca</nav></header>"""

    kpis = f"""
      <div class="kpis">
        <div class="kpi"><small>{nota(2)}Casos {sala['anio']}</small><b>{miles(r['casos'])}</b>
          <span>{miles(r['confirmados'])} confirmados · {miles(r['probables'])} probables</span></div>
        <div class="kpi"><small>Incidencia</small><b>{miles(r['incidencia'], 1)}</b><span>por 100 000 hab.</span></div>
        <div class="kpi"><small>Fallecidos</small><b>{r['defunciones']}</b>
          <span>{r['defunciones_relacionadas']} relacionados · {r['defunciones_en_investigacion']} en investigación</span></div>
        <div class="kpi"><small>Letalidad</small><b>{miles(r['letalidad'], 2)} %</b><span>fallecidos / casos</span></div>
        <div class="kpi"><small>SE {ultima_firme} (última completa)</small><b>{miles(casos_ultima)}</b>
          <span>casos en la semana</span></div>
        <div class="kpi semaforo"><small>Canal endémico · SE {ultima_firme}</small><b>{zona_nac}</b>
          <span>{nota(3)}ícono + texto, nunca solo color</span></div>
      </div>"""

    pantalla1 = f"""
    <section class="pantalla" id="p1"><h2 class="titulo-p">Pantalla 1 · Perú (vista inicial, escritorio 1280 px)</h2>
      <div class="marco">{cabecera}{franja_corte}{kpis}
        <div class="fila">
          <div class="caja mapa">{nota(4)}<h3>Mapa · incidencia por departamento, {sala['anio']}</h3>
            <div class="mapa-svg">{mapa_peru}
              <div class="tooltip">{nota(5)}<b>{ej['departamento']}</b>
                <div>{miles(ej['casos'])} casos · {miles(ej['incidencia'], 1)} por 100 000</div>
                <div>{ej['defunciones']} fallecidos · letalidad {miles(ej['letalidad'], 2)} %</div>
                <div>Graves: {graves_ej} · Canal: {ej_zona}</div>
                <div class="ayuda">Clic para ver sus provincias →</div></div>
            </div>{leyenda()}<p class="fuente">Fuente: CDC-MINSA, sala diaria (corte {corte_txt}). Población: INEI {sala['anio']}.
            Límites: IGN.</p></div>
          <div class="caja">{nota(6)}<h3>Departamentos con más casos</h3>
            <table><tr><th>#</th><th>Departamento</th><th>Casos</th><th>x100 mil</th><th>Fallec.</th><th style="width:22%"></th></tr>{ranking}</table>
            <p class="fuente">Ver los 25 · ordenar por columna · descargar CSV</p>
            <h3 style="margin-top:16px">Perfil de los casos {sala['anio']} (nacional)</h3>{perfil}
            <p class="fuente">Fuente: sala diaria CDC. Proporción de casos, no riesgo (falta población por edad).</p></div>
        </div>
        <div class="fila">
          <div class="caja ancha">{nota(7)}<h3>Casos por semana, {sala['anio']}, sobre el canal endémico (Perú)
            <span class="sel">Escala: lineal | logarítmica</span></h3>
            {svg_curva(nac_sem, canal_nac, 700, 220, prel)}
            <p class="fuente">Franjas: éxito · seguridad · alerta (por debajo del cuartil 3); encima = epidemia.
            Línea punteada: SE {', '.join(map(str, prel))} preliminares.</p></div>
          <div class="caja">{nota(8)}<h3>Señal del mar · anomalía Niño 1+2 (52 semanas)</h3>
            {svg_barras_mar(mar, 400, 160)}
            <p class="fuente">Última: {miles(mar[-1]['nino12_anomalia'], 1)} °C (SE {mar[-1]['semana']}-{mar[-1]['anio']}).
            <b>Señal, no pronóstico.</b> ENFEN: Niño costero extraordinario.</p></div>
        </div>
        <footer>{nota(9)} Metodología · limitaciones · licencias (CDC ODC-By, INEI, IGN CC BY-IGO, NASA, NOAA) ·
          código abierto en GitHub · «Casos notificados; cifras preliminares.»</footer>
      </div>
      <ol class="notas">
        <li>Fecha de corte y fuente de cada dato, siempre visibles (RF-01). Selector de año 2018–{sala['anio']} (RF-14).</li>
        <li>Resumen del año en curso desde la sala diaria (RF-02). Fallecidos separados en relacionados / en investigación.</li>
        <li>Semáforo del canal endémico con ícono y texto (RF-07, RNF-02).</li>
        <li>Mapa coroplético de <b>incidencia</b>, no de casos brutos; leyenda con escala y corte (RF-03).</li>
        <li>Pasar el mouse o tocar: resumen del departamento (RF-04). Clic → pantalla 2 (RF-05).</li>
        <li>Ranking ordenable y descargable (RF-15). Equivale al mapa para lector de pantalla (RNF-01).</li>
        <li>Curva epidémica semanal sobre el canal endémico; semanas preliminares punteadas (RF-08). En {sala['anio']}
          los casos superan tanto lo normal que el canal casi no se ve: se propone escala logarítmica opcional.</li>
        <li>Señal del mar con advertencia «señal, no pronóstico» (RF-12).</li>
        <li>Metodología, avisos y licencias (RF-16).</li>
      </ol>
    </section>"""

    pantalla2 = f"""
    <section class="pantalla" id="p2"><h2 class="titulo-p">Pantalla 2 · Departamento (tras clic en {ej['departamento']})</h2>
      <div class="marco">{cabecera}{franja_corte}
        <div class="migas">{nota(1)} <b>Perú › {ej['departamento']}</b> <span class="sel">← Volver al Perú</span>
          <span class="sel">Provincia: todas ▾</span> <span class="sel">Copiar enlace (?dep={DEP_EJEMPLO}&amp;anio={sala['anio']})</span></div>
        <div class="kpis">
          <div class="kpi"><small>Casos {sala['anio']}</small><b>{miles(ej['casos'])}</b>
            <span>{miles(ej['confirmados'])} conf. · {miles(ej['probables'])} prob.</span></div>
          <div class="kpi"><small>Incidencia</small><b>{miles(ej['incidencia'], 1)}</b><span>por 100 000 hab.</span></div>
          <div class="kpi"><small>Fallecidos</small><b>{ej['defunciones']}</b>
            <span>{ej['defunciones_relacionadas']} relac. · {ej['defunciones_en_investigacion']} en investig.</span></div>
          <div class="kpi"><small>Graves</small><b>{graves_ej}</b><span>dengue grave</span></div>
          <div class="kpi semaforo"><small>Canal endémico · SE {ultima_firme}</small><b>{ej_zona}</b><span>frente a sus 7 años base</span></div>
        </div>
        <div class="temporada">{nota(2)} <b>Temporada típica:</b> en {ej['departamento']} suele ir de la SE {e['se_inicio']} a la
          SE {e['se_fin']}, con pico en la SE {e['se_pico']} ({e['anios']} años analizados). <b>{sala['anio']} se sale de ese patrón.</b></div>
        <div class="fila">
          <div class="caja mapa">{nota(3)}<h3>Provincias · incidencia {sala['anio']}</h3>{mapa_dep}{leyenda()}</div>
          <div class="caja ancha">{nota(4)}<h3>Casos por semana, {sala['anio']}, sobre su canal endémico</h3>
            {svg_curva(ej_sem, ej_canal, 640, 230, prel)}
            <div class="relleno">{nota(5)} [Clima y casos, mismo eje de semanas, gráficos apilados (sin doble eje):
            1) casos · 2) anomalía de temperatura · 3) anomalía de lluvia · + pronóstico 7 días.
            Frase: «Aquí, cuando hizo más calor de lo normal, los casos tendieron a subir (relación moderada)».
            Costa norte: «El mar de hace 8 semanas estaba +5 °C sobre lo normal»]</div></div>
        </div>
        <div class="fila">
          <div class="caja ancha">{nota(6)}<h3>Distritos de {ej['departamento']} ({n_dis} con casos) · <span class="buscar">🔍 Buscar distrito…</span>
            <span class="sel">Descargar CSV · Excel</span></h3>
            <table><tr><th>Distrito ▾</th><th>Provincia</th><th>Casos ▾</th><th>x100 mil</th><th>Graves</th><th>Fallec.</th></tr>{filas_dis}</table>
            <p class="fuente">Mostrando 8 de {n_dis} · ordenar por columna · histórico 2018–2025 con tasa suavizada (D-016).</p></div>
          <div class="caja">{nota(7)}<h3>Formas clínicas y perfil</h3>
            <div class="relleno">[Sin alarma / con alarma / grave · curso de vida y sexo (celdas «&lt;5» marcadas)]</div></div>
        </div>
      </div>
      <ol class="notas">
        <li>Migas de pan, volver al Perú, filtro de provincia y enlace compartible (RF-05, RF-17).</li>
        <li>Temporada típica en lenguaje simple (RF-09).</li>
        <li>Mapa acercado con sus provincias; clic en una provincia filtra la tabla (RF-05).</li>
        <li>Curva del departamento sobre su canal endémico (RF-08).</li>
        <li>Clima y casos alineados por semana (anomalías), con la relación medida en el plan 2 y la advertencia
          «asociación, no causa» (RF-11, RF-12).</li>
        <li>Tabla de distritos con buscador, orden y descarga (RF-06, RF-15).</li>
        <li>Formas clínicas y perfil (RF-10, RF-13).</li>
      </ol>
    </section>"""

    movil = f"""
    <section class="pantalla" id="p3"><h2 class="titulo-p">Pantalla 3 · Móvil (360 px)</h2>
      <div class="marco movil">
        <header><div><b>Dengue en el Perú</b></div><nav>☰</nav></header>
        <div class="corte"><span>Corte {corte_txt} · CDC</span><span class="aviso">⚠ Preliminar</span></div>
        <div class="kpis dos">
          <div class="kpi"><small>Casos</small><b>{miles(r['casos'])}</b></div>
          <div class="kpi"><small>Fallecidos</small><b>{r['defunciones']}</b></div>
          <div class="kpi"><small>x100 mil</small><b>{miles(r['incidencia'], 1)}</b></div>
          <div class="kpi semaforo"><small>Canal</small><b>{zona_nac}</b></div>
        </div>
        <div class="caja">{svg_mapa(geo_dep, {k: clase(deps.get(k, {}).get("incidencia")) for k in geo_dep}, 320, 360)}
          {leyenda()}<p class="fuente">Toque un departamento para ver su resumen.</p></div>
        <div class="caja"><h3>Buscar mi distrito</h3><div class="buscar">🔍 Escriba su distrito…</div></div>
        <div class="caja"><h3>Casos por semana</h3>{svg_curva(nac_sem, canal_nac, 320, 160, prel)}</div>
      </div>
      <ol class="notas"><li>Una columna, sin desplazamiento horizontal (RNF-04); búsqueda de distrito arriba porque es la
        pregunta más común del ciudadano.</li></ol>
    </section>"""

    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Boceto del tablero</title>
<style>
  body {{ margin: 0; background: #e9e9e9; font: 13px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; color: #111; }}
  .pantalla {{ padding: 24px; display: flex; gap: 20px; align-items: flex-start; }}
  .titulo-p {{ position: absolute; margin: -20px 0 0; font-size: 13px; color: #555; }}
  .marco {{ width: 1280px; background: #fff; border: 1px solid #999; margin-top: 8px; }}
  .marco.movil {{ width: 360px; }}
  header {{ display: flex; justify-content: space-between; align-items: center; padding: 12px 20px; border-bottom: 2px solid #111; }}
  header b {{ font-size: 18px; }} header small {{ display: block; color: #666; }} nav {{ color: #444; }}
  .corte {{ display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 8px 20px; background: #f2f2f2; border-bottom: 1px solid #ccc; font-size: 12px; position: relative; }}
  .aviso {{ border: 1px solid #111; padding: 0 6px; }}
  .sel {{ border: 1px solid #888; padding: 1px 8px; border-radius: 3px; background: #fff; }}
  .kpis {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; padding: 14px 20px; position: relative; }}
  .kpis.dos {{ grid-template-columns: 1fr 1fr; }}
  .kpi {{ border: 1px solid #bbb; padding: 8px 10px; }} .kpi small {{ color: #555; display: block; }}
  .kpi b {{ font-size: 22px; display: block; }} .kpi span {{ font-size: 11px; color: #666; }}
  .semaforo {{ border: 2px solid #111; }} .semaforo b {{ font-size: 16px; }}
  .fila {{ display: flex; gap: 14px; padding: 0 20px 14px; }}
  .caja {{ border: 1px solid #bbb; padding: 10px 12px; position: relative; flex: 1; min-width: 0; }}
  .caja.ancha {{ flex: 1.7; }} .caja.mapa {{ flex: 1.25; }}
  h3 {{ margin: 0 0 8px; font-size: 14px; }}
  .mapa-svg {{ position: relative; }}
  .tooltip {{ position: absolute; left: 200px; top: 130px; background: #fff; border: 2px solid #111; padding: 8px 10px; width: 230px;
             box-shadow: 4px 4px 0 #999; font-size: 12px; }}
  .tooltip .ayuda {{ margin-top: 4px; font-weight: 600; }}
  .leyenda {{ display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: 11px; align-items: center; }}
  .leyenda b {{ width: 100%; }} .leyenda i {{ display: inline-block; width: 18px; height: 10px; margin-right: 4px; border: 1px solid #999; vertical-align: middle; }}
  .fuente {{ font-size: 11px; color: #666; margin: 6px 0 0; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ text-align: left; padding: 4px 6px; border-bottom: 1px solid #ddd; }} th {{ border-bottom: 2px solid #111; }}
  td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .barra {{ height: 8px; background: #777; min-width: 2px; }}
  .relleno {{ border: 1px dashed #888; background: repeating-linear-gradient(45deg, #fafafa 0 8px, #f0f0f0 8px 16px);
             padding: 18px; color: #555; margin-top: 8px; }}
  .migas, .temporada {{ padding: 10px 20px 0; display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }}
  .temporada {{ padding-bottom: 12px; }}
  .buscar {{ border: 1px solid #888; padding: 2px 10px; font-weight: normal; color: #666; }}
  footer {{ border-top: 1px solid #ccc; padding: 10px 20px; font-size: 11px; color: #555; }}
  .etq {{ font-size: 10px; text-anchor: middle; fill: #000; paint-order: stroke; stroke: #fff; stroke-width: 3px; }}
  .eje {{ font-size: 10px; fill: #555; }}
  .nota {{ display: inline-flex; width: 18px; height: 18px; border-radius: 50%; background: #111; color: #fff; font-size: 11px;
          font-weight: 700; align-items: center; justify-content: center; margin-right: 6px; vertical-align: middle; }}
  .notas {{ width: 300px; margin: 8px 0 0; padding: 12px 12px 12px 30px; background: #fff; border: 1px solid #999; font-size: 12px; }}
  .notas li {{ margin-bottom: 6px; }}
</style></head><body>
{pantalla1}{pantalla2}{movil}
</body></html>"""


def capturas() -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navegador = p.chromium.launch(channel="msedge", headless=True)
        pagina = navegador.new_page(viewport={"width": 1660, "height": 900}, device_scale_factor=1)
        pagina.goto((AQUI / "boceto.html").as_uri())
        for i, nombre in ((1, "01_peru"), (2, "02_departamento"), (3, "03_movil")):
            pagina.locator(f"#p{i}").screenshot(path=str(AQUI / f"{nombre}.png"))
        navegador.close()


if __name__ == "__main__":
    (AQUI / "boceto.html").write_text(construir(), encoding="utf-8")
    print("✓ docs/boceto/boceto.html")
    if "--capturas" in sys.argv:
        capturas()
        print("✓ capturas PNG")
