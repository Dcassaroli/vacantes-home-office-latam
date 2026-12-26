from pathlib import Path
import re

ruta = Path("dist/blog/como-evitar-estafas-trabajo-remoto-latam/index.html")
html = ruta.read_text(encoding="utf-8")

esperada = (
    "Detecta falsas ofertas de home office, tareas fraudulentas y solicitudes "
    "de dinero. Aprende a verificar empresas y proteger tus datos."
)

meta = re.search(
    r'<meta name="description" content="([^"]*)"',
    html
)

pruebas = {
    "Imagen visible": 'src="/static/portada-estafas.jpg"' in html,
    "Open Graph image": 'property="og:image"' in html,
    "Twitter Card": 'name="twitter:card" content="summary_large_image"' in html,
    "Twitter image": 'name="twitter:image"' in html,
    "Descripción SEO exacta": bool(meta and meta.group(1) == esperada),
    "Descripción dentro del límite": bool(meta and len(meta.group(1)) <= 155),
    "Canonical presente": 'rel="canonical"' in html,
}

for nombre, resultado in pruebas.items():
    print(f"[{'OK' if resultado else 'ERROR'}] {nombre}")

if meta:
    print(f"\nDescripción SEO: {meta.group(1)}")
    print(f"Caracteres: {len(meta.group(1))}")

if not all(pruebas.values()):
    raise SystemExit("\nAUDITORIA FALLIDA")

print("\nTODAS LAS COMPROBACIONES CORRECTAS")