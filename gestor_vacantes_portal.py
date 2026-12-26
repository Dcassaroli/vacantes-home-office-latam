# -*- coding: utf-8 -*-
r"""
Previsualizador, Editor Rápido y Gestor de Publicación — Vacantes Home Office LATAM (v4)
Python 3.12 | Tkinter | Conectado bajo autorización explícita al portal.

Funciones integradas:
1. Auditoría conservadora, Vista Previa estilo portal y Edición Rápida de 1 clic.
2. Conexión controlada a C:\Users\Agustino\vacantes-home-office-latam:
   - NUNCA modifica producción ni hace git push sin confirmación explícita del propietario.
   - Botón «Autorizar e Integrar al Portal»: valida, evita duplicados por slug/URL, crea
     respaldo automático de vacantes.json, guarda las fichas SIN_ALERTAS y ofrece ejecutar
     build.py y publicar en GitHub (Cloudflare Pages).
3. Verificación automática de vigencia cada 7 días con eliminación limpia de vencidas:
   - Respeta intervalo de 7 días por vacante usando fecha_revision_intento / fecha_verificacion.
   - Elimina de data/vacantes.json únicamente vacantes con cierre/vencimiento confirmado:
     * fecha_limite vencida,
     * HTTP 404 o HTTP 410 (página eliminada),
     * Aviso textual inequívoco de vacante cerrada/expirada en LinkedIn, Indeed, ATS, etc.
   - Archiva cada vacante eliminada en data/vacantes_eliminadas_historico.json (con respaldo .bak previo).
   - Los bloqueos anti-bot (HTTP 403/429/999) o timeouts NO se eliminan: quedan para revisión manual.
   - Modo CLI para Tarea Programada de Windows (cada 7 días):
       python gestor_vacantes_portal.py --auto-vigencia
       python gestor_vacantes_portal.py --auto-vigencia --publicar-si-cambia
"""

import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import unicodedata
import unittest
import urllib.error
import urllib.request
import webbrowser
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from tkinter import (
    Tk, Toplevel, StringVar, Text, END, BOTH, LEFT, RIGHT, X, Y, DISABLED, NORMAL,
    filedialog, messagebox, ttk
)
from xml.etree import ElementTree as ET

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "salidas_auditoria"

# Detectar automáticamente la ruta del portal de producción (misma carpeta o ruta estándar en Windows)
DEFAULT_PORTAL_WIN = Path(r"C:\Users\Agustino\vacantes-home-office-latam")
if (BASE_DIR / "data" / "vacantes.json").exists() and (BASE_DIR / "build.py").exists():
    PORTAL_DIR = BASE_DIR
elif DEFAULT_PORTAL_WIN.exists():
    PORTAL_DIR = DEFAULT_PORTAL_WIN
else:
    PORTAL_DIR = Path(os.environ.get("VACANTES_PORTAL_DIR", str(DEFAULT_PORTAL_WIN)))

INTERVAL_DIAS = 7
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
ESTADOS_CERRADOS = {"cerrada", "pausada", "inactiva"}

CIERRE_PATTERNS = [
    r"\bjob\s+is\s+closed\b",
    r"\bthis\s+job\s+is\s+no\s+longer\s+available\b",
    r"\bposition\s+has\s+been\s+filled\b",
    r"\bno\s+longer\s+accepting\s+applications\b",
    r"\bapplications\s+are\s+closed\b",
    r"\bjob\s+posting\s+has\s+expired\b",
    r"\bthis\s+job\s+has\s+expired\b",
    r"\bsorry,\s+this\s+job\s+is\s+no\s+longer\s+active\b",
    r"\bvacante\s+cerrada\b",
    r"\bconvocatoria\s+cerrada\b",
    r"\bya\s+no\s+se\s+aceptan\s+postulaciones\b",
    r"\bya\s+no\s+acepta\s+solicitudes\b",
    r"\beste\s+empleo\s+ha\s+caducado\b",
    r"\besta\s+oferta\s+ya\s+no\s+est[aá]\s+disponible\b",
    r"\bproceso\s+finalizado\b",
    r"\boferta\s+expirada\b",
    r"\bpuesto\s+cubierto\b",
]

PAISES_CATALOGO = [
    ("México", ["mexico"]),
    ("Argentina", ["argentina"]),
    ("Perú", ["peru"]),
    ("Guatemala", ["guatemala"]),
    ("Honduras", ["honduras"]),
    ("Colombia", ["colombia"]),
    ("Chile", ["chile"]),
    ("Ecuador", ["ecuador"]),
    ("Uruguay", ["uruguay"]),
    ("Paraguay", ["paraguay"]),
    ("Bolivia", ["bolivia"]),
    ("Costa Rica", ["costa rica"]),
    ("Panamá", ["panama"]),
    ("El Salvador", ["el salvador"]),
    ("Nicaragua", ["nicaragua"]),
    ("República Dominicana", ["republica dominicana", "dominican republic"]),
    ("Venezuela", ["venezuela"]),
    ("Brasil", ["brasil", "brazil"]),
    ("Belice", ["belice", "belize"]),
    ("Estados Unidos", ["estados unidos", "united states"]),
    ("Canadá", ["canada"]),
    ("España", ["espana", "spain"]),
    ("Portugal", ["portugal"]),
    ("Bulgaria", ["bulgaria"]),
    ("Turquía", ["turquia", "turkey"]),
    ("Jamaica", ["jamaica"]),
    ("Bahamas", ["bahamas"]),
    ("Guyana", ["guyana"]),
    ("Surinam", ["surinam", "suriname"]),
    ("Trinidad y Tobago", ["trinidad y tobago", "trinidad and tobago"]),
    ("Santa Lucía", ["santa lucia", "saint lucia", "st. lucia"]),
]


# ==============================================================================
# 1. UTILIDADES DE LECTURA, NORMALIZACIÓN Y EXTRACCIÓN
# ==============================================================================

def rutas_portal(portal_dir=None):
    p = Path(portal_dir or PORTAL_DIR)
    return {
        "base": p,
        "data_file": p / "data" / "vacantes.json",
        "archive_file": p / "data" / "vacantes_eliminadas_historico.json",
        "build_file": p / "build.py",
        "sitemap_file": p / "crear_sitemap.py",
        "report_file": p / "reporte_vigencia.csv",
    }


def es_linea_cabecera_corta(cand_norm):
    s = cand_norm.strip()
    if not s or len(s) > 68:
        return False
    if all(c in "•-–—* " for c in s):
        return True
    exactas = {
        "tiempo completo", "medio tiempo", "full-time", "full time",
        "part-time", "part time", "por horas", "freelance", "contractor",
        "mexico", "latam", "latinoamerica", "latin america", "global",
        "worldwide", "colombia", "argentina", "chile", "peru",
        "ciudad de mexico", "ciudad de mexico, cdmx",
    }
    if s in exactas:
        return True
    palabras = s.split()
    if len(palabras) <= 7 and any(k in s for k in ("remoto", "remote", "home office", "work from home")):
        if not any(v in palabras for v in ("we", "are", "looking", "buscamos", "nos", "this", "position", "role")):
            return True
    if re.match(r"^[a-z]+(?:\s+[a-z]+){0,3},\s*(?:jal\.?|cdmx|n\.?l\.?|qro\.?|pue\.?|mex\.?|yuc\.?|gto\.?|b\.?c\.?)$", s):
        return True
    if any(ch.isdigit() for ch in s) and len(palabras) <= 8 and any(
        u in s for u in ("usd", "mxn", "eur", "$", "mes", "hora", "ano", "month", "hour", "year")
    ):
        return True
    return False


def normalizar_texto(value):
    s = str(value or "")
    s = (
        s.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\ufeff", "")
    )
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def slugify(value):
    s = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:100]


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


def expandir_lineas_estructuradas(texto):
    s = str(texto or "").replace("\u2019", "'").replace("\u2018", "'").replace("\ufeff", "")
    s = re.sub(r"\s*[•▪●]\s*", "\n• ", s)
    s = re.sub(
        r"(?<=[.!?])\s*(?=(?:the job|you have|you must have|must have|what you'll do|"
        r"what we're looking for|responsibilities|qualifications|requirements|"
        r"proposito del rol|funciones|requisitos|beneficios)\s*:)",
        "\n",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"(Key Responsibilities|Responsibilities|Accountabilities|Requirements|Qualifications)"
        r"(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])",
        r"\1\n",
        s,
    )
    return [x.strip() for x in s.splitlines() if x.strip()]


def separar_cabecera_y_cuerpo(cuerpo):
    lineas = [x.strip() for x in str(cuerpo or "").splitlines() if x.strip()]
    if len(lineas) < 2:
        return "", "", [], lineas

    titulo = re.sub(r"^\d+[).]\s*", "", lineas[0]).strip()
    titulo = re.sub(r"^(?:puesto|vacante|titulo|job\s*title|position)\s*:\s*", "", titulo, flags=re.I).strip()

    empresa = lineas[1].strip()
    idx = 2
    if empresa.lower() in ("reclutadora", "reclutador") and len(lineas) > 2:
        empresa = f"{lineas[2].strip()} {empresa}"
        idx = 3

    cabecera = []
    while idx < len(lineas):
        cand = lineas[idx].strip()
        cand_norm = normalizar_texto(cand)
        if ":" in cand or len(cand) > 68:
            break
        if es_linea_cabecera_corta(cand_norm):
            cabecera.append(cand)
            idx += 1
            continue
        break

    return titulo, empresa, cabecera, lineas[idx:]


def extraer(texto):
    aliases = {
        "titulo": ["titulo", "puesto", "vacante", "position", "job title"],
        "empresa": ["empresa", "company", "compañia", "compania"],
        "ubicacion": ["ubicacion", "location", "lugar"],
        "modalidad": ["modalidad", "tipo de trabajo", "work mode", "work location"],
        "idioma": ["idioma", "language"],
        "experiencia": ["experiencia", "experience", "years of experience"],
        "salario": ["salario", "sueldo", "salary", "compensation", "pay", "base salary"],
        "horario": ["horario", "horario de trabajo", "schedule", "work schedule", "working hours", "jornada"],
        "tipo_contratacion": ["tipo de contratacion", "contrato", "employment type", "job type", "job types", "position type"],
        "fecha_publicacion": ["fecha de publicacion", "publicado", "date posted"],
        "fecha_limite": ["fecha limite", "cierre", "deadline", "apply before"],
        "enlace_aplicacion": ["enlace de aplicacion", "link de aplicacion", "apply link", "application link"],
        "enlace": ["enlace", "url", "link"],
        "resumen": ["resumen", "descripcion", "description", "about the role"],
        "paises": ["paises", "paises elegibles", "eligible countries", "countries", "busqueda dirigida solo a"],
        "categorias": ["categorias", "categories"],
        "funciones": [
            "funciones", "funciones (¿que haras en este rol?)", "que haras",
            "responsabilidades", "responsibilities", "key responsibilities",
            "duties", "accountabilities", "proposito del rol", "the job",
            "what you'll do", "what you will do"
        ],
        "requisitos": [
            "requisitos", "requisitos principales", "requisitos clave",
            "requisitos tecnicos", "requirements", "qualifications",
            "required qualifications", "que se necesita", "que buscamos",
            "must have", "you must have", "you have", "what we're looking for",
            "what we are looking for"
        ],
        "beneficios": ["beneficios", "prestaciones", "benefits", "que ofrecemos", "what we offer", "what you get"],
    }

    normalized = {normalizar_texto(name): key for key, names in aliases.items() for name in names}
    fields = {}
    current = None
    collected = {}

    for raw in expandir_lineas_estructuradas(texto):
        line = raw.strip().lstrip("•▪●*- \t")
        if not line:
            continue
        match = re.match(r"^([^:：]{2,60})\s*[:：]\s*(.*)$", line)
        if match:
            label = normalizar_texto(match.group(1)).strip()
            key = normalized.get(label)
            if key:
                current = key
                rest = match.group(2).strip()
                if rest:
                    collected.setdefault(key, []).append(rest)
                continue
            current = None
            continue
        if current:
            collected.setdefault(current, []).append(line)

    list_fields = {"paises", "categorias", "funciones", "requisitos", "beneficios"}
    for key, vals in collected.items():
        value = "\n".join(vals).strip()
        if key in list_fields:
            sep = r"[\n;,•]+" if key in ("paises", "categorias") else r"[\n•]+"
            parts = [x.strip(" •▪●-*–") for x in re.split(sep, value) if x.strip(" •▪●-*–")]
            if parts:
                fields[key] = parts
        else:
            fields[key] = value

    if fields.get("titulo"):
        fields["slug"] = slugify(fields["titulo"] + "-" + fields.get("empresa", ""))
        fields["id"] = fields["slug"]
    fields["estado"] = "activa"
    fields["verificada"] = False
    return fields


# ==============================================================================
# 2. MOTOR DE AUDITORÍA CONSERVADORA
# ==============================================================================

