import json
from pathlib import Path
from collections import Counter

vacantes = json.loads(
    Path("data/vacantes.json").read_text(encoding="utf-8-sig")
)

campos = [
    "titulo", "empresa", "resumen", "fecha_publicacion",
    "fecha_limite", "salario", "tipo_contratacion",
    "modalidad", "horario", "paises", "enlace_aplicacion"
]

print("TOTAL DE REGISTROS:", len(vacantes))

for campo in campos:
    presentes = sum(
        1 for v in vacantes
        if v.get(campo) not in (None, "", [], {})
    )
    print(f"{campo}: {presentes}/{len(vacantes)}")

print("\nTIPOS DE CONTRATACIÓN:")
print(Counter(
    str(v.get("tipo_contratacion"))
    for v in vacantes if v.get("tipo_contratacion")
))

print("\nMODALIDADES:")
print(Counter(
    str(v.get("modalidad"))
    for v in vacantes if v.get("modalidad")
))
