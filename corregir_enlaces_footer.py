import json
import shutil
from pathlib import Path
from datetime import datetime

root = Path(".")
json_path = root / "data" / "articulos.json"
base_path = root / "templates" / "base.html"

slug = "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027"

old_link = 'href=\\"/articulos/como-hacer-curriculum-formato-ats-trabajo-remoto/\\"'
new_link = 'href=\\"/blog/como-hacer-curriculum-formato-ats-trabajo-remoto/\\"'

old_footer = "Difundimos Ofertas verificadas y guías prácticas para trabajar desde casa."
new_footer = "Reunimos oportunidades laborales y guías prácticas para ayudarte a encontrar trabajo desde casa."

# Comprobar archivos y contenido antes de modificar
raw_json = json_path.read_text(encoding="utf-8")
data = json.loads(raw_json)

items = data if isinstance(data, list) else data.get("articulos", [])
article = next((x for x in items if x.get("slug") == slug), None)

if article is None:
    raise SystemExit("ERROR: No se encontró el artículo. No se modificó ningún archivo.")

if raw_json.count(old_link) != 1:
    raise SystemExit("ERROR: El enlace original no aparece exactamente una vez en el JSON. Sin cambios.")

base_text = base_path.read_text(encoding="utf-8")

if base_text.count(old_footer) != 1:
    raise SystemExit("ERROR: El texto original del footer no aparece exactamente una vez. Sin cambios.")

# Crear backups
stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
backup_json = json_path.with_name(json_path.name + "." + stamp + ".bak")
backup_base = base_path.with_name(base_path.name + "." + stamp + ".bak")

shutil.copy2(json_path, backup_json)
shutil.copy2(base_path, backup_base)

# Cambios quirúrgicos, sin reserializar el JSON
updated_json = raw_json.replace(old_link, new_link, 1)
updated_base = base_text.replace(old_footer, new_footer, 1)

json_path.write_text(updated_json, encoding="utf-8")
base_path.write_text(updated_base, encoding="utf-8")

# Validación posterior
check_data = json.loads(json_path.read_text(encoding="utf-8"))
check_items = check_data if isinstance(check_data, list) else check_data.get("articulos", [])
check_article = next((x for x in check_items if x.get("slug") == slug), None)

if check_article is None:
    raise SystemExit("ERROR: No se pudo validar el artículo.")

article_text = json.dumps(check_article, ensure_ascii=False)

checks = {
    "JSON válido": True,
    "Enlace ATS corregido": new_link.replace('\\"', '"') in article_text,
    "Enlace antiguo eliminado": old_link not in json_path.read_text(encoding="utf-8"),
    "Footer actualizado": new_footer in base_path.read_text(encoding="utf-8"),
    "CTA global conservada": "Ver vacantes disponibles" in (root / "templates" / "articulo.html").read_text(encoding="utf-8"),
    "Sin caracteres U+FFFD en plantillas": all("\ufffd" not in p.read_text(encoding="utf-8") for p in [base_path, root / "templates" / "articulo.html"])
}

print("\n========== RESULTADO ==========")
for label, ok in checks.items():
    print(("OK" if ok else "ERROR") + " - " + label)

print("\nBackups:")
print(backup_json)
print(backup_base)

if not all(checks.values()):
    raise SystemExit("Hay una validación fallida. No publiques los cambios.")

print("\nCORRECCIONES COMPLETADAS.")