# Registro de decisiones

> Cada decisión importante: qué se decidió, por qué y qué se descartó. Si algún día se cambia,
> se agrega una nueva entrada que la reemplaza (no se borra la anterior).

## D-001 · Automatización en GitHub Actions, tablero estático en Vercel (2026-12-29)

- **Decisión:** el ETL corre cada semana en GitHub Actions; publica agregados en el repo y Vercel
  redespliega el tablero estático.
- **Por qué:** costo $0, sin servidor encendido ni base de datos expuesta; los datos cambian una vez por semana.
- **Descartado:** Render (donde está PickLog): su plan gratis no tiene tareas programadas y el servicio
  se duerme. Power BI: no se actualiza solo gratis ni permite la navegación del mapa que buscamos.

## D-002 · El CSV oficial del CDC se descarga a mano (2026-12-29)

- **Contexto:** datosabiertos.gob.pe responde HTTP 418 a todo cliente automatizado (también a su API
  y a `robots.txt`); solo atiende a navegadores.
- **Decisión:** no suplantar a un navegador. La persona descarga el CSV desde la ficha y lo deja en
  `data/raw/cdc_dengue.csv`; `etl.extraer` lo verifica y registra su huella SHA-256 en el manifiesto.
- **Por qué:** respetar las reglas de acceso de la fuente. El archivo se actualiza ~1 vez al año, así
  que el costo manual es mínimo. Lo semanal (PDF del CDC, mapa, clima) sí admite acceso automático.

## D-003 · DuckDB + Parquet para el procesamiento (2026-12-29)

- **Decisión:** transformar con SQL en DuckDB y guardar capas intermedias en Parquet (zstd).
- **Por qué:** sin servidor; lee 118 MB en segundos; el CSV queda en 8,2 MB (14× menos); SQL es legible.
- **Descartado:** pandas (más memoria, menos legible para reglas), Postgres en la nube (costo y superficie de ataque).

## D-004 · Reparar el CSV leyendo desde los extremos de cada línea (2026-12-29)

- **Contexto:** 87 filas tienen comas dentro de `localidad` y una tiene una comilla mal cerrada
  (`"PSJE. VICTORIA N"51"`). El lector estricto de DuckDB se detiene; el modo flexible se tragaba líneas.
- **Decisión:** `etl/reparar.py` toma los 11 campos de la derecha y los 3 de la izquierda (bien definidos);
  `localidad` queda en medio y se descarta. Se compara con el lector CSV de Python en cada fila.
- **Resultado:** 1 065 274 filas, 0 diferencias. Queda como prueba automática (`tests/test_etl.py`).

## D-005 · Minimización de datos: fuera `localidad` y `localcod` (2026-12-29)

- **Por qué:** no hacen falta para ninguna de las 4 preguntas y son lo que más acerca a identificar a
  una persona (a veces es una dirección). Ley 29733 y principio de minimización.

## D-006 · Edades imposibles quedan sin edad (2026-12-29)

- **Contexto:** 14 casos con edades de 113 a 71 963 641 «años» (parecen documentos mal digitados).
- **Decisión:** se conserva el caso (cuenta como caso) pero con edad vacía. Regla R11.

## D-007 · Semana 53 en 2009 (2026-12-29)

- **Contexto:** 81 casos de 2009 están en la SE 53, pero por el calendario epidemiológico 2009 tuvo 52 semanas.
- **Decisión:** se conservan en 2009 y se informan (regla R05). En gráficos por fecha se ubicarán en la
  SE 52 (se decide al construir los agregados, paso 1.7).

## D-008 · Filas idénticas no se borran (2026-12-29)

- **Contexto:** 266 960 filas son idénticas a otra una vez quitada la localidad (mismo distrito, semana,
  edad, sexo y tipo). En una epidemia es esperable: son personas distintas.
- **Decisión:** se informan (R13) pero no se eliminan; el CSV no tiene un identificador de caso para
  distinguir duplicados reales.

## D-009 · Nombres geográficos del IGN, unión siempre por ubigeo (2026-12-30)

- **Contexto:** en el CSV del CDC la «ñ» llega dañada desde la fuente (carácter de reemplazo «�»:
  «NEPE�A», «BRE�A») y hay grafías distintas (Nazca/Nasca, Raimondi/Raymondi).
- **Decisión:** los casos se unen al mapa solo por ubigeo; los nombres que ve el público salen del IGN.

## D-010 · Mazamari y Pangoa en un solo polígono; distritos nuevos en su provincia (2026-12-30)

- **Contexto:** el IGN dibuja Mazamari (120604) y Pangoa (120606) como «Mazamari - Pangoa» (120699),
  zona con límite en controversia. Además, 10 distritos con casos se crearon después de 2015 (fecha de
  los límites), por ejemplo Alto Trujillo (130112).
- **Decisión:** tabla de equivalencias 120604/120606 → 120699. Los distritos sin polígono se pintan
  dentro de su provincia y aparecen con nombre en el cuadro de distritos.
