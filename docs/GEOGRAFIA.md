# Cruce geográfico

> Generado por `python -m etl.geografia` · 2026-12-30T05:20:25+00:00
> Mapa: COD-AB Perú (OCHA/HDX, fuente IGN, límites de 2015) · CC BY-IGO. Se une **siempre por ubigeo**.

- Mapa: 25 departamentos · 196 provincias · 1,873 distritos.
- Casos con polígono de distrito: **1,063,488 de 1,065,274
  (99.832 %)**, en 662 distritos con casos.

## Distritos con casos sin polígono

Distritos creados después de 2015 (fecha de los límites). Se muestran en el mapa dentro de su
provincia y aparecen con su nombre en el cuadro de distritos. Equivalencias aplicadas: Mazamari
(120604) y Pangoa (120606) → polígono «Mazamari - Pangoa» (120699, límite en controversia).

| Ubigeo | Departamento | Provincia | Distrito (CDC) | Casos | Años | Provincia en el mapa |
|---|---|---|---|---|---|---|
| 130112 | LA LIBERTAD | TRUJILLO | ALTO TRUJILLO | 1,165 | 2024–2025 | Trujillo |
| 080918 | CUSCO | LA CONVENCION | UNION ASHANINKA | 197 | 2022–2025 | La Convencion |
| 080917 | CUSCO | LA CONVENCION | MANITEA | 111 | 2022–2025 | La Convencion |
| 250307 | UCAYALI | PADRE ABAD | BOQUERON | 71 | 2021–2025 | Padre Abad |
| 080916 | CUSCO | LA CONVENCION | CIELO PUNCO | 69 | 2022–2025 | La Convencion |
| 080915 | CUSCO | LA CONVENCION | KUMPIRUSHIATO | 63 | 2022–2024 | La Convencion |
| 050513 | AYACUCHO | LA MAR | RIO MAGDALENA | 36 | 2023–2025 | La Mar |
| 250306 | UCAYALI | PADRE ABAD | HUIPOCA | 33 | 2022–2025 | Padre Abad |
| 050512 | AYACUCHO | LA MAR | UNION PROGRESO | 25 | 2022–2025 | La Mar |
| 221006 | SAN MARTIN | TOCACHE | SANTA LUCIA | 16 | 2022–2025 | Tocache |

## Nombres distintos entre CDC e IGN (mismo ubigeo)

Comparados sin tildes, mayúsculas ni signos. El tablero usa el nombre del IGN.
En el CSV del CDC la «ñ» ya viene dañada (bytes `EF BF BD`, el carácter de reemplazo «�»): se perdió
en la fuente, no en este proceso. Por eso los nombres siempre se toman del IGN.

| Ubigeo | CDC | IGN |
|---|---|---|
| 021806 | NEPE�A | Nepeña |
| 081106 | KOS�IPATA | Kosñipata |
| 110102 | LA TINGUI�A | La Tinguiña |
| 110301 | NAZCA | Nasca |
| 140115 | SA�A | Saña |
| 140201 | FERRE�AFE | Ferreñafe |
| 140202 | CA�ARIS | Cañaris |
| 150105 | BRE�A | Breña |
| 150501 | SAN VICENTE DE CA�ETE | San Vicente de Cañete |
| 150516 | ZU�IGA | Zuñiga |
| 170301 | I�APARI | Iñapari |
| 200701 | PARI�AS | Pariñas |
| 220505 | CU�UMBUQUI | Cuñumbuqui |
| 220703 | CASPIZAPA | Caspisapa |
| 250201 | RAIMONDI | Raymondi |
