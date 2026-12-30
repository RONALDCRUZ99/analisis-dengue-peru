"""Descarga automática de las tablas Excel de la sala situacional diaria del CDC (D-018).

La sala es una app Shiny: el archivo se genera dentro de una sesión del navegador y no hay enlace directo.
Por eso se usa un navegador automático (Playwright), con estas reglas:
- se identifica con el User-Agent del proyecto (no se hace pasar por una persona);
- una sola sesión al día, descargas en serie y con esperas: la carga equivale a una visita humana;
- si la app cambia y algo no se encuentra, falla con un mensaje claro y no publica nada.

Las tablas se guardan en `data/raw/sala_diaria/<fecha de corte>/`, que luego lee `etl.sala_diaria`.

Uso:
  python -m etl.descarga_sala_diaria             # Chromium de Playwright (GitHub Actions)
  python -m etl.descarga_sala_diaria --edge      # Microsoft Edge instalado (equipo local)
"""
from __future__ import annotations

import re
import sys
import time
from datetime import date

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

from etl.config import RAW, USER_AGENT
from etl.sala_diaria import URL

# id del botón de descarga en la app → nombre con que se guarda (el lector reconoce la tabla por su cabecera)
TABLAS = {
    "tab-dl_tbl_dep": "indicadores_departamento.xlsx",
    "tab-dl_tbl_dis": "indicadores_distrito.xlsx",
    "tab-dl_casos_sem": "casos_por_semana.xlsx",
    "tab-dl_def_sem": "defunciones_por_semana.xlsx",
    "tab-dl_hosp_sem": "hospitalizados_por_semana.xlsx",
    "tab-dl_tbl_edad_sexo": "edad_y_sexo.xlsx",
}
OBLIGATORIAS = {"tab-dl_tbl_dep", "tab-dl_casos_sem"}
ESPERA_MS = 90_000
INTENTOS = 3


def _abrir_pestanas(pagina, boton_id: str) -> None:
    """Activa, de afuera hacia adentro, cada pestaña que contiene al botón (Shiny no dibuja lo oculto)."""
    paneles = pagina.eval_on_selector(
        f"#{boton_id}",
        "el => { const ids = []; for (let p = el.closest('.tab-pane'); p; p = p.parentElement.closest('.tab-pane'))"
        " ids.unshift(p.id); return ids; }")
    for panel in paneles:
        pestana = pagina.locator(f'a[href="#{panel}"], button[data-bs-target="#{panel}"]').first
        if pestana.count():
            pestana.click()
            pagina.wait_for_timeout(1_500)


def descargar(usar_edge: bool = False) -> tuple[date, list[str], list[str]]:
    with sync_playwright() as p:
        navegador = p.chromium.launch(channel="msedge" if usar_edge else None, headless=True)
        contexto = navegador.new_context(user_agent=USER_AGENT, accept_downloads=True, locale="es-PE")
        pagina = contexto.new_page()
        for intento in range(1, INTENTOS + 1):  # el servidor del CDC a veces no responde: se reintenta
            try:
                pagina.goto(URL, wait_until="networkidle", timeout=ESPERA_MS)
                break
            except PlaywrightError:
                if intento == INTENTOS:
                    raise
                time.sleep(30 * intento)
        # Como haría una persona: con «Dengue» y «NACIONAL» elegidos por defecto, se pulsa «Procesar».
        # Antes hay que esperar a que la sesión de Shiny esté conectada; si no, el clic no hace nada.
        pagina.wait_for_function("() => window.Shiny && Shiny.shinyapp && Shiny.shinyapp.isConnected()",
                                 timeout=ESPERA_MS)
        pagina.wait_for_timeout(5_000)
        pagina.get_by_role("button", name=re.compile("Procesar")).click(timeout=ESPERA_MS)
        pagina.wait_for_timeout(20_000)  # la app calcula todo tras «Procesar»; cada tabla se espera abajo

        texto = pagina.locator("body").text_content(timeout=ESPERA_MS) or ""
        hallado = re.search(r"Corte diario:\s*(\d{2})-(\d{2})-(\d{4})", texto)
        if not hallado:
            raise RuntimeError("No se encontró la fecha de corte en la página (¿cambió la app?).")
        dia, mes, anio = hallado.groups()
        corte = date(int(anio), int(mes), int(dia))
        destino = RAW / "sala_diaria" / corte.isoformat()
        destino.mkdir(parents=True, exist_ok=True)

        ok, fallidas = [], []
        for boton_id, nombre in TABLAS.items():
            try:
                _abrir_pestanas(pagina, boton_id)
                boton = pagina.locator(f"#{boton_id}:not(.disabled)")
                boton.wait_for(state="visible", timeout=ESPERA_MS * 2)
                with pagina.expect_download(timeout=ESPERA_MS) as descarga:
                    boton.click()
                descarga.value.save_as(destino / nombre)
                ok.append(nombre)
                pagina.wait_for_timeout(2_000)  # pausa cortés entre descargas
            except PlaywrightTimeout:
                fallidas.append(nombre)
        navegador.close()

    faltan = [TABLAS[b] for b in OBLIGATORIAS if TABLAS[b] not in ok]
    if faltan:
        raise RuntimeError(f"No se pudieron descargar tablas obligatorias: {faltan}")
    return corte, ok, fallidas


def main(argv: list[str]) -> int:
    try:
        corte, ok, fallidas = descargar(usar_edge="--edge" in argv)
    except Exception as e:  # noqa: BLE001 - cualquier fallo se informa y el flujo se detiene sin publicar
        print(f"✗ Descarga fallida: {e}")
        return 2
    print(f"✓ Corte {corte}: {len(ok)} tablas → data/raw/sala_diaria/{corte}/ ({', '.join(ok)})")
    if fallidas:
        print(f"  ⚠ No disponibles: {', '.join(fallidas)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
