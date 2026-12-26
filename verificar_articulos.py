import json
from pathlib import Path

ruta = Path("data/articulos.json")
slugs = {
    "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027",
    "como-evitar-estafas-trabajo-remoto-latam"
}

with ruta.open("r", encoding="utf-8") as f:
    datos = json.load(f)

if not isinstance(datos, list):
    raise SystemExit("ERROR: la estructura raíz no es un array.")

if len(datos) != 4:
    raise SystemExit(f"ERROR: se esperaban 4 artículos; hay {len(datos)}.")

print("JSON: válido")
print(f"Artículos totales: {len(datos)}")

for slug in sorted(slugs):
    encontrados = [a for a in datos if a.get("slug") == slug]

    if len(encontrados) != 1:
        raise SystemExit(
            f"ERROR: el slug {slug} aparece {len(encontrados)} veces."
        )

    a = encontrados[0]

    print("\n" + "=" * 65)
    print("SLUG:", a.get("slug"))
    print("TÍTULO:", a.get("titulo"))
    print("DESCRIPCIÓN:", a.get("descripcion"))
    print("CATEGORÍA:", a.get("categoria"))
    print("FECHA:", a.get("fecha_publicacion"))
    print("LECTURA:", a.get("lectura"))
    print("IMAGEN:", a.get("imagen"))
    print("CARACTERES HTML:", len(a.get("contenido_html", "")))

    if not a.get("contenido_html"):
        raise SystemExit("ERROR: el artículo no tiene contenido HTML.")

print("\n" + "=" * 65)
print("COMPROBACIÓN TERMINADA: los dos artículos están íntegros.")
