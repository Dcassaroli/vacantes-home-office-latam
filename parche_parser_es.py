import ast
import shutil
from pathlib import Path
from textwrap import dedent

p = Path("bot_vacantes_latam.py")
source = p.read_text(encoding="utf-8-sig")
tree = ast.parse(source)

func = next(
    n for n in tree.body
    if isinstance(n, ast.FunctionDef) and n.name == "completar_campos_libres"
)

nuevo = dedent(r'''
def completar_campos_libres(texto, job):
    import re
    import unicodedata

    def normalizar(s):
        s = unicodedata.normalize("NFD", s.lower())
        return "".join(c for c in s if unicodedata.category(c) != "Mn")

    lineas = [x.strip(" \t•-*–") for x in texto.splitlines() if x.strip()]
    plano = normalizar(texto)

    # Limpiar prefijos del título sin modificar el resto.
    if job.get("titulo"):
        job["titulo"] = re.sub(
            r"^(puesto|vacante|job title)\s*:\s*",
            "", job["titulo"], flags=re.I
        ).strip()

    # Países: únicamente los mencionados expresamente en la oferta.
    paises_conocidos = [
        "Argentina", "México", "Perú", "Guatemala", "Honduras",
        "Colombia", "Chile", "Ecuador", "Uruguay", "Paraguay",
        "Bolivia", "Costa Rica", "Panamá", "El Salvador",
        "Nicaragua", "República Dominicana", "Venezuela",
        "Brasil", "Belice"
    ]

    m_paises = re.search(
        r"búsqueda dirigida solo a\s*:\s*([^\n]+)",
        texto, flags=re.I
    )
    if m_paises:
        fragmento = normalizar(m_paises.group(1))
        encontrados = []
        for pais in paises_conocidos:
            if re.search(r"(?<!\w)" + re.escape(normalizar(pais)) + r"(?!\w)", fragmento):
                encontrados.append(pais)
        if encontrados:
            job["paises"] = encontrados
            job["ubicacion"] = ", ".join(encontrados)

    # Reconocimiento de secciones en español e inglés.
    encabezados = {
        "accountabilities": "funciones",
        "responsibilities": "funciones",
        "key responsibilities": "funciones",
        "duties": "funciones",
        "funciones": "funciones",
        "responsabilidades": "funciones",
        "what you'll do": "funciones",
        "requirements": "requisitos",
        "required qualifications": "requisitos",
        "preferred qualifications": "requisitos",
        "qualifications": "requisitos",
        "technical requirements": "requisitos",
        "requisitos": "requisitos",
        "que se necesita": "requisitos",
        "what we're looking for": "requisitos",
        "what we are looking for": "requisitos",
        "benefits": "beneficios",
        "beneficios": "beneficios",
        "what we offer": "beneficios",
        "we offer": "beneficios",
    }

    encontrados = {
        "funciones": [],
        "requisitos": [],
        "beneficios": []
    }
    actual = None

    for linea in lineas:
        limpia = linea.strip()
        clave = normalizar(limpia).rstrip(":").strip()

        if clave in encabezados:
            actual = encabezados[clave]
            continue

        # Encabezados de condiciones: sus líneas contienen datos estructurados.
        if clave.rstrip(":") in (
            "condiciones laborales", "condiciones de trabajo",
            "how jobgether works", "hiring process",
            "please note", "compensation and contract details"
        ):
            actual = None
            continue

        if actual:
            # Evitar incorporar párrafos ajenos al listado.
            if len(limpia) > 3:
                encontrados[actual].append(limpia)

    for campo, valores in encontrados.items():
        valores = [
            re.sub(r"^[•▪●\-–*]\s*", "", x).strip()
            for x in valores if x.strip()
        ]
        if valores:
            job[campo] = valores

    # Capacitación: beneficio explícito, incluso si no tiene sección propia.
    for linea in lineas:
        if re.search(r"capacitación incluida|training included|paid training", linea, re.I):
            beneficios = job.setdefault("beneficios", [])
            if linea not in beneficios:
                beneficios.append(linea)

    # Modalidad.
    if re.search(r"100\s*%\s*remot|fully remote|100 percent remote", plano):
        job["modalidad"] = "100% remoto"
    elif re.search(r"\b(remote|remoto|home office|work from home)\b", plano):
        job["modalidad"] = "Remoto"

    # País México solo cuando la fuente lo identifica expresamente.
    if not job.get("paises") and re.search(
        r"(based in mexico|located in mexico|remote in mexico|remoto mexico|en mexico)",
        plano
    ):
        job["ubicacion"] = "México"
        job["paises"] = ["México"]

    # Idioma: conservar nivel cuando se especifica.
    if re.search(r"ingles\s*c1|c1\s*.*ingles|english\s*c1|c1\s*.*english", plano):
        job["idioma"] = "Inglés C1"
    elif re.search(r"fluency in both written and spoken english and spanish", plano):
        job["idioma"] = "Inglés y español"
    elif re.search(r"fluent english|fluency in english|ingles fluido", plano):
        job["idioma"] = "Inglés"

    # Experiencia: priorizar rangos completos antes de cantidades simples.
    m_exp = re.search(
        r"experiencia de\s*(\d+\s*(?:mes(?:es)?|años?)\s*(?:a|hasta|-)\s*\d+\s*(?:mes(?:es)?|años?))",
        texto, flags=re.I
    )
    if m_exp:
        job["experiencia"] = re.sub(r"\s+", " ", m_exp.group(1)).strip()
    else:
        m_exp = re.search(
            r"(\d+\+?\s*(?:years?|años?)\s*(?:of experience|de experiencia)?)",
            texto, flags=re.I
        )
        if m_exp:
            job["experiencia"] = m_exp.group(1).strip()

    # Tipo de contratación.
    if re.search(r"\bcontractor\b", plano):
        job["tipo_contratacion"] = "Contractor"
    elif re.search(r"independent contractor", plano):
        job["tipo_contratacion"] = "Independent contractor"
    elif re.search(r"\bfull[- ]time\b|jornada completa|tiempo completo", plano):
        job["tipo_contratacion"] = "Tiempo completo"

    # Horario: conservar días, horas y zona horaria de la fuente.
    m_horario = re.search(
        r"(lunes\s+a\s+viernes.{0,100}?(?:EST|CST|PST|AST|GMT|UTC)?|"
        r"de\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s+a\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s*(?:EST|CST|PST|AST)?)",
        texto, flags=re.I
    )
    if m_horario:
        job["horario"] = re.sub(r"\s+", " ", m_horario.group(1)).strip(" .,\n")
    elif re.search(r"turnos rotativos|rotating shifts", plano):
        job["horario"] = "Turnos rotativos"

    return job
''').strip()

lineas = source.splitlines()
inicio = func.lineno - 1
fin = func.end_lineno

backup = p.with_suffix(p.suffix + ".bak_parser_es")
shutil.copy2(p, backup)

lineas[inicio:fin] = nuevo.splitlines()
p.write_text("\n".join(lineas) + "\n", encoding="utf-8")

ast.parse(p.read_text(encoding="utf-8"))
print(f"Parche aplicado. Respaldo: {backup.name}")
