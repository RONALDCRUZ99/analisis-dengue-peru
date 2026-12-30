# Diccionario de datos públicos

> Generado por `python -m etl.oro`. Archivos en `data/public/oro/` con formato
> `{"columnas": [...], "filas": [[...]]}`. Fuente de casos: CDC-MINSA; población: INEI; mapa: IGN.

## anual.json · 8,462 filas · 615.4 KB

| Campo | Tipo | Descripción |
|---|---|---|
| `nivel` | texto | departamento, provincia o distrito |
| `ubigeo` | texto | código INEI de 6 dígitos (departamento: XX0000, provincia: XXXX00) |
| `ubigeo_mapa` | texto | código del polígono en el mapa (Mazamari y Pangoa → 120699, D-010) |
| `nombre` | texto | nombre oficial del IGN (o del INEI si el distrito no tiene polígono) |
| `anio` | entero | año epidemiológico |
| `casos` | entero | casos notificados (confirmados + probables); null si está suprimido |
| `confirmados` | entero | casos confirmados (tipo_dx = C) |
| `probables` | entero | casos probables (tipo_dx = P) |
| `sin_alarma` | entero | dengue sin signos de alarma (CIE-10 A97.0) |
| `con_alarma` | entero | dengue con signos de alarma (A97.1) |
| `graves` | entero | dengue grave (A97.2) |
| `poblacion` | entero | población INEI al 30 de junio; null antes de 2018 |
| `incidencia` | decimal | casos por 100 000 habitantes; null antes de 2018 |

## semanal_departamento.json · 17,077 filas · 706.7 KB

| Campo | Tipo | Descripción |
|---|---|---|
| `ubigeo_dep` | texto | código de departamento (2 dígitos); '00' = Perú |
| `anio` | entero | año epidemiológico |
| `semana` | entero | semana epidemiológica 1–53 (domingo a sábado) |
| `inicio` | fecha | domingo en que empieza la semana epidemiológica |
| `casos` | entero | casos notificados (confirmados + probables); null si está suprimido |
| `confirmados` | entero | casos confirmados (tipo_dx = C) |
| `probables` | entero | casos probables (tipo_dx = P) |
| `sin_alarma` | entero | dengue sin signos de alarma (CIE-10 A97.0) |
| `con_alarma` | entero | dengue con signos de alarma (A97.1) |
| `graves` | entero | dengue grave (A97.2) |

## semanal_provincia.json · 18,292 filas · 381.3 KB

| Campo | Tipo | Descripción |
|---|---|---|
| `ubigeo_prov` | texto | código de provincia (4 dígitos) |
| `anio` | entero | año epidemiológico |
| `semana` | entero | semana epidemiológica 1–53 (domingo a sábado) |
| `casos` | entero | casos notificados (confirmados + probables); null si está suprimido |
| `graves` | entero | dengue grave (A97.2) |

## perfil_departamento.json · 3,931 filas · 138.1 KB

| Campo | Tipo | Descripción |
|---|---|---|
| `ubigeo_dep` | texto | código de departamento (2 dígitos); '00' = Perú |
| `anio` | entero | año epidemiológico |
| `curso_vida` | texto | nino (0–11), adolescente (12–17), joven (18–29), adulto (30–59), adulto_mayor (60+) |
| `sexo` | texto | M o F |
| `casos` | entero | casos notificados (confirmados + probables); null si está suprimido |
| `suprimido` | lógico | true si había de 1 a 4 casos y se ocultó el valor |

## Archivos de otros pasos

### clima_semanal_provincia.json (`etl.clima`, NASA POWER, desde 2018)

| Campo | Tipo | Descripción |
|---|---|---|
| `ubigeo_prov` | texto | provincia (4 dígitos); clima en su punto central |
| `anio`, `semana` | entero | semana epidemiológica |
| `lluvia_mm` | decimal | lluvia total de la semana (mm) |
| `temp_media`, `temp_max`, `temp_min` | decimal | temperatura a 2 m, promedio semanal de los valores diarios (°C) |
| `humedad` | decimal | humedad relativa a 2 m, promedio semanal (%) |
| `dias_con_dato` | entero | días con dato en la semana (< 7 = semana incompleta) |

El histórico completo 2000→hoy está en `data/public/clima_semanal_provincia.parquet` (incluye `inicio`).

### sala_actual.json (`etl.sala`, sala situacional del CDC, año en curso)

| Campo | Descripción |
|---|---|
| `resumen` | `anio`, `semana`, `casos_acumulados`, `casos_semana`, `defunciones` (`_relacionadas`, `_en_investigacion`) |
| `resumen_es_de_esta_semana` | false si el PDF de la última semana no se pudo leer y se muestra el anterior |
| `departamentos` | por departamento: casos, casos de la semana, incidencia, formas clínicas, defunciones, letalidad (%) |
| `departamentos_semana` | semana de la última tabla por departamento que pasó la validación (D-013) |
| `avisos` | qué no se pudo leer o validar esta semana |

### sala_historial.json

Una fila por semana leída: `anio, semana, casos_acumulados, casos_semana, defunciones,
defunciones_relacionadas, defunciones_en_investigacion` (nacional).
