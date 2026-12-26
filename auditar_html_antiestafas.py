from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
import re

HTML = Path("dist/blog/como-evitar-estafas-trabajo-remoto-latam/index.html")
DIST = Path("dist")

if not HTML.exists():
    raise SystemExit(f"ERROR: no existe {HTML}")

class Auditor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.headings = []
        self.current_heading = None
        self.title = []
        self.in_title = False
        self.description = None
        self.images = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)

        if tag == "a":
            self.links.append({
                "href": a.get("href", ""),
                "text": "",
                "rel": a.get("rel", "")
            })

        if tag in ("h1", "h2", "h3"):
            self.current_heading = {"tag": tag, "text": ""}

        if tag == "title":
            self.in_title = True

        if tag == "meta" and a.get("name", "").lower() == "description":
            self.description = a.get("content", "")

        if tag == "img":
            self.images.append(a.get("src", ""))

    def handle_endtag(self, tag):
        if tag in ("h1", "h2", "h3") and self.current_heading:
            self.headings.append(self.current_heading)
            self.current_heading = None

        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.links:
            # El último enlace recibe el texto mientras no se cierre.
            pass

        if self.current_heading:
            self.current_heading["text"] += data

        if self.in_title:
            self.title.append(data)

parser = Auditor()
html = HTML.read_text(encoding="utf-8")
parser.feed(html)

# Extraer los enlaces con un segundo recorrido que conserva su texto.
class LinksParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.active = None

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            a = dict(attrs)
            self.active = {
                "href": a.get("href", ""),
                "text": "",
                "rel": a.get("rel", "")
            }

    def handle_data(self, data):
        if self.active is not None:
            self.active["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.active is not None:
            self.links.append(self.active)
            self.active = None

lp = LinksParser()
lp.feed(html)

print("=" * 70)
print("AUDITORÍA DEL HTML DE LA GUÍA ANTIESTAFAS")
print("=" * 70)

print("\n1. SEO")
print("Título:", "".join(parser.title).strip())
print("Meta descripción:", parser.description or "NO ENCONTRADA")
print("Longitud HTML:", len(html), "caracteres")

print("\n2. ENCABEZADOS")
for h in parser.headings:
    print(f'{h["tag"].upper()}: {h["text"].strip()}')

print("\n3. ENLACES")
internos = []
externos = []

for link in lp.links:
    href = link["href"].strip()
    if not href:
        continue

    if href.startswith(("http://", "https://")):
        externos.append(link)
    elif href.startswith("/") and not href.startswith("//"):
        internos.append(link)

print(f"Enlaces internos: {len(internos)}")
print(f"Enlaces externos: {len(externos)}")

fallos = []

for link in internos:
    href = link["href"]
    ruta = urlparse(href).path

    if not ruta or ruta == "/":
        destino = DIST / "index.html"
    else:
        destino = DIST / ruta.lstrip("/")

        if ruta.endswith("/"):
            destino = destino / "index.html"
        elif not destino.suffix:
            destino = destino / "index.html"

    existe = destino.exists()

    print(
        ("OK " if existe else "FALTA ") +
        f'{link["text"].strip()} -> {href}'
    )

    if not existe:
        fallos.append(href)

print("\nENLACES EXTERNOS:")
for link in externos:
    print(f'{link["text"].strip()} -> {link["href"]}')
    if "noopener" not in link["rel"]:
        print("  AVISO: revisar rel noopener")

print("\n4. IMAGENES")
for imagen in parser.images:
    if imagen.startswith("/"):
        existe = (DIST / imagen.lstrip("/")).exists()
        print(("OK " if existe else "FALTA ") + imagen)

print("\n5. CONTENIDO")
for frase in [
    "Nunca pagues para conseguir un empleo",
    "falsas tareas",
    "Comprueba la empresa",
    "Protege tu currículum",
    "Qué hacer si ya compartiste dinero o documentos",
    "Lista de comprobación antes de postularte",
    "Preguntas frecuentes",
    "garantizar que una oferta permanezca activa"
]:
    print(("OK " if frase.lower() in html.lower() else "REVISAR ") + frase)

print("\n" + "=" * 70)
print("RESULTADO")
print("Enlaces internos rotos:", len(fallos))
for fallo in fallos:
    print(" -", fallo)

if fallos:
    print("AUDITORÍA: REQUIERE CORRECCIONES")
    raise SystemExit(1)
else:
    print("AUDITORÍA DE ENLACES INTERNOS: CORRECTA")
