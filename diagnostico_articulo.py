import json
from pathlib import Path

root = Path(".")
slug = "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027"
targets = [
    "como-hacer-curriculum-formato-ats-trabajo-remoto",
    "Buscando tu próximo empleo remoto",
    "Ofertas verificadas",
    'href="/empleos/"',
    'href="/articulos/'
]

print("\n========== 1. ARTICULO EN JSON ==========")
data = json.loads((root / "data" / "articulos.json").read_text(encoding="utf-8"))
items = data if isinstance(data, list) else data.get("articulos", [])
for item in items:
    if item.get("slug") == slug:
        html = str(item.get("contenido", item.get("contenido_html", "")))
        print("Slug:", item.get("slug"))
        print("Titulo:", item.get("titulo"))
        print("\nEnlaces y llamadas a la accion:")
        for line in html.splitlines():
            low = line.lower()
            if "href=" in low or "buscando tu próximo" in low or "ver vacantes" in low:
                print(line.strip()[:700])
        print("\nEnlaces Alison:")
        for line in html.splitlines():
            if "alison.com" in line.lower() or "efset.org" in line.lower():
                print(line.strip()[:900])
        break
else:
    print("No se encontro el articulo en articulos.json")

print("\n========== 2. HTML GENERADO ==========")
dist = root / "dist"
matches = list(dist.rglob(f"*{slug}*.html")) if dist.exists() else []
if not matches:
    print("No se encontro HTML generado con el slug.")
for path in matches:
    print("\nARCHIVO:", path)
    content = path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    for i, line in enumerate(lines):
        low = line.lower()
        if any(t.lower() in low for t in targets) or "alison.com" in low:
            print(f"{i+1}: {line.strip()[:900]}")

print("\n========== 3. PLANTILLAS ==========")
folders = [root / "templates"]
for folder in folders:
    if not folder.exists():
        print("No existe:", folder)
        continue
    for path in folder.rglob("*.html"):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue
        found = []
        for i, line in enumerate(lines):
            low = line.lower()
            if any(t.lower() in low for t in targets):
                found.append((i+1, line.strip()[:500]))
        if found:
            print("\nPLANTILLA:", path)
            for number, line in found:
                print(f"{number}: {line}")

print("\n========== FIN DEL DIAGNOSTICO ==========")