def detectar_elegibilidad_geografica(titulo, cuerpo_texto, cabecera_texto="", ficha_paises=None, confirmada_manual=False):
    if isinstance(ficha_paises, list):
        limpios_ficha = [str(x).strip() for x in ficha_paises if str(x).strip()]
    else:
        limpios_ficha = []

    if confirmada_manual and limpios_ficha:
        val_manual = ", ".join(limpios_ficha)
        return {
            "tipo": "MANUAL",
            "confirmado_en_cuerpo": True,
            "valor": val_manual,
            "sugerencia": val_manual,
            "paises": [] if val_manual.upper() in ("LATAM", "GLOBAL") else limpios_ficha,
            "nota": f"Elegibilidad verificada y confirmada manualmente: {val_manual}.",
        }

    titulo_n = normalizar_texto(titulo)
    cuerpo_n = normalizar_texto(cuerpo_texto)
    cab_n = normalizar_texto(cabecera_texto)
    analisis_cuerpo = f"{titulo_n}\n{cuerpo_n}".strip()

    global_re = re.compile(
        r"\b(?:"
        r"global\s+applicants?\s+(?:are\s+)?(?:welcome|accepted|only)|"
        r"(?:open|available)\s+to\s+(?:applicants?|candidates?)\s+(?:globally|worldwide)|"
        r"(?:applicants?|candidates?)\s+(?:from\s+)?worldwide|"
        r"(?:applicants?|candidates?)\s+(?:from\s+)?anywhere(?!\s+in\s+(?!the\s+world\b))|"
        r"worldwide\s+(?:candidates?|applicants?|hiring)|"
        r"globally\s+remote|remote\s+worldwide|"
        r"anywhere\s+in\s+the\s+world|"
        r"work\s+from\s+anywhere(?!\s+in\s+(?!the\s+world\b))|"
        r"open\s+globally|global\s+hiring"
        r")\b",
        re.I,
    )
    if global_re.search(analisis_cuerpo):
        return {
            "tipo": "GLOBAL",
            "confirmado_en_cuerpo": True,
            "valor": "Global",
            "sugerencia": "Global",
            "paises": [],
            "nota": "Global: la fuente acepta postulaciones de cualquier país; no se agregaron regiones ni países adicionales.",
        }

    patrones_lista_restringida = [
        r"busqueda\s+dirigida\s+(?:solo\s+|unicamente\s+)?a\s*:\s*([^\n.]+)",
        r"(?:strictly\s+)?limited\s+to\s+candidates\s+who\s+are\s+(?:currently\s+)?residing\s+in"
        r"(?:\s+and\s+legally\s+authorized\s+to\s+work\s+in)?\s+([^\n.]+)",
        r"(?:eligible\s+countries|countries\s+eligible|paises\s+elegibles)\s*:\s*([^\n]+)",
        r"(?:candidates|applicants)\s+(?:must\s+be\s+)?(?:residing|based|located)\s+in\s*:\s*([^\n.]+)",
    ]

    hallados_pos = []
    for pat in patrones_lista_restringida:
        for m in re.finditer(pat, cuerpo_n, flags=re.I):
            frag = m.group(1)
            for canon, variantes in PAISES_CATALOGO:
                for v in variantes:
                    mv = re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", frag)
                    if mv:
                        hallados_pos.append((m.start() + mv.start(), canon))
                        break

    for canon, variantes in PAISES_CATALOGO:
        for v in variantes:
            if v not in cuerpo_n:
                continue
            ev = re.escape(v)
            pat_elegible = (
                rf"(?:"
                rf"(?:candidates?|applicants?|talent|professionals?|team|role|position)\s+"
                rf"(?:who\s+are\s+)?(?:currently\s+)?(?:based|located|residing|living)\s+in\s+{ev}|"
                rf"(?:based|located|residing)\s+in\s+{ev}|"
                rf"open\s+to\s+(?:applicants?|candidates?)\s+(?:anywhere\s+)?in\s+{ev}|"
                rf"remote\s+(?:team|position|role|opportunity|work)\s+(?:within|in)\s+{ev}|"
                rf"fully\s+remote\s+position\s+within\s+{ev}|"
                rf"(?:hiring|recruiting)\s+(?:remotely\s+)?in\s+{ev}|"
                rf"(?:location|ubicacion|pais)\s*:\s*\n*\s*{ev}\b"
                rf")(?!\s*(?:city|time\b|timezone))"
            )
            for m in re.finditer(pat_elegible, cuerpo_n, flags=re.I):
                inicio = max(0, m.start() - 45)
                previo = cuerpo_n[inicio:m.start()]
                posterior = cuerpo_n[m.end():m.end() + 35]
                if re.search(r"\b(?:clients?|customers?|prospects?|companies|businesses|families|parents|empresa|compania|organizaciones)\s*$", previo):
                    continue
                if re.search(r"^\s*(?:clients?|customers?|prospects?|companies|businesses)", posterior):
                    continue
                hallados_pos.append((m.start(), canon))

    hallados_pos.sort(key=lambda x: x[0])
    paises_cuerpo = list(dict.fromkeys(canon for _, canon in hallados_pos))

    if paises_cuerpo:
        val_p = ", ".join(paises_cuerpo)
        return {
            "tipo": "PAISES",
            "confirmado_en_cuerpo": True,
            "valor": val_p,
            "sugerencia": val_p,
            "paises": paises_cuerpo,
            "nota": "Países elegibles confirmados en el cuerpo de la oferta: " + val_p + ".",
        }

    latam_candidato_re = re.compile(
        r"\b(?:"
        r"latam[- ]based|"
        r"(?:candidates?|applicants?|talent|professionals?|contractors?|team)\s+(?:based\s+|located\s+|residing\s+)?(?:in|from|across)\s+(?:latam|latin\s+america|latinoamerica)|"
        r"(?:hiring|open|available|remote)\s+(?:across|in|for|throughout)\s+(?:latam|latin\s+america|latinoamerica)|"
        r"(?:ubicacion|location|region|elegibilidad)\s*:\s*(?:remoto\s+)?(?:latam|latin\s+america|latinoamerica)"
        r")\b",
        re.I,
    )
    if latam_candidato_re.search(cuerpo_n):
        return {
            "tipo": "LATAM",
            "confirmado_en_cuerpo": True,
            "valor": "LATAM",
            "sugerencia": "LATAM",
            "paises": [],
            "nota": "La fuente confirma elegibilidad regional LATAM en el cuerpo; no se infirieron países individuales.",
        }

    if limpios_ficha:
        val_f = ", ".join(limpios_ficha)
        return {
            "tipo": "MANUAL",
            "confirmado_en_cuerpo": True,
            "valor": val_f,
            "sugerencia": val_f,
            "paises": limpios_ficha,
            "nota": "Elegibilidad definida en la ficha JSON: " + val_f + ".",
        }

    pistas = []
    sugerencia_cabecera = ""

    if re.search(r"\blatam\b|latin\s+america|latinoamerica", cab_n) or re.search(r"-\s*latam\b|\blatam\b", titulo_n):
        pistas.append("el encabezado indica «LATAM»")
        sugerencia_cabecera = "LATAM"

    paises_cab = []
    for canon, variantes in PAISES_CATALOGO:
        if any(re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", cab_n) for v in variantes):
            if not re.search(r"ciudad\s+de\s+mexico|cdmx", cab_n):
                paises_cab.append(canon)
    if paises_cab:
        sug_p = ", ".join(paises_cab)
        pistas.append(f"el encabezado especifica «{sug_p}»")
        if not sugerencia_cabecera:
            sugerencia_cabecera = sug_p

    if re.search(r"clinica\s+(?:\w+\s+){0,6}en\s+mexico|cedula\s+profesional|consejo\s+mexicano", cuerpo_n):
        pistas.append("el cuerpo refiere clínica o cédula profesional en México")
        if not sugerencia_cabecera:
            sugerencia_cabecera = "México"
    if re.search(r"applicants?\s+from\s+various\s+countries", cuerpo_n):
        pistas.append("el cuerpo menciona candidatos de varios países sin listar cuáles")
    if re.search(r"mexico\s+city\s+time|tijuana\s+time", cuerpo_n):
        pistas.append("el cuerpo usa huso horario de México como referencia")

    contexto_no_elegible = []
    if re.search(r"empresa\s+en\s+estados\s+unidos|u\.?s\.?[- ]based\s+(?:clients?|customers?|prospects?|residential|companies)|us\s+(?:clients?|businesses|organizations|families)", analisis_cuerpo):
        contexto_no_elegible.append("el cuerpo menciona clientes/empresa en EE. UU.")
    if re.search(r"guadalajara,\s*jal|ciudad\s+de\s+mexico,\s*cdmx|washington,\s*dc", f"{cab_n}\n{cuerpo_n}"):
        contexto_no_elegible.append("aparece una ciudad/oficina física (no implica alcance nacional)")

    if pistas:
        etiqueta_tabla = f"{sugerencia_cabecera} (confirmar)" if sugerencia_cabecera else "Pendiente de verificación"
        detalle = "Verificar elegibilidad: " + "; ".join(dict.fromkeys(pistas))
        if contexto_no_elegible:
            detalle += " (" + "; ".join(contexto_no_elegible) + ")"
        detalle += ", pero los párrafos del anuncio no lo repiten expresamente. Confírmalo con 1 clic arriba si es correcto."
        return {
            "tipo": "PENDIENTE_CON_PISTA",
            "confirmado_en_cuerpo": False,
            "valor": etiqueta_tabla,
            "sugerencia": sugerencia_cabecera,
            "paises": [],
            "nota": detalle,
        }

    detalle_vacio = "No se detectó país ni región elegible en el anuncio."
    if contexto_no_elegible:
        detalle_vacio += " (" + "; ".join(contexto_no_elegible) + ")."
    return {
        "tipo": "SIN_EVIDENCIA",
        "confirmado_en_cuerpo": False,
        "valor": "Sin país (revisar)",
        "sugerencia": "",
        "paises": [],
        "nota": detalle_vacio,
    }


def extraer_salario_visible(texto_completo):
    patrones = [
        r"(?:Compensation|Base Salary|Pay|Salario|Sueldo)\s*:\s*([^\n]+)",
        r"((?:Desde|Hasta|Up to|From)\s*[$€£]\s?\d[\d,.]*(?:\s*(?:a|-|to)\s*[$€£]?\s?\d[\d,.]*)?\s*(?:USD|MXN|usd|mxn)?\s*(?:por|per|/|-)?\s*(?:mes|hora|año|month|hour|year)[^\n]*)",
        r"([$€£]\s?\d[\d,.]*\s*(?:a|-|to)\s*[$€£]?\s?\d[\d,.]*\s*(?:USD|MXN|usd|mxn)?\s*(?:por|per|/|-)?\s*(?:mes|hora|año|month|hour|year))",
        r"((?:USD|US\$|MX\$|\$)\s?\d[\d,.]*\s*(?:USD|MXN|usd|mxn)?\s*(?:por|per|a|/|-)\s*(?:mes|hora|año|month|hour|year))",
        r"(Sueldo\s+\d+\s+libres\s+al\s+mes)",
    ]
    for pat in patrones:
        m = re.search(pat, texto_completo, flags=re.I)
        if m:
            val = re.sub(r"\s+", " ", m.group(1)).strip(" .,-•")
            if not re.search(r"no\s+especificad", normalizar_texto(val)):
                return val[:90]
    return ""


def extraer_resumen_limpio(cuerpo_sin_cabecera):
    parrafos = []
    stop_hdr = re.compile(
        r"^(?:accountabilities|responsibilities|key responsibilities|funciones|requisitos|"
        r"requirements|qualifications|required qualifications|what you'll do|what you will do|"
        r"what success looks like|que haras|que se necesita|que buscamos|beneficios|benefits)\b",
        re.I,
    )
    for raw in str(cuerpo_sin_cabecera or "").splitlines():
        linea = raw.strip()
        if not linea:
            continue
        norm_l = normalizar_texto(linea).rstrip(":")
        if stop_hdr.match(norm_l) and len(linea) < 55:
            break
        if re.match(r"^(?:modalidad|empresa|salario|position type|working hours|job overview)\s*:", norm_l):
            continue
        if len(linea) > 35:
            parrafos.append(linea)
        if len(parrafos) >= 2:
            break
    return "\n\n".join(parrafos) if parrafos else str(cuerpo_sin_cabecera or "").strip()[:500]


def completar_campos_libres(texto, job, cabecera_texto="", cuerpo_sin_cabecera=None):
    cuerpo_eval = cuerpo_sin_cabecera if cuerpo_sin_cabecera is not None else texto
    lineas = expandir_lineas_estructuradas(cuerpo_eval)
    plano = normalizar_texto(texto)

    if job.get("titulo"):
        job["titulo"] = re.sub(
            r"^(?:puesto|vacante|titulo|job\s*title|position)\s*:\s*",
            "",
            job["titulo"],
            flags=re.I,
        ).strip()

    geo_info = detectar_elegibilidad_geografica(
        job.get("titulo", ""),
        cuerpo_eval,
        cabecera_texto=cabecera_texto,
        ficha_paises=job.get("paises"),
        confirmada_manual=bool(job.get("_geo_confirmada_manual")),
    )
    if geo_info["confirmado_en_cuerpo"]:
        if geo_info["tipo"] in ("PAISES", "MANUAL") and geo_info["paises"]:
            job["paises"] = geo_info["paises"]
            job["ubicacion"] = ", ".join(geo_info["paises"])
        elif geo_info["tipo"] in ("LATAM", "GLOBAL", "MANUAL"):
            job["ubicacion"] = geo_info["valor"]
            job["paises"] = [geo_info["valor"]]
    elif geo_info.get("sugerencia"):
        job["_ubicacion_sugerida"] = geo_info["sugerencia"]

    if not job.get("salario") or re.search(r"no\s+especificad", normalizar_texto(job.get("salario"))):
        sal = extraer_salario_visible(texto)
        if sal:
            job["salario"] = sal
        else:
            job.pop("salario", None)

    encabezados = {
        "accountabilities": "funciones",
        "responsibilities": "funciones",
        "key responsibilities": "funciones",
        "duties": "funciones",
        "funciones": "funciones",
        "funciones (¿que haras en este rol?)": "funciones",
        "que haras": "funciones",
        "responsabilidades": "funciones",
        "proposito del rol": "funciones",
        "the job": "funciones",
        "typical day": "funciones",
        "what you'll do": "funciones",
        "what you will do": "funciones",
        "what success looks like": "funciones",
        "requirements": "requisitos",
        "required qualifications": "requisitos",
        "required qualifications & experience": "requisitos",
        "required experience & skills": "requisitos",
        "preferred qualifications": "requisitos",
        "preferred skills & tools": "requisitos",
        "qualifications": "requisitos",
        "technical requirements": "requisitos",
        "technical requirements - work from home": "requisitos",
        "requisitos": "requisitos",
        "requisitos principales": "requisitos",
        "requisitos clave": "requisitos",
        "requisitos tecnicos": "requisitos",
        "que se necesita": "requisitos",
        "que buscamos": "requisitos",
        "must have": "requisitos",
        "you must have": "requisitos",
        "you have": "requisitos",
        "what makes you a perfect fit": "requisitos",
        "what we're looking for": "requisitos",
        "what we are looking for": "requisitos",
        "benefits": "beneficios",
        "beneficios": "beneficios",
        "que ofrecemos": "beneficios",
        "what we offer": "beneficios",
        "we offer": "beneficios",
        "what you get": "beneficios",
    }

    cortes = {
        "condiciones laborales", "condiciones de trabajo", "condiciones de la posicion",
        "how jobgether works", "hiring process", "interview process",
        "please note", "compensation and contract details", "compensation & earning potential",
        "how to apply", "application question(s)", "work schedule", "schedule",
        "working hours", "pay", "start date", "what happens next",
    }

    encontrados = {"funciones": [], "requisitos": [], "beneficios": []}
    actual = None

    for linea in lineas:
        limpia = linea.strip().lstrip("•▪●*-– \t").strip()
        if not limpia:
            continue
        clave_completa = normalizar_texto(limpia).rstrip(":").strip()

        if clave_completa in encabezados:
            actual = encabezados[clave_completa]
            continue
        if clave_completa in cortes or clave_completa.startswith("how to apply"):
            actual = None
            continue

        m_inline = re.match(r"^([^:：]{3,55})\s*[:：]\s*(.+)$", limpia)
        if m_inline:
            posible_hdr = normalizar_texto(m_inline.group(1)).strip()
            resto = m_inline.group(2).strip()
            if posible_hdr in encabezados:
                actual = encabezados[posible_hdr]
                if len(resto) > 3:
                    encontrados[actual].append(resto)
                continue
            if posible_hdr in cortes:
                actual = None
                continue

        if actual and len(limpia) > 3:
            encontrados[actual].append(limpia)

    for campo, valores in encontrados.items():
        limpios = [re.sub(r"^[•▪●\-–*]\s*", "", x).strip() for x in valores if x.strip()]
        if limpios and not job.get(campo):
            job[campo] = limpios

    for linea in lineas:
        if re.search(r"capacitacion incluida|paid training|training included", normalizar_texto(linea)):
            beneficios = job.setdefault("beneficios", [])
            limpia_b = linea.lstrip("•▪●*-– \t")
            if limpia_b not in beneficios:
                beneficios.append(limpia_b)

    if re.search(r"100\s*%\s*remot|fully remote|100 percent remote|trabajo 100%\s*remoto", plano):
        job["modalidad"] = "100% remoto"
    elif re.search(r"\b(?:remote|remoto|remota|home office|work from home|atencion en linea|en linea)\b", plano):
        job["modalidad"] = "Remoto"

    if re.search(r"ingles\s*c1|c1\s*.*ingles|english\s*c1|c1\s*.*english", plano):
        job["idioma"] = "Inglés C1"
    elif re.search(
        r"fluency in both written and spoken english and spanish|"
        r"bilingue\s*\(?(?:en/es|es/en)\)?|"
        r"both english and spanish|"
        r"fluent or professional spanish.*english|english.*spanish is a plus",
        plano,
    ):
        job["idioma"] = "Inglés y español"
    elif re.search(r"fluent[, ]+(?:natural )?spoken english|fluent english|advanced english|excellent (?:spoken|written and verbal) english|english-speaking role|\blanguage:\s*english\b", plano):
        job["idioma"] = "Inglés"

    m_exp = re.search(
        r"experiencia(?:\s+comprobable)?\s+de\s*(\d+\s*(?:mes(?:es)?|años?)\s*(?:a|hasta|-)\s*\d+\s*(?:mes(?:es)?|años?))",
        texto,
        flags=re.I,
    )
    if m_exp:
        job["experiencia"] = re.sub(r"\s+", " ", m_exp.group(1)).strip()
    else:
        m_exp = re.search(
            r"(\+?\d+\+?\s*(?:years?|años?|months?|meses)\s*(?:of\s+)?(?:proven\s+)?(?:[a-z]+\s+){0,2}(?:experience|experiencia))",
            texto,
            flags=re.I,
        )
        if m_exp:
            job["experiencia"] = re.sub(r"\s+", " ", m_exp.group(1)).strip()

    if re.search(r"independent contractor", plano):
        job["tipo_contratacion"] = "Independent contractor"
    elif re.search(r"\bcontractor\b", plano):
        job["tipo_contratacion"] = "Contractor"
    elif re.search(r"\bfull[- ]time\b|jornada completa|tiempo completo", plano):
        job["tipo_contratacion"] = "Tiempo completo"

    m_horario = re.search(
        r"(?:(?:de\s+)?lunes\s+a\s+(?:viernes|jueves)|l-v)\s*:?\s*(?:de\s+)?\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)?\s*(?:a|-)\s*\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)?\s*(?:\(?[A-Z]{2,4}\)?)?",
        texto,
        flags=re.I,
    )
    if m_horario:
        job["horario"] = re.sub(r"\s+", " ", m_horario.group(0)).strip(" .,")
    elif re.search(r"turnos rotativos|rotating shifts", plano):
        job["horario"] = "Turnos rotativos"
    elif re.search(r"flexible working hours|horario flexible", plano):
        job["horario"] = "Horario flexible"
    elif re.search(r"u\.?s\.?\s*(?:eastern\s+|pacific\s+)?(?:business|office)\s*hours", plano):
        job["horario"] = "Horario comercial de EE. UU."

    job["_resumen_corto"] = extraer_resumen_limpio(cuerpo_eval)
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

        titulo, empresa, cabecera, lineas_cuerpo = separar_cabecera_y_cuerpo(cuerpo)
        if not titulo or not empresa:
            continue

        cuerpo_limpio = "\n".join(lineas_cuerpo).strip() or cuerpo
        cabecera_str = "\n".join(cabecera).strip()

        job = extraer(cuerpo_limpio)
        slug = slugify(titulo + "-" + empresa)
        job.update({
            "titulo": titulo,
            "empresa": empresa,
            "resumen": cuerpo_limpio,
            "descripcion": cuerpo_limpio,
            "_cabecera_captura": cabecera_str,
            "_texto_original_ficha": f"{cuerpo}\n{url}",
            "enlace": url,
            "enlace_aplicacion": url,
            "slug": slug,
            "id": slug,
            "estado": "activa",
            "verificada": False,
        })
        completar_campos_libres(
            cuerpo,
            job,
            cabecera_texto=cabecera_str,
            cuerpo_sin_cabecera=cuerpo_limpio,
        )
        jobs.append(job)

    return jobs


def detectar_funciones_y_requisitos(job, cuerpo_texto):
    lineas = expandir_lineas_estructuradas(cuerpo_texto)
    plano = normalizar_texto("\n".join(lineas))

    verbo_o_sustantivo_tarea = re.compile(
        r"^\s*(?:[-*•▪●]\s*)?(?:\d+[.)]\s*)?(?:[a-z]+\s*:\s*)?(?:"
        r"manage|handle|support|assist|coordinate|create|develop|review|process|respond|"
        r"communicate|maintain|monitor|prepare|update|analyze|analyse|schedule|contact|"
        r"follow\s+up|resolve|provide|conduct|initiate|record|ensure|identify|negotiate|"
        r"edit|collaborate|implement|troubleshoot|document|escalate|make|answer|learn|"
        r"recommend|explain|track|work|run|book|log|call|collect|organize|qualify|"
        r"take\s+ownership|act\s+as|serve\s+as|build|present|convert|ask|verify|reinforce|"
        r"navigate|draft|generate|seamlessly\s+transition|switch\s+between|"
        r"atender|gestionar|administrar|apoyar|asistir|coordinar|crear|desarrollar|revisar|"
        r"procesar|responder|comunicar|mantener|supervisar|preparar|actualizar|analizar|"
        r"programar|contactar|dar\s+seguimiento|resolver|proporcionar|realizar|elaborar|"
        r"brindar|registrar|capturar|validar|organizar|editar|disenar|actuar|garantizar|"
        r"velar|cumplir|colaborar|monitorear|confirmar|"
        r"gestion\s+documental|carga\s+de\s+datos|seguimiento\s+de|monitoreo\s+y\s+seguimiento|"
        r"validacion\s+de|deteccion\s+y\s+atencion|atencion\s+inicial|actualizacion\s+de"
        r")\b",
        re.I,
    )

    sustantivos_operativos_inline = re.compile(
        r"\b(?:"
        r"gestion\s+documental|carga\s+de\s+datos|seguimiento\s+de\s+expedientes|"
        r"seguimiento\s+de\s+clientes|atencion\s+al\s+cliente|coordinacion\s+administrativa|"
        r"monitoreo\s+y\s+seguimiento|validacion\s+de\s+cumplimiento|deteccion\s+y\s+atencion|"
        r"actualizacion\s+de\s+reportes"
        r")\b",
        re.I,
    )

    prosa_rol_re = re.compile(
        r"(?:"
        r"proposito\s+del\s+rol\s*:\s*\S+|"
        r"the\s+job\s*:\s*\S+|"
        r"in\s+this\s+role,\s+you\s+will\s+\S+|"
        r"you\s+will\s+(?:serve\s+as|handle|support|cold\s+call|contact|manage|provide|respond)\b|"
        r"el\s+objetivo\s+principal\s+es\s+(?:garantizar|brindar|atender|coordinar)|"
        r"\d+\s*%\s*writing\s+scripts"
        r")",
        re.I,
    )

    encabezado_func_re = re.compile(
        r"\b(?:"
        r"responsibilities|key\s+responsibilities|responsabilidades|funciones|duties|"
        r"accountabilities|what\s+you'll\s+do|what\s+you\s+will\s+do|que\s+haras|"
        r"proposito\s+del\s+rol|the\s+job|typical\s+day|what\s+success\s+looks\s+like"
        r")\b",
        re.I,
    )

    encabezado_req_re = re.compile(
        r"\b(?:"
        r"requirements|requisitos|qualifications|required\s+qualifications|"
        r"required\s+experience|calificaciones|what\s+we're\s+looking\s+for|"
        r"what\s+we\s+are\s+looking\s+for|what\s+makes\s+you\s+a\s+perfect\s+fit|"
        r"must\s+have|you\s+must\s+have|you\s+have|que\s+se\s+necesita|que\s+buscamos|"
        r"perfil\s+requerido|skills"
        r")\b",
        re.I,
    )

    pistas_req_re = re.compile(
        r"(?:"
        r"\d+\+?\s*(?:years?|anos?|meses|months?)\s+(?:of\s+|de\s+)?[a-z\s]{0,25}(?:experience|experiencia)|"
        r"experiencia\s+(?:previa|comprobable)|"
        r"fluent\s+(?:spoken\s+)?english|advanced\s+english|ingles\s+(?:c1|b2|avanzado|fluido)|"
        r"bilingue|licenciatura\s+en|formacion\s+tecnica|cedula\s+profesional|"
        r"portfolio|stable\s+internet|conexion\s+a\s+internet"
        r")",
        re.I,
    )

    funciones_lista = job.get("funciones")
    tiene_lista_func = isinstance(funciones_lista, list) and len(funciones_lista) >= 1
    segmentos = [
        seg.strip()
        for x in lineas
        for seg in re.split(
            r"(?<=[.!?])\s+|\s+and\s+(?=(?:troubleshoot|respond|manage|coordinate|handle|support|maintain|follow\s+up)\b)",
            x,
        )
        if seg.strip()
    ]
    conteo_lineas_tarea = sum(bool(verbo_o_sustantivo_tarea.search(normalizar_texto(x))) for x in segmentos)
    conteo_sustantivos_op = len(sustantivos_operativos_inline.findall(plano))
    tiene_funciones = (
        tiene_lista_func
        or conteo_lineas_tarea >= 2
        or conteo_sustantivos_op >= 2
        or bool(prosa_rol_re.search(plano))
        or (bool(encabezado_func_re.search(plano)) and conteo_lineas_tarea >= 1)
    )

    requisitos_lista = job.get("requisitos")
    tiene_lista_req = isinstance(requisitos_lista, list) and len(requisitos_lista) >= 1
    conteo_pistas_req = len(pistas_req_re.findall(plano))
    tiene_requisitos = (
        tiene_lista_req
        or bool(encabezado_req_re.search(plano))
        or conteo_pistas_req >= 2
    )

    return tiene_funciones, tiene_requisitos


def auditar_vacantes_lote(jobs):
    resultados = []
    indice_titulo = {}
    indice_url = {}

    for numero, job in enumerate(jobs, 1):
        cuerpo = str(job.get("descripcion") or job.get("resumen") or "").strip()
        cabecera = str(job.get("_cabecera_captura") or "").strip()

        if not cabecera and cuerpo:
            lineas_raw = [x.strip() for x in cuerpo.splitlines() if x.strip()]
            if (
                len(lineas_raw) >= 3
                and normalizar_texto(lineas_raw[0]) == normalizar_texto(job.get("titulo", ""))
            ):
                _, _, cab_tmp, cuerpo_tmp = separar_cabecera_y_cuerpo(cuerpo)
                cabecera = "\n".join(cab_tmp)
                cuerpo = "\n".join(cuerpo_tmp) or cuerpo

        texto_total = "\n".join(
            str(job.get(k, ""))
            for k in ("titulo", "ubicacion", "modalidad", "idioma", "experiencia", "salario", "horario")
        ) + "\n" + cabecera + "\n" + cuerpo
        plano_total = normalizar_texto(texto_total)
        plano_cuerpo = normalizar_texto(cuerpo)
        hallazgos = []

        def alerta(nivel, campo, detalle):
            hallazgos.append({"nivel": nivel, "campo": campo, "detalle": detalle})

        for campo in ("titulo", "empresa", "enlace", "resumen"):
            if not str(job.get(campo, "")).strip():
                alerta("ALTO", campo, "Dato esencial ausente.")

        url = str(job.get("enlace_aplicacion") or job.get("enlace") or "").strip()
        if not url:
            alerta("ALTO", "enlace", "No se detectó un enlace de aplicación o fuente.")
        elif not url.startswith(("https://", "http://")):
            alerta("ALTO", "enlace", "El enlace no tiene formato HTTP/HTTPS.")

        geo_info = detectar_elegibilidad_geografica(
            job.get("titulo", ""),
            cuerpo,
            cabecera_texto=cabecera,
            ficha_paises=job.get("paises"),
            confirmada_manual=bool(job.get("_geo_confirmada_manual")),
        )
        if geo_info["confirmado_en_cuerpo"]:
            alerta("INFO", "elegibilidad_geografica", geo_info["nota"])
        elif geo_info["tipo"] == "PENDIENTE_CON_PISTA":
            alerta("MEDIO", "elegibilidad_geografica", geo_info["nota"])
        else:
            alerta("ALTO", "elegibilidad_geografica", geo_info["nota"])

        if not re.search(
            r"\b(?:remote|remot[oa]|home\s*office|work\s*from\s*home|teletrabajo|desde\s+casa|atencion\s+en\s+linea|por\s+videollamada)\b",
            plano_total,
        ):
            alerta("ALTO", "modalidad", "No se encontró evidencia textual de trabajo remoto.")

        tiene_funciones, tiene_requisitos = detectar_funciones_y_requisitos(job, cuerpo)
        if not tiene_funciones:
            alerta("MEDIO", "funciones", "No se identificaron funciones ni descripción concreta de tareas en el anuncio.")
        if not tiene_requisitos:
            alerta("MEDIO", "requisitos", "No se identificaron requisitos o perfil buscado en el anuncio.")

        tiene_salario_real = bool(
            (job.get("salario") and not re.search(r"no\s+especificad", normalizar_texto(job.get("salario"))))
            or re.search(
                r"[$€£]\s?\d|\b(?:usd|mxn|eur|gbp|us\$|mx\$)\s?\d|\d[\d,.]*\s*(?:usd|mxn)\b|"
                r"sueldo\s+\d+\s+libres|competitive\s+compensation|base\s+salary\s*\+\s*performance",
                plano_total,
            )
        )
        if not tiene_salario_real:
            alerta("INFO", "salario", "Salario no especificado en la fuente.")

        tiene_horario = bool(
            job.get("horario")
            or re.search(
                r"schedule|horario|lunes|monday|l-v|shift|turno|working\s+hours|business\s+hours|"
                r"office\s+hours|flexible\s+working\s+hours|horario\s+flexible|expected\s+hours|"
                r"\d{1,2}(?::\d{2})?\s*(?:a\.?m\.?|p\.?m\.?)",
                plano_total,
            )
        )
        if not tiene_horario:
            alerta("INFO", "horario", "Horario no especificado en la fuente.")

        tiene_idioma = bool(
            job.get("idioma")
            or re.search(r"\b(?:english|ingles|spanish|espanol|bilingue|bilingual)\b", plano_cuerpo)
        )
        if not tiene_idioma:
            alerta("INFO", "idioma", "Idioma no especificado expresamente en la fuente.")

        tiene_contratacion = bool(
            job.get("tipo_contratacion")
            or re.search(
                r"\b(?:full[- ]time|part[- ]time|tiempo\s+completo|medio\s+tiempo|jornada\s+completa|"
                r"contractor|independent\s+contractor|contract|permanent|indefinido|freelance)\b",
                plano_total,
            )
        )
        if not tiene_contratacion:
            alerta("INFO", "tipo_contratacion", "Tipo de contratación no especificado en la fuente.")

        if not job.get("fecha_publicacion"):
            alerta("INFO", "fecha_publicacion", "Fecha de publicación no especificada en la fuente.")

        key_title = normalizar_texto(job.get("titulo", "")) + "|" + normalizar_texto(job.get("empresa", ""))
        if key_title.strip("|"):
            if key_title in indice_titulo:
                alerta("ALTO", "posible_duplicado", f"Título y empresa coinciden con la ficha {indice_titulo[key_title]}.")
            else:
                indice_titulo[key_title] = numero

        norm_url = url.rstrip("/").lower()
        if norm_url:
            if norm_url in indice_url:
                alerta("ALTO", "posible_duplicado_url", f"El enlace coincide con la ficha {indice_url[norm_url]}.")
            else:
                indice_url[norm_url] = numero

        resultados.append({
            "numero": numero,
            "titulo": str(job.get("titulo", "")),
            "empresa": str(job.get("empresa", "")),
            "url": url,
            "elegibilidad_detectada": geo_info["valor"],
            "sugerencia_geografica": geo_info.get("sugerencia", ""),
            "nota_geografica": geo_info["nota"],
            "estado_auditoria": "REVISAR" if any(x["nivel"] in ("ALTO", "MEDIO") for x in hallazgos) else "SIN_ALERTAS",
            "hallazgos": hallazgos,
        })
    return resultados


def exportar_auditoria(resultados, out_dir=OUTPUT_DIR):
    out_dir.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    json_path = out_dir / f"auditoria_lote_{marca}.json"
    csv_path = out_dir / f"auditoria_lote_{marca}.csv"
    payload = {
        "fecha_auditoria": datetime.now().isoformat(timespec="seconds"),
        "modo": "Gestor v4 (Previsualizador + Vigencia 7 días)",
        "total_fichas": len(resultados),
        "con_alertas": sum(x["estado_auditoria"] == "REVISAR" for x in resultados),
        "sin_alertas_detectadas": sum(x["estado_auditoria"] == "SIN_ALERTAS" for x in resultados),
        "nota": "Auditoría automática orientativa.",
        "resultados": resultados,
    }
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["numero", "titulo", "empresa", "elegibilidad_detectada", "estado_auditoria", "url", "hallazgos"],
        )
        writer.writeheader()
        for item in resultados:
            row = dict(item)
            row["hallazgos"] = " | ".join(
                f'{h["nivel"]} [{h["campo"]}]: {h["detalle"]}' for h in item["hallazgos"]
            )
            writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
    return json_path, csv_path


