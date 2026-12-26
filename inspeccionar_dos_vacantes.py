import json
from pathlib import Path

archivo = Path("data/vacantes.json")
vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))

slugs = [
    "corrector-ingles-especialista-word-verbalia-solutions",
    "keywords-studios-videogames-customer-service-escrito"
]

for slug in slugs:
    print("\n" + "=" * 75)
    print("REGISTRO:", slug)

    v = next((x for x in vacantes if x.get("slug") == slug), None)

    if not v:
        print("No encontrado en JSON.")
        continue

    for campo in [
        "titulo", "empresa", "resumen", "descripcion",
        "paises", "modalidad", "idioma", "experiencia",
        "salario", "tipo_contratacion", "horario",
        "fecha_publicacion", "fecha_limite",
        "enlace_aplicacion", "funciones", "requisitos"
    ]:
        print(f"{campo}: {v.get(campo)!r}")

    html = Path("dist/empleos") / slug / "index.html"

    if html.exists():
        contenido = html.read_text(encoding="utf-8")
        inicio = contenido.find('"@type": "JobPosting"')

        if inicio >= 0:
            inicio = contenido.rfind("<script", 0, inicio)
            fin = contenido.find("</script>", inicio) + len("</script>")
            print("\nJSON-LD GENERADO:")
            print(contenido[inicio:fin])
        else:
            print("\nNo se encontró JobPosting en HTML.")
    else:
        print("\nNo existe HTML generado.")
