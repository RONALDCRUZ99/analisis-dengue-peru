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
}
