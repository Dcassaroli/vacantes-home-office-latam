import json
import re
import shutil
import unicodedata
from pathlib import Path

ARCHIVO = Path("data/vacantes.json")
RESPALDO = Path("data/vacantes.json.bak")

TEXTO_LATAM = "Aplica para México y todo LATAM"
TEXTO_NO_ESPECIFICADO = "Información no especificada por la empresa o reclutador"

VALORES_VACIOS = {
    "", "-", "n/a", "na", "no especificado", "no especificada",
    "sin especificar", "a convenir", "por definir", "no disponible"
}

PAISES_ESPECIFICOS = (
    "mexico", "colombia", "argentina", "chile", "peru", "ecuador",
    "venezuela", "uruguay", "paraguay", "bolivia", "panama",
    "costa rica", "guatemala", "honduras", "el salvador", "nicaragua",
    "republica dominicana", "puerto rico", "espana", "estados unidos", "usa", "eeuu", "brasil"
)


def normalizar(texto: str) -> str:
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sin_acentos.strip().lower())


def es_solo_latam(texto: str) -> bool:
    norm = normalizar(texto)
    tiene_latam = ("latam" in norm) or ("latinoamerica" in norm)
    tiene_pais = any(p in norm for p in PAISES_ESPECIFICOS)
    return tiene_latam and not tiene_pais


def actualizar_vacante(vacante: dict) -> tuple[int, int, int]:
    cambios_ubicacion = 0
    cambios_paises = 0
    cambios_campos = 0

    # 1. Campo 'ubicacion' (texto)
    if "ubicacion" in vacante and isinstance(vacante["ubicacion"], str):
        if es_solo_latam(vacante["ubicacion"]):
            vacante["ubicacion"] = TEXTO_LATAM
            cambios_ubicacion += 1

    # 2. Campo 'paises' (lista)
    if "paises" in vacante and isinstance(vacante["paises"], list):
        paises_norm = [normalizar(str(p)) for p in vacante["paises"] if str(p).strip()]
        if paises_norm and all(("latam" in p or "latinoamerica" in p) for p in paises_norm):
            vacante["paises"] = ["México", "LATAM"]
            cambios_paises += 1

    # 3. Campos faltantes o vacíos: salario y horario
    for clave in ("salario", "horario"):
        valor = vacante.get(clave)
        if valor is None or (isinstance(valor, str) and normalizar(valor) in VALORES_VACIOS):
            vacante[clave] = TEXTO_NO_ESPECIFICADO
            cambios_campos += 1

    return cambios_ubicacion, cambios_paises, cambios_campos


def main():
    if not ARCHIVO.exists():
        print(f"No se encontró {ARCHIVO}")
        return

    shutil.copy2(ARCHIVO, RESPALDO)

    with ARCHIVO.open("r", encoding="utf-8") as f:
        datos = json.load(f)

    lista = datos if isinstance(datos, list) else datos.get("vacantes", [])

    total_u = 0
    total_p = 0
    total_c = 0

    for vacante in lista:
        if isinstance(vacante, dict):
            u, p, c = actualizar_vacante(vacante)
            total_u += u
            total_p += p
            total_c += c

    with ARCHIVO.open("w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)

    print(f"Respaldo guardado en: {RESPALDO}")
    print(f"Ubicaciones (texto) actualizadas: {total_u}")
    print(f"Listas de países actualizadas a ['México', 'LATAM']: {total_p}")
    print(f"Campos faltantes/vacíos completados (salario/horario): {total_c}")


if __name__ == "__main__":
    main()