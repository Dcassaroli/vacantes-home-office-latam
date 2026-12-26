# -*- coding: utf-8 -*-
"""
Bot local de Vacantes Home Office LATAM
Python 3.12 | Tkinter | Sin APIs ni servicios externos.

- Importa TXT/DOCX o pega el texto de una vacante.
- Extrae campos por etiquetas; no inventa datos.
- Permite revisar/editar el JSON antes de agregarlo.
- Respalda vacantes.json, valida, ejecuta build.py.
- Revisa vigencia cada 7 dÃ­as. Los casos dudosos quedan para revisiÃ³n manual.
- Publicar en GitHub requiere pulsar el botÃ³n correspondiente.
"""

import csv
import json
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import urllib.error
import urllib.request
import zipfile
from datetime import date, datetime
from pathlib import Path
from tkinter import (
    Tk, Toplevel, StringVar, Text, END, BOTH, LEFT, RIGHT, X, Y,
    filedialog, messagebox, ttk
)
from xml.etree import ElementTree as ET

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "vacantes.json"
BUILD_FILE = BASE / "build.py"
REPORT_FILE = BASE / "reporte_vigencia.csv"
INTERVAL_DIAS = 7
USER_AGENT = "Mozilla/5.0 (compatible; VacantesBot/1.0)"
ESTADOS_CERRADOS = {"cerrada", "pausada", "inactiva"}
CATEGORIAS_VALIDAS = {
    "sin-experiencia", "espanol", "bilingues", "atencion-al-cliente",
    "chat-asistencia-virtual", "call-center", "freelance", "estudiantes",
    "internacionales"
}
PAISES_VALIDOS = {
    "Argentina", "Bahamas", "Bolivia", "Brasil", "Chile", "Colombia",
    "Costa Rica", "Ecuador", "El Salvador", "Guatemala", "Guyana",
    "Honduras", "Jamaica", "MÃ©xico", "Nicaragua", "PanamÃ¡", "Paraguay",
    "PerÃº", "RepÃºblica Dominicana", "Santa LucÃ­a", "Surinam",
    "Trinidad y Tobago", "Uruguay", "Venezuela"
}
CIERRE_PATTERNS = [
    r"\bjob\s+is\s+closed\b", r"\bposition\s+has\s+been\s+filled\b",
    r"\bno longer accepting applications\b", r"\bjob posting has expired\b",
    r"\bvacante\s+cerrada\b", r"\bconvocatoria\s+cerrada\b",
    r"\bya no se aceptan postulaciones\b", r"\bproceso\s+finalizado\b",
    r"\boferta\s+expirada\b", r"\bpuesto\s+cubierto\b"
]

def leer_docx(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs = []
    for p in root.findall(".//w:p", ns):
        parts = [t.text or "" for t in p.findall(".//w:t", ns)]
        if parts:
            paragraphs.append("".join(parts))
    return "\n".join(paragraphs)

def leer_archivo(path):
    path = Path(path)
    if path.suffix.lower() == ".docx":
        return leer_docx(path)
    return path.read_text(encoding="utf-8-sig", errors="replace")

def slugify(value):
    import unicodedata
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value[:100]

def extraer(texto):
    """ExtracciÃ³n conservadora basada en etiquetas habituales."""
    aliases = {
        "titulo": ["titulo", "puesto", "vacante", "position", "job title"],
        "empresa": ["empresa", "company", "compaÃ±ia", "compania"],
        "ubicacion": ["ubicacion", "location", "lugar"],
        "modalidad": ["modalidad", "tipo de trabajo", "work mode"],
        "idioma": ["idioma", "language"],
        "experiencia": ["experiencia", "experience"],
        "salario": ["salario", "sueldo", "salary", "compensation"],
        "horario": ["horario", "schedule", "jornada"],
        "tipo_contratacion": ["tipo de contratacion", "contrato", "employment type"],
        "fecha_publicacion": ["fecha de publicacion", "publicado", "date posted"],
        "fecha_limite": ["fecha limite", "cierre", "deadline", "apply before"],
        "enlace_aplicacion": ["enlace de aplicacion", "link de aplicacion", "apply link", "application link"],
        "enlace": ["enlace", "url", "link"],
        "resumen": ["resumen", "descripcion", "description", "about the role"],
        "paises": ["paises", "paÃ­ses elegibles", "eligible countries", "countries"],
        "categorias": ["categorias", "categorÃ­as", "categories"],
        "funciones": ["funciones", "responsabilidades", "responsibilities", "duties"],
        "requisitos": ["requisitos", "requirements", "qualifications"],
        "beneficios": ["beneficios", "prestaciones", "benefits"]
    }
    import unicodedata
    def norm_label(value):
        value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
        return re.sub(r"\s+", " ", value.lower()).strip()

    normalized = {}
    for key, names in aliases.items():
        for name in names:
            normalized[norm_label(name)] = key

    fields = {}
    current = None
    collected = {}
    for raw in texto.splitlines():
        line = raw.strip().lstrip("â€¢*- \t")
        if not line:
            continue
        match = re.match(r"^([^:ï¼š]{2,55})\s*[:ï¼š]\s*(.*)$", line)
        if match:
            label = norm_label(match.group(1))
            key = normalized.get(label)
            if key:
                current = key
                if match.group(2).strip():
                    collected.setdefault(key, []).append(match.group(2).strip())
                continue
            current = None
            continue
        if current:
            collected.setdefault(current, []).append(line)

    list_fields = {"paises", "categorias", "funciones", "requisitos", "beneficios"}
    for key, vals in collected.items():
        value = "\n".join(vals).strip()
        if key in list_fields:
            parts = [x.strip(" â€¢-*") for x in re.split(r"[\n;,]+", value) if x.strip(" â€¢-*")]
            fields[key] = parts
        else:
            fields[key] = value

    # TÃ­tulo/empresa solo se reconocen por etiqueta; no se adivinan.
    if fields.get("titulo"):
        fields["slug"] = slugify(fields["titulo"] + "-" + fields.get("empresa", ""))
        fields["id"] = fields["slug"]
    fields["estado"] = "activa"
    fields["verificada"] = False
    return fields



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
        r"(?:de\s+)?lunes\s+a\s+viernes\s+de\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s+a\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s*(?:EST|CST|PST|AST|GMT|UTC)?",
        texto, flags=re.I
    )
    if m_horario:
        job["horario"] = re.sub(r"\s+", " ", m_horario.group(0)).strip(" .,")
    elif re.search(r"turnos rotativos|rotating shifts", plano):
        job["horario"] = "Turnos rotativos"

    return job



