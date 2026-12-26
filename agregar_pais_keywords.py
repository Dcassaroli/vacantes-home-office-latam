import json
import shutil
from pathlib import Path

archivo = Path("data/vacantes.json")
respaldo = Path("data/vacantes.json.pre_paises_fix.bak")

vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))

objetivo = "keywords-studios-videogames-customer-service-escrito"
registros = [v for v in vacantes if v.get("slug") == objetivo]

if len(registros) != 1:
    raise SystemExit("ERROR: el registro no es único.")

if not respaldo.exists():
    shutil.copy2(archivo, respaldo)

registros[0]["paises"] = ["México"]

archivo.write_text(
    json.dumps(vacantes, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8"
)

print("País agregado correctamente: México")
