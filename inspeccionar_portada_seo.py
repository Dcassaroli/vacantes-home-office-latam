from html.parser import HTMLParser
from pathlib import Path

archivo = Path("dist/blog/como-evitar-estafas-trabajo-remoto-latam/index.html")
html = archivo.read_text(encoding="utf-8")

class Inspector(HTMLParser):
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)

        if tag == "meta":
            nombre = a.get("name", "").lower()
            prop = a.get("property", "").lower()

            if nombre == "description" or prop in (
                "og:image", "og:description", "twitter:image"
            ):
                valor = a.get("content", "")
                print(f"{nombre or prop}: {valor}")
                if nombre == "description":
                    print("Longitud de descripción:", len(valor))

        if tag == "link" and a.get("rel") == "canonical":
            print("Canonical:", a.get("href"))

        if tag == "img":
            print("Imagen IMG:", a.get("src"))

inspector = Inspector()
inspector.feed(html)

print("\nREFERENCIAS A LA PORTADA")
for numero, linea in enumerate(html.splitlines(), 1):
    if "portada-estafas" in linea:
        print(f"Línea {numero}: {linea[:500]}")

print("\nREFERENCIAS A IMÁGENES EN CSS")
for numero, linea in enumerate(html.splitlines(), 1):
    if "background-image" in linea or "background:" in linea:
        if "url(" in linea:
            print(f"Línea {numero}: {linea[:400]}")

print("\nINSPECCIÓN TERMINADA")
