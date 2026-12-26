from pathlib import Path

archivos = [
    ("build.py", ["def build_job_schema", "build_job_schema("]),
    ("templates/vacante.html", ["application/ld+json", "JobPosting", "schema"])
]

for nombre, patrones in archivos:
    ruta = Path(nombre)

    print("\n" + "=" * 75)
    print("ARCHIVO:", nombre)
    print("=" * 75)

    if not ruta.exists():
        print("No encontrado.")
        continue

    lineas = ruta.read_text(encoding="utf-8").splitlines()

    encontrados = set()

    for i, linea in enumerate(lineas):
        if any(p.lower() in linea.lower() for p in patrones):
            inicio = max(0, i - 5)
            fin = min(len(lineas), i + 35)

            if any(n in encontrados for n in range(inicio, fin)):
                continue

            encontrados.update(range(inicio, fin))

            print(f"\n--- Líneas {inicio + 1} a {fin} ---")
            for j in range(inicio, fin):
                print(f"{j + 1:4}: {lineas[j]}")

print("\nInspección terminada. No se modificó ningún archivo.")
