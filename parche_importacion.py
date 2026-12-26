from pathlib import Path
import re

p = Path("bot_vacantes_latam.py")
s = p.read_text(encoding="utf-8-sig")

if "def extraer_multiples(texto):" in s:
    raise SystemExit("El importador múltiple ya existe.")

# Insertar separador y extractor múltiple.
pos = s.index("def cargar_vacantes():")
parser = '''
def extraer_multiples(texto):
    partes = re.split(r"(?m)^[ \\\\t]*(https?://\\\\S+)[ \\\\t]*$", texto.strip())
    jobs = []
    for i in range(1, len(partes), 2):
        cuerpo, url = partes[i - 1].strip(), partes[i].strip()
        lineas = [x.strip() for x in cuerpo.splitlines() if x.strip()]
        if len(lineas) < 2:
            continue
        titulo = re.sub(r"^\\\\d+[).]\\\\s*", "", lineas[0]).strip()
        empresa = lineas[1].strip()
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
s = s[:pos] + parser + s[pos:]

# Estado de fichas pendientes.
s = s.replace(
    "        self.current = {}\\n",
    "        self.current = {}\\n        self.extracted_jobs = []\\n        self.job_index = 0\\n",
    1
)

# Botones de navegación.
line = '        ttk.Button(left, text="Extraer datos", command=self.extraer_datos).pack(anchor="e")'
if line not in s:
    raise SystemExit("No se encontró el botón Extraer datos. Sin cambios guardados.")
s = s.replace(line, line + '''
        nav = ttk.Frame(left)
        nav.pack(fill="x", pady=4)
        ttk.Button(nav, text="Anterior", command=self.anterior).pack(side="left")
        ttk.Button(nav, text="Siguiente", command=self.siguiente).pack(side="left", padx=5)
        self.nav_label = StringVar(value="Sin fichas")
        ttk.Label(nav, textvariable=self.nav_label).pack(side="left", padx=8)
''', 1)

# Sustituir método de extracción.
a = s.index("    def extraer_datos(self):")
b = s.index("    def agregar(self):", a)
methods = '''    def extraer_datos(self):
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
            self.nav_label.set("Extracción individual")
            self.status.set("No se detectaron URLs en líneas independientes.")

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
            messagebox.showerror("JSON inválido", str(e))
            return False

    def anterior(self):
        if self.extracted_jobs and self.job_index > 0 and self.guardar_ficha_editada():
            self.job_index -= 1
            self.mostrar_ficha()

    def siguiente(self):
        if self.extracted_jobs and self.job_index < len(self.extracted_jobs) - 1 and self.guardar_ficha_editada():
            self.job_index += 1
            self.mostrar_ficha()

'''
s = s[:a] + methods + s[b:]

# Al agregar, retirar la ficha actual y mostrar la siguiente.
lines = s.splitlines(keepends=True)
for i, line in enumerate(lines):
    if 'messagebox.showinfo("Agregada"' in line:
        addition = '''            if self.extracted_jobs:
                self.extracted_jobs.pop(self.job_index)
                if self.extracted_jobs:
                    self.job_index = min(self.job_index, len(self.extracted_jobs) - 1)
                    self.mostrar_ficha()
                else:
                    self.current = {}
                    self.editor.delete("1.0", END)
                    self.nav_label.set("Importación completada")
'''
        lines.insert(i + 1, addition)
        break
else:
    raise SystemExit("No se encontró el aviso de ficha agregada. Sin cambios guardados.")

s = "".join(lines)
compile(s, str(p), "exec")
p.write_text(s, encoding="utf-8")
print("Parche instalado y sintaxis correcta.")
