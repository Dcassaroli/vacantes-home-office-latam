import json
import re
import ssl
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ARCHIVO_JSON = Path("data/vacantes.json")
ARCHIVO_REPORTE = Path("reporte_enlaces.txt")
TIMEOUT = 12
MAX_HILOS = 10

FRASES_CERRADA = [
    "no longer accepting",
    "job has expired",
    "position has been filled",
    "no longer available",
    "job is closed",
    "this job is no longer",
    "vacante cerrada",
    "ya no está disponible",
    "oferta ha caducado",
    "ya no acepta solicitudes",
    "puesto cubierto",
    "expired job",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-MX,es;q=0.9,en;q=0.8",
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

REGEX_URL = re.compile(r"https?://[^\s\"'<>]+")


def obtener_campo(item, opciones, default=""):
    for clave in opciones:
        if clave in item and item[clave]:
            return str(item[clave]).strip()
    return default


def extraer_url(obj):
    """Busca recursivamente la primera URL http(s) dentro del objeto de la vacante."""
    if isinstance(obj, str):
        match = REGEX_URL.search(obj)
        if match:
            return match.group(0).rstrip(".,);]")
    elif isinstance(obj, dict):
        # Prioriza claves que suelen contener el enlace de postulación
        for clave, valor in obj.items():
            if any(k in clave.lower() for k in ("url", "link", "enlace", "aplica", "postul", "web")):
                encontrada = extraer_url(valor)
                if encontrada:
                    return encontrada
        # Si no, busca en el resto de los campos
        for valor in obj.values():
            encontrada = extraer_url(valor)
            if encontrada:
                return encontrada
    elif isinstance(obj, list):
        for elem in obj:
            encontrada = extraer_url(elem)
            if encontrada:
                return encontrada
    return ""


def revisar_vacante(idx, vacante):
    titulo = obtener_campo(vacante, ["titulo", "title", "puesto", "nombre"], f"Vacante #{idx + 1}")
    empresa = obtener_campo(vacante, ["empresa", "company", "compania"], "Sin empresa")
    url = extraer_url(vacante)

    if not url:
        texto_completo = json.dumps(vacante, ensure_ascii=False)
        if "@" in texto_completo:
            return ("CORREO", titulo, empresa, "", "Postulación por correo (no requiere validación web)")
        return ("SIN_URL", titulo, empresa, "", "No se encontró enlace en el JSON")

    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=SSL_CTX) as resp:
            status = resp.getcode()
            contenido = resp.read(150_000).decode("utf-8", errors="ignore").lower()

            for frase in FRASES_CERRADA:
                if frase in contenido:
                    return ("CERRADA", titulo, empresa, url, f"Detectado texto: '{frase}'")

            return ("ACTIVA", titulo, empresa, url, f"HTTP {status}")

    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return ("CAIDA", titulo, empresa, url, f"HTTP {e.code} (No existe)")
        elif e.code in (403, 429):
            return ("REVISAR_MANUAL", titulo, empresa, url, f"HTTP {e.code} (Bloqueo anti-bot)")
        else:
            return ("ERROR", titulo, empresa, url, f"HTTP {e.code}")
    except Exception as e:
        return ("ERROR", titulo, empresa, url, f"Error de conexión: {type(e).__name__}")


def main():
    if not ARCHIVO_JSON.exists():
        print(f"No se encontró el archivo: {ARCHIVO_JSON}")
        return

    with open(ARCHIVO_JSON, "r", encoding="utf-8-sig") as f:
        datos = json.load(f)

    vacantes = datos if isinstance(datos, list) else datos.get("vacantes", [])
    print(f"Revisando {len(vacantes)} vacantes en {ARCHIVO_JSON}...\n")

    resultados = []
    with ThreadPoolExecutor(max_workers=MAX_HILOS) as executor:
        futuros = [executor.submit(revisar_vacante, i, v) for i, v in enumerate(vacantes)]
        for futuro in as_completed(futuros):
            resultados.append(futuro.result())

    orden = {"CAIDA": 0, "CERRADA": 1, "ERROR": 2, "REVISAR_MANUAL": 3, "SIN_URL": 4, "CORREO": 5, "ACTIVA": 6}
    resultados.sort(key=lambda x: orden.get(x[0], 99))

    conteo = {k: 0 for k in orden}
    lineas_reporte = []

    for estado, titulo, empresa, url, detalle in resultados:
        conteo[estado] += 1
        if estado not in ("ACTIVA", "CORREO"):
            linea = f"[{estado}] {titulo} ({empresa}) -> {detalle}\n  URL: {url}\n"
            print(linea)
            lineas_reporte.append(linea)

    resumen = (
        "\n--- RESUMEN ---\n"
        f"Activas:        {conteo['ACTIVA']}\n"
        f"Por correo:     {conteo['CORREO']}\n"
        f"Caídas (404):   {conteo['CAIDA']}\n"
        f"Cerradas:       {conteo['CERRADA']}\n"
        f"Revisar manual: {conteo['REVISAR_MANUAL']} (LinkedIn/Indeed suelen bloquear scripts)\n"
        f"Otros errores:  {conteo['ERROR']}\n"
        f"Sin URL:        {conteo['SIN_URL']}\n"
    )
    print(resumen)

    with open(ARCHIVO_REPORTE, "w", encoding="utf-8") as f:
        f.write("REPORTE DE VACANTES A REVISAR\n=============================\n\n")
        f.writelines(lineas_reporte)
        f.write(resumen)

    print(f"Reporte guardado en: {ARCHIVO_REPORTE}")


if __name__ == "__main__":
    main()