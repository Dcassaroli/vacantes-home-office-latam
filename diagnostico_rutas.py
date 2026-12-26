from pathlib import Path

root = Path(".")
dist = root / "dist"
terms = [
    "4 recursos gratuitos para mejorar tu perfil",
    "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027",
    "como-hacer-curriculum-formato-ats-trabajo-remoto"
]

print("\n========== 1. HTML DEL ARTICULO ==========")
found = False
if dist.exists():
    for path in dist.rglob("*.html"):
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if any(term in content for term in terms):
            found = True
            print("\nARCHIVO:", path)
            lines = content.splitlines()
            for i, line in enumerate(lines):
                if any(term in line for term in terms):
                    print(f"Linea {i+1}: {line.strip()[:700]}")
                if 'href="/articulos/' in line or 'href="/blog/' in line or 'href="/empleos/' in line:
                    print(f"Enlace {i+1}: {line.strip()[:700]}")
                if "alison.com" in line.lower():
                    print(f"Alison {i+1}: {line.strip()[:900]}")
if not found:
    print("No se encontro el articulo por su contenido en dist.")

print("\n========== 2. RUTAS EN BUILD.PY ==========")
build = root / "build.py"
if build.exists():
    lines = build.read_text(encoding="utf-8", errors="replace").splitlines()
    keywords = ["articulo", "blog", "empleos", "output", "dist"]
    for i, line in enumerate(lines):
        if any(word in line.lower() for word in keywords):
            start = max(0, i-2)
            end = min(len(lines), i+3)
            print(f"\n--- Lineas {start+1}-{end} ---")
            for j in range(start, end):
                print(f"{j+1}: {lines[j]}")
else:
    print("No se encontro build.py")

print("\n========== 3. RUTAS REALES EN DIST ==========")
if dist.exists():
    for path in sorted(dist.rglob("index.html")):
        print(path)
else:
    print("No existe dist.")

print("\n========== FIN ==========")