def extraer_multiples(texto):
    patron = re.compile(r"https?://[^\s<>\"']+")
    coincidencias = list(patron.finditer(texto))
    jobs = []
    anterior = 0

    for m in coincidencias:
        cuerpo = texto[anterior:m.start()].strip()
        url = m.group().rstrip(".,;:!?)]}")
        anterior = m.end()

        if not cuerpo or not url:
            continue

        lineas = [x.strip() for x in cuerpo.splitlines() if x.strip()]
        if len(lineas) < 2:
            continue

        titulo = re.sub(r"^\d+[).]\s*", "", lineas[0]).strip()
        empresa = lineas[1]

        if empresa.lower() in ("reclutadora", "reclutador") and len(lineas) > 2:
            empresa = lineas[2] + " " + empresa

        job = extraer(cuerpo)
        job.update({
            "titulo": titulo,
            "empresa": empresa,
            "resumen": cuerpo,
            "descripcion": cuerpo,
            "enlace": url,
            "slug": slugify(titulo + "-" + empresa),
            "id": slugify(titulo + "-" + empresa),
            "estado": "activa",
            "verificada": False
        })
        completar_campos_libres(cuerpo, job)
        jobs.append(job)

    return jobs



def auditar_vacantes_lote(jobs):
    """Auditoría conservadora: separa datos ausentes de errores y respeta la fuente."""
    import unicodedata

    def norm(value):
        value = unicodedata.normalize("NFKD", str(value or "").lower())
        return "".join(c for c in value if unicodedata.category(c) != "Mn")

    # Lista mundial embebida: no requiere paquetes externos en el equipo del usuario.
    paises_mundo = ['Afghanistan', 'Albania', 'Algeria', 'American Samoa', 'Andorra', 'Angola', 'Anguilla', 'Antarctica', 'Antigua and Barbuda', 'Argentina', 'Armenia', 'Aruba', 'Australia', 'Austria', 'Azerbaijan', 'Bahamas', 'Bahrain', 'Bangladesh', 'Barbados', 'Belarus', 'Belgium', 'Belize', 'Benin', 'Bermuda', 'Bhutan', 'Bolivia', 'Bolivia, Plurinational State of', 'Bonaire, Sint Eustatius and Saba', 'Bosnia and Herzegovina', 'Botswana', 'Bouvet Island', 'Brazil', 'British Indian Ocean Territory', 'Brunei', 'Brunei Darussalam', 'Bulgaria', 'Burkina Faso', 'Burundi', 'Cabo Verde', 'Cambodia', 'Cameroon', 'Canada', 'Cape Verde', 'Cayman Islands', 'Central African Republic', 'Chad', 'Chile', 'China', 'Christmas Island', 'Cocos (Keeling) Islands', 'Colombia', 'Comoros', 'Congo', 'Congo, The Democratic Republic of the', 'Congo-Brazzaville', 'Congo-Kinshasa', 'Cook Islands', 'Costa Rica', 'Cote d Ivoire', "Cote d'Ivoire", 'Croatia', 'Cuba', 'Curacao', 'Curaçao', 'Cyprus', 'Czech Republic', 'Czechia', "Côte d'Ivoire", 'Côte d’Ivoire', 'Democratic Republic of the Congo', 'Denmark', 'Djibouti', 'Dominica', 'Dominican Republic', 'East Timor', 'Ecuador', 'Egypt', 'El Salvador', 'Equatorial Guinea', 'Eritrea', 'Estonia', 'Eswatini', 'Ethiopia', 'Falkland Islands (Malvinas)', 'Faroe Islands', 'Fiji', 'Finland', 'France', 'French Guiana', 'French Polynesia', 'French Southern Territories', 'Gabon', 'Gambia', 'Georgia', 'Germany', 'Ghana', 'Gibraltar', 'Greece', 'Greenland', 'Grenada', 'Guadeloupe', 'Guam', 'Guatemala', 'Guernsey', 'Guinea', 'Guinea-Bissau', 'Guyana', 'Haiti', 'Heard Island and McDonald Islands', 'Holy See (Vatican City State)', 'Honduras', 'Hong Kong', 'Hungary', 'Iceland', 'India', 'Indonesia', 'Iran', 'Iran, Islamic Republic of', 'Iraq', 'Ireland', 'Isle of Man', 'Israel', 'Italy', 'Ivory Coast', 'Jamaica', 'Japan', 'Jersey', 'Jordan', 'Kazakhstan', 'Kenya', 'Kiribati', "Korea, Democratic People's Republic of", 'Korea, Republic of', 'Kuwait', 'Kyrgyzstan', "Lao People's Democratic Republic", 'Laos', 'Latvia', 'Lebanon', 'Lesotho', 'Liberia', 'Libya', 'Liechtenstein', 'Lithuania', 'Luxembourg', 'Macao', 'Macedonia', 'Madagascar', 'Malawi', 'Malaysia', 'Maldives', 'Mali', 'Malta', 'Marshall Islands', 'Martinique', 'Mauritania', 'Mauritius', 'Mayotte', 'Mexico', 'Micronesia', 'Micronesia, Federated States of', 'Moldova', 'Moldova, Republic of', 'Monaco', 'Mongolia', 'Montenegro', 'Montserrat', 'Morocco', 'Mozambique', 'Myanmar', 'México', 'Namibia', 'Nauru', 'Nepal', 'Netherlands', 'New Caledonia', 'New Zealand', 'Nicaragua', 'Niger', 'Nigeria', 'Niue', 'Norfolk Island', 'North Korea', 'North Macedonia', 'Northern Mariana Islands', 'Norway', 'Oman', 'Pakistan', 'Palau', 'Palestine', 'Palestine, State of', 'Panama', 'Papua New Guinea', 'Paraguay', 'Peru', 'Philippines', 'Pitcairn', 'Poland', 'Portugal', 'Puerto Rico', 'Qatar', 'Republic of Korea', 'Republic of the Congo', 'Republica Dominicana', 'República Dominicana', 'Romania', 'Russia', 'Russian Federation', 'Rwanda', 'Réunion', 'Saint Barthélemy', 'Saint Helena, Ascension and Tristan da Cunha', 'Saint Kitts and Nevis', 'Saint Lucia', 'Saint Martin (French part)', 'Saint Pierre and Miquelon', 'Saint Vincent and the Grenadines', 'Samoa', 'San Marino', 'Santa Lucía', 'Sao Tome and Principe', 'Saudi Arabia', 'Senegal', 'Serbia', 'Seychelles', 'Sierra Leone', 'Singapore', 'Sint Maarten (Dutch part)', 'Slovakia', 'Slovenia', 'Solomon Islands', 'Somalia', 'South Africa', 'South Georgia and the South Sandwich Islands', 'South Korea', 'South Sudan', 'Spain', 'Sri Lanka', 'Sudan', 'Suriname', 'Svalbard and Jan Mayen', 'Swaziland', 'Sweden', 'Switzerland', 'Syria', 'Syrian Arab Republic', 'Taiwan', 'Taiwan, Province of China', 'Tajikistan', 'Tanzania', 'Tanzania, United Republic of', 'Thailand', 'The Bahamas', 'The Gambia', 'Timor-Leste', 'Togo', 'Tokelau', 'Tonga', 'Trinidad and Tobago', 'Trinidad y Tobago', 'Tunisia', 'Turkey', 'Turkmenistan', 'Turks and Caicos Islands', 'Tuvalu', 'Türkiye', 'U.S.A.', 'UAE', 'Uganda', 'UK', 'Ukraine', 'United Arab Emirates', 'United Kingdom', 'United States', 'United States Minor Outlying Islands', 'United States of America', 'Uruguay', 'USA', 'Uzbekistan', 'Vanuatu', 'Venezuela', 'Venezuela, Bolivarian Republic of', 'Viet Nam', 'Virgin Islands, British', 'Virgin Islands, U.S.', 'Wallis and Futuna', 'Western Sahara', 'Yemen', 'Zambia', 'Zimbabwe', 'Åland Islands']
    # Alias para nombres frecuentes y variantes en español/inglés.
    alias_pais = {
        "united states of america": "Estados Unidos",
        "united states": "Estados Unidos", "usa": "Estados Unidos", "u.s.a.": "Estados Unidos",
        "united kingdom": "Reino Unido", "uk": "Reino Unido",
        "turkiye": "Turquía", "turkey": "Turquía", "mexico": "México",
        "czech republic": "Chequia", "ivory coast": "Costa de Marfil",
        "cape verde": "Cabo Verde", "swaziland": "Esuatini",
        "east timor": "Timor Oriental", "the gambia": "Gambia",
        "bahamas": "Bahamas", "the bahamas": "Bahamas",
        "south korea": "Corea del Sur", "republic of korea": "Corea del Sur",
        "north korea": "Corea del Norte", "taiwan": "Taiwán",
        "russia": "Rusia", "syria": "Siria", "iran": "Irán", "laos": "Laos",
        "brunei": "Brunéi", "micronesia": "Micronesia", "palestine": "Palestina",
        "venezuela": "Venezuela", "bolivia": "Bolivia",
        "dominican republic": "República Dominicana", "republica dominicana": "República Dominicana",
        "trinidad and tobago": "Trinidad y Tobago", "trinidad y tobago": "Trinidad y Tobago",
        "saint lucia": "Santa Lucía", "santa lucia": "Santa Lucía",
        "cote d ivoire": "Costa de Marfil", "cote d'ivoire": "Costa de Marfil",
        "belize": "Belice", "brazil": "Brasil", "peru": "Perú",
        "ecuador": "Ecuador", "argentina": "Argentina", "guatemala": "Guatemala",
        "honduras": "Honduras", "el salvador": "El Salvador",
        "nicaragua": "Nicaragua", "costa rica": "Costa Rica", "panama": "Panamá",
        "paraguay": "Paraguay", "uruguay": "Uruguay", "colombia": "Colombia",
        "chile": "Chile", "jamaica": "Jamaica", "guyana": "Guyana",
        "curacao": "Curazao", "hong kong": "Hong Kong", "puerto rico": "Puerto Rico",
        "uae": "Emiratos Árabes Unidos", "united arab emirates": "Emiratos Árabes Unidos",
    }
    # Confirmaciones expresas del usuario para este lote; no generalizar a otras vacantes.
    confirmaciones = {
        ("representante de call center", "ana maria bracho reclutadora"): ["LATAM"],
        ("sales closer", "pavago"): ["LATAM"],
        ("sales representative", "atlantis utility"): ["México"],
        ("appointment confirmation specialist", "resolv.global"): ["México"],
    }

    # Los países solo se consideran elegibles si aparecen en campos de ubicación/países,
    # cerca de una instrucción geográfica, o en una lista de restricciones de ubicación.
    cues = (
        "eligible", "applicant", "candidate", "residents", "reside", "based in",
        "located in", "remote in", "remote from", "within", "anywhere in",
        "only in", "only from", "must be in", "must reside", "hiring in",
        "open to", "location restriction", "country restriction", "countries",
        "búsqueda dirigida", "dirigida solo", "solo para", "residir en",
        "ubicado en", "ubicada en", "desde cualquier", "dentro de", "en todo",
        "remoto en", "trabajo desde", "postulantes de", "candidatos de",
    )

    def country_mentions(text, require_context=True):
        normalized = norm(text)
        found = []
        # Longest first prevents a shorter alias from pre-empting a full country name.
        for original in sorted(paises_mundo, key=len, reverse=True):
            name = norm(original)
            if len(name) < 4:
                continue
            pattern = r"(?<![a-z])" + re.escape(name) + r"(?![a-z])"
            for match in re.finditer(pattern, normalized):
                left = normalized[max(0, match.start() - 260):match.start()]
                right = normalized[match.end():min(len(normalized), match.end() + 90)]
                context = left + " " + right
                # Country list can continue after a heading such as "location restrictions".
                if not require_context or any(cue in context for cue in cues):
                    label = alias_pais.get(name, original)
                    if label not in found:
                        found.append(label)
        return found

    def flatten(value):
        if isinstance(value, dict):
            return "\n".join(flatten(v) for v in value.values())
        if isinstance(value, (list, tuple, set)):
            return "\n".join(flatten(v) for v in value)
        return str(value or "")

    # Indicadores de tareas en español e inglés, para no depender exclusivamente
    # de encabezados como "Responsibilities" o "Funciones".
    verbos_tarea = re.compile(
        r"\b(?:write|craft|create|develop|edit|proofread|publish|produce|manage|"
        r"coordinate|support|handle|respond|assist|provide|prepare|schedule|"
        r"communicate|process|review|analy[sz]e|conduct|deliver|build|lead|"
        r"monitor|track|update|design|implement|perform|call|contact|follow up|"
        r"qualify|sell|close|book|attend|assess|evaluate|treat|consult|maintain|"
        r"organize|organise|resolve|troubleshoot|collect|record|ensure|collaborate|"
        r"draft|translate|research|plan|execute|identify|negotiate|convert|"
        r"capturar|redactar|escribir|crear|desarrollar|editar|corregir|publicar|"
        r"producir|gestionar|coordinar|apoyar|atender|responder|asistir|brindar|"
        r"preparar|programar|comunicar|procesar|revisar|analizar|realizar|entregar|"
        r"construir|dirigir|supervisar|monitorear|registrar|actualizar|diseñar|"
        r"implementar|contactar|dar seguimiento|calificar|vender|cerrar|agendar|"
        r"evaluar|tratar|consultar|mantener|organizar|resolver|recopilar|asegurar|"
        r"colaborar|identificar|negociar|convertir|brindar terapia|atender pacientes)\b",
        re.I,
    )

    resultados = []
    indice_titulo = {}
    indice_url = {}

    for numero, job in enumerate(jobs, 1):
        texto = "\n".join(
            flatten(job.get(k, "")) for k in (
                "resumen", "descripcion", "ubicacion", "modalidad", "idioma",
                "experiencia", "salario", "horario", "tipo_contratacion",
                "paises", "funciones", "requisitos", "beneficios"
            )
        )
        plano = norm(texto)
        hallazgos = []

        def alerta(nivel, campo, detalle):
            hallazgos.append({"nivel": nivel, "campo": campo, "detalle": detalle})

        for campo in ("titulo", "empresa"):
            if not str(job.get(campo, "")).strip():
                alerta("ALTO", campo, "Dato esencial ausente.")

        url = str(job.get("enlace_aplicacion") or job.get("enlace") or "").strip()
        if not url:
            alerta("ALTO", "enlace", "No se detectó un enlace de aplicación o fuente.")
        elif not url.startswith(("https://", "http://")):
            alerta("ALTO", "enlace", "El enlace no tiene formato HTTP/HTTPS.")

        # Geografía: primero las confirmaciones puntuales y campos estructurados.
        key = (norm(job.get("titulo", "")), norm(job.get("empresa", "")))
        geo_values = []
        if key in confirmaciones:
            geo_values.extend(confirmaciones[key])
        paises_ficha = job.get("paises", [])
        if isinstance(paises_ficha, list):
            geo_values.extend(str(x) for x in paises_ficha if str(x).strip())
        elif paises_ficha:
            geo_values.append(str(paises_ficha))
        ubicacion = str(job.get("ubicacion", "") or "").strip()
        if ubicacion:
            geo_values.append(ubicacion)

        region = []
        geo_plano = norm("\n".join(geo_values) + "\n" + texto)
        if re.search(r"\blatam\b|latin america|latin american|latinoamerica|latino america|latinoamericano", geo_plano):
            region.append("LATAM")
        if re.search(r"\bglobal\b|worldwide|world wide|anywhere in the world|mundial|global applicants", geo_plano):
            region.append("Global")
        if re.search(r"north america|south america|europe|asia pacific|emea|apac", geo_plano):
            region.append("región internacional indicada en la fuente")

        paises_detectados = []
        # Los campos estructurados son explícitos; el texto libre exige contexto de elegibilidad.
        for value in geo_values:
            for country in country_mentions(value, require_context=False):
                if country not in paises_detectados:
                    paises_detectados.append(country)
        for country in country_mentions(texto):
            if country not in paises_detectados:
                paises_detectados.append(country)

        if paises_detectados or region:
            etiquetas = []
            if paises_detectados:
                etiquetas.append("Países expresamente indicados: " + ", ".join(paises_detectados) + ".")
            if region:
                etiquetas.append("La publicación indica " + ", ".join(dict.fromkeys(region)) + "; no se infirieron países adicionales.")
            alerta("INFO", "elegibilidad_geografica", " ".join(etiquetas))
        else:
            alerta("MEDIO", "elegibilidad_geografica",
                   "No se pudo identificar con seguridad el territorio elegible. Confirmar en la fuente.")

        if not re.search(r"remote|remot[oa]|home office|work from home|teletrabajo|trabajo a distancia", plano):
            alerta("ALTO", "modalidad", "No se encontró evidencia textual de trabajo remoto.")

        # Los datos no publicados son INFO, no defectos de la ficha.
        if not (str(job.get("idioma", "")).strip() or re.search(r"english|ingl[eé]s|spanish|espa[nñ]ol|biling", plano)):
            alerta("INFO", "idioma", "La publicación no especifica un idioma requerido.")
        if not (str(job.get("salario", "")).strip() or re.search(
            r"[$€£]\s?\d|\b(?:usd|mxn|eur|gbp)\s?\d|salary|compensation|salario|sueldo|pay rate|a convenir|competitive pay|per hour|hourly rate",
            plano
        )):
            alerta("INFO", "salario", "La fuente no especifica remuneración. No se inventó un valor.")
        if not (str(job.get("horario", "")).strip() or re.search(
            r"schedule|horario|lunes|monday|shift|turno|\b\d{1,2}(?::\d{2})?\s?(?:am|pm)\b|flexible hours|horario flexible",
            plano
        )):
            alerta("INFO", "horario", "La fuente no especifica un horario concreto.")
        if not (str(job.get("experiencia", "")).strip() or re.search(
            r"experience|experiencia|years? of|años? de|months? of experience|meses de experiencia|no experience",
            plano
        )):
            alerta("INFO", "experiencia", "La publicación no especifica experiencia requerida.")
        if not str(job.get("tipo_contratacion", "")).strip() and not re.search(
            r"full[- ]time|part[- ]time|contractor|freelance|temporary|permanent|tiempo completo|medio tiempo|por contrato|independiente",
            plano
        ):
            alerta("INFO", "tipo_contratacion", "La fuente no especifica el tipo de contratación.")
        if not str(job.get("fecha_publicacion", "")).strip():
            alerta("INFO", "fecha_publicacion", "No se detectó fecha de publicación en el texto suministrado.")

        funciones = job.get("funciones")
        tiene_funciones = isinstance(funciones, list) and any(str(x).strip() for x in funciones)
        if not tiene_funciones:
            # Buscar tareas en líneas descriptivas, ignorando encabezados y metadatos.
            lineas = [norm(x.strip(" •▪●-*–\t")) for x in texto.splitlines() if len(x.strip()) >= 18]
            tiene_funciones = any(verbos_tarea.search(linea) for linea in lineas)
        if not tiene_funciones:
            alerta("MEDIO", "funciones", "No se reconocieron tareas concretas; revisar si la descripción las incluye con otra redacción.")

        requisitos = job.get("requisitos")
        tiene_requisitos = isinstance(requisitos, list) and any(str(x).strip() for x in requisitos)
        if not tiene_requisitos and re.search(
            r"requirements|qualifications|what we're looking for|what we are looking for|requisitos|perfil requerido|must have|you have|we are looking for|se requiere|indispensable",
            plano
        ):
            tiene_requisitos = True
        if not tiene_requisitos:
            alerta("INFO", "requisitos", "No se identificó una sección de requisitos en la extracción; no se presume que falten en la fuente.")

        key_title = norm(job.get("titulo", "")) + "|" + norm(job.get("empresa", ""))
        if key_title.strip("|"):
            if key_title in indice_titulo:
                alerta("ALTO", "posible_duplicado",
                       f"Título y empresa coinciden con la ficha {indice_titulo[key_title]}.")
            else:
                indice_titulo[key_title] = numero
        norm_url = url.rstrip("/").lower()
        if norm_url:
            if norm_url in indice_url:
                alerta("ALTO", "posible_duplicado_url",
                       f"El enlace coincide con la ficha {indice_url[norm_url]}.")
            else:
                indice_url[norm_url] = numero

        resultados.append({
            "numero": numero,
            "titulo": str(job.get("titulo", "")),
            "empresa": str(job.get("empresa", "")),
            "url": url,
            "estado_auditoria": "REVISAR" if any(x["nivel"] in ("ALTO", "MEDIO") for x in hallazgos) else "SIN_ALERTAS",
            "hallazgos": hallazgos,
        })

    return resultados


