from pathlib import Path
from datetime import datetime
import py_compile
import shutil
import sys

archivo = Path("bot_vacantes_latam.py")
if not archivo.exists():
    raise SystemExit("ERROR: No se encuentra bot_vacantes_latam.py")

original = archivo.read_text(encoding="utf-8")

inicio = original.find("def auditar_vacantes_lote(jobs):")
fin = original.find("\ndef exportar_auditoria_lote(", inicio)

if inicio < 0 or fin < 0:
    raise SystemExit("ERROR: No se encontraron los límites de la función. No se modificó nada.")

nueva_funcion = r'''def auditar_vacantes_lote(jobs):
    """
    Auditoría conservadora:
    - Revisa evidencia explícita.
    - No confunde datos no publicados con errores.
    - No infiere países a partir de LATAM o Global.
    - No modifica las fichas originales.
    """
    import re
    import unicodedata

    def norm(value):
        value = unicodedata.normalize("NFKD", str(value or "").lower())
        return "".join(c for c in value if not unicodedata.combining(c))

    paises = [
        "México", "Argentina", "Perú", "Guatemala", "Honduras", "Colombia",
        "Chile", "Ecuador", "Uruguay", "Paraguay", "Bolivia", "Costa Rica",
        "Panamá", "El Salvador", "Nicaragua", "República Dominicana",
        "Venezuela", "Brasil", "Belice"
    ]

    resultados = []
    indice_titulo = {}
    indice_url = {}

    for numero, job in enumerate(jobs, 1):
        hallazgos = []

        def alerta(nivel, campo, detalle):
            hallazgos.append({
                "nivel": nivel,
                "campo": campo,
                "detalle": detalle
            })

        def texto_campo(campo):
            valor = job.get(campo, "")
            if isinstance(valor, (list, tuple)):
                return "\n".join(str(x) for x in valor)
            return str(valor or "")

        descripcion = texto_campo("descripcion")
        resumen = texto_campo("resumen")
        cuerpo = "\n".join(x for x in (descripcion, resumen) if x)
        plano = norm(cuerpo)

        titulo = texto_campo("titulo").strip()
        empresa = texto_campo("empresa").strip()
        url = str(job.get("enlace_aplicacion") or job.get("enlace") or "").strip()

        # 1. Datos esenciales
        for campo, valor in (
            ("titulo", titulo),
            ("empresa", empresa),
            ("enlace", url),
            ("descripcion", cuerpo)
        ):
            if not valor:
                alerta("ALTO", campo, "Falta un dato esencial de la ficha.")

        if url and not url.startswith(("https://", "http://")):
            alerta("ALTO", "enlace", "El enlace no tiene formato HTTP/HTTPS.")

        # 2. Modalidad remota: se busca en toda la publicación.
        remoto = bool(re.search(
            r"\b(remote|remotely|remoto|remota|home office|work from home|"
            r"fully remote|100% remoto|teletrabajo|desde casa)\b",
            plano
        ))
        if not remoto:
            alerta("ALTO", "modalidad",
                   "No se encontró evidencia textual de trabajo remoto.")

        # 3. Elegibilidad geográfica.
        # Se consideran países de campos explícitos y frases contextuales.
        geo_campos = norm(
            texto_campo("paises") + "\n" + texto_campo("ubicacion")
        )
        lineas = [norm(x.strip()) for x in cuerpo.splitlines() if x.strip()]

        contexto_geo = []
        patrones_geo = (
            "based in", "located in", "hiring in", "remote in",
            "residents of", "residing in", "applicants in",
            "eligible countries", "open to candidates",
            "only applicants", "only candidates", "must be located",
            "búsqueda dirigida", "solo para", "solo residentes",
            "abierto a", "desde mexico", "desde méxico",
            "home office mexico", "home office méxico",
            "remoto mexico", "remoto méxico", "remoto latam",
            "home office latam", "remote latam", "latam-based",
            "global applicants", "worldwide", "mundial"
        )

        for linea in lineas:
            if any(p in linea for p in patrones_geo):
                contexto_geo.append(linea)

        geo_text = geo_campos + "\n" + "\n".join(contexto_geo)
        paises_detectados = [
            pais for pais in paises
            if re.search(r"(?<!\w)" + re.escape(norm(pais)) + r"(?!\w)", geo_text)
        ]

        region = []
        if re.search(r"\blatam\b|latin america|latinoamerica", geo_text):
            region.append("LATAM")
        if re.search(r"\bglobal\b|worldwide|world wide|mundial", geo_text):
            region.append("Global")

        if paises_detectados:
            detalle_geo = "Países expresamente indicados: " + ", ".join(
                dict.fromkeys(paises_detectados)
            ) + "."
            if region:
                detalle_geo += " También se menciona " + ", ".join(region) + "."
            alerta("INFO", "elegibilidad_geografica", detalle_geo)
        elif region:
            alerta("INFO", "elegibilidad_geografica",
                   "La publicación indica " + ", ".join(region) +
                   "; no se agregaron países individuales.")
        else:
            ubicacion = norm(texto_campo("ubicacion"))
            if ubicacion:
                alerta("MEDIO", "elegibilidad_geografica",
                       "La ficha contiene una ubicación, pero no confirma "
                       "qué países pueden postularse. Verificar alcance geográfico.")
            else:
                alerta("MEDIO", "elegibilidad_geografica",
                       "No se encontró una región o país elegible explícito. "
                       "Confirmar en la fuente antes de publicar.")

        # 4. Idioma: solo informar si no aparece; no asumir que es requisito.
        if not (texto_campo("idioma").strip() or re.search(
            r"\benglish\b|ingles|inglés|spanish|español|bilingual|bilingue|"
            r"bilingüe|fluent in|advanced english",
            plano
        )):
            alerta("INFO", "idioma",
                   "La publicación no especifica un idioma requerido.")

        # 5. Salario: ausencia de cifra no equivale a error.
        if not (texto_campo("salario").strip() or re.search(
            r"[$€£]\s?\d|\b(?:usd|mxn|eur|gbp)\s?\d|salary|compensation|"
            r"salario|sueldo|pay rate|a convenir|competitive pay|per hour|"
            r"por hora|per month|monthly",
            plano
        )):
            alerta("INFO", "salario",
                   "La fuente no especifica remuneración. No se inventó un valor.")

        # 6. Horario y experiencia: ausencias informativas, no errores.
        if not (texto_campo("horario").strip() or re.search(
            r"schedule|horario|lunes|monday|shift|turno|\b\d{1,2}(:\d{2})?\s*(am|pm)\b|"
            r"business hours|flexible hours|flexible schedule",
            plano
        )):
            alerta("INFO", "horario", "La fuente no especifica un horario concreto.")

        if not (texto_campo("experiencia").strip() or re.search(
            r"experience|experiencia|years? of|años? de experiencia|"
            r"\b\d+\+?\s+years?\b|\b\d+\+?\s+años?\b",
            plano
        )):
            alerta("INFO", "experiencia",
                   "La fuente no especifica un mínimo de experiencia.")

        if not texto_campo("tipo_contratacion").strip() and not re.search(
            r"full.time|part.time|contractor|independent contractor|contract\b|"
            r"permanent|temporary|tiempo completo|medio tiempo|contrato",
            plano
        ):
            alerta("INFO", "tipo_contratacion",
                   "La fuente no especifica el tipo de contratación.")

        if not texto_campo("fecha_publicacion").strip():
            alerta("INFO", "fecha_publicacion",
                   "No se detectó fecha de publicación en el texto suministrado.")

        # 7. Funciones y requisitos: evaluar contenido, no solo encabezados.
        funciones = texto_campo("funciones").strip()
        requisitos = texto_campo("requisitos").strip()

        indicadores_funciones = (
            "responsibilit", "you will", "you'll", "duties", "manage ",
            "provide ", "support ", "handle ", "develop ", "create ",
            "coordinate ", "maintain ", "assist ", "perform ", "responsable",
            "realizar ", "gestionar ", "atender ", "coordinar ", "desarrollar "
        )
        indicadores_requisitos = (
            "requirement", "qualification", "experience", "proficient",
            "must have", "you have", "skills", "bachelor", "degree",
            "requisito", "experiencia", "conocimiento", "dominio de",
            "licencia", "certificacion", "certificación"
        )

        tiene_funciones = bool(
            funciones or any(x in plano for x in indicadores_funciones)
        )
        tiene_requisitos = bool(
            requisitos or any(x in plano for x in indicadores_requisitos)
        )

        if not tiene_funciones:
            alerta("MEDIO", "funciones",
                   "No se identificaron responsabilidades ni tareas concretas.")
        if not tiene_requisitos:
            alerta("MEDIO", "requisitos",
                   "No se identificaron requisitos o cualificaciones concretas.")

        if len(cuerpo.strip()) < 250:
            alerta("MEDIO", "descripcion",
                   "La descripción es muy breve. Comprobar que se haya copiado completa.")

        # 8. Duplicados
        key_title = norm(titulo) + "|" + norm(empresa)
        if key_title.strip("|"):
            if key_title in indice_titulo:
                alerta("ALTO", "posible_duplicado",
                       "Título y empresa coinciden con la ficha " +
                       str(indice_titulo[key_title]) + ".")
            else:
                indice_titulo[key_title] = numero

        norm_url = url.rstrip("/").lower()
        if norm_url:
            if norm_url in indice_url:
                alerta("ALTO", "posible_duplicado_url",
                       "El enlace coincide con la ficha " +
                       str(indice_url[norm_url]) + ".")
            else:
                indice_url[norm_url] = numero

        niveles_revision = ("ALTO", "MEDIO")
        estado = "REVISAR" if any(
            x["nivel"] in niveles_revision for x in hallazgos
        ) else "SIN_ALERTAS"

        resultados.append({
            "numero": numero,
            "titulo": titulo,
            "empresa": empresa,
            "url": url,
            "estado_auditoria": estado,
            "hallazgos": hallazgos
        })

    return resultados
'''

copia = archivo.with_name(
    "bot_vacantes_latam_respaldo_" +
    datetime.now().strftime("%Y%m%d_%H%M%S") + ".py"
)
shutil.copy2(archivo, copia)

actualizado = original[:inicio] + nueva_funcion + original[fin:]

temporal = archivo.with_name("bot_vacantes_latam_temporal.py")
temporal.write_text(actualizado, encoding="utf-8")

try:
    py_compile.compile(str(temporal), doraise=True)
    temporal.replace(archivo)
    py_compile.compile(str(archivo), doraise=True)
except Exception as e:
    if temporal.exists():
        temporal.unlink()
    shutil.copy2(copia, archivo)
    print("ERROR: La reparación no se aplicó. Se restauró el original.")
    print(e)
    sys.exit(1)

print("REPARACION APLICADA CORRECTAMENTE")
print("Respaldo:", copia.name)
print("Archivo actualizado:", archivo.name)
print("Compilación Python: CORRECTA")
print("No se modificó vacantes.json ni se publicó el sitio.")
