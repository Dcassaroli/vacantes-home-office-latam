from pathlib import Path
import json
import re

dist = Path("dist")
invalidos = {"LATAM", "Toda LATAM", "Centroamérica", "Global"}

total = 0
con_paises = 0
sin_paises = 0
errores = []
muestras = {}

for archivo in dist.rglob("*.html"):
    html = archivo.read_text(encoding="utf-8-sig")

    bloques = re.findall(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.I | re.S
    )

    for bloque in bloques:
        try:
            datos = json.loads(bloque)
        except json.JSONDecodeError as e:
            errores.append(f"{archivo}: JSON inválido: {e}")
            continue

        elementos = datos if isinstance(datos, list) else [datos]

        for elemento in elementos:
            if not isinstance(elemento, dict):
                continue

            if elemento.get("@type") != "JobPosting":
                continue

            total += 1
            requisitos = elemento.get("applicantLocationRequirements", [])

            if requisitos:
                con_paises += 1
            else:
                sin_paises += 1

            for requisito in requisitos:
                if isinstance(requisito, dict):
                    nombre = requisito.get("name", "")
                    if nombre in invalidos:
                        errores.append(
                            f"{archivo}: país regional incorrecto: {nombre}"
                        )

            nombre_archivo = archivo.as_posix()
            if any(slug in nombre_archivo for slug in [
                "marketing-digital-deborah-salas-lopez",
                "corrector-ingles-especialista-word-verbalia-solutions",
                "customer-service-representative-omnie",
                "data-entry-dermocosmetica-tims",
            ]):
                muestras[nombre_archivo] = requisitos

print("\n--- AUDITORÍA JSON-LD ---")
print("JobPosting encontrados:", total)
print("Con países concretos:", con_paises)
print("Sin restricciones de países:", sin_paises)
print("Errores encontrados:", len(errores))

for error in errores:
    print("ERROR:", error)

print("\n--- FICHAS DE CONTROL ---")
for archivo, requisitos in muestras.items():
    print(archivo)
    print("  applicantLocationRequirements:", requisitos)

if total == 0:
    print("\nADVERTENCIA: No se encontraron objetos JobPosting.")
