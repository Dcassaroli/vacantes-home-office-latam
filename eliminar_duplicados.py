import json
import re
import shutil
from datetime import datetime
from pathlib import Path

ARCHIVO = Path("data/vacantes.json")
FECHA = datetime.now().strftime("%Y%m%d_%H%M%S")
RESPALDO = Path(f"data/vacantes_backup_{FECHA}.json")
REGEX_URL = re.compile(r"https?://[^\s\"'<>]+")


def extraer_url(obj):
    if isinstance(obj, str):
        match = REGEX_URL.search(obj)
        if match:
            return match.group(0).rstrip(".,);]")
    elif isinstance(obj, dict):
        for clave, valor in obj.items():
            if any(k in clave.lower() for k in ("url", "link", "enlace", "aplica", "postul", "web")):
                encontrada = extraer_url(valor)
                if encontrada:
                    return encontrada
        for valor in obj.values():
            encontrada = extraer_url(valor)
            if encontrada:
                return encontrada
    elif isinstance(obj, list):
        for elem in obj:
            encontrada = extraer_url(elem)
            if encontrada:
                return encontrada
    return ""


shutil.copy2(ARCHIVO, RESPALDO)
print(f"Respaldo creado en: {RESPALDO}")

with open(ARCHIVO, "r", encoding="utf-8-sig") as f:
    datos = json.load(f)

es_lista = isinstance(datos, list)
vacantes = datos if es_lista else datos.get("vacantes", [])

urls_vistas = set()
unicas = []
eliminadas = []

for v in vacantes:
    url = extraer_url(v).lower()
    if url and url in urls_vistas:
        titulo = v.get("titulo") or v.get("title") or "Sin título"
        eliminadas.append(f"{titulo} -> {url}")
    else:
        if url:
            urls_vistas.add(url)
        unicas.append(v)

salida = unicas if es_lista else {**datos, "vacantes": unicas}

with open(ARCHIVO, "w", encoding="utf-8") as f:
    json.dump(salida, f, ensure_ascii=False, indent=2)

print(f"Duplicados eliminados: {len(eliminadas)}")
for item in eliminadas:
    print(f" - {item}")
print(f"Vacantes restantes: {len(unicas)}")