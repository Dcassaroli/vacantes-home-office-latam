from pathlib import Path

p = Path("dist/blog/como-evitar-estafas-trabajo-remoto-latam/index.html")
html = p.read_text(encoding="utf-8")

checks = {
    "Nueva advertencia sobre pagos": "es una señal clara de alerta" in html,
    "Corrección sobre WhatsApp y Telegram": "tampoco confirma que sea legítima" in html,
    "Eliminada afirmación de verificación": "marcamos claramente cada publicación" not in html,
    "Apartado 5 conservado": "<h2>5." in html,
    "Imagen del artículo": "portada-estafas.jpg" in html,
    "Open Graph": 'property="og:image"' in html,
    "Twitter Card": 'name="twitter:card"' in html,
}

for nombre, ok in checks.items():
    print(f"[{'OK' if ok else 'ERROR'}] {nombre}")

print(f"\nResultado: {sum(checks.values())}/{len(checks)} comprobaciones correctas.")

if not all(checks.values()):
    raise SystemExit("AUDITORÍA FALLIDA")
