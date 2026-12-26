from pathlib import Path
import re, shutil

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8-sig")

if "def completar_campos_libres(" in s:
    print("El parche ya está instalado.")
    raise SystemExit

helper = r'''
def completar_campos_libres(texto, job):
    t = texto
    bajo = t.lower()

    def poner(campo, valor):
        if valor and not job.get(campo):
            job[campo] = valor

    job["titulo"] = re.sub(
        r"^(puesto|vacante|job title)\s*:\s*", "",
        job.get("titulo", ""), flags=re.I
    ).strip()

    if re.search(r"100%\s*remot|fully remote|completely remote", bajo):
        poner("modalidad", "100% remoto")
    elif re.search(r"\bremote\b|\bremoto\b|home office|desde casa", bajo):
        poner("modalidad", "Remoto")

    if re.search(r"remote.{0,35}mexico|remoto.{0,35}méxico|within mexico|en méxico", bajo):
        poner("ubicacion", "México")
    elif re.search(r"\blatam\b|latin america|latinoamérica", bajo):
        poner("ubicacion", "LATAM")

    salario = re.search(
        r"(?:US\$|USD\s*\$?|\$)\s*[\d,]+(?:\.\d+)?"
        r"(?:\s*[-–]\s*(?:US\$|USD\s*\$?|\$)?\s*[\d,]+(?:\.\d+)?)?"
        r"(?:\s*(?:USD|MXN))?(?:\s*(?:per|por|a)\s*(?:hour|hora|month|mes|week|semana))?",
        t, re.I
    )
    if salario:
        poner("salario", salario.group().strip())

    if re.search(r"\bfluent english\b|\benglish proficiency\b|\bspoken english\b", bajo):
        poner("idioma", "Inglés fluido")
    elif re.search(r"\benglish\b|\binglés\b", bajo):
        poner("idioma", "Inglés")

    exp = re.search(
        r"(?:\+?\d+(?:\.\d+)?\s*(?:years?|años?)\s*(?:of experience|de experiencia)?|more than \d+ years?)",
        bajo
    )
    if exp:
        poner("experiencia", exp.group().strip())

    if "independent contractor" in bajo:
        poner("tipo_contratacion", "Contratista independiente")
    elif re.search(r"\bfull.time\b", bajo):
        poner("tipo_contratacion", "Tiempo completo")

    if not job.get("horario"):
        m = re.search(
            r"(?im)^\s*(?:work schedule|schedule|horario(?: de trabajo)?)\s*:\s*(.+)$", t
        )
        if m:
            poner("horario", m.group(1).strip())

    for campo in ("funciones", "requisitos", "beneficios"):
        valores = job.get(campo)
        if isinstance(valores, list):
            partes = []
            for valor in valores:
                for item in re.split(r"\s*[•●▪]\s*", str(valor)):
                    item = item.strip(" \t\r\n-*•")
                    if item and item not in partes:
                        partes.append(item)
            job[campo] = partes

    return job
'''

needle = "def extraer_multiples(texto):"
if needle not in s:
    raise SystemExit("No se encontró extraer_multiples; no se modificó el archivo.")

s = s.replace(needle, helper + "\n\n" + needle, 1)
needle2 = "        jobs.append(job)"
if needle2 not in s:
    raise SystemExit("No se encontró jobs.append(job); no se modificó el archivo.")

s = s.replace(
    needle2,
    "        completar_campos_libres(cuerpo, job)\n" + needle2,
    1
)

shutil.copy2(p, p.with_suffix(".py.bak"))
p.write_text(s, encoding="utf-8")
print("Parche aplicado. Respaldo creado:", p.with_suffix(".py.bak"))
