# Dengue en el Perú · tablero abierto

Proyecto independiente de análisis de datos para la comunidad: dónde está el dengue, si está por
encima de lo normal y qué puede venir, en un tablero web con mapa que se actualiza solo.

**Estado:** ✅ [Plan 0](docs/PLAN-0.md) preguntas y fuentes · ✅ [Plan 1](docs/PLAN-1.md) ETL · ✅ [Plan 2](docs/PLAN-2.md) análisis → [hallazgos](docs/HALLAZGOS.md) ([contraste](docs/CONTRASTE.md)) · 🔄 [Plan 3](docs/PLAN-3.md) tablero web

Documentación: [arquitectura](docs/ARQUITECTURA.md) · [calidad](docs/CALIDAD.md) · [geografía](docs/GEOGRAFIA.md) · [población](docs/POBLACION.md) ·
[diccionario](docs/DICCIONARIO.md) · [decisiones](docs/DECISIONES.md)

## Fuentes

- Sala situacional diaria de dengue, CDC-MINSA (año en curso, descarga automática de lunes a viernes; [D-018](docs/DECISIONES.md))
- Sala situacional de dengue, CDC-MINSA (PDF semanal, respaldo)
- Población proyectada por distrito 2018–2026, INEI
- Clima diario: NASA POWER (MERRA-2), NASA Langley Research Center
- Temperatura del mar, índice Niño 1+2: NOAA Climate Prediction Center
- Vigilancia Epidemiológica de dengue, CDC-MINSA · Plataforma Nacional de Datos Abiertos (ODC-By)
- Límites administrativos del Perú, COD-AB (OCHA/HDX, fuente IGN) (CC BY-IGO)

## Referencias

- Evangelista Sifuentes, R. Y. (2026). Datos y código: Niño Costero y dengue en el norte del Perú,
  2000–2025. Zenodo. https://doi.org/10.5281/zenodo.25212840 (CC BY 4.0). Referencia metodológica
  (rezagos del clima); sus datos no se usan en este proceso.

## Aviso

No es una alerta oficial ni consejo médico. Ante síntomas, acude a tu establecimiento de salud.

## Licencias

- Código: MIT ([LICENSE](LICENSE)).
- Datos derivados: se publican con la atribución que exige cada fuente (ODC-By, CC BY 4.0, CC BY-IGO).
