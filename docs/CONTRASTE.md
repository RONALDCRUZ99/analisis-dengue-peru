# Contraste con fuentes externas

> Validación externa: nuestras cifras frente a lo que publican el CDC, la prensa y otros sitios.
> Revisado el 2026-12-30.

## Coinciden

| Dato | Nuestro | Externo | Fuente externa |
|---|---|---|---|
| Casos 2017 | 68 290 | 68 290 | Prensa que cita al CDC ([Mongabay](https://es.mongabay.com/2023/06/dengue-en-peru-casos-y-fallecidos-durante-el-brote/)) |
| Casos 2023 | 256 641 | 256 641 | Sala SE 47-2026 del CDC, citada en [Wikipedia](https://es.wikipedia.org/wiki/Epidemia_de_dengue_de_2026_en_Per%C3%BA) |
| Casos 2024 | 271 531 | 271 531 | Ídem |
| Casos 2025 | 35 853 | 35 852 | Ídem (1 caso de diferencia: la base se actualizó después) |
| 2026 por departamento a la SE 47 (La Libertad 28 181 · Lambayeque 23 171 · Piura 22 742 · Tumbes 3 427) | Iguales | Iguales | [PDF SE 47 del CDC](https://www.dge.gob.pe/portal/docs/vigilancia/sala/2026/SE47/dengue.pdf) |
| H1: años epidémicos 2017, 2023, 2024 | Regla D-015 | Brotes registrados por el CDC | [CDC (EE. UU.), MMWR 2024](https://www.cdc.gov/mmwr/volumes/73/wr/mm7304a4.htm) |
| H5: mar frente al norte, el más caliente de la serie | Anomalía Niño 1+2 de +5,2 / +6,4 °C | ENFEN: Niño costero **extraordinario**, más intenso que eventos previos, hasta marzo de 2027 | [Comunicado ENFEN N.° 22-2026](https://enfen.imarpe.gob.pe/download/comunicado-oficial-enfen-n-22-2026/) |
| H5: el calor del mar se asocia al dengue del norte | r 0,34–0,50 | El Minsa atribuye el aumento de 2026 a El Niño, concentrado en el norte | [Infobae, 18-11-2026](https://www.infobae.com/peru/2026/11/18/dengue-supera-las-100-muertes-confirmadas-en-peru-minsa-alerta-por-fenomeno-el-nino/) |

Fallecidos que no están en la base abierta pero sí en la sala SE 47: 2023 = 444; 2024 = 261; 2025 = 56.

## No coinciden (y por qué)

| Dato | Nuestro | Externo | Explicación |
|---|---|---|---|
| Casos 2026 | 170 988 (SE 49) | 211 492 y 499 fallecidos (29-12-2026) | Desfase. El PDF semanal más reciente es la SE 49; el CDC publica además una **sala diaria** (app Shiny) más actual. |
| Casos 2023 (prensa a mitad de año) | 256 641 | 222 620 a la SE 30 | Corte distinto: a mitad de año, no al cierre. |
| Casos 2024 | 271 531 | «280 000» | Cifra redondeada en declaraciones; puede incluir casos que luego se descartaron. |
| Fallecidos 2026 | 271 (SE 49) | 621 según SINADEF ([El Búho](https://elbuho.pe/2026/12/emergencia-nacional-por-dengue-hay-621-fallecidos-hospitales-colapsados-y-falta-de-insumos-medicos/)) | Registros distintos: SINADEF cuenta certificados de defunción que mencionan dengue; el CDC cuenta muertes investigadas por vigilancia. No se mezclan. |

## Fuentes nuevas encontradas (2026-12-30)

| Fuente | Corte | Qué trae | Descarga |
|---|---|---|---|
| [Sala situacional diaria](https://app7.dge.gob.pe/maps2/shiny_sala_diaria_web/?enf=dengue) (CDC, app Shiny) | Diario, lunes a viernes, 08:00 (29-12-2026) | Casos confirmados y probables; defunciones y hospitalizados por semana; tabla por departamento y **por distrito**; edad y sexo | Botones «Descargar Excel» |
| [Sala situacional semanal de metaxénicas](https://app7.dge.gob.pe/maps2/shiny_metaxenicas_web/) (CDC, app Shiny) | Semanal (SE 50 al 19-12-2026, actualizada el 23-12-2026) | **2021–2026** por departamento, provincia y distrito: casos, **defunciones**, incidencia, letalidad, tipo de diagnóstico, forma clínica, edad | Botones «Descargar» |
| Ocupación de camas por dengue (DGOS-RENOXI, Power BI) | Diario | Camas ocupadas | Solo visualización |

- Las dos apps del CDC cubren el vacío de 2026 por distrito y los fallecidos desde 2021.
- `robots.txt` de app7.dge.gob.pe no existe (responde 503) y no se encontraron términos de uso.
- Las descargas solo funcionan dentro de una sesión del navegador (Shiny): no hay un enlace directo al archivo.
- La sala semanal de metaxénicas sale **antes** que el PDF (SE 50 ya publicada; el PDF va en la SE 49).

## Lecciones para el tablero

1. **Cada cifra con su fecha de corte y su fuente.** Las cifras «no coinciden» casi siempre por el corte o la definición, no por error.
2. **Separar fallecidos relacionados y en investigación**, y aclarar que SINADEF es otro registro.
3. **Fuente nueva a evaluar (plan 4):** la sala diaria del CDC (`app7.dge.gob.pe`, app Shiny, de lunes a viernes). Antes de usarla hay que revisar sus términos y si permite lectura automatizada; si no, se queda el PDF semanal.
4. **Referente cercano:** [dengue.pe](https://dengue.pe/) es un sitio independiente con mapa y cifras diarias. El nuestro se diferencia por la historia desde 2000, el canal endémico, la relación con el clima y el mar, y el código y la metodología abiertos.
