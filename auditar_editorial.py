import json
import re
from pathlib import Path
from datetime import date, datetime
from collections import Counter

archivo = Path("data/vacantes.json")
vacantes = json.loads(archivo.read_text(encoding="utf-8-sig"))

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

patrones = {
    "Bolsa de talento / futuras oportunidades": [
        r"futur[oa]s? oportunidades",
        r"future opportunities",
        r"talent pool",
        r"talent community",
        r"candidate pool",
        r"banco de talento",
        r"bolsa de talento",
        r"pr[oó]ximos proyectos",
        r"proyectos futuros",
        r"cuando surjan oportunidades",
        r"when opportunities arise",
        r"no immediate (opening|vacancy|position)",
        r"no hay vacante",
        r"recopilaci[oó]n de curr[ií]culums",
    ],
    "Convocatoria o registro de candidatos": [
        r"registro de candidatos",
        r"join our talent",
        r"expresi[oó]n de inter[eé]s",
        r"expression of interest",
        r"general application",
        r"open application",
        r"spontaneous application",
    ],
    "Posible ausencia de contratación inmediata": [
        r"no estamos contratando actualmente",
        r"not currently hiring",
        r"future hiring",
        r"para futuras vacantes",
        r"para futuras posiciones",
        r"mantener tu perfil",
        r"keep your profile",
    ],
}

def texto_completo(v):
    campos = [
        "titulo", "empresa", "resumen", "descripcion",
        "modalidad", "tipo_contratacion", "horario",
        "experiencia", "funciones", "requisitos"
    ]

    partes = []

    for campo in campos:
        valor = v.get(campo)

        if isinstance(valor, list):
            partes.extend(str(x) for x in valor)
        elif valor:
            partes.append(str(valor))

    return " ".join(partes).lower()

hallazgos = []
calidad = Counter()

print("=" * 85)
print("AUDITORÍA EDITORIAL DE VACANTES")
print("Fecha:", hoy)
print("Registros totales:", len(vacantes))
print("Vacantes activas:", len(activas))
print("=" * 85)

for v in activas:
    texto = texto_completo(v)
    motivos = []

    for categoria, expresiones in patrones.items():
        encontradas = [
            patron for patron in expresiones
            if re.search(patron, texto, re.IGNORECASE)
        ]

        if encontradas:
            motivos.append(categoria)

    resumen = str(v.get("resumen") or v.get("descripcion") or "").strip()
    funciones = v.get("funciones")
    requisitos = v.get("requisitos")
    enlace = str(v.get("enlace_aplicacion") or "").strip()

    if len(resumen) < 180:
        motivos.append("Descripción breve (menos de 180 caracteres)")
        calidad["descripcion_breve"] += 1

    if not funciones:
        motivos.append("Sin funciones registradas")
        calidad["sin_funciones"] += 1

    if not requisitos:
        motivos.append("Sin requisitos registrados")
        calidad["sin_requisitos"] += 1

    if not enlace:
        motivos.append("Sin enlace de postulación")
        calidad["sin_enlace"] += 1

    publicacion = v.get("fecha_publicacion")

    try:
        fecha = datetime.strptime(publicacion, "%Y-%m-%d").date()
        antiguedad = (hoy - fecha).days
    except (ValueError, TypeError):
        antiguedad = None

    if antiguedad is not None and antiguedad > 30:
        motivos.append(f"Publicación con más de 30 días ({antiguedad} días)")
        calidad["publicacion_antigua"] += 1

    if motivos:
        hallazgos.append((v, motivos))

print("\n--- POSIBLES CONVOCATORIAS NO INMEDIATAS ---")

for v, motivos in hallazgos:
    motivos_editoriales = [
        m for m in motivos
        if m in patrones
    ]

    if motivos_editoriales:
        print("\nSLUG:", v.get("slug"))
        print("Título:", v.get("titulo"))
        print("Empresa:", v.get("empresa"))
        print("Motivos:", " | ".join(motivos_editoriales))
        print("Resumen:", str(v.get("resumen") or "")[:350])

print("\n--- FICHAS CON PROBLEMAS DE COMPLETITUD ---")

for v, motivos in hallazgos:
    motivos_calidad = [
        m for m in motivos
        if m not in patrones
    ]

    if motivos_calidad:
        print("\nSLUG:", v.get("slug"))
        print("Título:", v.get("titulo"))
        print("Problemas:", " | ".join(motivos_calidad))

print("\n--- RESUMEN DE CALIDAD ---")

for nombre, cantidad in calidad.items():
    print(f"{nombre}: {cantidad}")

print("\nVacantes con al menos un hallazgo:", len(hallazgos))
print("Auditoría terminada. No se modificó ningún archivo.")