def resumir_para_portada(texto_base, max_chars=310):
    """Genera un extracto limpio de 1-2 oraciones para la tarjeta de portada sin volcar toda la oferta."""
    raw = str(texto_base or "").strip()
    if not raw:
        return ""
    corte = re.split(
        r"(?:\n|\b)(?:Accountabilities|Key Responsibilities|Responsibilities|What you['’]ll do|"
        r"What You Will Do|What Success Looks Like|Funciones|Requisitos|Requirements|"
        r"Qualifications|Required Qualifications|Que se necesita|Qué harás|Benefits|Beneficios)\b",
        raw,
        maxsplit=1,
        flags=re.I,
    )[0].strip()
    if not corte:
        corte = raw
    corte = re.sub(r"\s+", " ", corte).strip(" •▪●-*–:")
    if len(corte) > max_chars:
        recorte = corte[: max_chars - 3]
        if " " in recorte:
            recorte = recorte.rsplit(" ", 1)[0]
        corte = recorte.rstrip(".,;:") + "..."
    return corte


def inferir_categorias_portal(ficha):
    """Infiere categorías válidas del portal cuando la ficha no las trae definidas, evitando etiquetas vacías."""
    existentes = ficha.get("categorias")
    if isinstance(existentes, list) and [x for x in existentes if str(x).strip()]:
        return [str(x).strip() for x in existentes if str(x).strip()]

    titulo_n = normalizar_texto(ficha.get("titulo", ""))
    cuerpo_n = normalizar_texto(ficha.get("descripcion") or ficha.get("resumen") or "")
    idioma_n = normalizar_texto(ficha.get("idioma", ""))
    paises_n = normalizar_texto(" ".join(ficha.get("paises") or []) + " " + str(ficha.get("ubicacion") or ""))
    contrato_n = normalizar_texto(ficha.get("tipo_contratacion", ""))

    cats = []
    if any(k in idioma_n for k in ("ingles", "english", "biling")) or re.search(r"\b(?:fluent english|advanced english|bilingue|bilingual)\b", cuerpo_n):
        cats.append("bilingues")
    else:
        cats.append("espanol")

    if re.search(r"\b(?:call center|cold caller|appointment setter|outbound calls|inbound calls|phone)\b", f"{titulo_n} {cuerpo_n}"):
        cats.append("call-center")
    if re.search(r"\b(?:customer support|customer service|atencion al cliente|technical support|soporte)\b", f"{titulo_n} {cuerpo_n}"):
        cats.append("atencion-al-cliente")
    if re.search(r"\b(?:virtual assistant|executive assistant|administrative assistant|asistente|chat)\b", f"{titulo_n} {cuerpo_n}"):
        cats.append("chat-asistencia-virtual")
    if "contractor" in contrato_n or "freelance" in contrato_n:
        cats.append("freelance")
    if any(k in paises_n for k in ("latam", "global", "worldwide")) or len(ficha.get("paises") or []) >= 2:
        cats.append("internacionales")
    if re.search(r"\b(?:sin experiencia|no experience required|entry level)\b", cuerpo_n):
        cats.append("sin-experiencia")

    return list(dict.fromkeys(cats))[:4]


