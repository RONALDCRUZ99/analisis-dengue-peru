# Calidad de datos

> Generado automáticamente por `python -m etl.calidad` · 2026-12-30T04:56:40+00:00 · fuente `cdc_dengue`
> Marco: ISO/IEC 25012. Las reglas «error» detienen el proceso; los «aviso» se documentan.

**Resultado: APROBADO ✅** · 1,065,274 casos ·
2000–2025 · 662 distritos · 23 departamentos ·
955,112 confirmados · 4,197 graves

| Regla | Dimensión | Severidad | Qué revisa | Fallan | % | |
|---|---|---|---|---|---|---|
| R00 | Completitud | error | no se pierde ninguna fila entre el CSV oficial y la capa plata | 0 | 0.0 % | ✅ |
| R01 | Exactitud sintáctica | error | ubigeo de 6 dígitos | 0 | 0.0 % | ✅ |
| R02 | Consistencia | error | ubigeo coherente con sus prefijos de departamento y provincia | 0 | 0.0 % | ✅ |
| R03 | Exactitud sintáctica | error | año entre 2000 y el año actual | 0 | 0.0 % | ✅ |
| R04 | Exactitud sintáctica | error | semana epidemiológica entre 1 y 53 | 0 | 0.0 % | ✅ |
| R05 | Exactitud semántica | aviso | semana 53 solo en años que la tienen | 81 | 0.0076 % | ⚠️ |
| R06 | Completitud | error | forma clínica conocida (CIE-10 A97.0 / A97.1 / A97.2) | 0 | 0.0 % | ✅ |
| R07 | Consistencia | error | la forma clínica coincide con el nombre de la enfermedad | 0 | 0.0 % | ✅ |
| R08 | Completitud | error | tipo de diagnóstico confirmado o probable | 0 | 0.0 % | ✅ |
| R09 | Completitud | aviso | sexo informado (M/F) | 0 | 0.0 % | ✅ |
| R10 | Completitud | aviso | edad informada y con unidad conocida (años, meses, días) | 0 | 0.0 % | ✅ |
| R11 | Exactitud semántica | aviso | edad posible (0 a 110 años); si no, se deja sin edad | 14 | 0.0013 % | ⚠️ |
| R12 | Consistencia | aviso | un ubigeo tiene un solo nombre de distrito | 0 | 0.0 % | ✅ |
| R13 | Unicidad | aviso | filas idénticas (pueden ser personas distintas con mismos datos: se informan, no se borran) | 266,960 | 25.0602 % | ⚠️ |
