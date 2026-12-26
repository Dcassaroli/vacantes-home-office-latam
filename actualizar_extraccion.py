from pathlib import Path
import ast, shutil

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8-sig")
tree = ast.parse(s)
node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "completar_campos_libres")

nuevo = r'''
def completar_campos_libres(texto, job):
    import re

    t = texto
    bajo = t.lower()

    def poner(campo, valor):
        if valor and not job.get(campo):
            job[campo] = valor

    job["titulo"] = re.sub(
        r"^(puesto|vacante|job title)\s*:\s*", "",
        job.get("titulo", ""), flags=re.I
    ).strip()

    # Secciones: admite encabezados solos o pegados a viñetas.
    secciones = {
        "funciones": [
            "key responsibilities", "responsibilities", "accountabilities",
            "duties", "funciones", "responsabilidades", "what you'll do"
        ],
        "requisitos": [
            "required qualifications", "preferred qualifications",
            "qualifications", "requirements", "requisitos",
            "what we're looking for", "what we are looking for",
            "technical requirements"
        ],
        "beneficios": [
            "benefits", "beneficios", "what we offer", "we offer"
        ]
    }

    encabezados = {
        re.sub(r"\s+", " ", nombre.lower()).strip(): campo
        for campo, nombres in secciones.items() for nombre in nombres
    }
    encontrados = {campo: [] for campo in secciones}
    actual = None

    for linea in t.splitlines():
        linea = linea.strip()
        if not linea:
            continue

        # Detecta encabezados al inicio, incluso "Responsibilities:• texto".
        m = re.match(r"^([^:]{2,65})\s*:?\s*(.*)$", linea)
        clave = re.sub(r"\s+", " ", m.group(1).lower()).strip() if m else ""
        if clave in encabezados:
            actual = encabezados[clave]
            resto = m.group(2).strip()
            if resto:
                encontrados[actual].append(resto)
            continue

        # Encabezados sin dos puntos.
        clave = re.sub(r"\s+", " ", linea.lower()).strip().rstrip(":")
        if clave in encabezados:
            actual = encabezados[clave]
            continue

        # Corta una sección al encontrar otro encabezado conocido.
        if re.match(r"^(how jobgether works|hiring process|please note|compensation and contract details)\b", linea, re.I):
            actual = None
            continue

        if actual:
            encontrados[actual].append(linea)

    for campo, lineas in encontrados.items():
        partes = []
        for linea in lineas:
            for item in re.split(r"\s*[•●▪]\s*", linea):
                item = item.strip(" \t\r\n-*•")
                if item and item not in partes:
                    partes.append(item)
        if partes:
            job[campo] = partes

    # Modalidad y ubicación explícitas.
    if re.search(r"100%\s*remot|fully remote|completely remote", bajo):
        poner("modalidad", "100% remoto")
    elif re.search(r"\bremote\b|\bremoto\b|home office|desde casa", bajo):
        poner("modalidad", "Remoto")

    if re.search(r"based in mexico|within mexico|remote.{0,35}mexico|remoto.{0,35}méxico|en méxico", bajo):
        poner("ubicacion", "México")
        poner("paises", ["México"])
    elif re.search(r"\blatam\b|latin america|latinoamérica", bajo):
        poner("ubicacion", "LATAM")

    # Salario sin conversiones ni estimaciones.
    salario = re.search(
        r"(?:US\$|USD\s*\$?|\$)\s*[\d,]+(?:\.\d+)?"
        r"(?:\s*[-–]\s*(?:US\$|USD\s*\$?|\$)?\s*[\d,]+(?:\.\d+)?)?"
        r"(?:\s*(?:USD|MXN))?(?:\s*(?:per|por|a)\s*(?:hour|hora|month|mes|week|semana))?",
        t, re.I
    )
    if salario:
        poner("salario", salario.group().strip())

    # Idiomas: solo establece los que la fuente exige expresamente.
    idiomas = []
    if re.search(r"\benglish\b|\binglés\b", bajo):
        idiomas.append("Inglés")
    if re.search(r"\bspanish\b|\bespañol\b", bajo):
        idiomas.append("Español")
    if re.search(r"\bboth\b.{0,70}\benglish\b.{0,70}\bspanish\b|\benglish\b.{0,70}\band\b.{0,30}\bspanish\b", bajo):
        poner("idioma", "Inglés y español")
    elif re.search(r"fluent english|fluency in english|inglés fluido", bajo):
        poner("idioma", "Inglés fluido")
    elif len(idiomas) == 1 and re.search(r"fluent|fluency|bilingual|proficiency|fluido", bajo):
        poner("idioma", idiomas[0] + " (fluido)")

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
        if re.search(r"rotating shifts", bajo):
            poner("horario", "Turnos rotativos")
        else:
            m = re.search(r"(?im)^\s*(?:work schedule|schedule|horario(?: de trabajo)?)\s*:\s*(.+)$", t)
            if m:
                poner("horario", m.group(1).strip())

    return job
'''

lineas = s.splitlines(keepends=True)
inicio = node.lineno - 1
fin = node.end_lineno
nuevo = nuevo.strip("\n") + "\n\n"
copia = p.with_suffix(".py.bak")
shutil.copy2(p, copia)
lineas[inicio:fin] = [nuevo]
p.write_text("".join(lineas), encoding="utf-8")
print("Lógica de extracción actualizada. Respaldo:", copia)