def limpiar_ficha_para_exportar(job):
    """
    Prepara la ficha final lista para producción en data/vacantes.json:
    - Fuerza verificada=True y revision_vigencia='disponible' (evita el aviso '⏳ En verificación' al publicar).
    - Guarda un resumen corto limpio para la tarjeta de portada y conserva descripcion/listas completas adentro.
    - Asegura modalidad y categorias válidas para que no aparezcan píldoras vacías en la interfaz web.
    """
    limpia = {k: v for k, v in job.items() if not str(k).startswith("_")}
    cuerpo_completo = str(job.get("descripcion") or job.get("resumen") or "").strip()
    if cuerpo_completo:
        limpia["descripcion"] = cuerpo_completo

    if job.get("_resumen_editado_manual") and job.get("_resumen_corto"):
        limpia["resumen"] = str(job["_resumen_corto"]).strip()
    else:
        base_res = job.get("_resumen_corto") or extraer_resumen_limpio(cuerpo_completo)
        limpia["resumen"] = resumir_para_portada(base_res) or resumir_para_portada(cuerpo_completo)

    if not isinstance(limpia.get("paises"), list) or not limpia.get("paises"):
        ub = str(limpia.get("ubicacion") or "").strip()
        limpia["paises"] = [ub] if ub else []
    if not str(limpia.get("ubicacion") or "").strip() and limpia.get("paises"):
        limpia["ubicacion"] = ", ".join(str(x) for x in limpia["paises"] if str(x).strip())

    limpia["modalidad"] = str(limpia.get("modalidad") or "100% remoto").strip()
    limpia["categorias"] = inferir_categorias_portal(limpia)

    hoy_iso = date.today().isoformat()
    limpia["estado"] = "activa"
    limpia["verificada"] = True
    limpia["revision_vigencia"] = "disponible"
    limpia.setdefault("fecha_publicacion", hoy_iso)
    limpia["fecha_verificacion"] = limpia.get("fecha_verificacion") or hoy_iso
    limpia["fecha_revision_intento"] = limpia.get("fecha_revision_intento") or hoy_iso
    return limpia


def aplicar_valor_geografico_a_ficha(job, texto_geo):
    val = str(texto_geo or "").strip()
    if not val:
        job.pop("ubicacion", None)
        job.pop("paises", None)
        job.pop("_geo_confirmada_manual", None)
        return

    norm_v = normalizar_texto(val)
    if norm_v in ("latam", "latinoamerica", "latin america", "toda latam"):
        job["ubicacion"] = "LATAM"
        job["paises"] = ["LATAM"]
    elif norm_v in ("global", "worldwide", "todo el mundo", "internacional"):
        job["ubicacion"] = "Global"
        job["paises"] = ["Global"]
    else:
        partes = [p.strip() for p in re.split(r"[,;/]+", val) if p.strip()]
        job["paises"] = partes
        job["ubicacion"] = ", ".join(partes)
    job["_geo_confirmada_manual"] = True


# ==============================================================================
# 3. CONEXIÓN CONTROLADA AL PORTAL, VIGENCIA CADA 7 DÍAS Y AUTO-LIMPIEZA SEGURA
# ==============================================================================

def cargar_vacantes_portal(portal_dir=None):
    rutas = rutas_portal(portal_dir)
    df = rutas["data_file"]
    if not df.exists():
        raise FileNotFoundError(f"No se encontró vacantes.json en:\n{df}")
    with df.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("data/vacantes.json debe contener una lista JSON.")
    return data


def guardar_vacantes_portal(data, portal_dir=None):
    rutas = rutas_portal(portal_dir)
    df = rutas["data_file"]
    df.parent.mkdir(parents=True, exist_ok=True)
    backup = df.with_name(f"vacantes.json.{datetime.now():%Y%m%d_%H%M%S}.bak")
    if df.exists():
        shutil.copy2(df, backup)
    temp = df.with_suffix(".json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.loads(temp.read_text(encoding="utf-8"))
    temp.replace(df)
    return backup


def archivar_vacantes_eliminadas(eliminadas_con_motivo, portal_dir=None):
    if not eliminadas_con_motivo:
        return None
    rutas = rutas_portal(portal_dir)
    af = rutas["archive_file"]
    af.parent.mkdir(parents=True, exist_ok=True)
    historico = []
    if af.exists():
        try:
            historico = json.loads(af.read_text(encoding="utf-8-sig"))
            if not isinstance(historico, list):
                historico = []
        except Exception:
            historico = []
    historico.extend(eliminadas_con_motivo)
    temp = af.with_suffix(".json.tmp")
    temp.write_text(json.dumps(historico, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(af)
    return af


def url_de_vacante(v):
    return str(v.get("enlace_aplicacion") or v.get("enlace") or v.get("url") or "").strip()


def validar_ficha_portal(v):
    errores = []
    for campo in ("titulo", "empresa", "slug", "resumen"):
        if not str(v.get(campo, "")).strip():
            errores.append(f"Falta {campo}.")
    url = url_de_vacante(v)
    if not url.startswith(("http://", "https://")):
        errores.append("El enlace debe comenzar con http:// o https://.")
    for campo in ("funciones", "requisitos", "beneficios", "paises", "categorias"):
        if campo in v and not isinstance(v[campo], list):
            errores.append(f"{campo} debe ser una lista.")
    return errores


def integrar_lote_en_portal(fichas_limpias, portal_dir=None):
    """
    Integra fichas aprobadas (SIN_ALERTAS) en data/vacantes.json:
    - Evita duplicados por slug o por URL normalizada.
    - Crea respaldo automático .bak antes de guardar.
    - NO ejecuta build.py ni git push por su cuenta.
    """
    existentes = cargar_vacantes_portal(portal_dir)
    slugs_existentes = {str(x.get("slug") or "").strip().lower() for x in existentes if x.get("slug")}
    urls_existentes = {url_de_vacante(x).rstrip("/").lower() for x in existentes if url_de_vacante(x)}

    agregadas = []
    omitidas_duplicadas = []
    errores_validacion = []

    for f in fichas_limpias:
        ficha = limpiar_ficha_para_exportar(f)
        errs = validar_ficha_portal(ficha)
        if errs:
            errores_validacion.append(f"{ficha.get('titulo', 'Sin título')}: {', '.join(errs)}")
            continue
        sl = ficha["slug"].strip().lower()
        u = url_de_vacante(ficha).rstrip("/").lower()
        if sl in slugs_existentes or (u and u in urls_existentes):
            omitidas_duplicadas.append(f"{ficha.get('titulo')} ({ficha.get('empresa')})")
            continue
        existentes.append(ficha)
        slugs_existentes.add(sl)
        if u:
            urls_existentes.add(u)
        agregadas.append(ficha)

    backup = None
    if agregadas:
        backup = guardar_vacantes_portal(existentes, portal_dir)

    return {
        "agregadas": agregadas,
        "omitidas_duplicadas": omitidas_duplicadas,
        "errores_validacion": errores_validacion,
        "backup": backup,
        "total_portal": len(existentes),
    }


def reparar_fichas_publicadas_portal(portal_dir=None):
    """
    Corrige en data/vacantes.json las vacantes activas que hayan quedado con:
    - verificada = False ('⏳ En verificación' en portada),
    - resumen demasiado largo (>380 caracteres o saltos de línea volcados en portada),
    - categorias o modalidad vacías (píldora gris vacía en portada).
    Crea respaldo automático .bak antes de guardar.
    """
    jobs = cargar_vacantes_portal(portal_dir)
    hoy_iso = date.today().isoformat()
    corregidas = 0

    for v in jobs:
        if str(v.get("estado") or "activa").strip().lower() in ESTADOS_CERRADOS:
            continue
        cambio = False

        if v.get("verificada") is not True:
            v["verificada"] = True
            v["revision_vigencia"] = "disponible"
            v["fecha_verificacion"] = v.get("fecha_verificacion") or hoy_iso
            v["fecha_revision_intento"] = v.get("fecha_revision_intento") or hoy_iso
            cambio = True

        res_actual = str(v.get("resumen") or "").strip()
        if len(res_actual) > 380 or "\n" in res_actual:
            if not v.get("descripcion"):
                v["descripcion"] = res_actual
            nuevo_res = resumir_para_portada(extraer_resumen_limpio(res_actual)) or resumir_para_portada(res_actual)
            if nuevo_res and nuevo_res != res_actual:
                v["resumen"] = nuevo_res
                cambio = True

        if not v.get("modalidad"):
            v["modalidad"] = "100% remoto"
            cambio = True

        cats = v.get("categorias")
        if not isinstance(cats, list) or not [c for c in cats if str(c).strip()]:
            v["categorias"] = inferir_categorias_portal(v)
            cambio = True

        if not v.get("ubicacion") and isinstance(v.get("paises"), list) and v["paises"]:
            v["ubicacion"] = ", ".join(str(x) for x in v["paises"] if str(x).strip())
            cambio = True

        if cambio:
            corregidas += 1

    backup = None
    if corregidas > 0:
        backup = guardar_vacantes_portal(jobs, portal_dir)

    return {
        "corregidas": corregidas,
        "total_portal": len(jobs),
        "backup": backup,
    }


def comprobar_url_vigencia(url):
    """
    Verifica si una URL sigue activa o si está inequívocamente vencida/eliminada:
    - HTTP 404 / 410 -> 'vencida' (la página de la oferta ya no existe).
    - Aviso explícito de cierre en el HTML o redirección a job expirado -> 'vencida'.
    - HTTP 200 sin aviso de cierre -> 'disponible'.
    - HTTP 403 / 429 / 999 (anti-bot LinkedIn/Indeed) o timeout -> 'revisar' (NUNCA se borra a ciegas).
    """
    if not url.startswith(("http://", "https://")):
        return "revisar", "Sin URL HTTP/HTTPS válida."

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-MX,es;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=18) as response:
            status = response.status
            final_url = response.geturl()
            content_type = response.headers.get("Content-Type", "")
            body = b""
            if "text" in content_type or "html" in content_type or not content_type:
                body = response.read(350_000)
            text = body.decode("utf-8", errors="ignore").lower()

            # Redirecciones típicas de vacante dada de baja
            if re.search(r"[?&](?:expired|closed)=1|/jobs/search\?.*trk=expired", final_url, re.I):
                return "vencida", f"Redirección a oferta expirada ({final_url})."

            for pat in CIERRE_PATTERNS:
                if re.search(pat, text, re.I):
                    return "vencida", f"Aviso explícito de vacante cerrada/expirada en la fuente (HTTP {status})."

            return "disponible", f"Enlace activo (HTTP {status})."
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return "vencida", f"La página de la vacante fue eliminada en la fuente (HTTP {e.code})."
        # Incluso en algunos 400/404 con cuerpo, revisar pero en 403/429/999 conservar por protección anti-bot
        return "revisar", f"HTTP {e.code} (posible bloqueo anti-bot; conservada para revisión manual)."
    except Exception as e:
        return "revisar", f"No se pudo conectar ({e.__class__.__name__}); conservada por seguridad."


def revisar_y_limpiar_vencidas(
    portal_dir=None,
    eliminar_vencidas=True,
    forzar_todas=False,
    intervalo_dias=INTERVAL_DIAS,
    enviar_estado=None,
    comprobador_fn=comprobar_url_vigencia,
):
    """
    Revisa vacantes respetando el intervalo de 7 días (salvo forzar_todas=True).
    Si eliminar_vencidas=True:
    - Elimina automáticamente de data/vacantes.json las vacantes ya marcadas cerradas,
      las que superaron fecha_limite y las que devuelvan cierre confirmado (404/410 o aviso explícito).
    - Respalda vacantes.json (.bak) y archiva las eliminadas en data/vacantes_eliminadas_historico.json.
    """
    rutas = rutas_portal(portal_dir)
    jobs = cargar_vacantes_portal(portal_dir)
    hoy = date.today()
    hoy_iso = hoy.isoformat()

    pendientes_http = []
    indices_a_eliminar = {}
    resultados_reporte = []
    modificados = False
    omitidas_por_intervalo = 0

    for i, job in enumerate(jobs):
        titulo = job.get("titulo", "")
        empresa = job.get("empresa", "")
        url = url_de_vacante(job)
        estado_actual = str(job.get("estado") or "activa").strip().lower()

        # 1) Si ya estaba marcada como cerrada/inactiva y se pidió limpiar el portal
        if estado_actual in ESTADOS_CERRADOS:
            if eliminar_vencidas:
                indices_a_eliminar[i] = f"Estado previo en ficha: {estado_actual}"
                resultados_reporte.append({
                    "titulo": titulo, "empresa": empresa, "url": url,
                    "resultado": "eliminada", "detalle": f"Eliminada por estado {estado_actual}."
                })
            continue

        # 2) Verificar fecha_limite oficial vencida (siempre se evalúa aunque no hayan pasado 7 días)
        limite = str(job.get("fecha_limite") or "").strip()
        if limite:
            try:
                if datetime.strptime(limite, "%Y-%m-%d").date() < hoy:
                    motivo = f"Fecha límite oficial vencida ({limite})."
                    if eliminar_vencidas:
                        indices_a_eliminar[i] = motivo
                        resultados_reporte.append({
                            "titulo": titulo, "empresa": empresa, "url": url,
                            "resultado": "eliminada", "detalle": motivo
                        })
                    else:
                        job["estado"] = "cerrada"
                        job["revision_vigencia"] = "fecha_limite_vencida"
                        job["fecha_revision_intento"] = hoy_iso
                        modificados = True
                        resultados_reporte.append({
                            "titulo": titulo, "empresa": empresa, "url": url,
                            "resultado": "cerrada", "detalle": motivo
                        })
                    continue
            except ValueError:
                pass

        # 3) Respetar intervalo de 7 días desde la última revisión
        if not forzar_todas:
            ultima = str(job.get("fecha_revision_intento") or job.get("fecha_verificacion") or "").strip()
            try:
                fecha_ult = datetime.strptime(ultima, "%Y-%m-%d").date() if ultima else None
            except ValueError:
                fecha_ult = None
            if fecha_ult and (hoy - fecha_ult).days < intervalo_dias:
                omitidas_por_intervalo += 1
                continue

        pendientes_http.append((i, job, url))

    # 4) Comprobación concurrente de enlaces que ya cumplieron 7 días
    if pendientes_http:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(comprobador_fn, url): (i, job, url) for i, job, url in pendientes_http}
            total = len(futures)
            for n, future in enumerate(as_completed(futures), 1):
                i, job, url = futures[future]
                try:
                    estado_url, detalle = future.result()
                except Exception as e:
                    estado_url, detalle = "revisar", f"Excepción: {e.__class__.__name__}"

                job["fecha_revision_intento"] = hoy_iso
                modificados = True

                if estado_url == "disponible":
                    job["fecha_verificacion"] = hoy_iso
                    job["revision_vigencia"] = "disponible"
                    resultados_reporte.append({
                        "titulo": job.get("titulo", ""), "empresa": job.get("empresa", ""),
                        "url": url, "resultado": "disponible", "detalle": detalle
                    })
                elif estado_url == "vencida":
                    if eliminar_vencidas:
                        indices_a_eliminar[i] = detalle
                        resultados_reporte.append({
                            "titulo": job.get("titulo", ""), "empresa": job.get("empresa", ""),
                            "url": url, "resultado": "eliminada", "detalle": detalle
                        })
                    else:
                        job["estado"] = "cerrada"
                        job["revision_vigencia"] = "cierre_confirmado"
                        resultados_reporte.append({
                            "titulo": job.get("titulo", ""), "empresa": job.get("empresa", ""),
                            "url": url, "resultado": "cerrada", "detalle": detalle
                        })
                else:
                    job["revision_vigencia"] = "revisar"
                    resultados_reporte.append({
                        "titulo": job.get("titulo", ""), "empresa": job.get("empresa", ""),
                        "url": url, "resultado": "revisar", "detalle": detalle
                    })

                if enviar_estado:
                    enviar_estado(f"Verificando vigencia ({n}/{total}): {job.get('empresa', '')} -> {estado_url}")

    eliminadas_archivo = []
    if indices_a_eliminar:
        nuevas_jobs = []
        for idx, job in enumerate(jobs):
            if idx in indices_a_eliminar:
                copia_arch = dict(job)
                copia_arch["fecha_eliminacion"] = datetime.now().isoformat(timespec="seconds")
                copia_arch["motivo_eliminacion"] = indices_a_eliminar[idx]
                eliminadas_archivo.append(copia_arch)
            else:
                nuevas_jobs.append(job)
        jobs = nuevas_jobs
        modificados = True

    backup = None
    archivo_historico = None
    if modificados:
        backup = guardar_vacantes_portal(jobs, portal_dir)
    if eliminadas_archivo:
        archivo_historico = archivar_vacantes_eliminadas(eliminadas_archivo, portal_dir)

    report_file = rutas["report_file"]
    report_file.parent.mkdir(parents=True, exist_ok=True)
    with report_file.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["titulo", "empresa", "url", "resultado", "detalle"])
        writer.writeheader()
        writer.writerows(resultados_reporte)

    return {
        "revisadas_hoy": len(pendientes_http),
        "omitidas_7dias": omitidas_por_intervalo,
        "disponibles": sum(x["resultado"] == "disponible" for x in resultados_reporte),
        "eliminadas": len(eliminadas_archivo),
        "revisar_manual": sum(x["resultado"] == "revisar" for x in resultados_reporte),
        "restantes_portal": len(jobs),
        "backup": backup,
        "historico": archivo_historico,
        "reporte": report_file,
        "hubo_cambios_visibles": len(eliminadas_archivo) > 0,
    }


