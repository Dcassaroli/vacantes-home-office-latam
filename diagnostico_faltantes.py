import json
from pathlib import Path

archivo = Path("data/vacantes.json")
data = json.loads(archivo.read_text(encoding="utf-8-sig"))

vacantes = data if isinstance(data, list) else data.get("vacantes", [])

print(f"Registros totales: {len(vacantes)}")

requeridos = ["titulo", "empresa", "fecha_publicacion", "resumen"]

def esta_activa(v):
    estado = str(v.get("estado", "")).strip().lower()
    return (
        v.get("activo") is True
        or v.get("activa") is True
        or estado in ("activo", "activa", "publicada", "publicado")
    )

activas = [v for v in vacantes if esta_activa(v)]

print(f"Registros activos detectados: {len(activas)}")
print("\n--- VACANTES ACTIVAS SIN DATOS PARA JSON-LD ---")

encontradas = 0

for v in activas:
    faltantes = [
        campo for campo in requeridos
        if not v.get(campo)
    ]

    if faltantes:
        encontradas += 1
        print(f"\nSlug: {v.get('slug', 'SIN SLUG')}")
        print(f"Título: {v.get('titulo', 'SIN TÍTULO')}")
        print(f"Campos faltantes: {', '.join(faltantes)}")

print(f"\nTotal con campos faltantes: {encontradas}")

if not activas:
    print("\nNo se detectaron vacantes activas con los criterios actuales.")
    print("Revisa los nombres de los campos de estado del JSON.")
