import json
import re
import html
from pathlib import Path
from datetime import date, datetime
from html.parser import HTMLParser


def normalizar(valor):
    if valor is None:
        return ""
    texto = html.unescape(str(valor))
    return re.sub(r"\s+", " ", texto).strip()


def limpiar(valor):
    texto = normalizar(valor)
    placeholders = (
        "información no especificada",
        "informacion no especificada",
        "no especificado por la empresa",
        "no especificada por la empresa",
    )
    if any(p in texto.lower() for p in placeholders):
        return ""
    return texto


def activa(v, hoy):
    estado = (v.get("estado") or "activa").strip().lower()

    if estado in {"pausada", "inactiva", "cerrada"}:
        return False

    limite = (v.get("fecha_limite") or "").strip()
    if not limite:
        return True

    try:
        return datetime.strptime(limite, "%Y-%m-%d").date() >= hoy
    except ValueError:
        return True


class AnalizadorHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.seccion = None
        self.captura = None
        self.buffer = []
        self.encabezados = []
        self.parrafos = {}
        self.elementos = {}

    def handle_starttag(self, tag, attrs):
        if tag in {"h2", "p", "li"}:
            self.captura = tag
            self.buffer = []

    def handle_data(self, data):
        if self.captura:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag != self.captura:
            return

        texto = normalizar(" ".join(self.buffer))

        if tag == "h2":
            self.seccion = texto
            self.encabezados.append(texto)
            self.parrafos.setdefault(self.seccion, [])
            self.elementos.setdefault(self.seccion, [])

        elif tag == "p":
            self.parrafos.setdefault(self.seccion, []).append(texto)

        elif tag == "li":
            self.elementos.setdefault(self.seccion, []).append(texto)

        self.captura = None
        self.buffer = []


def contiene_texto(lista, texto):
    objetivo = normalizar(texto).casefold()
    return bool(objetivo) and any(
        normalizar(item).casefold() == objetivo
        for item in lista
    )


ruta_datos = Path("data/vacantes.json")
ruta_dist = Path("dist")

datos = json.loads(ruta_datos.read_text(encoding="utf-8-sig"))
hoy = date.today()
activas = [v for v in datos if activa(v, hoy)]

errores = []
estadisticas = {
    "paginas_html": 0,
    "json_ld_valido": 0,
    "descripcion_json_ld_correcta": 0,
    "descripcion_html": 0,
    "con_funciones": 0,
    "con_requisitos": 0,
    "con_beneficios": 0,
}

for v in activas:
    slug = v.get("slug") or "(sin slug)"
    archivo = ruta_dist / "empleos" / slug / "index.html"

    if not archivo.exists():
        errores.append((slug, "Página HTML inexistente"))
        continue

    contenido = archivo.read_text(encoding="utf-8")
    estadisticas["paginas_html"] += 1

    coincidencia = re.search(
        r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>(.*?)</script\s*>""",
        contenido,
        re.IGNORECASE | re.DOTALL
    )

    # JSON-LD: solo se valida cuando la p?gina lo incluye.
    if coincidencia:
        try:
            schema = json.loads(coincidencia.group(1))
        except json.JSONDecodeError as e:
            errores.append((slug, f"JSON inv?lido: {e}"))
        else:
            if schema.get("@type") != "JobPosting":
                errores.append((slug, "El JSON-LD no tiene @type JobPosting"))
            else:
                estadisticas["json_ld_valido"] += 1

                descripcion_schema = normalizar(schema.get("description"))
                resumen = limpiar(v.get("resumen"))

                if not descripcion_schema:
                    errores.append((slug, "JSON-LD sin description"))
                elif resumen and descripcion_schema != normalizar(resumen):
                    errores.append((slug, "La description del JSON-LD no coincide con el resumen original"))
                else:
                    estadisticas["descripcion_json_ld_correcta"] += 1

                if "<script" in descripcion_schema.lower():
                    errores.append((slug, "Contenido potencialmente inseguro en description"))

    # HTML: se valida siempre, con o sin JSON-LD.
    parser = AnalizadorHTML()
    parser.feed(contenido)
    parser.close()

    seccion_descripcion = parser.parrafos.get("Descripción del puesto", [])
    resumen = limpiar(v.get("resumen"))

    if resumen:
        if contiene_texto(seccion_descripcion, resumen):
            estadisticas["descripcion_html"] += 1
        else:
            errores.append((slug, "El resumen no aparece en el párrafo de Descripción del puesto"))

    for campo, etiqueta, estadistica in [
        ("funciones", "Funciones principales", "con_funciones"),
        ("requisitos", "Requisitos", "con_requisitos"),
        ("beneficios", "Beneficios", "con_beneficios"),
    ]:
        valores = v.get(campo)
        valores = valores if isinstance(valores, list) else []
        valores = [limpiar(x) for x in valores]
        valores = [x for x in valores if x]

        if not valores:
            continue

        if etiqueta not in parser.encabezados:
            errores.append((slug, f"Falta encabezado HTML: {etiqueta}"))
            continue

        elementos_html = parser.elementos.get(etiqueta, [])
        faltantes = []

        for item in valores:
            if not contiene_texto(elementos_html, item):
                faltantes.append(item)

        if faltantes:
            for item in faltantes:
                errores.append((slug, f"Elemento de {campo} no encontrado en su sección: {item[:100]}"))
        else:
            estadisticas[estadistica] += 1


print("=" * 75)
print("AUDITORÍA DE DESCRIPCIONES JSON-LD Y HTML")
print("Fecha:", hoy.isoformat())
print("Vacantes activas:", len(activas))
print("=" * 75)

print("\n--- CONTENIDO GENERADO ---")
for campo, cantidad in estadisticas.items():
    print(f"{campo}: {cantidad}")

print("\n--- ERRORES ---")
if errores:
    for slug, error in errores:
        print(f"{slug} | {error}")
else:
    print("No se encontraron errores.")

print("\nTotal de errores:", len(errores))
print("\nAuditoría terminada. No se modificó ningún archivo.")
