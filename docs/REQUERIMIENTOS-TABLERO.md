# Requerimientos del tablero (plan 3, paso 3.2)

> Qué debe hacer el tablero (RF), con qué calidad (RNF) y de qué archivo de la capa oro sale cada cifra.
> Estado: borrador para aprobación · 2026-12-30

## Usuarios y preguntas

| Usuario | Pregunta principal | Vista |
|---|---|---|
| Autoridad regional (DIRESA, municipio) | ¿Mi departamento está por encima de lo normal esta semana? ¿Viene la temporada? | Departamento: semáforo + curva + temporada |
| Autoridad nacional | ¿Dónde está el problema? ¿Cuántos fallecidos? | Perú: mapa + ranking + sala situacional |
| Ciudadano | ¿Cuántos casos hay en mi distrito? | Tabla de distritos con buscador |
| Periodista / investigador | ¿De dónde sale el dato? ¿Puedo descargarlo? | Metodología + descargas |

## Requerimientos funcionales (RF)

| ID | Requerimiento |
|---|---|
| RF-01 | **Cabecera de corte:** semana epidemiológica y fecha de cada fuente (sala, base CDC, clima, mar), siempre visible. |
| RF-02 | **Resumen nacional (año en curso):** casos acumulados, casos de la semana, fallecidos (relacionados y en investigación), letalidad. Fuente: sala situacional. |
| RF-03 | **Mapa del Perú por departamento:** color = incidencia por 100 000; leyenda con la escala y la fecha de corte. |
| RF-04 | **Pasar el mouse (o tocar) un departamento:** resumen con casos, incidencia, graves, fallecidos y zona del canal endémico. |
| RF-05 | **Clic en un departamento:** el mapa se acerca y muestra sus provincias; botón «volver al Perú». |
| RF-06 | **Tabla de distritos** del departamento elegido: casos, incidencia, incidencia suavizada; buscador y orden por columna. |
| RF-07 | **Semáforo del canal endémico** (éxito, seguridad, alerta, epidemia) con ícono y texto, para el Perú y cada departamento. |
| RF-08 | **Curva epidémica semanal** del año elegido sobre el canal endémico. |
| RF-09 | **Temporada típica:** «En Piura la temporada suele ir de la SE 11 a la SE 31, con pico en la SE 18». |
| RF-10 | **Formas clínicas** (sin alarma, con alarma, grave) y tipo de diagnóstico por año. |
| RF-11 | **Clima:** últimas 12 semanas de lluvia y temperatura de la provincia elegida (NASA POWER) y **pronóstico de 7 días** en vivo (Open-Meteo). |
| RF-12 | **Señal del mar:** anomalía Niño 1+2 de las últimas 52 semanas, con la advertencia «señal, no pronóstico». |
| RF-13 | **Perfil:** casos por etapa de vida y sexo (celdas «<5» marcadas). |
| RF-14 | **Selector de año** 2018–2026 (incidencia existe desde 2018); la serie histórica de casos desde 2000. |
| RF-15 | **Descargas:** CSV de cada tabla y enlace al diccionario de datos. |
| RF-16 | **Metodología y avisos:** casos notificados, datos preliminares, limitaciones de cada hallazgo, licencias. |
| RF-17 | **Enlace compartible:** la URL guarda departamento, provincia y año (`?dep=20&anio=2025`). |

## Requerimientos no funcionales (RNF)

| ID | Requerimiento | Cómo se verifica |
|---|---|---|
| RNF-01 | WCAG 2.2 AA: contraste, teclado, foco visible, cada gráfico con tabla equivalente | axe + prueba con teclado |
| RNF-02 | El color nunca es la única señal (ícono + texto en el semáforo) | Revisión visual |
| RNF-03 | Carga útil en 3G: menos de 300 KB iniciales comprimidos; datos por departamento bajo demanda | Lighthouse con 3G simulado |
| RNF-04 | Funciona en móvil (360 px) sin desplazamiento horizontal | Captura móvil |
| RNF-05 | Sitio estático: sin backend, sin base de datos expuesta, sin cookies ni rastreo | Revisión de red |
| RNF-06 | Cabeceras de seguridad: CSP (solo Open-Meteo como origen externo), HSTS, nosniff | securityheaders / curl |
| RNF-07 | Cifras idénticas a la capa oro | Prueba automática |
| RNF-08 | Si Open-Meteo falla, el tablero sigue funcionando y lo avisa | Prueba sin red externa |
| RNF-09 | Español claro; números con formato peruano (170 988; 1 298,3) | Revisión |
| RNF-10 | Modo claro y oscuro | Captura en ambos modos |

## Contrato de datos (qué lee cada vista)

| Vista / elemento | Archivo oro | Notas |
|---|---|---|
| Cabecera de corte | `metadatos.json`, `sala_actual.json`, `fuentes.json` | |
| Resumen nacional 2026 | `sala_actual.json` → `resumen` | |
| Mapa 2026 por departamento | `sala_actual.json` → `departamentos` | Tabla de la **SE 47** (las de SE 48–49 son imágenes): mostrar su semana |
| Mapa 2018–2025 | `anual.json` (nivel departamento y provincia) | `ubigeo_mapa` une con el polígono |
| Tabla de distritos | `anual.json` (nivel distrito) + `incidencia_suavizada.json` | Solo hasta 2025: la sala no trae distritos |
| Semáforo y curva | `canal_endemico.json`, `semanal_departamento.json` | Canal 2025 y 2026; 2026 sin casos semanales por departamento (solo total nacional) |
| Provincias (curva) | `semanal_provincia.json` | |
| Temporada | `estacionalidad.json` | |
| Clima histórico | `clima_semanal_provincia.json` | 3,9 MB: **partir por departamento** (paso 3.4) |
| Señal del mar | `nino12_semanal.json`, `rezago_nino.json` | |
| Rezago del clima | `rezago_clima.json` | En metodología, no en la vista principal |
| Perfil | `perfil_departamento.json` | |

## Vacíos conocidos (se muestran, no se esconden)

- **2026 por provincia y distrito:** no existe en datos abiertos. Se muestra «disponible al publicarse la base 2026».
- **Fallecidos históricos y serotipos:** la base abierta no los trae; solo el total del año en curso (sala).
- **Tabla de departamentos de la sala:** si el PDF trae la tabla como imagen, se usa la última semana legible y se indica cuál.

## Decisión técnica propuesta (D-017)

- **Next.js con exportación estática** en Vercel: páginas HTML ya generadas, sin servidor.
- **Mapa con d3-geo en SVG**, sin mapa base de terceros: 25 departamentos y 196 provincias se dibujan
  ligeros, accesibles (cada región es un elemento con nombre) y sin claves de API.
- **Geometría IGN simplificada a TopoJSON** (mapshaper): un archivo nacional y uno por departamento.