- **Resultado:** 99,83 % de los casos caen en un polígono de distrito; el 100 % en uno de provincia.

## D-011 · Población del INEI 2018–2026; incidencia solo desde 2018 (2026-12-30)

- **Contexto:** REUNIS (MINSA) muestra la población solo en un tablero de Tableau, sin archivo. HDX
  (COD-PS) solo trae departamentos. El INEI publica en gob.pe un Excel por distrito y año, 2018–2026,
  que incluye los distritos creados hasta 2025 (Alto Trujillo, Unión Asháninka…).
- **Decisión:** usar el cuadro del INEI como denominador. La incidencia se calcula desde 2018; los años
  2000–2017 se muestran solo con casos (no se inventa población con métodos no oficiales).
- **Validación:** suma de distritos = provincia = departamento = Perú en los 9 años (0 diferencias);
  todo distrito con casos desde 2018 tiene población. Para el polígono «Mazamari - Pangoa» (120699)
  se suma la población de ambos distritos.
- **Alcance:** el canal endémico usa los 5–7 años previos, que quedan cubiertos (2019–2025).

## D-012 · Capa oro: qué se publica y cómo (2026-12-30)

- **Archivos:** anual (territorio × año), semanal por departamento y por provincia (desde 2018), perfil
  por departamento (curso de vida × sexo) y metadatos. JSON compacto `{columnas, filas}`: ~1,8 MB en total.
- **Privacidad:** distrito × semana no se publica como archivo (el tablero usa distrito × año); edad y
  sexo solo por departamento y año, con supresión de 1 a 4 casos (530 de 3 931 celdas). Pruebas
  automáticas impiden publicar campos personales o celdas pequeñas visibles.
- **Conciliación:** cada archivo suma exactamente los 1 065 274 casos de la capa plata; si no, el proceso
  se detiene. Contraste externo: Piura 2023 = 79 304, 2024 = 32 246, 2025 = 1 117, iguales a la sala
  situacional del CDC (SE 42-2026).
- **Advertencia para el análisis:** distritos muy pequeños dan incidencias enormes con pocos casos
  (Llipata: 172 casos, 1 891 hab. → 9 096 por 100 000). El tablero mostrará siempre casos junto a la
  tasa; el suavizado de tasas se evalúa en el plan 2.

## D-013 · Año en curso desde el PDF del CDC: solo lo legible y validado (opción A) (2026-12-30)

- **Contexto:** la sala situacional semanal cambia de formato: en las SE 43, 46 y 47 de 2026 las tablas
  vinieron como texto; en la SE 48 y 49, como imágenes. La sala interactiva es una app Shiny (sin datos
  descargables) y las tablas por distrito de 2026 no existen en la ruta de años anteriores.
- **Decisión (elegida por el usuario):** cada semana se lee el resumen nacional (frases del PDF). La
  tabla por departamento solo se publica si viene como texto y valida (suma de departamentos = Perú;
  formas clínicas = casos; tabla = resumen). Si no, se conserva la última tabla válida con su semana y
  un aviso. Se descartó el OCR (opción B) por el riesgo de leer mal números de salud.
- **Pendiente sugerido:** pedir al CDC (cdc.respuesta@dge.gob.pe) los datos 2026 en formato abierto. El
  CSV anual (~oct. 2027) reemplazará lo leído del PDF.
- **Resultado actual:** resumen SE 49-2026 (170 988 casos, 271 fallecidos); departamentos al corte SE 47.

## D-014 · Clima histórico por provincia con NASA POWER (2026-12-30)

- **Decisión:** clima diario de NASA POWER (MERRA-2) en el punto central de cada una de las 196 provincias,
  agregado a semanas epidemiológicas: lluvia (suma), temperatura media/máx./mín. y humedad (promedios).
- **Por qué provincia:** un departamento mezcla costa, sierra y selva; promediar su clima no tiene sentido.
- **Por qué NASA POWER:** 196 puntos × 26 años diarios superan el límite gratuito de Open-Meteo; NASA POWER
  da cada punto completo en una consulta (~3,5 s). Es la misma fuente del estudio de Zenodo (Niño costero).
  Open-Meteo se reserva para el clima actual en el tablero (lo pide el navegador).
- **Incremental:** la primera carga tarda ~12 min; luego se vuelven a pedir solo las últimas 4 semanas de
  cada provincia (NASA completa los días recientes con retraso). `dias_con_dato` < 7 marca semanas incompletas.
- **Limitación:** es un dato modelado (reanálisis, ~50 km), no de estación meteorológica: sirve para
  tendencias y rezagos, no para el valor exacto de una ciudad.

## D-015 · Años epidémicos y canal endémico (2026-12-30)

- **Contexto:** el canal endémico de la OPS calcula lo «normal» de cada semana con los años previos y pide
  excluir los años epidémicos. Hay que definir cuáles son, de forma reproducible.