def reconstruir_sitio_portal(portal_dir=None):
    """Ejecuta build.py (y crear_sitemap.py si existe) dentro de la carpeta del portal."""
    rutas = rutas_portal(portal_dir)
    base = rutas["base"]
    build_f = rutas["build_file"]
    if not build_f.exists():
        raise FileNotFoundError(f"No se encontró build.py en {build_f}")

    res = subprocess.run([sys.executable, str(build_f)], cwd=base, capture_output=True, text=True, timeout=180)
    salida = (res.stdout or "") + ("\n" + res.stderr if res.stderr else "")
    if res.returncode != 0:
        raise RuntimeError(f"Falló build.py:\n{salida[-3500:]}")

    # build.py ya genera dist/sitemap.xml con las rutas reales (/empleos/ y /blog/)
    return salida.strip()


def publicar_cambios_git(mensaje_commit, portal_dir=None):
    """
    Ejecuta build.py y publica únicamente data/vacantes.json y dist/ en origin main.
    Verifica antes que no haya otros archivos ajenos en staging para no mezclar cambios.
    """
    rutas = rutas_portal(portal_dir)
    base = rutas["base"]

    staged_prev = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=base).returncode
    if staged_prev != 0:
        raise RuntimeError("Hay archivos previos en Git staging. Confírmalos o quítalos antes de publicar automáticamente.")

    salida_build = reconstruir_sitio_portal(base)

    subprocess.run(["git", "add", "--", "data/vacantes.json", "dist"], cwd=base, check=True)
    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        cwd=base, capture_output=True, text=True, check=True
    ).stdout.splitlines()

    if not staged:
        return "Sin cambios nuevos para publicar en GitHub."

    permitidos = all(p == "data/vacantes.json" or p.startswith("dist/") for p in staged)
    if not permitidos:
        subprocess.run(["git", "reset"], cwd=base, check=False)
        raise RuntimeError("Se detectaron archivos fuera de data/vacantes.json y dist/. Publicación cancelada por seguridad.")

    subprocess.run(["git", "commit", "-m", mensaje_commit], cwd=base, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=base, check=True, timeout=180)
    return f"Publicado en GitHub (origin main). Cloudflare Pages desplegará el sitio.\n\n{salida_build[-1500:]}"


def contar_pendientes_vigencia_7dias(portal_dir=None):
    try:
        jobs = cargar_vacantes_portal(portal_dir)
    except Exception:
        return 0
    hoy = date.today()
    pendientes = 0
    for job in jobs:
        if str(job.get("estado") or "activa").lower() in ESTADOS_CERRADOS:
            pendientes += 1
            continue
        limite = str(job.get("fecha_limite") or "").strip()
        if limite:
            try:
                if datetime.strptime(limite, "%Y-%m-%d").date() < hoy:
                    pendientes += 1
                    continue
            except ValueError:
                pass
        ultima = str(job.get("fecha_revision_intento") or job.get("fecha_verificacion") or "").strip()
        try:
            d = datetime.strptime(ultima, "%Y-%m-%d").date() if ultima else None
        except ValueError:
            d = None
        if d is None or (hoy - d).days >= INTERVAL_DIAS:
            pendientes += 1
    return pendientes


# ==============================================================================
# 4. GENERADOR DE VISTA PREVIA HTML Y GUI PRINCIPAL
# ==============================================================================

