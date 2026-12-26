import json
import shutil
from pathlib import Path
from datetime import datetime

archivo = Path("data/vacantes.json")
slug = "keywords-studios-videogames-customer-service-escrito"

vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))

coincidencias = [v for v in vacantes if v.get("slug") == slug]

if len(coincidencias) != 1:
    raise SystemExit(f"ERROR: se encontraron {len(coincidencias)} registros.")

v = coincidencias[0]

print("Registro:", v.get("titulo"))
print("Salario actual:", v.get("salario"))
print("Tipo actual:", repr(v.get("tipo_contratacion")))
print("Enlace actual:", repr(v.get("enlace_aplicacion")))

if not v.get("salario"):
    raise SystemExit("ERROR: el salario está vacío. No se modificó nada.")

if v.get("tipo_contratacion") or v.get("enlace_aplicacion"):
    raise SystemExit("ERROR: algún campo ya contiene información. Revisión manual necesaria.")

respaldo = archivo.with_name(
    f"vacantes.json.pre_keywords_fix_{datetime.now():%Y%m%d_%H%M%S}.bak"
)

shutil.copy2(archivo, respaldo)

v["tipo_contratacion"] = "Tiempo completo, permanente"
v["enlace_aplicacion"] = "https://apply.workable.com/keywords-intl1/j/3B6B6BEFCB"

archivo.write_text(
    json.dumps(vacantes, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

verificacion = json.loads(archivo.read_text(encoding="utf-8"))
registro = next(x for x in verificacion if x.get("slug") == slug)

print("\nCORRECCIÓN APLICADA")
print("Tipo:", registro["tipo_contratacion"])
print("Salario conservado:", registro["salario"])
print("Enlace:", registro["enlace_aplicacion"])
print("Respaldo:", respaldo)
print("Total de registros:", len(verificacion))
