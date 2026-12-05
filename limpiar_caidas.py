import json
import shutil
from datetime import datetime
from pathlib import Path

ARCHIVO = Path("data/vacantes.json")
FECHA = datetime.now().strftime("%Y%m%d_%H%M%S")
RESPALDO = Path(f"data/vacantes_backup_{FECHA}.json")

URLS_CAIDAS = {
    "https://lnkd.in/p/gHu8-yet",
    "https://www.linkedin.com/jobs/view/4490390272/",
    "https://www.linkedin.com/jobs/view/4482709791/",
    "https://alea.teamtailor.com/jobs/8589958-technical-support-agent-latam",
    "https://www.linkedin.com/jobs/view/4476358481/",
    "https://www.linkedin.com/jobs/view/4487134035/",
}

if not ARCHIVO.exists():
    raise FileNotFoundError(f"No se encontró {ARCHIVO}")

# Respaldo previo con fecha y hora
shutil.copy2(ARCHIVO, RESPALDO)
print(f"Respaldo creado en: {RESPALDO}")

with open(ARCHIVO, "r", encoding="utf-8-sig") as f:
    datos = json.load(f)

es_lista = isinstance(datos, list)
vacantes = datos if es_lista else datos.get("vacantes", [])
original = len(vacantes)


def es_caida(vacante):
    texto = json.dumps(vacante, ensure_ascii=False)
    return any(url in texto for url in URLS_CAIDAS)


filtradas = [v for v in vacantes if not es_caida(v)]
eliminadas = original - len(filtradas)

salida = filtradas if es_lista else {**datos, "vacantes": filtradas}

with open(ARCHIVO, "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=2)

print(f"Vacantes eliminadas: {eliminadas}")
print(f"Vacantes restantes:  {len(filtradas)}")