def exportar_auditoria_lote(resultados):
    """Exporta JSON y CSV; no toca vacantes.json ni dist/."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = BASE / f"auditoria_lote_{marca}.json"
    csv_path = BASE / f"auditoria_lote_{marca}.csv"
    payload = {
        "fecha_auditoria": datetime.now().isoformat(timespec="seconds"),
        "total_fichas": len(resultados),
        "con_alertas": sum(x["estado_auditoria"] == "REVISAR" for x in resultados),
        "sin_alertas_detectadas": sum(x["estado_auditoria"] == "SIN_ALERTAS" for x in resultados),
        "nota": "Auditoría automática orientativa. No modifica fichas ni confirma vigencia o elegibilidad por sí sola.",
        "resultados": resultados,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "numero", "titulo", "empresa", "url", "estado_auditoria", "hallazgos"
        ])
        writer.writeheader()
        for item in resultados:
            row = dict(item)
            row["hallazgos"] = " | ".join(
                f'{h["nivel"]} [{h["campo"]}]: {h["detalle"]}'
                for h in item["hallazgos"]
            )
            writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
    return json_path, csv_path

def cargar_vacantes():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"No existe {DATA_FILE}")
    with DATA_FILE.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("vacantes.json debe contener una lista.")
    return data

def guardar_json(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    backup = DATA_FILE.with_name(
        f"vacantes.json.{datetime.now():%Y%m%d_%H%M%S}.bak"
    )
    shutil.copy2(DATA_FILE, backup)
    temp = DATA_FILE.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.loads(temp.read_text(encoding="utf-8"))
    temp.replace(DATA_FILE)
    return backup

def validar_vacante(v):
    errores = []
    for campo in ("titulo", "empresa", "slug", "resumen"):
        if not str(v.get(campo, "")).strip():
            errores.append(f"Falta {campo}.")
    for campo in ("enlace_aplicacion", "enlace"):
        if v.get(campo) and not str(v[campo]).startswith(("https://", "http://")):
            errores.append(f"{campo} debe comenzar con http:// o https://.")
    for campo in ("funciones", "requisitos", "beneficios", "paises", "categorias"):
        if campo in v and not isinstance(v[campo], list):
            errores.append(f"{campo} debe ser una lista.")
    if not isinstance(v.get("paises", []), list):
        errores.append("paises debe ser una lista.")
    if v.get("fecha_publicacion"):
        try: datetime.strptime(v["fecha_publicacion"], "%Y-%m-%d")
        except Exception: errores.append("fecha_publicacion debe usar AAAA-MM-DD.")
    if v.get("fecha_limite"):
        try: datetime.strptime(v["fecha_limite"], "%Y-%m-%d")
        except Exception: errores.append("fecha_limite debe usar AAAA-MM-DD.")
    return errores

def url_vacante(v):
    return (v.get("enlace_aplicacion") or v.get("enlace") or v.get("url") or "").strip()

def comprobar_url(url):
    if not url.startswith(("http://", "https://")):
        return "revisar", "No hay URL vÃ¡lida."
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=18) as response:
            status = response.status
            final_url = response.geturl()
            content_type = response.headers.get("Content-Type", "")
            body = b""
            if "text" in content_type or "html" in content_type:
                body = response.read(350_000)
            text = body.decode("utf-8", errors="ignore").lower()
            if any(re.search(p, text, re.I) for p in CIERRE_PATTERNS):
                return "cerrada", f"El sitio muestra un aviso explÃ­cito de cierre (HTTP {status})."
            return "disponible", f"Enlace accesible (HTTP {status}); destino: {final_url}"
    except urllib.error.HTTPError as e:
        return "revisar", f"HTTP {e.code}; no confirma que la vacante estÃ© cerrada."
    except Exception as e:
        return "revisar", f"No se pudo confirmar el enlace: {e.__class__.__name__}."

def revisar_vigencia(enviar_estado=None):
    jobs = cargar_vacantes()
    hoy = date.today()
    pendientes = []
    resultados = []
    modificados = False
    for i, job in enumerate(jobs):
        estado = (job.get("estado") or "activa").strip().lower()
        if estado in ESTADOS_CERRADOS:
            continue
        # Cuenta el Ãºltimo intento para no reintentar cada vez cuando quedÃ³ pendiente de revisiÃ³n manual.
        ultima = job.get("fecha_revision_intento") or job.get("fecha_verificacion") or ""
        try:
            fecha = datetime.strptime(ultima, "%Y-%m-%d").date()
        except Exception:
            fecha = None
        if fecha and (hoy - fecha).days < INTERVAL_DIAS:
            continue
        limite = job.get("fecha_limite") or ""
        try:
            if limite and datetime.strptime(limite, "%Y-%m-%d").date() < hoy:
                job["estado"] = "cerrada"
                job["revision_vigencia"] = "fecha_limite_vencida"
                job["fecha_revision_intento"] = hoy.isoformat()
                modificados = True
                resultados.append({
                    "titulo": job.get("titulo", ""), "empresa": job.get("empresa", ""),
                    "url": url_vacante(job), "resultado": "cerrada",
                    "detalle": f"La fecha lÃ­mite oficial ({limite}) ya venciÃ³."
                })
                continue
        except ValueError:
            pass
        pendientes.append((i, job, url_vacante(job)))

    # RevisiÃ³n concurrente para que una lista grande no tarde horas.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(comprobar_url, url): (i, job, url)
                   for i, job, url in pendientes}
        total = len(futures)
        for n, future in enumerate(as_completed(futures), 1):
            i, job, url = futures[future]
            try:
                resultado, detalle = future.result()
            except Exception as e:
                resultado, detalle = "revisar", f"Error inesperado: {e.__class__.__name__}."
            job["fecha_revision_intento"] = hoy.isoformat()
            if resultado == "disponible":
                job["fecha_verificacion"] = hoy.isoformat()
                job["revision_vigencia"] = "disponible"
            elif resultado == "cerrada":
                job["estado"] = "cerrada"
                job["revision_vigencia"] = "cierre_confirmado"
            else:
                job["revision_vigencia"] = "revisar"
            modificados = True
            resultados.append({
                "titulo": job.get("titulo", ""),
                "empresa": job.get("empresa", ""),
                "url": url,
                "resultado": resultado,
                "detalle": detalle
            })
            if enviar_estado:
                enviar_estado(f"Revisadas {n}/{total}: {job.get('empresa','')} â€” {resultado}")

    if modificados:
        backup = guardar_json(jobs)
    else:
        backup = None
    with REPORT_FILE.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["titulo", "empresa", "url", "resultado", "detalle"])
        writer.writeheader()
        writer.writerows(resultados)
    return resultados, backup

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Bot de Vacantes Home Office LATAM")
        self.root.geometry("1050x760")
        self.root.minsize(850, 600)
        self.current = {}
        self._build_ui()
        self.root.after(700, self.aviso_revision_pendiente)

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill=X)
        ttk.Label(top, text="BOT DE VACANTES HOME OFFICE LATAM", font=("Segoe UI", 15, "bold")).pack(side=LEFT)
        ttk.Button(top, text="Importar TXT / DOCX", command=self.importar).pack(side=RIGHT, padx=4)
        ttk.Button(top, text="Revisar vigencia ahora", command=self.revisar).pack(side=RIGHT, padx=4)

        panes = ttk.Panedwindow(self.root, orient="horizontal")
        panes.pack(fill=BOTH, expand=True, padx=10, pady=5)
        left = ttk.Frame(panes, padding=5)
        right = ttk.Frame(panes, padding=5)
        panes.add(left, weight=1)
        panes.add(right, weight=1)

        ttk.Label(left, text="Texto de la vacante (pega o importa)").pack(anchor="w")
        self.source = Text(left, wrap="word", height=20)
        self.source.pack(fill=BOTH, expand=True, pady=5)
        ttk.Button(left, text="Extraer datos", command=self.extraer_datos).pack(anchor="e")
        nav = ttk.Frame(left)
        nav.pack(fill="x", pady=4)
        ttk.Button(nav, text="Anterior", command=self.anterior).pack(side="left")
        ttk.Button(nav, text="Siguiente", command=self.siguiente).pack(side="left", padx=5)
        ttk.Button(nav, text="Auditar lote completo", command=self.auditar_lote).pack(side="left", padx=8)
        self.nav_label = StringVar(value="Sin fichas")
        ttk.Label(nav, textvariable=self.nav_label).pack(side="left", padx=8)


        ttk.Label(right, text="Ficha JSON editable").pack(anchor="w")
        self.editor = Text(right, wrap="none", height=20, font=("Consolas", 9))
        self.editor.pack(fill=BOTH, expand=True, pady=5)
        ttk.Label(right, text="Edita el JSON si hace falta. No se completan datos desconocidos.", foreground="#555").pack(anchor="w")
        ttk.Button(right, text="Validar y agregar al portal", command=self.agregar).pack(anchor="e", pady=5)

        bottom = ttk.Frame(self.root, padding=10)
        bottom.pack(fill=X)
        self.status = StringVar(value=f"Archivo: {DATA_FILE}")
        ttk.Label(bottom, textvariable=self.status).pack(side=LEFT, fill=X, expand=True)
        ttk.Button(bottom, text="Generar sitio (build.py)", command=self.generar).pack(side=RIGHT, padx=4)
        ttk.Button(bottom, text="Publicar en GitHub", command=self.publicar).pack(side=RIGHT, padx=4)

    def importar(self):
        path = filedialog.askopenfilename(
            filetypes=[("Texto o Word", "*.txt *.docx"), ("Todos", "*.*")]
        )
        if not path: return
        try:
            contenido = leer_archivo(path)
            self.source.delete("1.0", END)
            self.source.insert("1.0", contenido)
            self.status.set(f"Importado: {Path(path).name}")
        except Exception as e:
            messagebox.showerror("Error al importar", str(e))

    def extraer_datos(self):
        texto = self.source.get("1.0", END).strip()
        if not texto:
            messagebox.showwarning("Falta texto", "Pega o importa primero las vacantes.")
            return
        self.extracted_jobs = extraer_multiples(texto)
        self.job_index = 0
        if self.extracted_jobs:
            self.mostrar_ficha()
            self.status.set(f"Detectadas {len(self.extracted_jobs)} vacantes.")
        else:
            self.current = extraer(texto)
            self.editor.delete("1.0", END)
            self.editor.insert("1.0", json.dumps(self.current, ensure_ascii=False, indent=2))
            self.nav_label.set("ExtracciÃ³n individual")
            self.status.set("No se detectaron URLs en lÃ­neas independientes.")

    def mostrar_ficha(self):
        self.current = self.extracted_jobs[self.job_index]
        self.editor.delete("1.0", END)
        self.editor.insert("1.0", json.dumps(self.current, ensure_ascii=False, indent=2))
        self.nav_label.set(f"Ficha {self.job_index + 1} de {len(self.extracted_jobs)}")

    def guardar_ficha_editada(self):
        if not self.extracted_jobs:
            return True
        try:
            job = json.loads(self.editor.get("1.0", END))
            if not isinstance(job, dict):
                raise ValueError("La ficha debe ser un objeto JSON.")
            self.extracted_jobs[self.job_index] = job
            self.current = job
            return True
        except Exception as e:
            messagebox.showerror("JSON invÃ¡lido", str(e))
            return False

    def anterior(self):
        if self.extracted_jobs and self.job_index > 0 and self.guardar_ficha_editada():
            self.job_index -= 1
            self.mostrar_ficha()

    def siguiente(self):
        if self.extracted_jobs and self.job_index < len(self.extracted_jobs) - 1 and self.guardar_ficha_editada():
            self.job_index += 1
            self.mostrar_ficha()

    def auditar_lote(self):
        if not getattr(self, "extracted_jobs", None):
            messagebox.showwarning(
                "Sin lote",
                "Primero pega o importa el texto con todas las vacantes y pulsa «Extraer datos»."
            )
            return
        if not self.guardar_ficha_editada():
            return
        resultados = auditar_vacantes_lote(self.extracted_jobs)
        json_path, csv_path = exportar_auditoria_lote(resultados)
        con_alertas = sum(x["estado_auditoria"] == "REVISAR" for x in resultados)
        sin_alertas = len(resultados) - con_alertas
        resumen = (
            f"Auditoría terminada.\n\n"
            f"Fichas analizadas: {len(resultados)}\n"
            f"Con alertas para revisar: {con_alertas}\n"
            f"Sin alertas automáticas: {sin_alertas}\n\n"
            f"JSON: {json_path.name}\nCSV: {csv_path.name}\n\n"
            "No se modificó vacantes.json, no se generó el sitio y no se publicó nada."
        )
        self.status.set(f"Auditoría de {len(resultados)} fichas exportada.")
        messagebox.showinfo("Auditoría por lote", resumen)

    def agregar(self):
        try:
            job = json.loads(self.editor.get("1.0", END))
            if not isinstance(job, dict):
                raise ValueError("La ficha debe ser un objeto JSON.")
            errores = validar_vacante(job)
            if errores:
                messagebox.showerror("No se puede agregar", "\n".join(errores))
                return
            jobs = cargar_vacantes()
            slug = job["slug"].strip()
            if any((x.get("slug") or "").lower() == slug.lower() for x in jobs):
                messagebox.showerror("Duplicado", f"Ya existe una vacante con slug: {slug}")
                return
            if not job.get("id"):
                job["id"] = slug
            job.setdefault("estado", "activa")
            job.setdefault("verificada", False)
            job.setdefault("fecha_verificacion", "")
            job.setdefault("revision_vigencia", "pendiente")
            if job.get("paises"):
                desconocidos = [p for p in job["paises"] if p not in PAISES_VALIDOS and p.lower() not in {"latam", "global", "toda latam"}]
                if desconocidos:
                    messagebox.showwarning("Revisar paÃ­ses", "PaÃ­ses no reconocidos; no se modificaron:\n" + ", ".join(desconocidos))
            if not messagebox.askyesno("Confirmar", "Â¿Agregar esta vacante a vacantes.json?\nSe crearÃ¡ un respaldo automÃ¡tico."):
                return
            jobs.append(job)
            backup = guardar_json(jobs)
            self.status.set(f"Vacante agregada. Respaldo: {backup.name}")
            messagebox.showinfo("Agregada", "Vacante agregada y JSON validado.\nAhora puedes generar el sitio.")
            if self.extracted_jobs:
                self.extracted_jobs.pop(self.job_index)
                if self.extracted_jobs:
                    self.job_index = min(self.job_index, len(self.extracted_jobs) - 1)
                    self.mostrar_ficha()
                else:
                    self.current = {}
                    self.editor.delete("1.0", END)
                    self.nav_label.set("ImportaciÃ³n completada")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def generar(self):
        if not BUILD_FILE.exists():
            messagebox.showerror("No se encuentra build.py", f"Se esperaba en:\n{BUILD_FILE}")
            return
        if not messagebox.askyesno("Generar sitio", "Se ejecutarÃ¡ build.py y se reconstruirÃ¡ dist/. Â¿Continuar?"):
            return
        try:
            result = subprocess.run(["python", str(BUILD_FILE)], cwd=BASE, capture_output=True, text=True, timeout=180)
            output = (result.stdout or "") + ("\n" + result.stderr if result.stderr else "")
            if result.returncode != 0:
                messagebox.showerror("FallÃ³ build.py", output[-5000:])
            else:
                messagebox.showinfo("Sitio generado", output[-2500:] or "Build completado.")
        except Exception as e:
            messagebox.showerror("Error al generar", str(e))

    def publicar(self):
        if not messagebox.askyesno("Publicar", "Se validarÃ¡ el JSON, se ejecutarÃ¡ build.py y despuÃ©s se harÃ¡ git add, commit y push a origin main.\nÂ¿Confirmas que deseas publicar?"):
            return
        try:
            # No tocar ni mezclar archivos que el usuario ya hubiera preparado en staging.
            staged_before = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=BASE).returncode
            if staged_before != 0:
                raise RuntimeError("Hay archivos ya preparados en Git (staging). Haz commit o quÃ­talos del staging antes de publicar con el bot.")
            with DATA_FILE.open("r", encoding="utf-8-sig") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise RuntimeError("vacantes.json no contiene una lista vÃ¡lida.")
            build = subprocess.run(["python", str(BUILD_FILE)], cwd=BASE, capture_output=True, text=True, timeout=180)
            if build.returncode != 0:
                raise RuntimeError("FallÃ³ build.py; no se publicÃ³ nada.\n" + (build.stderr or build.stdout)[-3500:])
            subprocess.run(["git", "add", "--", "data/vacantes.json", "dist"], cwd=BASE, check=True)
            staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=BASE, capture_output=True, text=True, check=True).stdout.splitlines()
            permitidos = all(p == "data/vacantes.json" or p.startswith("dist/") for p in staged)
            if not permitidos:
                subprocess.run(["git", "reset"], cwd=BASE, check=False)
                raise RuntimeError("Se detectaron archivos fuera de data/vacantes.json y dist. Se cancelÃ³ la publicaciÃ³n.")
            if not staged:
                messagebox.showinfo("Sin cambios", "No hay archivos permitidos para publicar.")
                return
            subprocess.run(["git", "commit", "-m", f"Actualizar vacantes {date.today().isoformat()}"], cwd=BASE, check=True)
            subprocess.run(["git", "push", "origin", "main"], cwd=BASE, check=True, timeout=180)
            messagebox.showinfo("Publicado", "Push completado. Cloudflare Pages realizarÃ¡ el despliegue.")
        except subprocess.CalledProcessError as e:
            messagebox.showerror("Error de Git", f"El proceso se detuvo. Conserva tus cambios locales.\nComando fallido: {e.cmd}")
        except Exception as e:
            messagebox.showerror("PublicaciÃ³n cancelada", str(e))

    def revisar(self):
        self.status.set("Revisando enlaces; puede tardar...")
        def worker():
            try:
                resultados, backup = revisar_vigencia(lambda s: self.root.after(0, self.status.set, s))
                disponibles = sum(x["resultado"] == "disponible" for x in resultados)
                cerradas = sum(x["resultado"] == "cerrada" for x in resultados)
                manual = sum(x["resultado"] == "revisar" for x in resultados)
                msg = (f"RevisiÃ³n terminada.\n\nDisponibles: {disponibles}\n"
                       f"Cierre explÃ­cito detectado: {cerradas}\nRevisiÃ³n manual: {manual}\n"
                       f"Reporte: {REPORT_FILE.name}")
                if backup: msg += f"\nRespaldo: {backup.name}"
                self.root.after(0, messagebox.showinfo, "Vigencia", msg)
                self.root.after(0, self.status.set, "RevisiÃ³n de vigencia terminada.")
            except Exception as e:
                self.root.after(0, messagebox.showerror, "Error de revisiÃ³n", str(e))
                self.root.after(0, self.status.set, "La revisiÃ³n no pudo completarse.")

        threading.Thread(target=worker, daemon=True).start()

    def aviso_revision_pendiente(self):
        try:
            jobs = cargar_vacantes()
            hoy = date.today()
            pendientes = []
            for job in jobs:
                if (job.get("estado") or "activa").lower() in ESTADOS_CERRADOS:
                    continue
                ultima = job.get("fecha_revision_intento") or job.get("fecha_verificacion")
                try: d = datetime.strptime(ultima, "%Y-%m-%d").date() if ultima else None
                except Exception: d = None
                if d is None or (hoy - d).days >= INTERVAL_DIAS:
                    pendientes.append(job)
            if pendientes:
                self.status.set(f"{len(pendientes)} vacantes requieren revisiÃ³n (intervalo: 7 dÃ­as).")
                if messagebox.askyesno("RevisiÃ³n de vigencia", f"Hay {len(pendientes)} vacantes que ya deben revisarse.\nÂ¿Revisarlas ahora?"):
                    self.revisar()
        except Exception as e:
            self.status.set(f"No se pudo comprobar la fecha de revisiÃ³n: {e}")

if __name__ == "__main__":
    if "--revisar-vigencia" in sys.argv:
        try:
            resultados, backup = revisar_vigencia(print)
            disponibles = sum(x["resultado"] == "disponible" for x in resultados)
            cerradas = sum(x["resultado"] == "cerrada" for x in resultados)
            manual = sum(x["resultado"] == "revisar" for x in resultados)
            print(f"\nResumen: disponibles={disponibles}, cerradas={cerradas}, revisiÃ³n_manual={manual}")
            print(f"Reporte: {REPORT_FILE}")
            if backup:
                print(f"Respaldo: {backup}")
        except Exception as exc:
            print(f"ERROR: {exc}")
            raise SystemExit(1)
    else:
        root = Tk()
        app = App(root)
        root.mainloop()

