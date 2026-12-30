# Plan 0 · Preguntas y fuentes

> Proyecto público de análisis de datos para la comunidad: el dengue en el Perú en un tablero web
> con mapa que se actualiza solo. Este documento define el problema, verifica las fuentes y fija
> los estándares antes de escribir una sola línea de ETL.
>
> Estado: borrador para revisión · 2026-12-29 · Autor: Ronaldo Cruz

---

## 1. Propósito

Dar a vecinos, municipios, centros de salud y periodistas una forma simple de ver **dónde está el
dengue, si está por encima de lo normal y qué puede venir**, con datos oficiales, citados y
reproducibles. No reemplaza a la vigilancia oficial del CDC-MINSA: la hace más fácil de leer.

## 2. Las preguntas (lo que el tablero debe responder)

| # | Pregunta | Quién la usa | Decisión que apoya | Plan que la responde |
|---|---|---|---|---|
| P1 | ¿Dónde hay dengue y cómo va contra lo normal para esta semana? | Vecinos, municipios, prensa | Dónde limpiar criaderos, fumigar, avisar | 2 y 3 |
| P2 | ¿Cuándo empieza y termina la temporada en cada zona? | Centros de salud, DIRESA | Cuándo reforzar personal y pruebas | 2 |
| P3 | ¿El mar caliente (Niño 1+2), la lluvia o la temperatura anticipan brotes? ¿Con cuántas semanas? | Autoridades, investigadores | Prepararse antes del brote | 2 y 5 |
| P4 | ¿Cuántos casos esperar en las próximas semanas, con qué margen? | Hospitales, logística | Camas, sueros, pruebas | 5 |

**Fuera de alcance:** diagnóstico o consejo médico, alertas oficiales, datos de personas, costos de
medicina (posible plan 7, solo con precios oficiales y como estimación referencial).

## 3. Conceptos que usaremos

- **Semana epidemiológica (SE):** el MINSA cuenta por semanas, de domingo a sábado; el año tiene 52 o 53.
- **Incidencia acumulada (IA):** casos ÷ población × 100 000. El mapa se pinta con tasas, nunca con
  casos absolutos (si no, las ciudades grandes siempre «ganan»).
- **Canal endémico:** banda de lo esperado para cada semana, calculada con los años anteriores
  (método de la OPS: mediana y cuartiles, o media geométrica ± 2 DE; se excluyen años de epidemia).
  Encima de la banda = brote.
- **Caso confirmado / probable:** columna `tipo_dx` (C / P), a confirmar con el diccionario oficial.
- **Rezago (lag):** el efecto del clima aparece semanas después en los casos.

## 4. Fuentes verificadas

