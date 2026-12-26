from pathlib import Path
import shutil

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8-sig")

inicio = s.index("    # Horario: conservar días, horas y zona horaria de la fuente.")
fin = s.index("    return job", inicio)

nuevo = '''    # Horario: conservar días, horas y zona horaria de la fuente.
    m_horario = re.search(
        r"(lunes\\\\s+a\\\\s+viernes\\\\s+de\\\\s+\\\\d{1,2}(?::\\\\d{2})?\\\\s*(?:am|pm)?"
        r"\\\\s+a\\\\s+\\\\d{1,2}(?::\\\\d{2})?\\\\s*(?:am|pm)?"
        r"\\\\s*(?:EST|CST|PST|AST|GMT|UTC)?)",
        texto, flags=re.I
    )
    if m_horario:
        job["horario"] = re.sub(r"\\\\s+", " ", m_horario.group(1)).strip(" .,\\\\n")
    elif re.search(r"turnos rotativos|rotating shifts", plano):
        job["horario"] = "Turnos rotativos"

'''

backup = p.with_suffix(".py.bak_horario")
shutil.copy2(p, backup)

s = s[:inicio] + nuevo + s[fin:]
p.write_text(s, encoding="utf-8")

compile(s, str(p), "exec")
print("Horario corregido. Respaldo:", backup.name)
