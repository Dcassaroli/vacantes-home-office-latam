from pathlib import Path
import re

path = Path("build.py")
content = path.read_text(encoding="utf-8")

new_function = '''def build_job_schema(v: dict) -> str | None:
    if not (v.get("titulo") and v.get("empresa") and v.get("fecha_publicacion") and v.get("resumen")):
        return None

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
        "description": v["resumen"],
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

pattern = r"def build_job_schema\(v: dict\) -> str \| None:.*?(?=\ndef write_page\()"

updated, count = re.subn(
    pattern,
    lambda match: new_function,
    content,
    count=1,
    flags=re.S
)

if count != 1:
    raise SystemExit("ERROR: No se encontró la función. No se modificó build.py.")

compile(updated, str(path), "exec")
path.write_text(updated, encoding="utf-8")

print("CORRECCIÓN APLICADA. build.py actualizado correctamente.")
