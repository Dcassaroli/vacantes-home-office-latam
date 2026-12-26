import json
from pathlib import Path
from collections import Counter

vacantes = json.loads(
    Path("data/vacantes.json").read_text(encoding="utf-8-sig")
)

print("TOTAL:", len(vacantes))
print("\nCOMBINACIONES DE CAMPOS:")

combinaciones = Counter(
    tuple(sorted(v.keys())) for v in vacantes
)

for campos, cantidad in combinaciones.items():
    print(f"\n{cantidad} registros:")
    print(", ".join(campos))

print("\nREGISTROS CON CAMPOS DEL SCHEMA:")
for v in vacantes:
    requeridos = ["titulo", "empresa", "fecha_publicacion", "resumen"]
    faltantes = [c for c in requeridos if not v.get(c)]

    if faltantes:
        print(
            f"ID: {v.get('id')} | "
            f"Slug: {v.get('slug')} | "
            f"Faltan: {', '.join(faltantes)}"
        )
