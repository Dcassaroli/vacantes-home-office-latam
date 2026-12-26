import json
from pathlib import Path
from datetime import date, datetime
from collections import Counter

archivo = Path("data/vacantes.json")
vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))
hoy = date.today()

def activa(v):
    estado = (v.get("estado") or "activa").strip().lower()

    if estado in {"pausada", "inactiva", "cerrada"}:
        return False

    limite = (v.get("fecha_limite") or "").strip()
    if not limite:
        return True
    try:
        return datetime.strptime(limite, "%Y-%m-%d").date() >= hoy
    except ValueError:
        return True

activas = [v for v in vacantes if activa(v)]

def texto(valor):
    if isinstance(valor, list):
        return " ".join(str(x).strip() for x in valor if x)
    return str(valor or "").strip()

def longitud_completa(v):
    campos = [
        "resumen", "funciones", "requisitos",
        "experiencia", "horario", "idioma",
        "modalidad", "tipo_contratacion",
        "salario", "paises"
    ]
    return sum(len(texto(v.get(c))) for c in campos)

problemas = Counter()
revisar = []

for v in activas:
    faltantes = []

    for campo in ["resumen", "funciones", "requisitos"]:
        if not texto(v.get(campo)):
            faltantes.append(campo)

    for campo in ["experiencia", "horario", "idioma"]:
        valor = texto(v.get(campo)).lower()
        if not valor or "no especificado" in valor:
            faltantes.append(campo)

    total = longitud_completa(v)

    if total < 350:
        faltantes.append(f"contenido total reducido ({total} caracteres)")

    if faltantes:
        revisar.append((v, faltantes, total))
        for campo in faltantes:
            problemas[campo.split(" (")[0]] += 1

print("=" * 75)
print("AUDITORÍA DE CONTENIDO COMPLETO")
print("Fecha:", hoy)
print("Vacantes activas:", len(activas))
print("=" * 75)

print("\n--- REGISTROS QUE REQUIEREN REVISIÓN ---")

for v, faltantes, total in revisar:
    print("\nSLUG:", v.get("slug"))
    print("Título:", v.get("titulo"))
    print("Empresa:", v.get("empresa"))
    print("Contenido total:", total, "caracteres")
    print("Campos:", ", ".join(faltantes))

print("\n--- RESUMEN ---")
for campo, cantidad in problemas.items():
    print(f"{campo}: {cantidad}")

print("\nVacantes con hallazgos:", len(revisar))
print("Auditoría terminada. No se modificó ningún archivo.")
