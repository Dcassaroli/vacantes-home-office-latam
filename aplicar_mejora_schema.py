from pathlib import Path
from datetime import datetime

ruta = Path("build.py")
original = ruta.read_text(encoding="utf-8")

inicio = original.find("def build_job_schema(v: dict) -> str | None:")
fin = original.find("\n\n\ndef write_page", inicio)

if inicio == -1 or fin == -1:
    raise SystemExit("ERROR: No se encontró la función o su límite. No se modificó nada.")

if "import html" not in original.split("SITE_URL")[0]:
    original = original.replace(
        "import json\n",
        "import json\nimport html\n",
        1
    )

inicio = original.find("def build_job_schema(v: dict) -> str | None:")
fin = original.find("\n\n\ndef write_page", inicio)

nueva_funcion = r'''def build_job_schema(v: dict) -> str | None:
    if not (
        v.get("titulo")
        and v.get("empresa")
        and v.get("fecha_publicacion")
        and v.get("resumen")
    ):
        return None

    def limpiar(valor):
        if valor is None:
            return ""

        if isinstance(valor, list):
            partes = [limpiar(item) for item in valor]
            return " ".join(parte for parte in partes if parte)

        texto = str(valor).strip()

        placeholders = (
            "información no especificada",
            "informacion no especificada",
            "no especificado por la empresa",
            "no especificada por la empresa",
        )

        if any(p in texto.lower() for p in placeholders):
            return ""

        return texto

    def escapar(valor):
        return html.escape(limpiar(valor), quote=True)

    def crear_lista(titulo, valores):
        if not isinstance(valores, list):
            return ""

        elementos = [
            f"<li>{escapar(item)}</li>"
            for item in valores
            if limpiar(item)
        ]

        if not elementos:
            return ""

        return (
            f"<h3>{html.escape(titulo)}</h3>"
            "<ul>" + "".join(elementos) + "</ul>"
        )

    descripcion = [
        f"<p>{escapar(v.get('resumen'))}</p>"
    ]

    descripcion.append(
        crear_lista("Funciones principales", v.get("funciones"))
    )
    descripcion.append(
        crear_lista("Requisitos", v.get("requisitos"))
    )
    descripcion.append(
        crear_lista("Beneficios", v.get("beneficios"))
    )

    condiciones = [
        ("Países permitidos", limpiar(v.get("paises"))),
        ("Modalidad", limpiar(v.get("modalidad"))),
        ("Idioma", limpiar(v.get("idioma"))),
        ("Experiencia", limpiar(v.get("experiencia"))),
        ("Salario", limpiar(v.get("salario"))),
        ("Horario", limpiar(v.get("horario"))),
        ("Tipo de contratación", limpiar(v.get("tipo_contratacion"))),
    ]

    elementos_condiciones = [
        f"<li><strong>{html.escape(etiqueta)}:</strong> "
        f"{html.escape(valor, quote=True)}</li>"
        for etiqueta, valor in condiciones
        if valor
    ]

    if elementos_condiciones:
        descripcion.append(
            "<h3>Condiciones del empleo</h3>"
            "<ul>" + "".join(elementos_condiciones) + "</ul>"
        )

    paises_validos = {
        "Argentina", "Bahamas", "Bolivia", "Brasil", "Chile",
        "Colombia", "Costa Rica", "Ecuador", "El Salvador",
        "Guatemala", "Guyana", "Honduras", "Jamaica", "México",
        "Nicaragua", "Panamá", "Paraguay", "Perú",
        "República Dominicana", "Santa Lucía", "Surinam",
        "Trinidad y Tobago", "Uruguay", "Venezuela",
    }

    paises_elegibles = [
        pais.strip()
        for pais in v.get("paises", [])
        if isinstance(pais, str) and pais.strip() in paises_validos
    ]

    schema = {
        "@context": "https://schema.org/",
        "@type": "JobPosting",
        "title": v["titulo"],
        "description": "".join(descripcion),
        "datePosted": v["fecha_publicacion"],
        "hiringOrganization": {
            "@type": "Organization",
            "name": v["empresa"],
        },
        "jobLocationType": "TELECOMMUTE",
    }

    if paises_elegibles:
        schema["applicantLocationRequirements"] = [
            {"@type": "Country", "name": pais}
            for pais in paises_elegibles
        ]

    if v.get("fecha_limite"):
        schema["validThrough"] = v["fecha_limite"]

    return json.dumps(schema, ensure_ascii=False, indent=2)
'''

modificado = original[:inicio] + nueva_funcion + original[fin:]

respaldo = Path(
    f"build.py.pre_description_fix_{datetime.now():%Y%m%d_%H%M%S}.bak"
)

respaldo.write_text(
    Path("build.py").read_text(encoding="utf-8"),
    encoding="utf-8"
)

ruta.write_text(modificado, encoding="utf-8")

print("CAMBIO APLICADO")
print("Respaldo:", respaldo)
print("Archivo modificado:", ruta)
print("Registros JSON originales: intactos")
