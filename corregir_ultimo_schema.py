import json
import shutil
from pathlib import Path

archivo = Path("data/vacantes.json")
respaldo = Path("data/vacantes.json.pre_schema_fix.bak")

vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))

slug_objetivo = "keywords-studios-videogames-customer-service-escrito"

encontradas = [
    v for v in vacantes
    if v.get("slug") == slug_objetivo
]

if len(encontradas) != 1:
    raise SystemExit(
        f"ERROR: se esperaba encontrar 1 registro y se encontraron {len(encontradas)}."
    )

v = encontradas[0]

if not v.get("fecha") or not v.get("descripcion"):
    raise SystemExit("ERROR: faltan los campos originales para realizar la corrección.")

if not respaldo.exists():
    shutil.copy2(archivo, respaldo)

v["fecha_publicacion"] = v["fecha"]
v["resumen"] = v["descripcion"]

archivo.write_text(
    json.dumps(vacantes, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

print("CORRECCIÓN APLICADA")
print("Vacante:", v["titulo"])
print("fecha_publicacion:", v["fecha_publicacion"])
print("resumen:", "Copiado desde descripcion")
print("Respaldo:", respaldo)
