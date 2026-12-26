from pathlib import Path
import shutil

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8-sig")

inicio = s.index("    # Horario: conservar días, horas y zona horaria de la fuente.")
fin = s.index("    return job", inicio)

nuevo = r'''    # Horario: conservar días, horas y zona horaria de la fuente.
    m_horario = re.search(
        r"(?:de\s+)?lunes\s+a\s+viernes\s+de\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s+a\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?\s*(?:EST|CST|PST|AST|GMT|UTC)?",
        texto, flags=re.I
    )
    if m_horario:
        job["horario"] = re.sub(r"\s+", " ", m_horario.group(0)).strip(" .,")
    elif re.search(r"turnos rotativos|rotating shifts", plano):
        job["horario"] = "Turnos rotativos"

'''

backup = p.with_suffix(".py.bak_horario2")
shutil.copy2(p, backup)
s = s[:inicio] + nuevo + s[fin:]
p.write_text(s, encoding="utf-8")
compile(s, str(p), "exec")
print("Corrección aplicada. Respaldo:", backup.name)
