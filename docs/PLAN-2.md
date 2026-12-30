# Plan 2 · Análisis exploratorio (EDA)

> Objetivo: responder con datos las preguntas P1–P3 del plan 0 y producir los indicadores que el tablero
> mostrará (canal endémico, temporada, rezago del clima). Fase de CRISP-DM: «entender los datos».
>
> Estado: en curso · inicio 2026-12-30

## Preguntas → análisis → salida

| # | Pregunta | Análisis | Salida para el tablero |
|---|---|---|---|
| 2.1 | ¿Cómo ha evolucionado el dengue? ¿Qué años fueron epidemia? | Curva anual y semanal 2000–2025; años atípicos | Gráfico histórico |
| 2.2 | ¿Cuándo empieza, pica y termina la temporada en cada departamento? (P2) | Semana del 10 %, 50 % y 90 % de los casos del año; semana pico típica | `oro/estacionalidad.json` |
| 2.3 | ¿Esta semana está por encima de lo normal? (P1) | **Canal endémico** (OPS, método de cuartiles con 7 años previos, sin años epidémicos) | `oro/canal_endemico.json` |
| 2.4 | ¿La lluvia y la temperatura anticipan los casos? ¿Con cuántas semanas? (P3) | Correlación cruzada con rezagos de 0 a 12 semanas, sobre **anomalías** (sin la estacionalidad) | `oro/rezago_clima.json` |
| 2.5 | ¿El mar caliente frente a Piura (Niño 1+2) anuncia epidemias en la costa norte? (P3) | Índice semanal Niño 1+2 (NOAA) contra casos de Tumbes, Piura, Lambayeque y La Libertad | Gráfico y hallazgo |
| 2.6 | ¿Cómo comparar distritos grandes y chicos sin engañar? | Suavizado bayesiano empírico de la incidencia (problema de números pequeños) | Columna `incidencia_suavizada` |
| 2.7 | ¿A quién afecta más? | Incidencia por curso de vida y sexo; formas graves | Gráfico de perfil |

## Método y cuidados

- **Correlación no es causalidad:** lluvia y dengue suben juntos en verano por la estación. Por eso se
  comparan anomalías (lo que se aparta de lo normal para esa semana), no los valores crudos.
- **Canal endémico:** se excluyen los años epidémicos del cálculo de lo «normal», como recomienda la
  OPS; si no, una epidemia pasada vuelve «normal» una epidemia futura.
- **Notebook reproducible:** `analisis/02_exploratorio.ipynb` lee solo la capa oro (no microdatos), así
  cualquiera puede repetirlo desde GitHub.
- **Hallazgos escritos:** `docs/HALLAZGOS.md`, cada uno con su gráfico, su número y su limitación.

## Pasos

| # | Paso | Estado |
|---|---|---|
| 2.0 | Entorno de análisis (Jupyter, matplotlib) y fuente Niño 1+2 (NOAA) | ✅ |
| 2.1 | Evolución histórica | ⏳ |
| 2.2 | Estacionalidad por departamento | ✅ cálculo (falta gráfico) |
| 2.3 | Canal endémico (D-015) | ✅ cálculo (falta gráfico) |
| 2.4 | Clima y rezago | ⏳ |
| 2.5 | Niño costero | ⏳ |
| 2.6 | Suavizado de incidencia | ⏳ |
| 2.7 | Perfil de afectados | ⏳ |
| 2.8 | HALLAZGOS.md + salidas para el tablero | ⏳ |