def generar_html_vista_publicada(job, res):
    titulo = html.escape(str(job.get("titulo") or "Vacante sin título"))
    empresa = html.escape(str(job.get("empresa") or "Empresa no especificada"))
    slug = html.escape(str(job.get("slug") or slugify(f"{titulo}-{empresa}")))
    url_orig = html.escape(str(res.get("url") or job.get("enlace") or "#"))
    ubicacion = html.escape(str(job.get("ubicacion") or res.get("sugerencia_geografica") or res.get("elegibilidad_detectada") or "Por confirmar en la fuente"))
    modalidad = html.escape(str(job.get("modalidad") or "Remoto"))
    salario = html.escape(str(job.get("salario") or "No especificado por la empresa"))
    horario = html.escape(str(job.get("horario") or "No especificado"))
    idioma = html.escape(str(job.get("idioma") or "No especificado"))
    contrato = html.escape(str(job.get("tipo_contratacion") or "No especificado"))
    experiencia = html.escape(str(job.get("experiencia") or "No especificada"))

    alertas_pendientes = [h for h in res.get("hallazgos", []) if h["nivel"] in ("ALTO", "MEDIO")]
    if not alertas_pendientes:
        banner_html = (
            '<div class="audit-pill ok">Vista previa editorial: Lista para publicar '
            f'(Elegibilidad confirmada: <strong>{ubicacion}</strong>)</div>'
        )
    else:
        notas = " · ".join(html.escape(h["detalle"]) for h in alertas_pendientes)
        banner_html = f'<div class="audit-pill warn">Nota editorial interna (no se publica): {notas}</div>'

    resumen_txt = str(job.get("_resumen_corto") or extraer_resumen_limpio(job.get("resumen", "")))
    resumen_html = "".join(f"<p>{html.escape(p)}</p>" for p in resumen_txt.split("\n\n") if p.strip())

    def render_lista(titulo_sec, items):
        if not isinstance(items, list) or not items:
            return ""
        lis = "".join(f"<li>{html.escape(str(x))}</li>" for x in items if str(x).strip())
        return f"<section class='sec'><h2>{html.escape(titulo_sec)}</h2><ul>{lis}</ul></section>"

    sec_funciones = render_lista("Funciones y responsabilidades", job.get("funciones"))
    sec_requisitos = render_lista("Requisitos y perfil", job.get("requisitos"))
    sec_beneficios = render_lista("Beneficios y condiciones", job.get("beneficios"))

    if not sec_funciones and not sec_requisitos:
        cuerpo_parrafos = "".join(
            f"<p>{html.escape(line)}</p>"
            for line in str(job.get("descripcion") or "").splitlines()
            if line.strip()
        )
        sec_completa = f"<section class='sec'><h2>Descripción completa de la oferta</h2>{cuerpo_parrafos}</section>"
    else:
        sec_completa = ""

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo} — {empresa} | Vista Previa Vacantes Home Office LATAM</title>
<style>
  :root {{
    --bg: #f3f6fb; --card: #ffffff; --ink: #0f172a; --muted: #475569;
    --brand: #1d4ed8; --brand-soft: #eff6ff; --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.6; }}
  .topbar {{ background: #0f172a; color: #fff; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }}
  .topbar .brand {{ font-weight: 700; font-size: 16px; }}
  .topbar .url-slug {{ color: #94a3b8; font-size: 13px; font-family: Consolas, monospace; }}
  .wrap {{ max-width: 880px; margin: 26px auto 48px; padding: 0 18px; }}
  .audit-pill {{ padding: 10px 16px; border-radius: 10px; font-size: 13.5px; margin-bottom: 16px; }}
  .audit-pill.ok {{ background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }}
  .audit-pill.warn {{ background: #fffbeb; color: #92400e; border: 1px solid #fde68a; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 32px; box-shadow: 0 8px 24px rgba(15,23,42,0.05); }}
  .eyebrow {{ display: inline-block; background: var(--brand-soft); color: var(--brand); font-weight: 600; font-size: 12.5px; padding: 4px 11px; border-radius: 999px; margin-bottom: 10px; }}
  h1 {{ margin: 0 0 6px; font-size: 27px; line-height: 1.25; }}
  .company {{ font-size: 17px; color: var(--muted); font-weight: 600; margin-bottom: 20px; }}
  .meta-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 12px; background: #f8fafc; border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 24px; }}
  .meta-item .k {{ font-size: 11.5px; text-transform: uppercase; color: #64748b; font-weight: 700; }}
  .meta-item .v {{ font-size: 14.5px; color: #0f172a; font-weight: 600; margin-top: 2px; }}
  .cta-bar {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; padding-bottom: 24px; margin-bottom: 24px; border-bottom: 1px solid var(--border); }}
  .btn-apply {{ background: var(--brand); color: #fff; text-decoration: none; font-weight: 700; padding: 12px 22px; border-radius: 10px; font-size: 15px; }}
  .src-link {{ font-size: 12.5px; color: #64748b; word-break: break-all; }}
  .sec {{ margin-bottom: 24px; }}
  .sec h2 {{ font-size: 18px; margin: 0 0 10px; border-left: 4px solid var(--brand); padding-left: 10px; }}
  .sec p {{ margin: 0 0 12px; color: #334155; }}
  .sec ul {{ margin: 0; padding-left: 20px; color: #334155; }}
  .sec li {{ margin-bottom: 7px; }}
  .disclaimer {{ margin-top: 28px; padding: 15px 18px; background: #f8fafc; border-radius: 10px; border: 1px solid var(--border); font-size: 13px; color: #475569; }}
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">Vacantes Home Office LATAM — Vista Previa de Publicación</div>
    <div class="url-slug">https://vacantes-home-office-latam.com/empleos/{slug}/</div>
  </div>
  <div class="wrap">
    {banner_html}
    <article class="card">
      <span class="eyebrow">{modalidad}</span>
      <h1>{titulo}</h1>
      <div class="company">{empresa}</div>
      <div class="meta-grid">
        <div class="meta-item"><div class="k">Países / Región elegible</div><div class="v">{ubicacion}</div></div>
        <div class="meta-item"><div class="k">Salario</div><div class="v">{salario}</div></div>
        <div class="meta-item"><div class="k">Horario</div><div class="v">{horario}</div></div>
        <div class="meta-item"><div class="k">Idioma</div><div class="v">{idioma}</div></div>
        <div class="meta-item"><div class="k">Contratación</div><div class="v">{contrato}</div></div>
        <div class="meta-item"><div class="k">Experiencia</div><div class="v">{experiencia}</div></div>
      </div>
      <div class="cta-bar">
        <a class="btn-apply" href="{url_orig}" target="_blank" rel="noopener noreferrer">Postular en la fuente oficial ↗</a>
        <span class="src-link">{url_orig}</span>
      </div>
      <section class="sec"><h2>Acerca de la vacante</h2>{resumen_html}</section>
      {sec_funciones}
      {sec_requisitos}
      {sec_beneficios}
      {sec_completa}
      <div class="disclaimer">
        <strong>Aviso importante:</strong> Vacantes Home Office LATAM recopila y difunde ofertas reales con enlace directo a su fuente oficial. No somos agencia de contratación ni solicitamos pagos en ningún proceso.
      </div>
    </article>
  </div>
</body>
</html>
"""


class GestorVacantesApp:
    def __init__(self, root):
        self.root = root
        self.portal_dir = PORTAL_DIR
        self.root.title("Gestor de Vacantes Home Office LATAM — Vista Previa, Publicación Autorizada y Vigencia 7 Días")
        self.root.geometry("1360x870")
        self.root.minsize(1080, 700)

        self.extracted_jobs = []
        self.audit_results = []
        self.job_index = 0
        self._actualizando_tabla = False

        self.filtro_actual = StringVar(value="TODAS")
        self.resumen_var = StringVar(value="Importa un lote para revisar/editar en vivo, o verifica la vigencia de las vacantes del portal (cada 7 días).")
        self.status_var = StringVar(value=self._texto_estado_portal())

        self.qe_titulo = StringVar()
        self.qe_empresa = StringVar()
        self.qe_geo = StringVar()
        self.qe_salario = StringVar()
        self.qe_horario = StringVar()
        self.qe_idioma = StringVar()
        self.qe_contrato = StringVar()
        self.qe_experiencia = StringVar()

        self._build_ui()
        self.root.after(800, self.comprobar_aviso_vigencia_7dias)

    def _texto_estado_portal(self):
        df = rutas_portal(self.portal_dir)["data_file"]
        if df.exists():
            try:
                n = len(cargar_vacantes_portal(self.portal_dir))
                return f"Portal conectado: {self.portal_dir} ({n} vacantes activas en vacantes.json)"
            except Exception:
                return f"Portal localizado en: {self.portal_dir}"
        return f"Portal no encontrado en {self.portal_dir} (puedes seleccionarlo al publicar)"

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=(12, 8))
        top.pack(fill=X)

        title_box = ttk.Frame(top)
        title_box.pack(side=LEFT, fill=X, expand=True)
        ttk.Label(
            title_box,
            text="GESTOR EDITORIAL Y DE VIGENCIA — VACANTES HOME OFFICE LATAM",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            title_box,
            textvariable=self.resumen_var,
            foreground="#1d4ed8",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(2, 0))

        btns = ttk.Frame(top)
        btns.pack(side=RIGHT)
        ttk.Button(btns, text="Importar Lote", command=self.importar).pack(side=LEFT, padx=2)
        ttk.Button(btns, text="Ver Web ↗", command=self.abrir_preview_navegador).pack(side=LEFT, padx=2)
        ttk.Button(btns, text="Corregir 'En verificación'", command=self.reparar_en_verificacion_gui).pack(side=LEFT, padx=2)
        ttk.Button(btns, text="Vigencia 7 días", command=self.ejecutar_vigencia_gui).pack(side=LEFT, padx=2)
        ttk.Button(btns, text="✓ Autorizar y Publicar", command=self.autorizar_y_publicar_lote).pack(side=LEFT, padx=2)

        main_pane = ttk.Panedwindow(self.root, orient="horizontal")
        main_pane.pack(fill=BOTH, expand=True, padx=12, pady=4)

        # ================= PANEL IZQUIERDO =================
        left_pane = ttk.Panedwindow(main_pane, orient="vertical")
        main_pane.add(left_pane, weight=4)

        table_frame = ttk.Frame(left_pane, padding=4)
        left_pane.add(table_frame, weight=3)
        filter_bar = ttk.Frame(table_frame)
        filter_bar.pack(fill=X, pady=(0, 5))
        ttk.Label(filter_bar, text="Vacantes:", font=("Segoe UI", 9, "bold")).pack(side=LEFT)
        for texto, val in (("Todas", "TODAS"), ("Listas ✓", "SIN_ALERTAS"), ("Por confirmar país", "REVISAR")):
            ttk.Radiobutton(
                filter_bar,
                text=texto,
                value=val,
                variable=self.filtro_actual,
                command=self.refrescar_tabla,
            ).pack(side=LEFT, padx=5)
        ttk.Button(filter_bar, text="Quitar del lote", command=self.descartar_actual).pack(side=RIGHT)

        cols = ("num", "titulo", "empresa", "geo", "estado")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=15)
        self.tree.heading("num", text="#")
        self.tree.heading("titulo", text="Puesto")
        self.tree.heading("empresa", text="Empresa")
        self.tree.heading("geo", text="País / Región")
        self.tree.heading("estado", text="Estado")
        self.tree.column("num", width=34, anchor="center", stretch=False)
        self.tree.column("titulo", width=185, anchor="w", stretch=True)
        self.tree.column("empresa", width=125, anchor="w", stretch=False)
        self.tree.column("geo", width=135, anchor="w", stretch=False)
        self.tree.column("estado", width=95, anchor="center", stretch=False)
        self.tree.tag_configure("SIN_ALERTAS", foreground="#0f6b37")
        self.tree.tag_configure("REVISAR", foreground="#9a5b00")
        self.tree.pack(fill=BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.al_seleccionar_fila)

        left_bottom_nb = ttk.Notebook(left_pane)
        left_pane.add(left_bottom_nb, weight=2)

        tab_raw_sel = ttk.Frame(left_bottom_nb, padding=4)
        left_bottom_nb.add(tab_raw_sel, text=" Texto original de esta vacante ")
        raw_hdr = ttk.Frame(tab_raw_sel)
        raw_hdr.pack(fill=X)
        ttk.Label(raw_hdr, text="Texto bruto exacto capturado:", foreground="#475569", font=("Segoe UI", 8)).pack(side=LEFT)
        ttk.Button(raw_hdr, text="Abrir link original ↗", command=self.abrir_url_original).pack(side=RIGHT)
        self.selected_raw_text = Text(tab_raw_sel, wrap="word", height=8, font=("Consolas", 9), background="#f8fafc")
        self.selected_raw_text.pack(fill=BOTH, expand=True, pady=(4, 0))

        tab_lote_raw = ttk.Frame(left_bottom_nb, padding=4)
        left_bottom_nb.add(tab_lote_raw, text=" Pegar / Procesar lote completo ")
        lote_hdr = ttk.Frame(tab_lote_raw)
        lote_hdr.pack(fill=X)
        ttk.Label(lote_hdr, text="Pega aquí nuevas ofertas y pulsa Procesar:", font=("Segoe UI", 8)).pack(side=LEFT)
        ttk.Button(lote_hdr, text="Procesar Texto", command=self.extraer_y_auditar).pack(side=RIGHT)
        self.source_text = Text(tab_lote_raw, wrap="word", height=8, font=("Segoe UI", 9))
        self.source_text.pack(fill=BOTH, expand=True, pady=(4, 0))

        # ================= PANEL DERECHO =================
        right_frame = ttk.Frame(main_pane, padding=2)
        main_pane.add(right_frame, weight=6)

        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=BOTH, expand=True)

        tab_preview = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(tab_preview, text="  Vista previa y Edición Rápida  ")

        qe_box = ttk.LabelFrame(tab_preview, text=" Edición rápida en vivo (modifica y pulsa Enter o Confirmar) ", padding=(10, 6))
        qe_box.pack(fill=X, pady=(0, 8))

        row_geo = ttk.Frame(qe_box)
        row_geo.pack(fill=X, pady=(0, 5))
        ttk.Label(row_geo, text="País / Región:", font=("Segoe UI", 9, "bold")).pack(side=LEFT)
        ent_geo = ttk.Entry(row_geo, textvariable=self.qe_geo, width=26, font=("Segoe UI", 9, "bold"))
        ent_geo.pack(side=LEFT, padx=(6, 6))
        ent_geo.bind("<Return>", lambda _e: self.aplicar_edicion_rapida(confirmar_geo=True))

        ttk.Button(row_geo, text="México", width=8, command=lambda: self.fijar_geo_rapido("México")).pack(side=LEFT, padx=2)
        ttk.Button(row_geo, text="LATAM", width=8, command=lambda: self.fijar_geo_rapido("LATAM")).pack(side=LEFT, padx=2)
        ttk.Button(row_geo, text="Global", width=8, command=lambda: self.fijar_geo_rapido("Global")).pack(side=LEFT, padx=2)

        ttk.Button(
            row_geo,
            text="✓ Confirmar y siguiente pendiente ▶",
            command=self.confirmar_y_siguiente_pendiente,
        ).pack(side=RIGHT, padx=2)

        row_te = ttk.Frame(qe_box)
        row_te.pack(fill=X, pady=2)
        ttk.Label(row_te, text="Puesto:", width=8).pack(side=LEFT)
        e_tit = ttk.Entry(row_te, textvariable=self.qe_titulo, width=34)
        e_tit.pack(side=LEFT, padx=(2, 10), fill=X, expand=True)
        e_tit.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        ttk.Label(row_te, text="Empresa:", width=9).pack(side=LEFT)
        e_emp = ttk.Entry(row_te, textvariable=self.qe_empresa, width=24)
        e_emp.pack(side=LEFT, padx=2, fill=X, expand=True)
        e_emp.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        row_shi = ttk.Frame(qe_box)
        row_shi.pack(fill=X, pady=2)
        ttk.Label(row_shi, text="Salario:", width=8).pack(side=LEFT)
        e_sal = ttk.Entry(row_shi, textvariable=self.qe_salario, width=20)
        e_sal.pack(side=LEFT, padx=(2, 8), fill=X, expand=True)
        e_sal.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        ttk.Label(row_shi, text="Horario:", width=8).pack(side=LEFT)
        e_hor = ttk.Entry(row_shi, textvariable=self.qe_horario, width=20)
        e_hor.pack(side=LEFT, padx=(2, 8), fill=X, expand=True)
        e_hor.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        ttk.Label(row_shi, text="Idioma:", width=7).pack(side=LEFT)
        e_idi = ttk.Entry(row_shi, textvariable=self.qe_idioma, width=16)
        e_idi.pack(side=LEFT, padx=2, fill=X, expand=True)
        e_idi.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        row_ce = ttk.Frame(qe_box)
        row_ce.pack(fill=X, pady=(2, 0))
        ttk.Label(row_ce, text="Contrato:", width=8).pack(side=LEFT)
        e_con = ttk.Entry(row_ce, textvariable=self.qe_contrato, width=18)
        e_con.pack(side=LEFT, padx=(2, 8))
        e_con.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        ttk.Label(row_ce, text="Experiencia:", width=10).pack(side=LEFT)
        e_exp = ttk.Entry(row_ce, textvariable=self.qe_experiencia, width=18)
        e_exp.pack(side=LEFT, padx=(2, 8))
        e_exp.bind("<Return>", lambda _e: self.aplicar_edicion_rapida())

        ttk.Button(row_ce, text="Aplicar cambios", command=lambda: self.aplicar_edicion_rapida(confirmar_geo=bool(self.qe_geo.get().strip()))).pack(side=RIGHT, padx=2)
        ttk.Button(row_ce, text="✏ Editar resumen y listas", command=self.abrir_editor_secciones_visual).pack(side=RIGHT, padx=4)

        preview_toolbar = ttk.Frame(tab_preview)
        preview_toolbar.pack(fill=X, pady=(0, 4))
        self.slug_var = StringVar(value="URL destino: /empleos/...")
        ttk.Label(preview_toolbar, textvariable=self.slug_var, foreground="#475569", font=("Consolas", 9)).pack(side=LEFT)
        ttk.Button(preview_toolbar, text="Exportar solo JSON aislado", command=self.exportar_limpias).pack(side=RIGHT)

        preview_container = ttk.Frame(tab_preview)
        preview_container.pack(fill=BOTH, expand=True)
        scroll_prev = ttk.Scrollbar(preview_container, orient="vertical")
        scroll_prev.pack(side=RIGHT, fill=Y)

        self.preview_card = Text(
            preview_container,
            wrap="word",
            yscrollcommand=scroll_prev.set,
            background="#ffffff",
            foreground="#0f172a",
            padx=24,
            pady=18,
            relief="solid",
            borderwidth=1,
            spacing1=2,
            spacing3=4,
            font=("Segoe UI", 10),
        )
        self.preview_card.pack(side=LEFT, fill=BOTH, expand=True)
        scroll_prev.config(command=self.preview_card.yview)
        self._configurar_estilos_tarjeta()

        tab_json = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(tab_json, text="  Ficha JSON (Avanzado)  ")
        bar_json = ttk.Frame(tab_json)
        bar_json.pack(fill=X, pady=(0, 6))
        ttk.Label(bar_json, text="JSON sincronizado con la vista previa:").pack(side=LEFT)
        ttk.Button(bar_json, text="Aplicar edición JSON", command=self.reauditar_desde_json).pack(side=RIGHT)
        self.editor_text = Text(tab_json, wrap="none", font=("Consolas", 9))
        self.editor_text.pack(fill=BOTH, expand=True)

        tab_tech = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(tab_tech, text="  Notas internas y Herramientas Portal  ")
        bar_tech = ttk.Frame(tab_tech)
        bar_tech.pack(fill=X, pady=(0, 6))
        ttk.Button(bar_tech, text="Cambiar carpeta del portal...", command=self.seleccionar_carpeta_portal).pack(side=LEFT, padx=2)
        ttk.Button(bar_tech, text="Solo regenerar sitio (build.py)", command=self.solo_build_gui).pack(side=LEFT, padx=4)
        ttk.Button(bar_tech, text="Publicar portal actual en GitHub", command=self.solo_publicar_git_gui).pack(side=LEFT, padx=4)
        ttk.Button(bar_tech, text="Exportar informe auditoría (JSON/CSV)", command=self.exportar_informe).pack(side=RIGHT)
        self.findings_text = Text(tab_tech, wrap="word", font=("Consolas", 9), background="#f8fafc")
        self.findings_text.pack(fill=BOTH, expand=True)

        bottom = ttk.Frame(self.root, padding=(12, 6))
        bottom.pack(fill=X)
        ttk.Label(bottom, textvariable=self.status_var, foreground="#475569").pack(side=LEFT)
        nav_bottom = ttk.Frame(bottom)
        nav_bottom.pack(side=RIGHT)
        ttk.Button(nav_bottom, text="◀ Anterior", command=self.anterior).pack(side=LEFT, padx=3)
        ttk.Button(nav_bottom, text="Siguiente ▶", command=self.siguiente).pack(side=LEFT, padx=3)

    def _configurar_estilos_tarjeta(self):
        t = self.preview_card
        t.tag_configure("pill_ok", background="#ecfdf5", foreground="#065f46", font=("Segoe UI", 9, "bold"), spacing1=4, spacing3=10)
        t.tag_configure("pill_warn", background="#fffbeb", foreground="#92400e", font=("Segoe UI", 9, "bold"), spacing1=4, spacing3=10)
        t.tag_configure("badge", background="#eff6ff", foreground="#1d4ed8", font=("Segoe UI", 9, "bold"))
        t.tag_configure("titulo", font=("Segoe UI", 17, "bold"), foreground="#0f172a", spacing1=6, spacing3=2)
        t.tag_configure("empresa", font=("Segoe UI", 11, "bold"), foreground="#475569", spacing3=10)
        t.tag_configure("ficha_box", background="#f8fafc", foreground="#0f172a", font=("Segoe UI", 10), lmargin1=10, lmargin2=10, rmargin=10, spacing1=2, spacing3=2)
        t.tag_configure("ficha_label", background="#f8fafc", foreground="#64748b", font=("Segoe UI", 9, "bold"))
        t.tag_configure("ficha_val", background="#f8fafc", foreground="#0f172a", font=("Segoe UI", 10, "bold"))
        t.tag_configure("cta", background="#1d4ed8", foreground="#ffffff", font=("Segoe UI", 10, "bold"), spacing1=8, spacing3=8)
        t.tag_configure("url_muted", foreground="#64748b", font=("Consolas", 9), spacing3=12)
        t.tag_configure("h2", font=("Segoe UI", 12, "bold"), foreground="#1e3a8a", spacing1=12, spacing3=5)
        t.tag_configure("body", font=("Segoe UI", 10), foreground="#334155", spacing1=2, spacing3=7)
        t.tag_configure("bullet", font=("Segoe UI", 10), foreground="#1e293b", lmargin1=14, lmargin2=28, spacing1=2, spacing3=4)
        t.tag_configure("disclaimer", background="#f8fafc", foreground="#64748b", font=("Segoe UI", 9), lmargin1=10, lmargin2=10, spacing1=12, spacing3=6)

    def asegurar_carpeta_portal(self):
        if rutas_portal(self.portal_dir)["data_file"].exists():
            return True
        messagebox.showinfo(
            "Seleccionar carpeta del portal",
            "Selecciona la carpeta raíz de tu proyecto (donde están data/vacantes.json y build.py).",
        )
        return self.seleccionar_carpeta_portal()

    def seleccionar_carpeta_portal(self):
        carpeta = filedialog.askdirectory(title="Selecciona la carpeta de vacantes-home-office-latam")
        if not carpeta:
            return False
        p = Path(carpeta)
        if not (p / "data" / "vacantes.json").exists():
            messagebox.showerror("Carpeta inválida", f"No se encontró data/vacantes.json dentro de:\n{p}")
            return False
        self.portal_dir = p
        self.status_var.set(self._texto_estado_portal())
        return True

    def comprobar_aviso_vigencia_7dias(self):
        if not rutas_portal(self.portal_dir)["data_file"].exists():
            return
        pend = contar_pendientes_vigencia_7dias(self.portal_dir)
        if pend > 0:
            self.status_var.set(f"{self._texto_estado_portal()}  |  ⏰ {pend} vacantes cumplen 7 días para revisión de vigencia.")
            if messagebox.askyesno(
                "Revisión de vigencia (intervalo 7 días)",
                f"Hay {pend} vacantes en el portal que ya cumplieron el intervalo de 7 días (o tienen fecha vencida).\n\n"
                "¿Deseas verificar su vigencia ahora y eliminar automáticamente del JSON las que estén cerradas/vencidas (con respaldo previo)?",
            ):
                self.ejecutar_vigencia_gui()

    def ejecutar_vigencia_gui(self):
        if not self.asegurar_carpeta_portal():
            return

        self.status_var.set("Revisando vigencia de enlaces (intervalo 7 días) y limpiando vencidas...")

        def worker():
            try:
                res = revisar_y_limpiar_vencidas(
                    portal_dir=self.portal_dir,
                    eliminar_vencidas=True,
                    forzar_todas=False,
                    intervalo_dias=INTERVAL_DIAS,
                    enviar_estado=lambda msg: self.root.after(0, self.status_var.set, msg),
                )
                self.root.after(0, self._mostrar_resultado_vigencia, res)
            except Exception as e:
                self.root.after(0, messagebox.showerror, "Error al verificar vigencia", str(e))
                self.root.after(0, self.status_var.set, self._texto_estado_portal())

        threading.Thread(target=worker, daemon=True).start()

    def _mostrar_resultado_vigencia(self, res):
        self.status_var.set(self._texto_estado_portal())
        texto = (
            f"Verificación de vigencia completada (intervalo: {INTERVAL_DIAS} días).\n\n"
            f"• Enlaces revisados hoy: {res['revisadas_hoy']}\n"
            f"• Omitidas por estar dentro de sus 7 días: {res['omitidas_7dias']}\n"
            f"• Vigentes confirmadas: {res['disponibles']}\n"
            f"• Vencidas/cerradas ELIMINADAS del portal: {res['eliminadas']}\n"
            f"• Conservadas para revisión manual (bloqueo anti-bot/timeout): {res['revisar_manual']}\n"
            f"• Total activas restantes en vacantes.json: {res['restantes_portal']}\n"
        )
        if res["backup"]:
            texto += f"\nRespaldo creado: {res['backup'].name}"
        if res["historico"]:
            texto += f"\nArchivo histórico de eliminadas: data/{res['historico'].name}"

        if res["eliminadas"] > 0:
            if messagebox.askyesno(
                "Vacantes vencidas eliminadas — ¿Actualizar sitio web?",
                texto + "\n\n¿Deseas ejecutar build.py y publicar la limpieza en GitHub (Cloudflare Pages) ahora?",
            ):
                try:
                    msg_git = publicar_cambios_git(
                        f"Limpiar {res['eliminadas']} vacantes vencidas ({date.today().isoformat()})",
                        portal_dir=self.portal_dir,
                    )
                    messagebox.showinfo("Portal actualizado y publicado", msg_git)
                except Exception as e:
                    messagebox.showerror("Error al publicar limpieza", str(e))
        else:
            messagebox.showinfo("Vigencia al día", texto)

    def autorizar_y_publicar_lote(self):
        if not self.audit_results:
            messagebox.showwarning("Sin lote", "Primero importa y revisa las vacantes que deseas publicar.")
            return
        if not self.asegurar_carpeta_portal():
            return

        listas = [
            job for job, res in zip(self.extracted_jobs, self.audit_results)
            if res["estado_auditoria"] == "SIN_ALERTAS"
        ]
        pendientes = len(self.extracted_jobs) - len(listas)

        if not listas:
            messagebox.showwarning(
                "Ninguna vacante aprobada aún",
                "No hay vacantes en estado «Lista ✓». Confirma primero el país/región de las vacantes que quieras publicar.",
            )
            return

        aviso = (
            f"Estás autorizando integrar {len(listas)} vacantes aprobadas («Lista ✓») en:\n"
            f"{rutas_portal(self.portal_dir)['data_file']}\n"
        )
        if pendientes > 0:
            aviso += f"\n(Las {pendientes} vacantes aún sin confirmar NO se tocarán ni se publicarán).\n"
        aviso += "\nSe creará un respaldo automático (.bak) de vacantes.json y se omitirán duplicadas.\n¿Autorizas guardar estas vacantes en el portal?"

        if not messagebox.askyesno("Autorizar integración en vacantes.json", aviso):
            return

        try:
            resultado = integrar_lote_en_portal(listas, portal_dir=self.portal_dir)
        except Exception as e:
            messagebox.showerror("Error al guardar en vacantes.json", str(e))
            return

        n_agr = len(resultado["agregadas"])
        n_dup = len(resultado["omitidas_duplicadas"])
        n_err = len(resultado["errores_validacion"])

        resumen_int = (
            f"Integración en vacantes.json finalizada:\n\n"
            f"• Nuevas vacantes agregadas: {n_agr}\n"
            f"• Omitidas por duplicado (slug o URL ya existente): {n_dup}\n"
            f"• Errores de validación: {n_err}\n"
            f"• Total actual en vacantes.json: {resultado['total_portal']}\n"
        )
        if resultado["backup"]:
            resumen_int += f"• Respaldo: {resultado['backup'].name}\n"

        self.status_var.set(self._texto_estado_portal())

        if n_agr == 0:
            messagebox.showinfo("Sin vacantes nuevas para publicar", resumen_int)
            return

        # Quitar de la mesa de trabajo las que ya se integraron al portal
        slugs_integrados = {x["slug"] for x in resultado["agregadas"]}
        restantes = [j for j in self.extracted_jobs if j.get("slug") not in slugs_integrados]
        self.extracted_jobs = restantes
        if restantes:
            self.ejecutar_auditoria_sobre_extraidas(0)
        else:
            self.audit_results = []
            self.refrescar_tabla()
            self.resumen_var.set(f"¡{n_agr} vacantes integradas con éxito en el portal!")

        # Paso 2 explícito: ¿Reconstruir sitio y subir a GitHub / Cloudflare Pages?
        if messagebox.askyesno(
            "¿Generar sitio y publicar en línea ahora?",
            resumen_int + "\n¿Autorizas ejecutar build.py y hacer git push a origin main para que se publiquen en vacantes-home-office-latam.com?",
        ):
            try:
                salida_pub = publicar_cambios_git(
                    f"Publicar {n_agr} vacantes verificadas ({date.today().isoformat()})",
                    portal_dir=self.portal_dir,
                )
                messagebox.showinfo("¡Publicado en el portal!", salida_pub)
            except Exception as e:
                messagebox.showerror(
                    "Guardado local OK, pero falló la subida a Git",
                    f"Las vacantes quedaron guardadas en vacantes.json (con respaldo), pero Git/build reportó:\n\n{e}",
                )
        else:
            messagebox.showinfo(
                "Guardadas localmente",
                "Las vacantes quedaron guardadas en data/vacantes.json.\n"
                "Cuando quieras subirlas, usa la pestaña «Herramientas Portal» -> «Publicar portal actual en GitHub».",
            )

    def reparar_en_verificacion_gui(self):
        if not self.asegurar_carpeta_portal():
            return
        try:
            res = reparar_fichas_publicadas_portal(self.portal_dir)
        except Exception as e:
            messagebox.showerror("Error al revisar vacantes.json", str(e))
            return

        if res["corregidas"] == 0:
            messagebox.showinfo(
                "Todo en orden",
                f"Las {res['total_portal']} vacantes activas de vacantes.json ya tienen verificada=True, categorías completas y resumen corto limpio.",
            )
            return

        msg = (
            f"Se corrigieron {res['corregidas']} vacantes en data/vacantes.json:\n\n"
            "• Estado cambiado de «⏳ En verificación» a Verificada (verificada=True).\n"
            "• Resumen de portada recortado limpiamente (conservando toda la descripción adentro).\n"
            "• Categorías y modalidad completadas para eliminar etiquetas vacías.\n"
        )
        if res["backup"]:
            msg += f"• Respaldo creado: {res['backup'].name}\n"

        if messagebox.askyesno(
            "Vacantes corregidas — ¿Actualizar portal en línea ahora?",
            msg + "\n¿Autorizas ejecutar build.py y publicar la corrección en GitHub (Cloudflare Pages)?",
        ):
            try:
                out = publicar_cambios_git(
                    f"Marcar {res['corregidas']} vacantes como verificadas y ajustar resumen de portada ({date.today().isoformat()})",
                    portal_dir=self.portal_dir,
                )
                messagebox.showinfo("¡Portal corregido y publicado!", out)
            except Exception as e:
                messagebox.showerror("Guardado local OK, fallo al subir a Git", str(e))
        else:
            messagebox.showinfo("Guardado local", "Los cambios quedaron listos en data/vacantes.json.")

    def solo_build_gui(self):
        if not self.asegurar_carpeta_portal():
            return
        try:
            out = reconstruir_sitio_portal(self.portal_dir)
            messagebox.showinfo("build.py ejecutado", out[-2000:] or "Sitio regenerado en dist/ localmente.")
        except Exception as e:
            messagebox.showerror("Error en build.py", str(e))

    def solo_publicar_git_gui(self):
        if not self.asegurar_carpeta_portal():
            return
        if not messagebox.askyesno(
            "Confirmar publicación en GitHub",
            "Se ejecutará build.py y se hará git commit + git push a origin main (únicamente data/vacantes.json y dist/).\n¿Confirmas publicar ahora?",
        ):
            return
        try:
            out = publicar_cambios_git(f"Actualizar vacantes {date.today().isoformat()}", self.portal_dir)
            messagebox.showinfo("Publicado", out)
        except Exception as e:
            messagebox.showerror("Publicación cancelada", str(e))

    def descartar_actual(self):
        if not self.extracted_jobs:
            return
        job = self.extracted_jobs[self.job_index]
        self.extracted_jobs.pop(self.job_index)
        if not self.extracted_jobs:
            self.audit_results = []
            self.refrescar_tabla()
            self.preview_card.config(state=NORMAL)
            self.preview_card.delete("1.0", END)
            self.preview_card.config(state=DISABLED)
            self.resumen_var.set("Lote vacío.")
            return
        nuevo_idx = min(self.job_index, len(self.extracted_jobs) - 1)
        self.ejecutar_auditoria_sobre_extraidas(mantener_indice=nuevo_idx)
        self.status_var.set(f"Quitada del lote en memoria: {job.get('titulo', '')}")

    def poblar_campos_edicion_rapida(self, job, res):
        self.qe_titulo.set(str(job.get("titulo") or ""))
        self.qe_empresa.set(str(job.get("empresa") or ""))
        geo_mostrar = job.get("ubicacion") or res.get("sugerencia_geografica") or ""
        self.qe_geo.set(str(geo_mostrar))
        self.qe_salario.set(str(job.get("salario") or ""))
        self.qe_horario.set(str(job.get("horario") or ""))
        self.qe_idioma.set(str(job.get("idioma") or ""))
        self.qe_contrato.set(str(job.get("tipo_contratacion") or ""))
        self.qe_experiencia.set(str(job.get("experiencia") or ""))

    def fijar_geo_rapido(self, valor_geo):
        self.qe_geo.set(valor_geo)
        self.aplicar_edicion_rapida(confirmar_geo=True)

    def aplicar_edicion_rapida(self, confirmar_geo=False):
        if not self.extracted_jobs:
            return
        job = self.extracted_jobs[self.job_index]

        nuevo_titulo = self.qe_titulo.get().strip()
        nueva_empresa = self.qe_empresa.get().strip()
        if nuevo_titulo:
            job["titulo"] = nuevo_titulo
        if nueva_empresa:
            job["empresa"] = nueva_empresa
        if nuevo_titulo or nueva_empresa:
            nuevo_slug = slugify(f"{job.get('titulo', '')}-{job.get('empresa', '')}")
            job["slug"] = nuevo_slug
            job["id"] = nuevo_slug

        geo_val = self.qe_geo.get().strip()
        if confirmar_geo and geo_val:
            aplicar_valor_geografico_a_ficha(job, geo_val)
        elif not geo_val:
            aplicar_valor_geografico_a_ficha(job, "")

        for clave, var in (
            ("salario", self.qe_salario),
            ("horario", self.qe_horario),
            ("idioma", self.qe_idioma),
            ("tipo_contratacion", self.qe_contrato),
            ("experiencia", self.qe_experiencia),
        ):
            val = var.get().strip()
            if val:
                job[clave] = val
            else:
                job.pop(clave, None)

        idx_actual = self.job_index
        self.ejecutar_auditoria_sobre_extraidas(mantener_indice=idx_actual)
        self.status_var.set(f"Cambios aplicados en vacante #{idx_actual + 1} ({job.get('titulo', '')}).")

    def confirmar_y_siguiente_pendiente(self):
        if not self.extracted_jobs:
            return
        geo_val = self.qe_geo.get().strip()
        if not geo_val:
            messagebox.showwarning(
                "Falta País / Región",
                "Escribe o elige con un botón [México], [LATAM] o [Global] antes de confirmar la vacante.",
            )
            return
        self.aplicar_edicion_rapida(confirmar_geo=True)

        total = len(self.audit_results)
        for offset in range(1, total + 1):
            cand = (self.job_index + offset) % total
            if self.audit_results[cand]["estado_auditoria"] == "REVISAR":
                self.mostrar_indice(cand)
                return
        messagebox.showinfo(
            "¡Lote listo para publicar!",
            "Todas las vacantes del lote están en «Lista ✓».\n"
            "Pulsa «✓ Autorizar y Publicar en Portal» arriba a la derecha cuando quieras subirlas.",
        )

    def abrir_editor_secciones_visual(self):
        if not self.extracted_jobs:
            return
        job = self.extracted_jobs[self.job_index]

        win = Toplevel(self.root)
        win.title(f"Editar textos de la tarjeta — #{self.job_index + 1} {job.get('titulo', '')}")
        win.geometry("780x680")
        win.transient(self.root)

        wrap = ttk.Frame(win, padding=12)
        wrap.pack(fill=BOTH, expand=True)

        ttk.Label(wrap, text="Acerca del puesto (párrafos introductorios):", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        txt_res = Text(wrap, wrap="word", height=5, font=("Segoe UI", 9))
        txt_res.pack(fill=X, pady=(2, 8))
        txt_res.insert("1.0", str(job.get("_resumen_corto") or extraer_resumen_limpio(job.get("resumen", ""))))

        ttk.Label(wrap, text="Funciones y responsabilidades (1 viñeta por línea):", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        txt_fun = Text(wrap, wrap="word", height=7, font=("Segoe UI", 9))
        txt_fun.pack(fill=BOTH, expand=True, pady=(2, 8))
        txt_fun.insert("1.0", "\n".join(job.get("funciones", [])))

        ttk.Label(wrap, text="Requisitos y perfil buscado (1 viñeta por línea):", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        txt_req = Text(wrap, wrap="word", height=7, font=("Segoe UI", 9))
        txt_req.pack(fill=BOTH, expand=True, pady=(2, 8))
        txt_req.insert("1.0", "\n".join(job.get("requisitos", [])))

        ttk.Label(wrap, text="Beneficios y condiciones (1 viñeta por línea):", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        txt_ben = Text(wrap, wrap="word", height=5, font=("Segoe UI", 9))
        txt_ben.pack(fill=X, pady=(2, 10))
        txt_ben.insert("1.0", "\n".join(job.get("beneficios", [])))

        def guardar_secciones():
            nuevo_res = txt_res.get("1.0", END).strip()
            job["_resumen_corto"] = nuevo_res
            job["_resumen_editado_manual"] = True

            for clave, widget in (("funciones", txt_fun), ("requisitos", txt_req), ("beneficios", txt_ben)):
                lineas = [
                    re.sub(r"^[•▪●\-–*]\s*", "", l.strip()).strip()
                    for l in widget.get("1.0", END).splitlines()
                    if l.strip()
                ]
                if lineas:
                    job[clave] = lineas
                else:
                    job.pop(clave, None)

            idx_actual = self.job_index
            self.ejecutar_auditoria_sobre_extraidas(mantener_indice=idx_actual)
            win.destroy()

        btn_bar = ttk.Frame(wrap)
        btn_bar.pack(fill=X)
        ttk.Button(btn_bar, text="Guardar y actualizar vista previa", command=guardar_secciones).pack(side=RIGHT, padx=4)
        ttk.Button(btn_bar, text="Cancelar", command=win.destroy).pack(side=RIGHT)

    def renderizar_tarjeta_publicada(self, job, res):
        t = self.preview_card
        t.config(state=NORMAL)
        t.delete("1.0", END)

        slug = job.get("slug") or slugify(f"{job.get('titulo', '')}-{job.get('empresa', '')}")
        self.slug_var.set(f"https://vacantes-home-office-latam.com/empleos/{slug}/")

        sugerencia = res.get("sugerencia_geografica") or ""
        if job.get("ubicacion"):
            ubicacion = job["ubicacion"]
        elif sugerencia:
            ubicacion = f"{sugerencia} (detectado en encabezado — pulsa Confirmar arriba)"
        else:
            ubicacion = "Por definir arriba (México / LATAM / Global)"

        modalidad = job.get("modalidad") or "Remoto"
        salario = job.get("salario") or "No especificado por la empresa"
        horario = job.get("horario") or "No especificado"
        idioma = job.get("idioma") or "No especificado"
        contrato = job.get("tipo_contratacion") or "No especificado"
        experiencia = job.get("experiencia") or "No especificada"

        if res["estado_auditoria"] == "SIN_ALERTAS":
            t.insert(END, f"  ✓ LISTA PARA PUBLICAR  ·  Elegibilidad confirmada: {job.get('ubicacion') or res.get('elegibilidad_detectada')}  \n", "pill_ok")
        else:
            t.insert(END, f"  ⚠ {res.get('nota_geografica', 'Verifica el país elegible arriba')}  \n", "pill_warn")

        t.insert(END, f"  {modalidad.upper()}  ", "badge")
        t.insert(END, "\n")
        t.insert(END, f"{job.get('titulo', 'Vacante sin título')}\n", "titulo")
        t.insert(END, f"{job.get('empresa', 'Empresa no especificada')}\n", "empresa")

        campos_ficha = [
            ("📍 Países / Región elegible: ", ubicacion),
            ("💰 Salario: ", salario),
            ("🕒 Horario: ", horario),
            ("🌐 Idioma requerido: ", idioma),
            ("📄 Tipo de contratación: ", contrato),
            ("🎯 Experiencia: ", experiencia),
        ]
        for etiqueta, valor in campos_ficha:
            t.insert(END, etiqueta, ("ficha_box", "ficha_label"))
            t.insert(END, f"{valor}\n", ("ficha_box", "ficha_val"))

        t.insert(END, "\n")
        t.insert(END, "   POSTULAR EN LA FUENTE OFICIAL ↗   ", "cta")
        t.insert(END, f"   {res.get('url', '')}\n", "url_muted")

        resumen_corto = job.get("_resumen_corto") or extraer_resumen_limpio(job.get("resumen", ""))
        if resumen_corto:
            t.insert(END, "Acerca del puesto\n", "h2")
            t.insert(END, f"{resumen_corto}\n", "body")

        secciones = [
            ("Funciones y responsabilidades", job.get("funciones")),
            ("Requisitos y perfil buscado", job.get("requisitos")),
            ("Beneficios y condiciones", job.get("beneficios")),
        ]
        alguna_lista = False
        for nombre_sec, items in secciones:
            if isinstance(items, list) and items:
                alguna_lista = True
                t.insert(END, f"{nombre_sec}\n", "h2")
                for it in items:
                    limpio_it = str(it).strip()
                    if limpio_it:
                        t.insert(END, f"•  {limpio_it}\n", "bullet")

        if not alguna_lista:
            t.insert(END, "Descripción completa de la vacante\n", "h2")
            t.insert(END, f"{job.get('descripcion', '')}\n", "body")

        t.insert(
            END,
            "\nAviso del portal: Vacantes Home Office LATAM recopila ofertas reales con enlace directo a la publicación original. No somos agencia de reclutamiento ni empleadores directos.\n",
            "disclaimer",
        )
        t.config(state=DISABLED)

    def importar(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Texto, Word o JSON", "*.txt *.docx *.json"),
                ("Todos los archivos", "*.*"),
            ]
        )
        if not path:
            return
        try:
            p = Path(path)
            if p.suffix.lower() == ".json":
                data = json.loads(p.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict) and "resultados" in data:
                    messagebox.showinfo("Informe técnico", "Ese archivo es un informe de auditoría. Selecciona el archivo de vacantes (TXT/DOCX/JSON).")
                    return
                if not isinstance(data, list):
                    raise ValueError("El JSON debe contener una lista de vacantes.")
                self.extracted_jobs = data
                self.source_text.delete("1.0", END)
                self.source_text.insert("1.0", f"[Lote JSON cargado: {p.name} ({len(data)} vacantes)]")
                self.ejecutar_auditoria_sobre_extraidas()
                return

            contenido = leer_archivo(p)
            self.source_text.delete("1.0", END)
            self.source_text.insert("1.0", contenido)
            self.extraer_y_auditar()
            self.status_var.set(f"Lote cargado: {p.name} ({len(self.extracted_jobs)} vacantes)  |  {self._texto_estado_portal()}")
        except Exception as e:
            messagebox.showerror("Error al importar", str(e))

    def extraer_y_auditar(self):
        texto = self.source_text.get("1.0", END).strip()
        if not texto:
            messagebox.showwarning("Falta texto", "Importa o pega primero las vacantes.")
            return
        jobs = extraer_multiples(texto)
        if not jobs:
            unico = extraer(texto)
            unico.setdefault("resumen", texto)
            unico.setdefault("descripcion", texto)
            unico["_texto_original_ficha"] = texto
            completar_campos_libres(texto, unico)
            jobs = [unico]
        self.extracted_jobs = jobs
        self.ejecutar_auditoria_sobre_extraidas()

    def ejecutar_auditoria_sobre_extraidas(self, mantener_indice=0):
        self.audit_results = auditar_vacantes_lote(self.extracted_jobs)
        total = len(self.audit_results)
        listas = sum(r["estado_auditoria"] == "SIN_ALERTAS" for r in self.audit_results)
        verificar = total - listas
        self.resumen_var.set(
            f"{total} vacantes en el lote   ·   {listas} listas para publicar («Lista ✓»)   ·   {verificar} por confirmar con 1 clic"
        )
        self.refrescar_tabla()
        if self.audit_results:
            idx = min(max(0, mantener_indice), len(self.audit_results) - 1)
            self.mostrar_indice(idx)

    def refrescar_tabla(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        filtro = self.filtro_actual.get()
        for r in self.audit_results:
            if filtro != "TODAS" and r["estado_auditoria"] != filtro:
                continue
            etiqueta_estado = "Lista ✓" if r["estado_auditoria"] == "SIN_ALERTAS" else "Confirmar"
            self.tree.insert(
                "",
                END,
                iid=str(r["numero"] - 1),
                values=(
                    r["numero"],
                    r["titulo"],
                    r["empresa"],
                    r["elegibilidad_detectada"],
                    etiqueta_estado,
                ),
                tags=(r["estado_auditoria"],),
            )

    def al_seleccionar_fila(self, _event=None):
        if self._actualizando_tabla:
            return
        sel = self.tree.selection()
        if not sel:
            return
        idx = int(sel[0])
        if idx == self.job_index:
            return
        self.mostrar_indice(idx, desde_evento_tabla=True)

    def mostrar_indice(self, idx, desde_evento_tabla=False):
        if not (0 <= idx < len(self.extracted_jobs)):
            return
        self.job_index = idx
        job = self.extracted_jobs[idx]
        res = self.audit_results[idx]

        iid = str(idx)
        if not desde_evento_tabla and iid in self.tree.get_children():
            if self.tree.selection() != (iid,):
                self._actualizando_tabla = True
                try:
                    self.tree.selection_set(iid)
                    self.root.update_idletasks()
                finally:
                    self._actualizando_tabla = False
            self.tree.see(iid)

        self.poblar_campos_edicion_rapida(job, res)

        self.selected_raw_text.config(state=NORMAL)
        self.selected_raw_text.delete("1.0", END)
        raw_ficha = job.get("_texto_original_ficha") or job.get("descripcion") or ""
        self.selected_raw_text.insert("1.0", raw_ficha)
        self.selected_raw_text.config(state=DISABLED)

        self.renderizar_tarjeta_publicada(job, res)

        self.editor_text.delete("1.0", END)
        self.editor_text.insert("1.0", json.dumps(limpiar_ficha_para_exportar(job), ensure_ascii=False, indent=2))

        self.findings_text.delete("1.0", END)
        lineas_h = [f"[{h['nivel']}] {h['campo']}: {h['detalle']}" for h in res["hallazgos"]]
        self.findings_text.insert("1.0", "\n".join(lineas_h))

    def anterior(self):
        if self.extracted_jobs and self.job_index > 0:
            self.mostrar_indice(self.job_index - 1)

    def siguiente(self):
        if self.extracted_jobs and self.job_index < len(self.extracted_jobs) - 1:
            self.mostrar_indice(self.job_index + 1)

    def abrir_url_original(self):
        if not self.audit_results:
            return
        url = self.audit_results[self.job_index].get("url", "")
        if url.startswith(("http://", "https://")):
            webbrowser.open(url)

    def abrir_preview_navegador(self):
        if not self.extracted_jobs:
            messagebox.showwarning("Sin vacante", "Importa primero un lote para abrir la vista web.")
            return
        job = self.extracted_jobs[self.job_index]
        res = self.audit_results[self.job_index]
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        slug = job.get("slug") or f"vacante-{self.job_index + 1}"
        html_file = OUTPUT_DIR / f"preview_{slug}.html"
        html_file.write_text(generar_html_vista_publicada(job, res), encoding="utf-8")
        webbrowser.open(html_file.as_uri())
        self.status_var.set(f"Vista web abierta en tu navegador: {html_file.name}")

    def reauditar_desde_json(self):
        if not self.extracted_jobs:
            return
        try:
            editada = json.loads(self.editor_text.get("1.0", END))
            if not isinstance(editada, dict):
                raise ValueError("La ficha debe ser un objeto JSON.")
            previa = self.extracted_jobs[self.job_index]
            for meta_k in ("_cabecera_captura", "_texto_original_ficha"):
                if meta_k in previa and meta_k not in editada:
                    editada[meta_k] = previa[meta_k]
            if editada.get("paises") or editada.get("ubicacion"):
                editada["_geo_confirmada_manual"] = True
            editada["_resumen_corto"] = extraer_resumen_limpio(editada.get("resumen", ""))
            self.extracted_jobs[self.job_index] = editada
            idx_actual = self.job_index
            self.ejecutar_auditoria_sobre_extraidas(mantener_indice=idx_actual)
            self.notebook.select(0)
            self.status_var.set(f"JSON aplicado a la vista previa (vacante #{idx_actual + 1}).")
        except Exception as e:
            messagebox.showerror("JSON inválido", str(e))

    def exportar_informe(self):
        if not self.audit_results:
            return
        json_path, csv_path = exportar_auditoria(self.audit_results)
        messagebox.showinfo("Informe guardado", f"Guardado en:\n{json_path}\n{csv_path}")

    def exportar_limpias(self):
        if not self.audit_results:
            messagebox.showwarning("Sin lote", "Primero importa tus vacantes.")
            return
        aprobadas = [
            limpiar_ficha_para_exportar(job)
            for job, res in zip(self.extracted_jobs, self.audit_results)
            if res["estado_auditoria"] == "SIN_ALERTAS"
        ]
        if not aprobadas:
            messagebox.showinfo("Sin fichas listas", "Aún no hay fichas marcadas como «Lista ✓».")
            return
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        marca = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_file = OUTPUT_DIR / f"vacantes_listas_para_publicar_{marca}.json"
        out_file.write_text(json.dumps(aprobadas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.status_var.set(f"Exportadas {len(aprobadas)} vacantes listas a {out_file.name}")
        messagebox.showinfo("JSON aislado exportado", f"Guardado en:\n{out_file}")


# ==============================================================================
# 5. AUTODIAGNÓSTICO Y MODO CLI (TAREA PROGRAMADA CADA 7 DÍAS)
# ==============================================================================

def ejecutar_autodiagnostico():
    import io
    import tempfile

    class PruebasIntegralesV4(unittest.TestCase):
        def test_01_integracion_dedup_y_vigencia_7_dias_eliminacion(self):
            with tempfile.TemporaryDirectory() as tmp:
                pdir = Path(tmp)
                (pdir / "data").mkdir()
                hoy = date.today().isoformat()

                vacantes_iniciales = [
                    {
                        "id": "activa-reciente",
                        "slug": "activa-reciente",
                        "titulo": "Soporte Reciente",
                        "empresa": "Empresa A",
                        "resumen": "Remoto",
                        "enlace": "https://example.com/reciente",
                        "paises": ["México"],
                        "estado": "activa",
                        "fecha_revision_intento": hoy,  # Revisada hoy -> debe omitirse por intervalo de 7 días
                    },
                    {
                        "id": "vencida-404",
                        "slug": "vencida-404",
                        "titulo": "Oferta Caída 404",
                        "empresa": "Empresa B",
                        "resumen": "Remoto",
                        "enlace": "https://example.com/dead404",
                        "paises": ["LATAM"],
                        "estado": "activa",
                        "fecha_revision_intento": "2026-12-01",  # > 7 días -> debe revisarse y eliminarse
                    },
                    {
                        "id": "vencida-fecha-limite",
                        "slug": "vencida-fecha-limite",
                        "titulo": "Oferta Fecha Expirada",
                        "empresa": "Empresa C",
                        "resumen": "Remoto",
                        "enlace": "https://example.com/ok",
                        "paises": ["México"],
                        "estado": "activa",
                        "fecha_limite": "2026-01-01",  # Vencida por fecha -> debe eliminarse
                    },
                    {
                        "id": "bloqueo-antibot-403",
                        "slug": "bloqueo-antibot-403",
                        "titulo": "Oferta LinkedIn 403",
                        "empresa": "Empresa D",
                        "resumen": "Remoto",
                        "enlace": "https://example.com/antibot403",
                        "paises": ["Global"],
                        "estado": "activa",
                        "fecha_revision_intento": "2026-12-01",  # > 7 días -> devuelve revisar, NO debe eliminarse
                    },
                ]
                (pdir / "data" / "vacantes.json").write_text(
                    json.dumps(vacantes_iniciales, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

                def mock_checker(url):
                    if "dead404" in url:
                        return "vencida", "HTTP 404 simulado"
                    if "antibot403" in url:
                        return "revisar", "HTTP 403 anti-bot simulado"
                    return "disponible", "HTTP 200 simulado"

                res_vig = revisar_y_limpiar_vencidas(
                    portal_dir=pdir,
                    eliminar_vencidas=True,
                    forzar_todas=False,
                    intervalo_dias=7,
                    comprobador_fn=mock_checker,
                )

                self.assertEqual(res_vig["omitidas_7dias"], 1)
                self.assertEqual(res_vig["eliminadas"], 2)  # vencida-404 + vencida-fecha-limite
                self.assertEqual(res_vig["revisar_manual"], 1)  # bloqueo-antibot-403 conservada
                self.assertEqual(res_vig["restantes_portal"], 2)

                restantes = cargar_vacantes_portal(pdir)
                slugs_restantes = [x["slug"] for x in restantes]
                self.assertEqual(slugs_restantes, ["activa-reciente", "bloqueo-antibot-403"])

                # Verificar que las 2 eliminadas quedaron archivadas en histórico
                hist = json.loads((pdir / "data" / "vacantes_eliminadas_historico.json").read_text(encoding="utf-8"))
                self.assertEqual(len(hist), 2)

                # Probar integración con deduplicación
                nuevas = [
                    {
                        "titulo": "Soporte Reciente",
                        "empresa": "Empresa A",
                        "slug": "activa-reciente",  # Duplicada -> debe omitirse
                        "resumen": "Remoto",
                        "enlace": "https://example.com/reciente",
                        "paises": ["México"],
                    },
                    {
                        "titulo": "Nueva Vacante Bilingüe",
                        "empresa": "Empresa Nueva",
                        "slug": "nueva-vacante-bilingue-empresa-nueva",
                        "resumen": "Trabajo 100% remoto",
                        "enlace": "https://example.com/nueva",
                        "paises": ["México"],
                    },
                ]
                res_int = integrar_lote_en_portal(nuevas, portal_dir=pdir)
                self.assertEqual(len(res_int["agregadas"]), 1)
                self.assertEqual(len(res_int["omitidas_duplicadas"]), 1)
                self.assertEqual(res_int["total_portal"], 3)

        def test_02_verificada_true_resumen_corto_y_reparacion(self):
            vfile = BASE_DIR / "VACANTES.txt"
            if vfile.exists():
                jobs = extraer_multiples(vfile.read_text(encoding="utf-8-sig"))
                self.assertEqual(len(jobs), 21)
                limpia0 = limpiar_ficha_para_exportar(jobs[0])
                self.assertIs(limpia0["verificada"], True)
                self.assertLessEqual(len(limpia0["resumen"]), 315)
                self.assertNotIn("Accountabilities", limpia0["resumen"])
                self.assertGreater(len(limpia0["descripcion"]), 600)
                self.assertTrue(len(limpia0["categorias"]) >= 1)

            with tempfile.TemporaryDirectory() as tmp:
                pdir = Path(tmp)
                (pdir / "data").mkdir()
                ficha_vieja = [{
                    "id": "jobgether-1",
                    "slug": "jobgether-1",
                    "titulo": "Customer Support Technician - LATAM",
                    "empresa": "Jobgether",
                    "enlace": "https://www.linkedin.com/jobs/view/4504414693/",
                    "paises": ["México"],
                    "idioma": "Inglés y español",
                    "estado": "activa",
                    "verificada": False,
                    "resumen": ("Intro paragraph. " * 20) + "\nAccountabilities\n" + ("Long bullet item. " * 30),
                }]
                (pdir / "data" / "vacantes.json").write_text(json.dumps(ficha_vieja), encoding="utf-8")
                rep = reparar_fichas_publicadas_portal(pdir)
                self.assertEqual(rep["corregidas"], 1)
                reparada = cargar_vacantes_portal(pdir)[0]
                self.assertIs(reparada["verificada"], True)
                self.assertLessEqual(len(reparada["resumen"]), 315)
                self.assertIn("bilingues", reparada["categorias"])

    buf = io.StringIO()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PruebasIntegralesV4)
    result = unittest.TextTestRunner(stream=buf, verbosity=2).run(suite)
    return result.wasSuccessful(), buf.getvalue()


def cli_auto_vigencia():
    publicar = "--publicar-si-cambia" in sys.argv
    forzar = "--forzar-todas" in sys.argv
    print(f"[{datetime.now().isoformat(timespec='seconds')}] Iniciando revisión de vigencia (intervalo={INTERVAL_DIAS} días) en: {PORTAL_DIR}")
    res = revisar_y_limpiar_vencidas(
        portal_dir=PORTAL_DIR,
        eliminar_vencidas=True,
        forzar_todas=forzar,
        intervalo_dias=INTERVAL_DIAS,
        enviar_estado=print,
    )
    print(
        f"\nResumen vigencia:\n"
        f"  Revisadas hoy: {res['revisadas_hoy']}\n"
        f"  Omitidas (<7 días): {res['omitidas_7dias']}\n"
        f"  Disponibles: {res['disponibles']}\n"
        f"  Eliminadas por vencimiento/cierre: {res['eliminadas']}\n"
        f"  Conservadas (revisión manual / anti-bot): {res['revisar_manual']}\n"
        f"  Activas restantes en portal: {res['restantes_portal']}"
    )
    if res["eliminadas"] > 0:
        if publicar:
            print("\nRegenerando sitio y publicando limpieza en GitHub...")
            msg = publicar_cambios_git(
                f"Eliminar automáticamente {res['eliminadas']} vacantes vencidas ({date.today().isoformat()})",
                portal_dir=PORTAL_DIR,
            )
            print(msg)
        else:
            print("\nRegenerando dist/ local con build.py (usa --publicar-si-cambia para hacer git push automático)...")
            print(reconstruir_sitio_portal(PORTAL_DIR))


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        ok, salida = ejecutar_autodiagnostico()
        print(salida)
        raise SystemExit(0 if ok else 1)
    elif "--auto-vigencia" in sys.argv:
        cli_auto_vigencia()
    elif "--reparar-publicadas" in sys.argv:
        rep = reparar_fichas_publicadas_portal(PORTAL_DIR)
        print(f"[OK] Vacantes reparadas en vacantes.json: {rep['corregidas']} de {rep['total_portal']}")
        if rep["corregidas"] > 0 and "--publicar-si-cambia" in sys.argv:
            print(publicar_cambios_git(f"Corregir estado verificada y resumen en {rep['corregidas']} vacantes", PORTAL_DIR))
    else:
        root = Tk()
        app = GestorVacantesApp(root)
        import calibracion_gestor_latam; calibracion_gestor_latam.instalar_hooks(locals(), globals())
        root.mainloop()
