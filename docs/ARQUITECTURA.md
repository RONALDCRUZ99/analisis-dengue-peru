# Arquitectura de datos

> En síntesis: un **pequeño data warehouse** (estilo *lakehouse* ligero) que reúne fuentes públicas, las
> limpia y las une con claves comunes, más una **automatización semanal** que lo llena. Costo: $0.
> No usa servidor de base de datos: archivos Parquet/JSON versionados en GitHub y consultados con DuckDB.
>
> Estado: borrador · 2026-12-30. Se completa al cerrar el plan 4 (automatización) con el diagrama final.

## Flujo

```
Fuentes                 ETL (etl/)               Capas (medallón)                 Consumo
─────────               ──────────               ─────────────────                ───────
CDC-MINSA CSV (manual) ─┐                        bronce  data/raw       privada
Sala situacional PDF  ──┤  extraer → reparar →   plata   data/interim   privada
INEI población        ──┼─ limpiar → calidad →   oro     data/public/oro pública ──→ tablero web (Vercel)
IGN límites           ──┤  geografía/población/                                 ──→ cuaderno (analisis/)
NASA POWER clima      ──┤  clima/niño → oro                                     ──→ modelo (plan 5)
NOAA Niño 1+2         ──┘
                         ▲
                         └── GitHub Actions, una vez por semana (plan 4)
```

## Correspondencia con un data warehouse

| Concepto | En este proyecto | Dónde |
|---|---|---|
| Fuentes | CSV del CDC, PDF de la sala, INEI, IGN, NASA POWER, NOAA | [PLAN-0](PLAN-0.md) |
| ETL | Descarga con huella SHA-256, reparación del CSV, limpieza, validación | `etl/` · [PLAN-1](PLAN-1.md) |
| Staging | **Bronce**: archivos tal como llegan (privado, fuera de git) | `data/raw` |
| Zona limpia | **Plata**: casos limpios, todavía por caso (privado, fuera de git) | `data/interim` |
| Data marts | **Oro**: agregados listos para el tablero (público) | `data/public/oro` |
| Calidad | Reglas R00–R13 y cuadre con los totales oficiales del CDC | [CALIDAD](CALIDAD.md) |
| Diccionario | Campos, tipos y supresión de cada archivo publicado | [DICCIONARIO](DICCIONARIO.md) |
| Linaje | Origen, fecha, tamaño y SHA-256 de cada fuente | `data/public/fuentes.json` |
| Decisiones | Por qué se eligió cada criterio | [DECISIONES](DECISIONES.md) |
| Carga programada | GitHub Actions semanal; si fallan pruebas o calidad, no publica | plan 4 |

## Modelo dimensional

**Claves compartidas:** `ubigeo` (lugar) y `anio` + `semana` epidemiológica (tiempo, OPS: domingo a sábado).

| Tipo | Tabla | Grano |
|---|---|---|
| Dimensión | Territorio: departamento › provincia › distrito (IGN) | ubigeo |
| Dimensión | Tiempo: año › semana epidemiológica | año-semana |
| Dimensión | Población (INEI, desde 2018) | ubigeo-año |
| Dimensión | Persona: curso de vida y sexo (solo agregado) | departamento-año |
| Hecho | Casos de dengue (forma clínica, tipo de diagnóstico) | ubigeo-semana |
| Hecho | Clima: lluvia y temperatura (NASA POWER) | provincia-semana |
| Hecho | Mar: índice Niño 1+2 (NOAA) | semana |
| Hecho | Sala situacional: casos, fallecidos (CDC) | departamento-semana del año en curso |

**Diferencia con un warehouse empresarial:** allí la capa oro suele ser un esquema estrella en un servidor
(Snowflake, SQL Server). Aquí el oro se publica como agregados precalculados en JSON: es más rápido para
un tablero web estático, cuesta $0 y nunca expone casos individuales (Ley 29733, D-005, D-012).

## Seguridad y privacidad

- Microdatos solo en bronce y plata, fuera de git. Lo público son agregados.
- Sin `localidad`; edad y sexo solo por departamento y año; celdas de 1–4 casos suprimidas («<5»).
- Sin secretos: todas las fuentes son públicas; el tablero no tiene backend ni base de datos expuesta.

## Escala y operación (propuesta, 2026-12-30)

**Cuántos usuarios soporta.** El tablero es estático y lo sirve una CDN, así que la concurrencia no es el
límite: miles de visitas a la vez reciben archivos ya hechos. El límite es la **cuota mensual** del plan gratuito.

| Hosting gratuito | Límite que importa | Visitas al mes (≈ 20 peticiones y 400 KB por visita) | Si se supera |
|---|---|---|---|
| Vercel Hobby | 1 M peticiones y 100 GB al mes | ≈ 50 000 | Pausa el proyecto (hasta ~30 días) |
| Cloudflare Pages Free | Estáticos ilimitados; 500 compilaciones al mes | Sin tope por tráfico | — |

Riesgo: en una epidemia con cobertura de prensa el tráfico sube justo cuando el tablero más se necesita.

**Cadencia de actualización.**

| Tarea (GitHub Actions) | Cuándo | Fuente |
|---|---|---|
| Diaria | Lunes a viernes, después del corte de las 08:00 | Sala diaria del CDC (año en curso) |
| Semanal | Tras la publicación de la sala de metaxénicas | Sala semanal (2021–2026), clima NASA, mar NOAA |
| Bajo demanda | Cuando el CDC publique una base nueva | CSV histórico (descarga manual) |

**Mejoras de arquitectura.**
1. Clima de Open-Meteo calculado una vez al día por la tarea diaria y publicado como archivo estático,
   en vez de que cada visitante consulte la API (sin dependencia en vivo ni cuota por visitante, CSP más estricta).
2. Datos partidos por departamento y cargados bajo demanda; pocos archivos por visita.
3. Barrera de calidad: si una descarga falla o no cuadra, se publica lo último bueno y se abre un aviso (issue).
4. Aviso de frescura en el tablero si el último corte tiene más de 3 días hábiles.
5. Git guarda solo el estado vigente de la capa oro; las instantáneas diarias, como series acumuladas
   compactas, para que el repositorio no crezca sin control.

## Pendiente de documentar

- Diagrama final con el flujo de GitHub Actions y Vercel (plan 4).
- Contrato de datos del tablero: qué archivo oro lee cada vista (plan 3).
