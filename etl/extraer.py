"""Paso 1.2 · Extracción con manifiesto (linaje de datos).

Dos modos según lo que permite cada fuente:
- automático: pregunta a la fuente (HEAD) tamaño y fecha; si no cambió, no descarga; si cambió,
  descarga a un temporal, verifica el tamaño y lo reemplaza de forma atómica.
- manual: la fuente no admite clientes automatizados. La persona descarga el archivo desde la ficha
  y lo deja en data/raw/; aquí solo se verifica y se registra.

En ambos casos el manifiesto (data/public/fuentes.json) anota de dónde vino, cuándo, cuánto pesa y
su huella SHA-256: si alguien obtiene otros números, se puede comprobar si partió del mismo archivo.

Uso: python -m etl.extraer [--forzar]
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime

import requests

from etl.config import FUENTES, PUBLIC, RAW, USER_AGENT

MANIFIESTO = PUBLIC / "fuentes.json"  # público: no tiene datos personales, sí el linaje
CABECERAS = {"User-Agent": USER_AGENT}


def _leer_manifiesto() -> dict:
    return json.loads(MANIFIESTO.read_text(encoding="utf-8")) if MANIFIESTO.exists() else {}


def _guardar_manifiesto(manifiesto: dict) -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    MANIFIESTO.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(ruta) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _ahora() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _registro(fuente: dict, destino, **extra) -> dict:
    return {
        "nombre": fuente["nombre"],
        "ficha": fuente["ficha"],
        "url": fuente["url"],
        "licencia": fuente["licencia"],
        "acceso": fuente.get("acceso", "automatico"),
        "tamano": destino.stat().st_size,
        "sha256": _sha256(destino),
        **extra,
    }


def _manual(clave: str, fuente: dict, destino, manifiesto: dict) -> bool:
    if not destino.exists():
        raise SystemExit(
            f"[{clave}] Descarga manual requerida.\n"
            f"  1. Abre {fuente['ficha']}\n"
            f"  2. Descarga el CSV y guárdalo como {destino}\n"
            f"  3. Vuelve a correr: python -m etl.extraer"
        )
    huella = _sha256(destino)
    if manifiesto.get(clave, {}).get("sha256") == huella:
        print(f"[{clave}] sin cambios (sha256 {huella[:12]}…).")
        return False
    modificado = datetime.fromtimestamp(destino.stat().st_mtime, UTC).isoformat(timespec="seconds")
    manifiesto[clave] = _registro(fuente, destino, archivo_fecha=modificado, registrado=_ahora())
    _guardar_manifiesto(manifiesto)
    print(f"[{clave}] registrado · {destino.stat().st_size / 1e6:.1f} MB · sha256 {huella[:12]}…")
    return True


def _automatico(clave: str, fuente: dict, destino, manifiesto: dict, forzar: bool) -> bool:
    previo = manifiesto.get(clave, {})
    cab = requests.head(fuente["url"], headers=CABECERAS, allow_redirects=True, timeout=60)
    cab.raise_for_status()
    tamano_remoto = int(cab.headers.get("Content-Length", 0))
    modificado = cab.headers.get("Last-Modified")

    if destino.exists() and not forzar and previo.get("tamano") == tamano_remoto and previo.get("modificado") == modificado:
        print(f"[{clave}] sin cambios (modificado {modificado}); no se descarga.")
        return False

    RAW.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix(".part")
    print(f"[{clave}] descargando {tamano_remoto / 1e6:.1f} MB…")
    with requests.get(fuente["url"], headers=CABECERAS, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(temporal, "wb") as f:
            for bloque in r.iter_content(1 << 20):
                f.write(bloque)
    if tamano_remoto and temporal.stat().st_size != tamano_remoto:
        temporal.unlink()
        raise RuntimeError(f"[{clave}] descarga incompleta")
    temporal.replace(destino)  # reemplazo atómico: nunca queda un archivo a medias

    manifiesto[clave] = _registro(fuente, destino, modificado=modificado, descargado=_ahora())
    _guardar_manifiesto(manifiesto)
    print(f"[{clave}] listo · sha256 {manifiesto[clave]['sha256'][:12]}…")
    return True


def extraer(clave: str, forzar: bool = False) -> bool:
    """Devuelve True si hay una versión nueva del archivo."""
    fuente = FUENTES[clave]
    destino = RAW / fuente["archivo"]
    manifiesto = _leer_manifiesto()
    if fuente.get("acceso") == "manual":
        return _manual(clave, fuente, destino, manifiesto)
    return _automatico(clave, fuente, destino, manifiesto, forzar)


if __name__ == "__main__":
    for clave in FUENTES:
        extraer(clave, forzar="--forzar" in sys.argv)
