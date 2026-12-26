from pathlib import Path
import re, shutil

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8")
shutil.copy2(p, p.with_name("bot_vacantes_latam.py.pre_urls.bak"))

nuevo = r'''def extraer_multiples(texto):
    patron = re.compile(r"https?://[^\s<>\"']+")
    coincidencias = list(patron.finditer(texto))
    jobs = []
    anterior = 0

    for m in coincidencias:
        cuerpo = texto[anterior:m.start()].strip()
        url = m.group().rstrip(".,;:!?)\]}")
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
        jobs.append(job)

    return jobs
'''

patron_funcion = r"(?ms)^def extraer_multiples\(texto\):.*?(?=^def |\Z)"
s2, n = re.subn(patron_funcion, lambda _: nuevo + "\n\n", s, count=1)

if n != 1:
    raise SystemExit("ERROR: no se encontró la función extraer_multiples.")

p.write_text(s2, encoding="utf-8")
print("Parche aplicado. Respaldo creado:", p.with_name("bot_vacantes_latam.py.pre_urls.bak"))
