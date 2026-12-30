"""Genera y ejecuta analisis/02_exploratorio.ipynb (plan 2) y guarda las figuras en docs/figuras/.

El cuaderno se escribe desde aquí (y no a mano) para que sea reproducible y revisable en git:
cada celda de texto explica qué se hace y por qué; cada celda de código lee solo la capa oro.

Uso: python -m analisis.crear_cuaderno
"""
from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parent.parent
CUADERNO = RAIZ / "analisis" / "02_exploratorio.ipynb"

md = nbformat.v4.new_markdown_cell
code = nbformat.v4.new_code_cell

CELDAS = [
    md("""# Dengue en el Perú · análisis exploratorio (plan 2)

Este cuaderno responde con datos las preguntas del [plan 0](../docs/PLAN-0.md). Lee **solo la capa oro**
(`data/public/oro`), que no tiene datos personales: cualquiera puede repetirlo desde GitHub.

Fuentes: casos CDC-MINSA (2000–2025, datos abiertos) · población INEI · clima NASA POWER · mar NOAA (Niño 1+2).
Los indicadores se calculan en `analisis/indicadores.py` (el mismo código que usa la carga semanal)."""),
    code("""import statistics as st
from pathlib import Path
import matplotlib.pyplot as plt
from analisis.indicadores import cargar, series_semanales, anios_epidemicos

FIG = Path('../docs/figuras'); FIG.mkdir(parents=True, exist_ok=True)
# Paleta de la guía de visualización: azul para una serie, naranja para la segunda; estados reservados
AZUL, NARANJA, TINTA, GRIS = '#257de0', '#f47230', '#191919', '#666666'
ESTADO = {'exito': '#0aac23', 'seguridad': '#fbb315', 'alerta': '#f18a59', 'epidemia': '#dc3c3d'}
plt.rcParams.update({'figure.dpi': 110, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#cccccc', 'axes.labelcolor': GRIS, 'xtick.color': GRIS, 'ytick.color': GRIS,
                     'axes.grid': True, 'grid.color': '#eeeeee', 'grid.linewidth': 0.8, 'font.size': 10})
NOMBRES = {l.split(',')[0][:2]: l.split(',')[2] for l in Path('../data/public/territorio.csv').read_text(encoding='utf-8').splitlines()[1:]
           if l.split(',')[1] == 'departamento'}
NOMBRES['00'] = 'Perú'
series = series_semanales()"""),

    md("""## 2.1 · ¿Cómo ha evolucionado el dengue?

Casos notificados por año en el Perú. En naranja, los años que la regla del canal endémico marca como
**epidémicos** (Tukey en escala logarítmica sobre los años previos no epidémicos; ver
[D-015](../docs/DECISIONES.md))."""),
    code("""anual = {a: sum(s) for a, s in series['00'].items()}
epid = anios_epidemicos(series['00'])
fig, ax = plt.subplots(figsize=(9, 3.6))
anios = sorted(anual)
ax.bar(anios, [anual[a] for a in anios], color=[NARANJA if epid[a] else AZUL for a in anios], width=0.8)
for a in anios:
    if epid[a]:
        ax.annotate(f'{anual[a]:,}'.replace(',', ' '), (a, anual[a]), ha='center', va='bottom', fontsize=8, color=TINTA)
ax.set_title('Casos de dengue por año, Perú 2000–2025 (naranja = año epidémico)', loc='left', color=TINTA)
ax.yaxis.set_major_formatter(lambda v, _: f'{v/1000:.0f} mil')
fig.tight_layout(); fig.savefig(FIG / '21_casos_anuales.png'); plt.show()
print('Años epidémicos:', [a for a in anios if epid[a]])"""),
    md("""**Hallazgo.** El dengue no solo sube y baja: crece. Las tres epidemias detectadas (2017, 2023, 2024)
coinciden con las registradas; 2023 y 2024 superaron los 250 mil casos cada una, casi 4 veces el récord
anterior (2017)."""),

    md("""## 2.2 · ¿Cuándo es la temporada en cada departamento?

Para cada año con al menos 50 casos se mide la semana en que se llega al 10 % de los casos del año
(inicio), al 50 % (mitad) y al 90 % (fin); se muestra la mediana entre años (2010–2025)."""),
    code("""est = sorted(cargar('estacionalidad.json'), key=lambda r: r['se_mitad'])
fig, ax = plt.subplots(figsize=(8, 0.32 * len(est) + 1))
for i, r in enumerate(est):
    ax.plot([r['se_inicio'], r['se_fin']], [i, i], color=AZUL, lw=2, solid_capstyle='round')
    ax.plot(r['se_pico'], i, 'o', color=AZUL, ms=7, mec='white', mew=2)
ax.set_yticks(range(len(est)), [NOMBRES.get(r['ubigeo_dep'], r['ubigeo_dep']) for r in est])
ax.set_xlabel('Semana epidemiológica (línea: del 10 % al 90 % de los casos · punto: semana pico típica)')
ax.set_xlim(0, 53); ax.set_title('Temporada típica del dengue por departamento, 2010–2025', loc='left', color=TINTA)
fig.tight_layout(); fig.savefig(FIG / '22_temporada.png'); plt.show()"""),
    md("""**Hallazgo.** En la costa la temporada es corta y concentrada (Piura: del 10 % en la SE 11 al 90 % en la
SE 31, pico en la SE 18, inicios de mayo). En la selva (Loreto, San Martín, Ucayali) el dengue está casi
todo el año: el 10 % llega en las primeras semanas y el 90 % recién al final."""),

    md("""## 2.3 · Canal endémico: ¿una semana está por encima de lo normal?

Método de cuartiles de la OPS: para cada semana, los casos de los años base (7 previos, sin epidémicos)
dan Q1, mediana y Q3. Zonas: **éxito** (< Q1), **seguridad** (Q1–mediana), **alerta** (mediana–Q3),
**epidemia** (> Q3). Ejemplo: Piura y Perú en 2025, último año completo del CSV oficial."""),
    code("""canal = cargar('canal_endemico.json')
fig, ejes = plt.subplots(1, 2, figsize=(11, 3.8))
for ax, dep in zip(ejes, ('00', '20')):
    filas = [r for r in canal if r['ubigeo_dep'] == dep and r['anio'] == 2025]
    se = [r['semana'] for r in filas]
    q1, q2, q3 = ([r[k] for r in filas] for k in ('q1', 'mediana', 'q3'))
    tope = max(max(q3), max(r['casos'] for r in filas)) * 1.15
    ax.fill_between(se, 0, q1, color=ESTADO['exito'], alpha=.25, lw=0)
    ax.fill_between(se, q1, q2, color=ESTADO['seguridad'], alpha=.30, lw=0)
    ax.fill_between(se, q2, q3, color=ESTADO['alerta'], alpha=.30, lw=0)
    ax.fill_between(se, q3, tope, color=ESTADO['epidemia'], alpha=.12, lw=0)
    ax.plot(se, [r['casos'] for r in filas], color=TINTA, lw=2, label='Casos 2025')
    ax.set_ylim(0, tope); ax.set_xlim(1, 52)
    ax.set_title(f"{NOMBRES[dep]} 2025 · base {filas[0]['anios_base']}", loc='left', color=TINTA, fontsize=10)
    ax.set_xlabel('Semana epidemiológica')
from matplotlib.patches import Patch
zonas = [Patch(color=ESTADO[z], alpha=a, label=nombre) for z, nombre, a in
         (('epidemia', 'Epidemia', .25), ('alerta', 'Alerta', .5), ('seguridad', 'Seguridad', .5), ('exito', 'Éxito', .4))]
ejes[1].legend(handles=[plt.Line2D([], [], color=TINTA, lw=2, label='Casos 2025'), *zonas], frameon=False,
               loc='upper right', fontsize=8)
fig.suptitle('Canal endémico (OPS, cuartiles)', x=0.01, ha='left', color=TINTA)
fig.tight_layout(); fig.savefig(FIG / '23_canal_endemico.png'); plt.show()"""),
    md("""**Hallazgo.** 2025 empezó en zona de epidemia (arrastre de la epidemia de 2024) y bajó a lo esperado
desde mediados de año. **Limitación:** si la enfermedad se expande a zonas donde antes casi no había (Lima),
la base es baja y cualquier aumento sale «epidemia»; el tablero lo explicará."""),

    md("""## 2.4 · ¿La lluvia y la temperatura anticipan los casos?

Por provincia (2018–2025, provincias con ≥ 500 casos): se quita a casos y clima su promedio de cada semana
del año (**anomalías**) y se mide la correlación entre el clima de hace *k* semanas y los casos de hoy, para
*k* = 0…12. Sin quitar la estación, todo «correlaciona» solo porque ambos suben en verano."""),
    code("""rc = cargar('rezago_clima.json')
fig, ax = plt.subplots(figsize=(8, 3.6))
for var, color, nombre in (('temp_media', NARANJA, 'Temperatura'), ('lluvia_mm', AZUL, 'Lluvia')):
    curvas = [r['curva_r_0a12'] for r in rc if r['variable'] == var]
    mediana = [st.median(c[k] for c in curvas if c[k] is not None) for k in range(13)]
    ax.plot(range(13), mediana, color=color, lw=2, marker='o', ms=5, mec='white', label=nombre)
    k = max(range(13), key=lambda i: mediana[i])
    ax.annotate(f'{nombre}: r = {mediana[k]:.2f} a {k} sem.', (k, mediana[k]), xytext=(5, 6),
                textcoords='offset points', fontsize=8, color=TINTA)
ax.axhline(0, color='#bbbbbb', lw=1)
ax.set_xlabel('Rezago: semanas entre el clima y los casos'); ax.set_ylabel('Correlación (mediana de provincias)')
ax.set_title('Clima de hace k semanas vs. casos de hoy (anomalías, 71 provincias)', loc='left', color=TINTA)
ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / '24_rezago_clima.png'); plt.show()
norte = [r for r in rc if r['variable'] == 'lluvia_mm' and r['ubigeo_prov'][:2] in ('20', '14', '24')]
print('Lluvia en Piura, Lambayeque y Tumbes: rezago mediano', st.median(r['mejor_rezago'] for r in norte),
      'semanas · r mediano', round(st.median(r['r'] for r in norte), 2))"""),
    md("""**Hallazgo.** La **temperatura** es la señal más consistente: los periodos más cálidos de lo normal vienen
con más dengue (correlación moderada, ~0,30, en 53 de 71 provincias r > 0,2). Pero la curva es **plana**
de 0 a 12 semanas: la anomalía de temperatura dura semanas, así que no se puede fijar un rezago exacto.
La **lluvia** no anticipa los casos a nivel nacional (r ≈ 0); en la costa norte, que es seca, aparece una
señal débil (r ≈ 0,15–0,22) con 8 a 12 semanas de rezago. **Correlación no es causalidad:** estas señales
se probarán como predictores en el plan 5, comparándolas contra un modelo sin clima."""),

    md("""## 2.5 · ¿El mar caliente frente a Piura anuncia epidemias en la costa norte?

Índice **Niño 1+2** (NOAA): anomalía de la temperatura del mar frente a Tumbes, Piura y Lambayeque.
Arriba, el mar; abajo, los casos semanales de la costa norte (Tumbes, Piura, Lambayeque, La Libertad).
Dos gráficos con su propio eje, no uno con dos ejes."""),
    code("""nino = cargar('nino12_semanal.json')
historial = cargar('sala_historial.json')
costa = ('24', '20', '14', '13')
semanas = sorted({(a, se) for d in costa for a, s in series[d].items() for se in range(1, 53)})
casos = [sum(series[d].get(a, [0] * 53)[se - 1] for d in costa) for a, se in semanas]
x = [a + (se - 1) / 52 for a, se in semanas]
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True, gridspec_kw={'height_ratios': [1, 1.3]})
xn = [f['anio'] + (f['semana'] - 1) / 52 for f in nino]
ax1.fill_between(xn, 0, [max(f['nino12_anomalia'], 0) for f in nino], color=NARANJA, lw=0)
ax1.fill_between(xn, 0, [min(f['nino12_anomalia'], 0) for f in nino], color='#bbbbbb', lw=0)
ax1.set_ylabel('Mar: anomalía °C'); ax1.set_title('Mar frente al norte (Niño 1+2) y dengue en la costa norte (casos: CSV oficial, hasta 2025)', loc='left', color=TINTA)
ultimo = nino[-1]; ax1.annotate(f"{ultimo['nino12_anomalia']:+.1f} °C (SE {ultimo['semana']}-{ultimo['anio']})",
                               (xn[-1], ultimo['nino12_anomalia']), xytext=(-110, -4), textcoords='offset points', fontsize=8, color=TINTA)
ax2.plot(x, casos, color=AZUL, lw=1.2)
ax2.set_ylabel('Casos por semana'); ax2.set_xlim(2000, 2027)
for anio, etiqueta in ((2017, 'Niño costero 2017'), (2023, 'Niño costero 2023')):
    ax2.annotate(etiqueta, (anio + .25, max(c for xi, c in zip(x, casos) if anio <= xi < anio + 1)), fontsize=8, color=TINTA,
                 xytext=(-80, -2), textcoords='offset points')
fig.tight_layout(); fig.savefig(FIG / '25_nino_costero.png'); plt.show()
for r in cargar('rezago_nino.json'):
    print(f"{NOMBRES[r['ubigeo_dep']]:12} mejor rezago {r['mejor_rezago']:2} semanas · r = {r['r']}")"""),
    md("""**Hallazgo.** Las dos grandes epidemias de la costa norte (2017 y 2023) llegaron tras un calentamiento
fuerte del mar (Niño costero: +2,3 °C y +3,5 °C). La correlación entre la anomalía del mar y los casos es
de 0,34 a 0,50, con 6 a 11 semanas de rezago. **A fines de 2026 la anomalía llega a +5 / +6 °C, la más alta
de toda la serie desde 2000.** Esto es una señal para las autoridades, no un pronóstico: el plan 5 medirá
cuánto anticipa de verdad. (La anomalía del mar cambia lento y se parece a sí misma semana a semana, así
que el rezago exacto es poco preciso.)"""),

    md("""## 2.6 · Distritos chicos y tasas engañosas

La incidencia de un distrito pequeño es inestable: 3 casos en 200 habitantes son 1 500 por 100 000. El
**suavizado bayesiano empírico** acerca la tasa de cada distrito a la de su departamento, más cuanto menos
población tiene. Se compara la tasa cruda con la suavizada (2018–2025)."""),
    code("""eb = [r for r in cargar('incidencia_suavizada.json') if r['casos'] > 0]
fig, ax = plt.subplots(figsize=(6, 4.6))
ax.scatter([r['incidencia'] for r in eb], [r['incidencia_suavizada'] for r in eb],
           c=[r['peso_propio'] for r in eb], cmap='Blues', vmin=0, vmax=1, s=12, edgecolors='none')
tope = max(r['incidencia'] for r in eb); ax.plot([0, tope], [0, tope], color='#bbbbbb', lw=1)
ax.set_xlabel('Incidencia cruda (por 100 000)'); ax.set_ylabel('Incidencia suavizada')
ax.set_title('Cruda vs. suavizada por distrito y año (más claro = menos peso propio)', loc='left', color=TINTA, fontsize=10)
fig.tight_layout(); fig.savefig(FIG / '26_suavizado.png'); plt.show()
cambian = [r for r in eb if r['peso_propio'] < 0.5]
print(f'{len(cambian)} de {len(eb)} distritos-año con casos cambian mucho (peso propio < 0,5)')"""),
    md("""**Hallazgo.** Casi todos los puntos están sobre la diagonal: con epidemias tan grandes, la mayoría de
distritos tiene casos suficientes para confiar en su tasa. Solo 57 de 3 165 distritos-año cambian mucho
(lugares muy pequeños). Llipata (Palpa, Ica), la tasa más alta de 2024 (9 096 por 100 000), **no** es un
artefacto: tuvo 172 casos. El tablero mostrará la tasa suavizada y siempre los casos al lado."""),

    md("""## 2.7 · ¿A quién afecta?

Casos por curso de vida y sexo (por departamento y año, con supresión de celdas < 5). No hay población por
edad en las fuentes usadas, así que se muestran proporciones de casos, no tasas."""),
    code("""perfil = [r for r in cargar('perfil_departamento.json') if r['casos'] is not None and r['anio'] >= 2018]
orden = ['nino', 'adolescente', 'joven', 'adulto', 'adulto_mayor']
etiquetas = ['Niños 0–11', 'Adolescentes 12–17', 'Jóvenes 18–29', 'Adultos 30–59', 'Adultos mayores 60+']
total = sum(r['casos'] for r in perfil)
fig, ax = plt.subplots(figsize=(8, 3.2))
for j, (sexo, color, nombre) in enumerate((('F', AZUL, 'Mujeres'), ('M', NARANJA, 'Hombres'))):
    valores = [100 * sum(r['casos'] for r in perfil if r['curso_vida'] == c and r['sexo'] == sexo) / total for c in orden]
    ax.barh([i + (0.2 if j else -0.2) for i in range(5)], valores, height=0.38, color=color, label=nombre)
ax.set_yticks(range(5), etiquetas); ax.invert_yaxis(); ax.set_xlabel('% de los casos 2018–2025')
ax.set_title('Casos por curso de vida y sexo, Perú 2018–2025', loc='left', color=TINTA); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(FIG / '27_perfil.png'); plt.show()"""),
    md("""**Hallazgo.** Los adultos de 30 a 59 años concentran la mayor parte de los casos (38 %). Entre niños y
adolescentes hay más casos en hombres; desde los 18 años, en mujeres (el Aedes pica sobre todo de día,
dentro y cerca de la casa: una hipótesis, no algo que estos datos prueben). Sin población por edad no se
puede decir qué grupo tiene más **riesgo**; queda como pendiente."""),

    md("""## Resumen para el tablero

| Indicador | Archivo | Uso |
|---|---|---|
| Canal endémico por departamento | `oro/canal_endemico.json` | semáforo «¿está por encima de lo normal?» |
| Temporada típica | `oro/estacionalidad.json` | «la temporada en Piura suele ir de marzo a julio» |
| Rezago del clima | `oro/rezago_clima.json` | «la temperatura de hace 3 semanas…» |
| Mar Niño 1+2 | `oro/nino12_semanal.json` | alerta de Niño costero |
| Incidencia suavizada | `oro/incidencia_suavizada.json` | color del mapa por distrito |

Hallazgos con su limitación: [docs/HALLAZGOS.md](../docs/HALLAZGOS.md)."""),
]


def main() -> None:
    nb = nbformat.v4.new_notebook(cells=CELDAS, metadata={"language_info": {"name": "python"}})
    NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(CUADERNO.parent)}}).execute()
    nbformat.write(nb, CUADERNO)
    print(f"cuaderno ejecutado: {CUADERNO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
