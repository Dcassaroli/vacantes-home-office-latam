from pathlib import Path

secciones = {
    "build.py": [(107, 175)],
    "templates/vacante.html": [(28, 110)]
}

for archivo, rangos in secciones.items():
    lineas = Path(archivo).read_text(encoding="utf-8").splitlines()

    print("\n" + "=" * 75)
    print("ARCHIVO:", archivo)
    print("=" * 75)

    for inicio, fin in rangos:
        print(f"\n--- Líneas {inicio}-{min(fin, len(lineas))} ---")
        for i in range(inicio - 1, min(fin, len(lineas))):
            print(f"{i + 1:4}: {lineas[i]}")

print("\nInspección terminada. No se modificó ningún archivo.")
