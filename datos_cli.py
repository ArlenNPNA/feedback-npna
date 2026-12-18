"""
datos_cli.py — Respaldar, vaciar o recargar la base de datos desde la terminal
==============================================================================

Usa la misma base que la app: DATABASE_URL (entorno o .streamlit/secrets.toml);
si no hay, el SQLite local datos/feedback.db.

    python datos_cli.py exportar [archivo.json]   Respaldo de todo en un JSON
    python datos_cli.py importar archivo.json     Agrega a la base lo de un respaldo
    python datos_cli.py semilla                   Borra todo y pone los datos ficticios de ejemplo
    python datos_cli.py vaciar                    Borra TODO el feedback (antes de publicarla)

"vaciar" y "semilla" piden confirmación y no se pueden deshacer: exporta antes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import almacen


def confirmar(accion: str) -> bool:
    print(f"Base: {almacen.url_base().split('@')[-1]}")   # sin usuario ni contraseña
    print(f"Esto va a {accion}. No se puede deshacer.")
    return input('Escribe BORRAR para continuar: ').strip() == "BORRAR"


def main(args: list[str]) -> int:
    if not args:
        print(__doc__)
        return 1
    orden = args[0]
    if orden == "exportar":
        archivo = Path(args[1] if len(args) > 1 else f"respaldo_{almacen.ahora()[:10]}.json")
        archivo.write_text(json.dumps(almacen.exportar(), ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Listo: {archivo}")
    elif orden == "importar" and len(args) > 1:
        almacen.importar(json.loads(Path(args[1]).read_text(encoding="utf-8")))
        print("Listo.")
    elif orden == "semilla":
        if confirmar("borrar todo y poner los datos ficticios de ejemplo"):
            almacen.reiniciar_demo()
            print("Listo.")
    elif orden == "vaciar":
        if confirmar("borrar todo el feedback, solicitudes, planes, proyectos y buzón de HR"):
            almacen.vaciar()
            print("Listo: la base quedó vacía.")
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