| Fuente | Qué trae | Granularidad | Periodo | Formato | Licencia | Verificado |
|---|---|---|---|---|---|---|
| [Vigilancia Epidemiológica de dengue · CDC-MINSA](https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue) (Plataforma Nacional de Datos Abiertos) | **Un registro por caso notificado** | Distrito (ubigeo), localidad, SE, edad, sexo, tipo de dengue | 2000–2025 | CSV, 118 MB | ODC-By (atribución) | ✅ descargado el encabezado; modificado 2026-10-21 |
| [Casos de dengue en la región Piura · GORE Piura](https://www.datosabiertos.gob.pe/dataset/casos-de-dengue-en-la-regi%C3%B3n-piura-gobierno-regional-piura) | Casos de la región | Región Piura, mensual | Por revisar | CSV, XLSX (diccionario), DOCX | ODC-By | ⚠️ ficha vista, archivo no |
| [Sala situacional de dengue · CDC-MINSA](https://www.dge.gob.pe/portal/docs/vigilancia/sala/2026/SE42/dengue.pdf) | Año en curso: casos, incidencia, formas clínicas, **fallecidos, letalidad, serotipos (DENV-1/2/3, del INS)**, curso de vida | Departamento y **distrito** (una sección por departamento) | Semanal (URL predecible: `/sala/<año>/SE<nn>/dengue.pdf`) | PDF de texto (~110 págs., 6 MB), extraíble | Sin licencia declarada (dato público oficial; se cita) | ✅ SE42-2026 leído: 82 554 casos, 91 defunciones |
| [Open-Meteo](https://open-meteo.com) | Clima actual, pronóstico e histórico (lluvia, temperatura, humedad) | Por coordenada (capital de cada departamento/provincia) | Diario/horario, 1940– | API JSON, sin clave | CC BY 4.0 (datos), uso no comercial gratuito | ⏳ plan 1 |
| [Límites administrativos · COD-AB Perú (OCHA/HDX, fuente IGN)](https://data.humdata.org/dataset/cod-ab-per) | Mapa: 25 departamentos, 196 provincias, 1 873 distritos | Hasta distrito, con ubigeo INEI (`PE` + 6 dígitos) | Límites 2015, revisado 2025-10-30 | GeoJSON, SHP, GDB, XLSX | CC BY-IGO | ✅ metadatos y códigos revisados |
| [Datos y código: Niño Costero y dengue en el norte del Perú, 2000–2025 (Zenodo)](https://zenodo.org/records/25212840) · DOI 10.5281/zenodo.25212840 | Casos semanales + Niño 1+2 + clima local (NASA POWER) | 17 provincias costeras del norte | 2000–2025 | XLSX + código Python | CC BY 4.0 | ✅ ficha leída |
| NOAA · índice Niño 1+2 | Temperatura del mar frente a Piura | Semanal/mensual | 1982– | Texto/CSV | Dominio público (gobierno de EE. UU.) | ⏳ plan 1 |
| NASA POWER (API) | Temperatura, lluvia, humedad por coordenada | Diario | 1981– | API JSON/CSV | Uso libre con cita | ⏳ plan 1 |
| Población por distrito · INEI / MINSA (REUNIS) | Denominador de la incidencia | Distrito, por año | — | XLSX | Por confirmar | ❌ no encontrada en datos abiertos; buscar en plan 1 |

### Hallazgos que cambian el diseño

1. **Ya existe la base oficial por distrito y semana** (2000–2025). No hace falta leer PDF para la historia.
2. **Son microdatos:** un registro por persona (localidad, edad, sexo). Por privacidad **nunca se
   publican tal cual**: solo agregados (ver §6).
3. **No es tiempo real:** el CSV se actualizó el 2026-10-21 y llega hasta 2025. El año en curso solo
   está en los PDF semanales. El tablero mostrará siempre **la fecha de corte** de cada dato.
4. **El mapa es de 2015 (1 873 distritos)** y hoy hay distritos creados después: el ETL debe
   reportar los ubigeo que no cruzan, no esconderlos.
5. Los nombres vienen en MAYÚSCULAS y sin tildes: se une siempre por **ubigeo**, nunca por nombre.

### Perfil del CSV oficial (descargado el 2026-12-29)

- 1 065 274 casos · 662 distritos con al menos un caso · 2000–2025.
- Forma clínica (`enfermedad` / CIE-10): sin signos de alarma 944 670 (A97.0) · con signos de alarma 116 407 (A97.1) · grave 4 197 (A97.2).
- `tipo_dx`: confirmados 955 112 (C) · probables 110 162 (P).
- `tipo_edad`: A = años (1 058 299), M = meses (6 644), D = días (331) → la edad real debe normalizarse.
- Sexo: F 572 211 · M 493 063.
- Años pico: 2023 (256 641) y 2024 (271 531); 2017 (68 290, Niño costero). Departamento con más casos en total: Piura (239 078).
- **No trae fallecidos ni serotipo:** esos vienen de la sala situacional semanal (PDF).

### Diccionario observado del CSV oficial (a validar con la ficha)

`departamento, provincia, distrito, localidad, enfermedad, ano, semana, diagnostic (CIE-10, ej. A97.0),
tipo_dx (C/P), diresa, ubigeo, localcod, edad, tipo_edad (A = años…), sexo (M/F)`

## 5. Estándares que seguimos

| Ámbito | Estándar | Cómo se aplica aquí |
|---|---|---|
| Proceso | **CRISP-DM** | Plan 0 = entender el problema y los datos; 1 = preparación; 2 = análisis; 5 = modelado y evaluación; 3–4 = despliegue |
| Datos abiertos | **Principios FAIR** | Fuentes con DOI/URL, metadatos, formatos abiertos (CSV/Parquet/GeoJSON), licencia explícita |
| Calidad de datos | **ISO/IEC 25012** (exactitud, completitud, consistencia, actualidad) | Pruebas automáticas en el ETL: ubigeo válido, SE 1–53, duplicados, nulos; informe de calidad por carga |
| Epidemiología | **OPS/OMS**: semana epidemiológica, incidencia por 100 000, canal endémico | Mismos métodos que la vigilancia oficial |
| Pronóstico | **EPIFORGE 2020** (guía para reportar pronósticos de epidemias) | Modelo base para comparar, validación en años no vistos, intervalos, limitaciones escritas |
| Privacidad | **Ley 29733** (Protección de Datos Personales, Perú) | Microdatos fuera del repo y de la web; solo agregados; supresión de celdas pequeñas |
| Seguridad | **OWASP ASVS / Top 10** | Web estática sin backend público, sin secretos en el repo, dependencias fijadas y auditadas, cabeceras de seguridad |
| Accesibilidad | **WCAG 2.2 AA** | Contraste, teclado, texto alternativo del mapa (tabla equivalente), no depender solo del color |
| Visualización | Coropletas con tasas; paletas aptas para daltonismo (ColorBrewer) | Diseño basado en tableros de referencia (OPS PLISA, sala situacional del CDC), no inventado |
| Reproducibilidad | Dependencias fijadas, datos versionados, linaje | Cualquiera puede clonar y obtener los mismos números |

## 6. Privacidad y seguridad

- Los microdatos crudos (118 MB) **no se suben al repositorio**: el ETL los descarga de la fuente.
- La web publica solo agregados: distrito × semana (como ya publica el CDC) y edad/sexo solo a
  nivel de departamento por año.
- Celdas con 1 a 4 casos en cruces finos se muestran como «< 5».
- La base de datos **no está expuesta**: el ETL genera archivos estáticos (JSON/Parquet) que la web lee.
  No hay API ni formulario que atacar.
- Repositorio público con escaneo de secretos, Dependabot y acciones con permisos mínimos.

## 7. Arquitectura (costo $0)

```
 GitHub Actions (gratis en repo público) · cada lunes
   ├─ histórico: CSV CDC-MINSA (solo si cambió: se compara su fecha/tamaño)
   ├─ semana actual: PDF de la sala situacional → tablas por departamento y distrito
   ├─ clima: Open-Meteo (histórico para el análisis de rezago)
   │   extraer → validar (calidad) → transformar → agregar
   ├─ microdatos: solo en memoria del proceso, nunca se guardan en el repo
   └─ commit de agregados públicos (JSON + TopoJSON simplificado) → Vercel redespliega solo
                                     ▼
 Vercel (plan gratuito) · tablero web estático
   ├─ mapa del Perú → hover: resumen del departamento → clic: zoom con sus provincias
   ├─ distritos en un cuadro (tabla ordenable y descargable)
   ├─ leyenda con la fecha de corte de cada fuente
   └─ clima actual por departamento: el navegador lo pide a Open-Meteo (sin backend)
```

- **Sin servidor propio ni base de datos en la nube:** no hay nada que pagar, dormir ni atacar.
- **Por qué no en Render (donde está PickLog):** el plan gratis de Render no incluye tareas programadas
  (cron) y su servicio web se duerme; GitHub Actions sí tiene horario semanal gratis.
- **Ojo:** GitHub pausa los horarios tras 60 días sin actividad en el repo; el commit semanal de datos
  lo mantiene activo, y el flujo también se puede correr a mano.
- Solo tablero web (sin Power BI): es el que se actualiza solo, se navega (zoom, hover, cuadros) y se publica para todos.

## 8. Planes

| Plan | Qué hacemos | Resultado |
|---|---|---|
| **0 · Preguntas y fuentes** | Este documento | Problema definido y fuentes verificadas |
| 1 · ETL | Descarga, validación de calidad, unión con población y mapa, agregados | Base limpia y reproducible + informe de calidad |
| 2 · Análisis exploratorio | Estacionalidad, canal endémico, clima y Niño 1+2 con rezago | Notebook con hallazgos |
| 3 · Diseño y tablero web | Referentes → wireframe → tablero con mapa | Tablero publicado |
| 4 · Automatización | ETL programado; la web se reconstruye al cambiar los datos | Se actualiza sola |
| 5 · Proyección | Pronóstico de 4 a 8 semanas contra un modelo base | Proyección con margen |
| 6 · Publicación | Página en rcruzh.com que enlaza el proyecto | Caso en el portafolio |

## 9. Decisiones (2026-12-29)

1. Repositorio público: **`analisis-dengue-peru`**.
2. Tablero en **Vercel**; automatización semanal en **GitHub Actions** ($0; ver §7).
3. Aprendizaje: Claude escribe y **explica cada paso**; todo queda documentado en `docs/`.
4. Mapa: **todo el Perú**. Hover = resumen del departamento; clic = zoom con sus provincias;
   distritos en un cuadro aparte. Leyenda con la fecha de corte.
5. Para autoridades: casos, incidencia, **fallecidos, letalidad, forma clínica, serotipos**, y clima
   (lluvia y temperatura) con su rezago sobre los casos.

## 9b. Documentación del proyecto

| Archivo | Contenido |
|---|---|
| `docs/PLAN-<n>.md` | Un documento por plan: objetivo, pasos, resultado, lo aprendido |
| `docs/DICCIONARIO.md` | Cada campo publicado: origen, tipo, unidad, reglas |
| `docs/DECISIONES.md` | Registro de decisiones (qué, por qué, alternativas descartadas) |
| `docs/METODOLOGIA.md` | Fórmulas (incidencia, canal endémico, letalidad, rezago) y limitaciones |
| `docs/CALIDAD.md` | Pruebas de calidad y el informe de cada carga |
| `CHANGELOG.md` | Cambios por versión |

## 10. Riesgos

| Riesgo | Mitigación |
|---|---|
| El CSV oficial se actualiza ~1 vez al año | Año en curso desde los PDF semanales; fecha de corte visible |
| Cambio de formato en los PDF | Pruebas del extractor; si falla, el tablero conserva el último dato válido y lo indica |
| Distritos nuevos sin polígono | Reporte de ubigeo sin cruzar; se agregan a su provincia |
| Subregistro / casos probables | Mostrar confirmados y probables por separado; nota metodológica |
| Interpretación como alerta oficial | Aviso visible: proyecto independiente, fuente CDC-MINSA |
