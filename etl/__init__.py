"""ETL del proyecto analisis-dengue-peru (ver docs/PLAN-1.md)."""
import sys

# La consola de Windows usa cp1252 y no imprime «→» ni «·»; GitHub Actions ya usa UTF-8.
for _flujo in (sys.stdout, sys.stderr):
    if hasattr(_flujo, "reconfigure"):
        _flujo.reconfigure(encoding="utf-8")
