# Boceto del tablero (plan 3, paso 3.3)

Boceto de baja fidelidad en blanco y negro: define **qué va y dónde**, no colores ni tipografía (eso viene
con el sistema de diseño). Usa el mapa real del IGN y cifras reales de la capa oro; los recuadros rayados
«[ … ]» son partes aún sin gráfico definido. Cada número negro remite a un requerimiento (RF/RNF) de
[REQUERIMIENTOS-TABLERO.md](../REQUERIMIENTOS-TABLERO.md).

| Pantalla | Imagen |
|---|---|
| 1 · Perú (vista inicial, escritorio) | ![Perú](01_peru.png) |
| 2 · Departamento (clic en Piura) | ![Departamento](02_departamento.png) |
| 3 · Móvil (360 px) | ![Móvil](03_movil.png) |

Regenerar: `python docs/boceto/generar.py --capturas` (necesita `data/raw/ign_limites.geojson.zip` y Edge).
