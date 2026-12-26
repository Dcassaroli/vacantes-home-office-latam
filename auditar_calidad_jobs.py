import json
import re
from pathlib import Path
from datetime import date, datetime
from collections import Counter

vacantes = json.loads(
    Path("data/vacantes.json").read_text(encoding="utf-8-sig")
)

hoy = date.today()

def activa(v):
    limite = (v.get("fecha_limite") or "").strip()
    if not limite:
        return True
    try:
        return datetime.strptime(limite, "%Y-%m-%d").date() >= hoy
    except ValueError:
        return True

activas = [v for v in vacantes if activa(v)]

def fecha_valida(valor):
    if not isinstance(valor, str):
        return False
    try:
        datetime.strptime(valor, "%Y-%m-%d")
        return True
    except ValueError:
        return False

print("AUDITORÍA DE CALIDAD GOOGLE JOBS")
print("Fecha de revisión:", hoy)
print("Vacantes activas:", len(activas))

problemas = Counter()

print("\n--- FECHAS DE PUBLICACIÓN INVÁLIDAS ---")
for v in activas:
    if not fecha_valida(v.get("fecha_publicacion")):
        problemas["fecha_publicacion"] += 1
        print(v.get("slug"), "|", repr(v.get("fecha_publicacion")))

print("\n--- FECHAS LÍMITE INVÁLIDAS ---")
for v in activas:
    limite = v.get("fecha_limite")
    if limite and not fecha_valida(limite):
        problemas["fecha_limite"] += 1
        print(v.get("slug"), "|", repr(limite))

print("\n--- FECHAS LÍMITE ANTERIORES A PUBLICACIÓN ---")
for v in activas:
    publicacion = v.get("fecha_publicacion")
    limite = v.get("fecha_limite")

    if fecha_valida(publicacion) and fecha_valida(limite):
        if limite < publicacion:
            problemas["limite_anterior"] += 1
            print(v.get("slug"), "|", publicacion, "->", limite)

print("\n--- SALARIOS QUE PARECEN NO ESPECIFICADOS ---")
for v in activas:
    salario = str(v.get("salario") or "").strip().lower()
    if any(x in salario for x in [
        "no especificado", "información no", "informacion no",
        "por definir", "n/a", "no disponible"
    ]):
        problemas["salario_no_especificado"] += 1
        print(v.get("slug"), "|", v.get("salario"))

print("\n--- TIPOS DE CONTRATACIÓN VACÍOS ---")
for v in activas:
    if not v.get("tipo_contratacion"):
        problemas["tipo_contratacion_vacio"] += 1
        print(v.get("slug"), "|", v.get("titulo"))

print("\n--- ENLACES DE APLICACIÓN VACÍOS ---")
for v in activas:
    enlace = str(v.get("enlace_aplicacion") or "").strip()
    if not enlace:
        problemas["enlace_vacio"] += 1
        print(v.get("slug"), "|", v.get("titulo"))

print("\n--- RESUMEN ---")
for nombre, cantidad in problemas.items():
    print(f"{nombre}: {cantidad}")

print("\nAuditoría terminada.")
