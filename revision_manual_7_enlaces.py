import csv
import json
import webbrowser
from pathlib import Path

datos = json.loads(
    Path("data/vacantes.json").read_text(encoding="utf-8")
)

objetivos = {
    "gestor-de-cobranza-atrato",
    "help-desk-representative-globaltize",
    "ejecutivo-prospeccion-comercial-b2b-implemental-systems",
    "customer-support-representative-latam-jove",
    "customer-support-engineer-tier-1-windows-jumpcloud",
    "data-entry-clerk-remote-qasar-al-murjan-mexico",
    "copywriter-loyalty-revolut",
}

resultados = []

for v in datos:
    if v.get("slug") not in objetivos:
        continue

    url = (v.get("enlace_aplicacion") or v.get("enlace") or "").strip()
    if not url:
        continue

    print("\n" + "=" * 70)
    print("EMPRESA:", v.get("empresa"))
    print("VACANTE:", v.get("titulo"))
    print("URL:", url)
    print("=" * 70)

    webbrowser.open(url, new=2)

    print("\nRevisa la página que se abrió.")
    print("A = Oferta activa y permite postularse")
    print("C = Oferta cerrada o eliminada")
    print("R = Redirige a otra página")
    print("B = Bloqueada, pide iniciar sesión o no permite comprobar")
    print("N = No se pudo determinar")

    while True:
        estado = input("Resultado (A/C/R/B/N): ").strip().upper()
        if estado in {"A", "C", "R", "B", "N"}:
            break
        print("Opción no válida. Escribe A, C, R, B o N.")

    nota = input("Observación (Enter si no hay): ").strip()

    resultados.append({
        "empresa": v.get("empresa"),
        "slug": v.get("slug"),
        "titulo": v.get("titulo"),
        "url": url,
        "resultado_manual": estado,
        "observacion": nota,
    })

    print("Resultado guardado en memoria.")

salida = Path("revision_manual_7_enlaces.csv")

with salida.open("w", newline="", encoding="utf-8-sig") as f:
    campos = [
        "empresa", "slug", "titulo", "url",
        "resultado_manual", "observacion"
    ]
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(resultados)

print("\n" + "=" * 70)
print("REVISIÓN TERMINADA")
print("Vacantes revisadas:", len(resultados))
print("Reporte:", salida.resolve())
print("No se modificó data/vacantes.json.")
