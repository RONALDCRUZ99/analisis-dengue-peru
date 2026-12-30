"""Rutas y fuentes en un solo lugar: si una URL cambia, se corrige aquí y no en cinco archivos."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"          # bronce: tal cual llega (fuera de git)
INTERIM = RAIZ / "data" / "interim"  # plata: limpio, por caso (fuera de git)
PUBLIC = RAIZ / "data" / "public"    # oro: agregados sin datos personales (en git)

# User-Agent genérico que identifica al proyecto (buena práctica al consumir servicios públicos).
USER_AGENT = "analisis-dengue-peru-etl/0.1 (+https://github.com/RONALDCRUZ99/analisis-dengue-peru)"

FUENTES = {
    "cdc_dengue": {
        "nombre": "Vigilancia Epidemiológica de dengue (CDC-MINSA)",
        "ficha": "https://www.datosabiertos.gob.pe/dataset/vigilancia-epidemiol%C3%B3gica-de-dengue",
        "url": "https://www.datosabiertos.gob.pe/sites/default/files/datos_abiertos_vigilancia_dengue_2000_2025_0.csv",
        "archivo": "cdc_dengue.csv",
        "licencia": "ODC-By 1.0",
        # El portal rechaza a todo cliente automatizado (HTTP 418, incluso robots.txt). No se suplanta
        # a un navegador: se descarga a mano desde la ficha (se actualiza ~1 vez al año). Ver DECISIONES.md.
        "acceso": "manual",
    },
    "ign_limites": {
        "nombre": "Límites administrativos del Perú, COD-AB (OCHA/HDX; fuente: Instituto Geográfico Nacional)",
        "ficha": "https://data.humdata.org/dataset/cod-ab-per",
        "url": "https://data.humdata.org/dataset/54fc7f4d-f4c0-4892-91f6-2fe7c1ecf363/resource/760d9671-f602-4e77-86ae-7c05ebb1d86b/download/per_admin_boundaries.geojson.zip",
        "archivo": "ign_limites.geojson.zip",
        "licencia": "CC BY-IGO",
    },
    "inei_poblacion": {
        "nombre": "Perú: población total proyectada al 30 de junio, por departamento, provincia y distrito, 2018-2026 (INEI)",
        "ficha": "https://www.gob.pe/institucion/inei/informes-publicaciones/6894980-peru-poblacion-total-proyectada-al-30-de-junio-de-cada-ano-segun-departamento-provincia-y-distrito-2018-2026",
        "url": "https://cdn.www.gob.pe/uploads/document/file/8261096/6894980-peru-poblacion-total-proyectada-al-30-de-junio-de-cada-ano-segun-departamento-provincia-y-distrito-2018-2026.xlsx",
        "archivo": "inei_poblacion.xlsx",
        "licencia": "Información pública del Estado peruano (se cita la fuente)",
    },
    "noaa_nino": {
        "nombre": "Índices semanales de temperatura del mar (Niño 1+2, 3, 3.4, 4), NOAA Climate Prediction Center",
        "ficha": "https://www.cpc.ncep.noaa.gov/data/indices/",
        "url": "https://www.cpc.ncep.noaa.gov/data/indices/wksst9120.for",
        "archivo": "noaa_wksst.txt",
        "licencia": "Dominio público (Gobierno de EE. UU.)",
    },
}
