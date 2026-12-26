import json
from pathlib import Path
from html.parser import HTMLParser

ARCHIVO = Path("data/articulos.json")

SLUG_RUTA = "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027"
SLUG_ESTAFAS = "como-evitar-estafas-trabajo-remoto-latam"

class AnalizadorEnlaces(HTMLParser):
    def __init__(self):
        super().__init__()
        self.enlaces = []
        self.actual = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.actual = {
                "href": dict(attrs).get("href", ""),
                "texto": ""
            }

    def handle_data(self, data):
        if self.actual is not None:
            self.actual["texto"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.actual is not None:
            self.enlaces.append(self.actual)
            self.actual = None

with ARCHIVO.open("r", encoding="utf-8") as f:
    articulos = json.load(f)

ruta = [a for a in articulos if a.get("slug") == SLUG_RUTA]
estafas = [a for a in articulos if a.get("slug") == SLUG_ESTAFAS]

if len(ruta) != 1 or len(estafas) != 1:
    raise SystemExit("ERROR: no se encontraron exactamente los dos artículos.")

print("=" * 75)
print("1. ENLACES ACTUALES DE LA RUTA GRATUITA 2027")
print("=" * 75)

analizador = AnalizadorEnlaces()
analizador.feed(ruta[0].get("contenido_html", ""))

for i, enlace in enumerate(analizador.enlaces, 1):
    print(f"{i}. TEXTO: {enlace['texto'].strip()}")
    print(f"   URL:   {enlace['href']}")

print("\nTotal de enlaces:", len(analizador.enlaces))

print("\n" + "=" * 75)
print("2. HTML ACTUAL DE LA GUIA ANTIESTAFAS")
print("=" * 75)
print(estafas[0].get("contenido_html", ""))

print("\n" + "=" * 75)
print("3. METADATOS QUE SE DEBEN PRESERVAR")
print("=" * 75)

for articulo in (ruta[0], estafas[0]):
    print("\nSlug:", articulo["slug"])
    for campo in ("titulo", "descripcion", "categoria",
                  "lectura", "fecha_publicacion", "imagen"):
        print(f"{campo}: {articulo.get(campo)}")

print("\nDIAGNOSTICO TERMINADO. NO SE MODIFICO NINGUN ARCHIVO.")