- **Pruebas (todas con 7 años previos):**
  1. Tukey (Q3 + 1,5 RIC) con casos crudos: Piura 2024 (32 246) no salía epidémico porque 2023 (79 304)
     estaba en la base. Una epidemia escondía a la siguiente.
  2. Igual, pero sacando de la base los epidémicos ya detectados: marcaba 7 años nacionales; el dengue
     crece con los años y cualquier aumento parecía atípico.
  3. Tukey en escala logarítmica, sacando los ya detectados: a nivel nacional detecta exactamente 2017,
     2023 y 2024 (las tres epidemias registradas) ✅. Por departamento es inestable en series muy
     variables (Piura: de 125 casos en 2020 a 79 304 en 2023 → solo marcaba 2015).
- **Decisión:** en cada departamento se excluyen sus años epidémicos (regla 3) **y** los nacionales.
  Base de 7 años; si quedan menos de 5, se amplía hasta 10 años atrás.
- **Limitación:** con la expansión del dengue (p. ej. Lima), un año puede salir «epidemia» frente a una
  base de años en que la enfermedad casi no existía allí; el tablero lo explicará.

## D-016 · Corrección: Llipata no es un caso de números pequeños (2026-12-30)

- En D-012 se puso a Llipata (172 casos, 1 891 hab.) como ejemplo de tasa engañosa. El suavizado bayesiano
  empírico (plan 2.6) le da peso propio 0,93: 172 casos bastan para confiar en su tasa. El problema de
  números pequeños existe pero es acotado (57 de 3 165 distritos-año). El mapa usará la tasa suavizada.

## D-017 · Tablero estático en Vercel (2026-12-30)

- **Decisión del usuario:** Vercel (plan Hobby) hasta que el tráfico crezca y haya donaciones.
- **Técnica:** Next.js con exportación estática, mapa con d3-geo en SVG sobre límites IGN simplificados (TopoJSON),
  sin mapa base de terceros ni claves de API.
- **Riesgo aceptado:** el plan Hobby incluye ~1 M de peticiones y 100 GB al mes (≈ 50 000 visitas); si se supera,
  Vercel pausa el proyecto. Mitigación: pocos archivos por visita, datos por departamento bajo demanda, y el
  sitio queda portable a Cloudflare Pages (estáticos sin tope) si hace falta. Ver [ARQUITECTURA](ARQUITECTURA.md).

## D-018 · Año en curso desde la sala diaria del CDC, descargada a diario (2026-12-30)

- **Contexto:** el PDF semanal (D-013) va con 2–3 semanas de atraso y sus tablas a veces son imágenes. La
  sala diaria del CDC (app Shiny, lunes a viernes, corte 08:00) trae casos, fallecidos, la serie semanal por
  departamento y una tabla **por distrito**, en Excel. Contraste en [CONTRASTE](CONTRASTE.md).
- **Acceso:** el Excel solo se genera dentro de una sesión del navegador. Con aprobación del usuario se usa un
  navegador automático (Playwright) que se identifica con el User-Agent del proyecto, abre una sola sesión al
  día, pulsa «Procesar» y descarga tabla por tabla con pausas. `robots.txt` no existe y no hay términos de uso
  publicados; si el CDC pide no hacerlo, se vuelve a la descarga manual.
- **Validación:** si no cuadran los totales entre tablas (indicadores = semanal = distritos = perfil) no se
  publica y se conserva lo último bueno.
- **Detalles:** Lima = DIRIS Lima Norte, Sur, Centro y Este + Lima Región. «\*\*\*\*» junto a una unidad = «con
  casos en investigación». Las 2 últimas semanas se marcan preliminares. 14 distritos nuevos sin polígono IGN
  se muestran en su provincia (como D-010). Nombres distintos se corrigen en `ALIAS` (Nazca → Nasca).
- **Lo que no cambia:** el CSV histórico (2000–2025) sigue siendo la base del análisis; la sala diaria solo
  cubre el año en curso y el PDF semanal queda como respaldo.

## D-019 · Estilo visual cívico-editorial con tema claro y oscuro (2026-12-30)

- **Pedido del usuario:** más color y un estilo moderno, con modo claro y oscuro como rcruzh.com. Referencia
  visual generada con Gemini (`docs/boceto/Gemini_Generated_Image_*.jpeg`) y propuesta «civic-editorial bento».
- **Decisión:** claro editorial (#f6f7f9 / tarjetas blancas) y oscuro pizarra (#0b1120 / #111827), selector ☀/☾
  que se recuerda (`localStorage dengue:tema`; si no hay elección, el tema del sistema). Tipografía Geist con cifras
  tabulares. Color solo para datos y estados: rampa cálida ámbar → carmesí para magnitudes del mapa; colores de
  estado del canal endémico (OPS) siempre con ícono + texto.
- **Cambios de interacción:** cabecera fija con buscador de departamento o distrito (Ctrl K), pestañas y
  pastillas de estado; mapa y ranking sincronizados (incidencia · casos · fallecidos · canal); curva con zona de
  epidemia, sombreado de semanas en consolidación y vista «zoom al canal»; referencias de 2017 y 2023 en el mar.
