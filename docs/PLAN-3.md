# Plan 3 · Diseño y tablero web

> Objetivo: un tablero web público, rápido y accesible, con el mapa del Perú, que responda P1–P3 para
> autoridades y ciudadanos. No se inventa diseño: se siguen los referentes oficiales y los estándares.
>
> Estado: 🔄 en curso · 2026-12-30

## 3.1 Referentes (qué muestran los tableros oficiales)

| Referente | Qué tomamos |
|---|---|
| [OPS · PLISA, dengue](https://www3.paho.org/data/index.php/en/dengue.html) | Indicadores estándar: casos, incidencia por 100 000, graves, fallecidos, letalidad, serotipos; nivel regional → país → subnacional |
| [OPS · informes de situación](https://www.paho.org/sites/default/files/2026/10/2026-cde-dengue-sitrep-americas-epi-week-37-oct.pdf) | Aviso de «datos preliminares», corte por semana epidemiológica, curva epidémica |
| [OMS · vigilancia global](https://www.who.int/publications/i/item/who-wer10140-285-289) | Serie mensual comparable entre países; fecha de actualización visible |
| [CDC Perú · salas de situación](https://www.dge.gob.pe/portalnuevo/sala-de-situacion/) | Canal endémico, casos por departamento, formas clínicas, fallecidos; el formato que ya conocen las autoridades |
| [LSHTM · OpenDengue / Global Dengue Observatory](https://www.lshtm.ac.uk/newsevents/news/2026/first-global-early-warning-system-dengue-launches) | Alerta temprana con clima; separar dato observado de proyección |
| [El Peruano · mapa por distrito](https://elperuano.pe/noticia/310327-mapa-del-dengue-en-el-peru-cuantos-casos-se-han-registrado-en-tu-distrito-consulta-aqui) | Lo que busca el ciudadano: «¿cuántos casos hay en mi distrito?» |

**Patrón común:** fecha de corte siempre visible · curva por semana epidemiológica · mapa coroplético de
incidencia · tabla descargable · aviso de datos preliminares · fuente citada.

## Estándares que aplicamos

- **Accesibilidad:** WCAG 2.2 AA (contraste, teclado, foco visible, lector de pantalla, tabla equivalente a cada gráfico).
- **Visualización:** mapa coroplético de **incidencia** (no de casos brutos) en una sola gama de color; el
  semáforo del canal endémico con color + ícono + texto; nunca doble eje; leyenda con la fecha de corte.
- **Rendimiento:** web estática, carga útil en 3G; mapa simplificado (TopoJSON).
- **Seguridad:** OWASP — sin backend ni base de datos expuesta, cabeceras de seguridad (CSP), sin cookies ni rastreo.
- **Honestidad del dato:** «casos notificados», preliminares, y la proyección (plan 5) separada de lo observado.

## Pasos

| # | Paso | Estado |
|---|---|---|
| 3.1 | Referentes y estándares | ✅ |
| 3.2 | [Requisitos (RF/RNF) y contrato de datos](REQUERIMIENTOS-TABLERO.md) | ✅ borrador |
| 3.3 | **[Boceto en blanco y negro](boceto/) → aprobación del usuario antes de programar** | ✅ aprobado |
| 3.4 | Mapa: geometría IGN simplificada a TopoJSON (`python -m etl.mapa`) | ✅ |
| 3.5 | Tablero en `web/`: Perú → departamento (25 páginas) → provincias y distritos; descargas CSV y Excel | ✅ |
| 3.6 | Clima y casos apilados (NASA POWER); pronóstico Open-Meteo precalculado en la tarea diaria | 🔄 pronóstico pendiente |
| 3.7 | Pruebas: accesibilidad, rendimiento 3G, seguridad, cifras contra la capa oro | |
| 3.8 | Despliegue en Vercel (con permiso) | |
