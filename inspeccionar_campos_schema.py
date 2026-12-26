import json
from pathlib import Path

archivo = Path("build.py")
lineas = archivo.read_text(encoding="utf-8").splitlines()

print("=== IMPORTS DE BUILD.PY ===")
for i, linea in enumerate(lineas[:35], 1):
    print(f"{i:3}: {linea}")

print("\n=== TIPOS Y EJEMPLOS DE CAMPOS ===")

vacantes = json.loads(
    Path("data/vacantes.json").read_text(encoding="utf-8-sig")
)

campos = [
    "resumen", "funciones", "requisitos", "beneficios",
    "paises", "modalidad", "idioma", "experiencia",
    "salario", "horario", "tipo_contratacion"
]

for campo in campos:
    tipos = {}
    ejemplos = []

    for v in vacantes:
        valor = v.get(campo)
        tipo = type(valor).__name__
        tipos[tipo] = tipos.get(tipo, 0) + 1

        if valor and len(ejemplos) < 2:
            ejemplos.append(valor)

    print(f"\n{campo}:")
    print("Tipos:", tipos)
    for ejemplo in ejemplos:
        print("Ejemplo:", repr(ejemplo)[:500])

print("\nInspección terminada. No se modificó ningún archivo.")
