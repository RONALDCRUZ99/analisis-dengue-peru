# Plan 1 · ETL (extraer, transformar, cargar)

> Objetivo: convertir las fuentes oficiales en datos limpios, validados y agregados, listos para el
> tablero, con un proceso que cualquiera pueda volver a correr y obtener los mismos números.
>
> Estado: ✅ cerrado · 2026-12-29 → 2026-12-30

## Herramientas y por qué

| Herramienta | Para qué | Por qué esta |
|---|---|---|
| Python 3.12+ | Orquestar el proceso | Estándar en analítica; corre igual en tu PC y en GitHub Actions |
| **DuckDB** | Leer el CSV de 118 MB y transformarlo con SQL | Base analítica embebida: sin servidor, rapidísima con CSV/Parquet, y se trabaja en SQL |
| Parquet | Formato intermedio (columnar, comprimido, con tipos) | Estándar abierto de datos analíticos; 5–10× más liviano que CSV |
| pytest | Pruebas del ETL | Que un cambio no rompa los números sin darnos cuenta |
| ruff | Estilo y errores de código | Un solo comando, rápido |

## Capas de datos (patrón medallón)

```
data/raw/       BRONCE  · archivos tal cual llegan de la fuente (NO se suben a git: microdatos)
data/interim/   PLATA   · limpios y tipados, todavía por caso (NO se suben a git)
data/public/    ORO     · agregados sin datos personales → esto lee la web (SÍ se sube)
```

## Pasos

| # | Paso | Resultado | Estado |
|---|---|---|---|
| 1.1 | Entorno reproducible: `.venv`, `requirements.txt` con versiones fijas | Mismo entorno en cualquier PC | ✅ |
| 1.2 | Extracción del CSV histórico con **manifiesto** (URL, fecha, tamaño, SHA-256) | Linaje: sabemos de dónde y cuándo vino cada dato | ✅ |
| 1.3a | Reparar el CSV (comas y comillas rotas en `localidad`) y quitar `localidad` | 1 065 274 filas, 0 perdidas | ✅ |
| 1.3 | Plata: tipos, edad en años, ubigeo de 6 dígitos, inicio de la SE, curso de vida | `data/interim/casos.parquet` (8,2 MB) | ✅ |
| 1.4 | Calidad: 14 reglas ISO/IEC 25012 con informe (aprobado; 3 avisos) | `data/public/calidad.json` + [CALIDAD.md](CALIDAD.md) | ✅ |
| 1.5 | Geografía: límites IGN (HDX) y cruce por ubigeo | 99,83 % de casos con polígono; 10 distritos nuevos en su provincia → [GEOGRAFIA.md](GEOGRAFIA.md) | ✅ |
| 1.6 | Población INEI por distrito 2018–2026 (denominador de la incidencia) | 1 892 distritos, jerarquía sin diferencias → [POBLACION.md](POBLACION.md) | ✅ |
| 1.7 | Oro: agregados públicos con supresión de celdas pequeñas y conciliación | 4 archivos JSON (~1,8 MB) + metadatos → [DICCIONARIO.md](DICCIONARIO.md) | ✅ |
| 1.8 | Año en curso: sala situacional semanal (PDF) → resumen nacional semanal y tabla por departamento validada (D-013) | `oro/sala_actual.json` + historial semanal | ✅ |
| 1.9 | Clima histórico (NASA POWER) por provincia en semanas epidemiológicas, incremental (D-014) | `clima_semanal_provincia.parquet` + `oro/clima_semanal_provincia.json` | ✅ |
| 1.10 | Pruebas + [DICCIONARIO.md](DICCIONARIO.md) + [DECISIONES.md](DECISIONES.md) | Documentación completa (21 pruebas) | ✅ |

## Cómo correrlo

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows (en Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
# 1.2 · El CSV del CDC se descarga a mano (ver DECISIONES D-002):
#       https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue
#       → guárdalo como data/raw/cdc_dengue.csv
python -m etl.extraer         # verifica y registra su huella en data/public/fuentes.json
python -m etl.reparar         # 1.3a corrige filas rotas y quita la localidad
python -m etl.limpiar         # 1.3  genera la capa plata
python -m etl.calidad         # 1.4  valida; si falla una regla «error», se detiene
python -m etl.geografia       # 1.5  baja el mapa del IGN (HDX) y cruza los casos por ubigeo
python -m etl.poblacion       # 1.6  población INEI por distrito y año, con validación jerárquica
python -m etl.oro             # 1.7  agregados públicos (data/public/oro) y diccionario
python -m etl.sala            # 1.8  última sala situacional del CDC (resumen + departamentos validados)
python -m etl.clima           # 1.9  clima semanal por provincia (primera vez ~12 min; luego incremental)
python -m pytest -q           # pruebas
```

## Lo aprendido

- **Perfilar antes de confiar:** el CSV oficial traía comas y comillas rotas; sin revisarlo, el modo
  «flexible» habría perdido filas en silencio.
- **Toda limpieza se prueba:** cada caso raro real quedó como prueba automática.
- **Las reglas de calidad también se equivocan:** R13 decía que casi todo era duplicado; el número
  absurdo delató el error en la regla. Un resultado imposible es una pista, no una conclusión.
- **Respetar a la fuente:** si un portal no admite programas, se descarga a mano y se documenta.
- **Toda fuente se valida contra otra:** los totales de Piura coincidieron con el PDF del CDC; la población
  del INEI cuadra en su jerarquía; la tabla del PDF solo se acepta si suma el total nacional.
- **Una fuente frágil se trata como frágil:** el PDF del CDC cambia de formato; es mejor mostrar el último
  dato válido con su fecha que un número mal leído.
- **Privacidad por diseño:** la dirección se descarta al inicio, y hay pruebas que impiden publicar campos
  personales o celdas pequeñas.
- **Incremental y respetuoso:** solo se descarga lo que cambió, con pausas e identificación honesta.

## Resultado del plan

| Capa | Contenido |
|---|---|
| Bronce (privada) | CSV del CDC, mapa IGN, población INEI, PDF semanal |
| Plata (privada) | 1 065 274 casos limpios, sin dirección |
| Oro (pública) | anual, semanal, perfil, sala 2026, clima, territorio, población, calidad y linaje |

Siguiente: **plan 2 · análisis exploratorio** (estacionalidad, canal endémico, clima y rezago).

