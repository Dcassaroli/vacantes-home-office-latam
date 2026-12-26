import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path.cwd()
JSON_FILE = ROOT / "data" / "articulos.json"
SLUG = "certificar-ingles-c1-gratis-home-office"

ATS_TEXT = "guía para crear un currículum compatible con sistemas ATS"
ATS_URL = "/blog/como-hacer-curriculum-formato-ats-trabajo-remoto/"
VACANTES_TEXT = "Ver vacantes disponibles"
VACANTES_URL = "/empleos/"
ALISON_DOMAIN = "alison.com/es/curso/diplomatura-en-ingles-nivel-c1"

def backup(path):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = path.with_name(path.name + "." + stamp + ".bak")
    shutil.copy2(path, target)
    print("Respaldo:", target)

def link_phrase(html, phrase, url):
    parts = re.split(r'(<a\b[^>]*>.*?</a\s*>)', html, flags=re.I | re.S)

    # Si ya existe un enlace con ese texto, no duplicarlo.
    for part in parts:
        if re.match(r'<a\b', part, flags=re.I) and phrase.casefold() in part.casefold():
            return html, False

    for i, part in enumerate(parts):
        if re.match(r'<a\b', part, flags=re.I):
            continue
        if phrase in part:
            replacement = f'<a href="{url}">{phrase}</a>'
            parts[i] = part.replace(phrase, replacement, 1)
            return "".join(parts), True

    raise ValueError("No se encontró el texto para enlazar: " + phrase)

def fix_alison(html):
    pattern = re.compile(
        r'(?P<prefix>\bhref\s*=\s*)(?P<quote>["\'])(?P<url>[^"\']*'
        + re.escape(ALISON_DOMAIN)
        + r'[^"\']*)(?P=quote)',
        flags=re.I
    )

    matches = list(pattern.finditer(html))
    if not matches:
        raise ValueError("No se encontró el enlace de Alison en el artículo.")

    changed = False

    def replace(match):
        nonlocal changed
        old_url = match.group("url")
        new_url = old_url.replace("\\&", "&").replace("&amp;", "&")
        # Mantener los parámetros existentes y corregir su codificación HTML.
        new_url = new_url.replace("&", "&amp;")
        if new_url != old_url:
            changed = True
        return (
            match.group("prefix")
            + match.group("quote")
            + new_url
            + match.group("quote")
        )

    return pattern.sub(replace, html), changed

if not JSON_FILE.exists():
    raise SystemExit("ERROR: No existe data/articulos.json")

with JSON_FILE.open("r", encoding="utf-8-sig") as f:
    articles = json.load(f)

if not isinstance(articles, list):
    raise SystemExit("ERROR: articulos.json no contiene un arreglo.")

found = [a for a in articles if a.get("slug") == SLUG]
if len(found) != 1:
    raise SystemExit("ERROR: No se encontró exactamente un artículo con ese slug.")

article = found[0]
content_key = "contenido_html"
content = article.get(content_key, "")

if not isinstance(content, str) or not content:
    raise SystemExit("ERROR: El artículo no contiene contenido_html.")

# Preparar primero todos los cambios en memoria.
new_content, ats_changed = link_phrase(content, ATS_TEXT, ATS_URL)
new_content, alison_changed = fix_alison(new_content)

# El CTA puede estar en el artículo o en una plantilla.
template_changes = []
if VACANTES_TEXT in new_content:
    new_content, cta_changed = link_phrase(
        new_content, VACANTES_TEXT, VACANTES_URL
    )
    article[content_key] = new_content
    print("CTA: corregido en el contenido del artículo.")
else:
    candidates = []
    for path in (ROOT / "templates").rglob("*.html"):
        raw = path.read_text(encoding="utf-8")
        parts = re.split(r'(<a\b[^>]*>.*?</a\s*>)', raw, flags=re.I | re.S)
        already_linked = any(
            re.match(r'<a\b', p, flags=re.I)
            and VACANTES_TEXT in p
            for p in parts
        )
        if not already_linked and any(
            not re.match(r'<a\b', p, flags=re.I) and VACANTES_TEXT in p
            for p in parts
        ):
            candidates.append((path, raw))

    if len(candidates) != 1:
        raise SystemExit(
            "ERROR: No se pudo identificar una única plantilla para el CTA. "
            f"Coincidencias encontradas: {len(candidates)}. No se guardaron cambios."
        )

    path, raw = candidates[0]
    updated, cta_changed = link_phrase(raw, VACANTES_TEXT, VACANTES_URL)
    template_changes.append((path, updated))
    print("CTA: corregido en", path.relative_to(ROOT))

# Guardar solo si hay cambios y crear respaldos antes de escribir.
json_changed = new_content != content
if json_changed:
    backup(JSON_FILE)
    article[content_key] = new_content
    with JSON_FILE.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
        f.write("\n")

for path, updated in template_changes:
    if updated != path.read_text(encoding="utf-8"):
        backup(path)
        path.write_text(updated, encoding="utf-8", newline="\n")

# Comprobar que el JSON sigue siendo un arreglo válido.
with JSON_FILE.open("r", encoding="utf-8") as f:
    check = json.load(f)

if not isinstance(check, list) or len(check) != len(articles):
    raise SystemExit("ERROR: Falló la validación del JSON.")

article_check = next(a for a in check if a.get("slug") == SLUG)
if ATS_TEXT not in article_check[content_key]:
    raise SystemExit("ERROR: No se conservó el texto del enlace ATS.")
if ALISON_DOMAIN not in article_check[content_key]:
    raise SystemExit("ERROR: No se conservó el enlace de Alison.")

print("\nCAMBIOS PREPARADOS")
print("ATS:", "actualizado" if ats_changed else "ya estaba enlazado")
print("Alison:", "URL corregida" if alison_changed else "URL ya estaba correcta")
print("CTA:", "actualizado")
print("Artículo:", article_check.get("titulo", SLUG))

# Generar el sitio.
print("\nGenerando el sitio...")
result = subprocess.run(
    [sys.executable, "build.py"],
    cwd=ROOT,
    text=True
)
if result.returncode != 0:
    raise SystemExit("ERROR: build.py terminó con errores.")

# Localizar y validar la página generada.
html_path = ROOT / "dist" / "blog" / SLUG / "index.html"
if not html_path.exists():
    raise SystemExit("ERROR: No se encontró el HTML generado: " + str(html_path))

html = html_path.read_text(encoding="utf-8")

checks = {
    "Enlace ATS": ATS_URL in html and ATS_TEXT in html,
    "Enlace Alison": ALISON_DOMAIN in html and "\\&" not in html,
    "CTA de vacantes": VACANTES_URL in html and VACANTES_TEXT in html,
    "Título del artículo": article_check["titulo"] in html,
    "Contenido EF SET": "EF SET" in html,
    "Contenido Alison": "Alison" in html,
}

print("\nVALIDACIÓN DEL HTML")
for name, ok in checks.items():
    print(("OK - " if ok else "ERROR - ") + name)

if not all(checks.values()):
    raise SystemExit(
        "\nLa validación no pasó por completo. No se abrirá la página."
    )

print("\nTOTAL:", sum(checks.values()), "de", len(checks))
print("Página local:", html_path)
print("No se realizó ningún push ni publicación.")