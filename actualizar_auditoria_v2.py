# -*- coding: utf-8 -*-
"""Actualiza SOLO auditar_vacantes_lote() en bot_vacantes_latam.py."""
from pathlib import Path
from datetime import datetime
import re
import sys

BASE = Path(__file__).resolve().parent
TARGET = BASE / "bot_vacantes_latam.py"
TEMPLATE = BASE / "bot_vacantes_latam_auditoria_lote_v2.py"


def extraer_funcion(texto: str) -> str:
    inicio = texto.find("def auditar_vacantes_lote(jobs):")
    if inicio < 0:
        raise RuntimeError("No se encontró auditar_vacantes_lote() en el archivo nuevo.")
    fin = texto.find("def exportar_auditoria_lote(", inicio)
    if fin < 0:
        raise RuntimeError("No se encontró el final de la función de auditoría.")
    return texto[inicio:fin].rstrip() + "\n\n\n"


def main() -> int:
    if not TARGET.is_file():
        print(f"ERROR: No existe {TARGET}")
        return 1
    if not TEMPLATE.is_file():
        print(f"ERROR: No existe {TEMPLATE}")
        return 1

    actual = TARGET.read_text(encoding="utf-8-sig")
    plantilla = TEMPLATE.read_text(encoding="utf-8-sig")
    nueva_funcion = extraer_funcion(plantilla)

    inicio = actual.find("def auditar_vacantes_lote(jobs):")
    if inicio < 0:
        print("ERROR: El bot actual no contiene auditar_vacantes_lote(). No se modificó nada.")
        return 1
    fin = actual.find("def exportar_auditoria_lote(", inicio)
    if fin < 0:
        print("ERROR: No se encontró exportar_auditoria_lote() después de la auditoría. No se modificó nada.")
        return 1

    actualizado = actual[:inicio] + nueva_funcion + actual[fin:]
    try:
        compile(actualizado, str(TARGET), "exec")
    except SyntaxError as exc:
        print(f"ERROR: La nueva versión no compila: {exc}. No se modificó nada.")
        return 1

    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = TARGET.with_name(f"bot_vacantes_latam.py.{marca}.bak")
    temporal = TARGET.with_name("bot_vacantes_latam.py.tmp")

    backup.write_bytes(TARGET.read_bytes())
    try:
        temporal.write_text(actualizado, encoding="utf-8", newline="\n")
        # Validación final del archivo temporal antes del reemplazo.
        compile(temporal.read_text(encoding="utf-8"), str(TARGET), "exec")
        temporal.replace(TARGET)
    except Exception as exc:
        if temporal.exists():
            temporal.unlink()
        if backup.exists():
            TARGET.write_bytes(backup.read_bytes())
        print(f"ERROR: No se pudo instalar el cambio: {exc}")
        print("Se restauró el respaldo original.")
        return 1

    print("ACTUALIZACIÓN TERMINADA")
    print(f"Bot actualizado: {TARGET}")
    print(f"Respaldo creado: {backup}")
    print("Solo se reemplazó auditar_vacantes_lote().")
    print("No se modificó data/vacantes.json, no se generó el sitio ni se publicó nada.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
