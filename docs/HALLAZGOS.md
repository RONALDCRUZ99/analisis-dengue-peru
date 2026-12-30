# Hallazgos del análisis exploratorio (plan 2)

> Cada hallazgo con su número, su gráfico y su limitación. Cuaderno reproducible:
> [analisis/02_exploratorio.ipynb](../analisis/02_exploratorio.ipynb) (lee solo la capa oro).
> Corte: casos CDC-MINSA 2000–2025 · sala situacional SE 49-2026 · mar NOAA SE 51-2026 · 2026-12-30.

## H1 · El dengue crece, y 2023–2024 fueron excepcionales

![Casos por año](figuras/21_casos_anuales.png)

- Años epidémicos detectados por la regla (D-015): **2017, 2023 y 2024**, los mismos registrados por el CDC.
- 2023 (256 641) y 2024 (271 531) casi cuadruplicaron el récord anterior (2017: 68 290).
- 2026 va en 170 988 casos a la SE 49 (sala situacional), el tercer año más alto de la serie.
- **Limitación:** son casos notificados; parte del aumento puede venir de mejor vigilancia y más pruebas.

## H2 · La temporada depende de la región

![Temporada](figuras/22_temporada.png)

- Costa: temporada corta y concentrada. Piura: 10 % de los casos en la SE 11, pico en la SE 18 (inicios de
  mayo), 90 % en la SE 31. Lima y Callao: pico en la SE 15–16.
- Selva (Loreto, San Martín, Ucayali, Madre de Dios): transmisión casi todo el año.
- **Uso en el tablero:** «En Piura la temporada suele ir de mediados de marzo a fines de julio».

## H3 · Canal endémico: «¿está por encima de lo normal?»

![Canal endémico](figuras/23_canal_endemico.png)

- Método de cuartiles de la OPS con 7 años base sin epidémicos (D-015). 2025 empezó en zona de epidemia
  (arrastre de 2024) y volvió a lo esperado desde mediados de año.
- **Limitación:** donde el dengue es nuevo (Lima), la base es baja y un aumento moderado sale «epidemia».

## H4 · La temperatura acompaña al dengue; la lluvia, solo en la costa norte

![Rezago del clima](figuras/24_rezago_clima.png)

- Sobre anomalías (sin la estacionalidad), 71 provincias con ≥ 500 casos, 2018–2025:
  - **Temperatura:** correlación ~0,30 (r > 0,2 en 53 de 71 provincias), pero plana de 0 a 12 semanas: hay
    asociación, no un rezago preciso (la anomalía de temperatura dura semanas).
  - **Lluvia:** sin señal nacional (r ≈ −0,04); señal débil en la costa norte (r 0,15–0,22, 8–12 semanas).
- **Limitación:** correlación no es causalidad; el clima es modelado (NASA POWER, ~50 km), no de estación.

## H5 · El mar frente al norte nunca estuvo tan caliente en la serie

![Niño costero](figuras/25_nino_costero.png)

- Las grandes epidemias de la costa norte llegaron tras calentamientos del mar Niño 1+2: 2017 (+2,3 °C) y
  2023 (+3,5 °C). Correlación anomalía del mar–casos: 0,34 a 0,50 en Tumbes, Piura, Lambayeque y La Libertad.
- **A fines de 2026 la anomalía llega a +5,2 / +6,4 °C, la más alta desde 2000.** En la SE 47-2026 La
  Libertad, Lambayeque y Piura ya encabezaban los casos del país.
- **Es una señal, no un pronóstico.** El plan 5 medirá cuánto anticipa realmente.

## H6 · Las tasas de distritos chicos casi no engañan aquí

![Suavizado](figuras/26_suavizado.png)

- Suavizado bayesiano empírico hacia la tasa del departamento: solo 57 de 3 165 distritos-año con casos
  cambian mucho. Llipata (Palpa, Ica), 9 096 por 100 000 en 2024, es real: 172 casos (corrige lo dicho en D-012).
- **Uso en el tablero:** el mapa por distrito usa la tasa suavizada y muestra siempre los casos.

## H7 · Perfil de los casos

![Perfil](figuras/27_perfil.png)

- Adultos de 30–59 años: 38 % de los casos 2018–2025. En menores de 18 hay más casos en hombres; desde los
  18, en mujeres.
- **Limitación:** sin población por edad no se puede comparar el riesgo entre grupos; solo la proporción.
