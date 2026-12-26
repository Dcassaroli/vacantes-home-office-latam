import json
import shutil
from pathlib import Path

raiz = Path(".")
archivo_json = raiz / "data" / "articulos.json"
archivo_tpl = raiz / "templates" / "articulo.html"

slug_objetivo = "como-evitar-estafas-trabajo-remoto-latam"
descripcion = (
    "Detecta falsas ofertas de home office, tareas fraudulentas y solicitudes "
    "de dinero. Aprende a verificar empresas y proteger tus datos."
)

if len(descripcion) > 155:
    raise SystemExit("ERROR: la descripción supera los 155 caracteres.")

# Leer y validar JSON
articulos = json.loads(archivo_json.read_text(encoding="utf-8"))
objetivos = [a for a in articulos if a.get("slug") == slug_objetivo]

if len(objetivos) != 1:
    raise SystemExit("ERROR: no se encontró exactamente un artículo objetivo.")

articulo = objetivos[0]

if articulo.get("imagen") != "/static/portada-estafas.jpg":
    raise SystemExit("ERROR: la imagen del artículo no coincide con la esperada.")

# Leer plantilla
contenido = archivo_tpl.read_text(encoding="utf-8-sig")

bloque_head = '''{% extends "base.html" %}

{% block extra_head %}
{% if art.slug == "como-evitar-estafas-trabajo-remoto-latam" and art.imagen %}
  <meta property="og:image" content="{{ site_url }}{{ art.imagen }}">
  <meta property="og:image:alt" content="{{ art.titulo }}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{{ site_url }}{{ art.imagen }}">
  <meta name="twitter:image:alt" content="{{ art.titulo }}">
{% endif %}
{% endblock %}

'''

if "{% block extra_head %}" not in contenido:
    if not contenido.startswith('{% extends "base.html" %}'):
        raise SystemExit("ERROR: no se reconoce el inicio de articulo.html.")

    contenido = contenido.replace(
        '{% extends "base.html" %}\n',
        bloque_head,
        1
    )
else:
    raise SystemExit("ERROR: articulo.html ya contiene extra_head; no se modificó.")

ancla = '    <h1>{{ art.titulo }}</h1>\n'
imagen_html = '''    <h1>{{ art.titulo }}</h1>
    {% if art.slug == "como-evitar-estafas-trabajo-remoto-latam" and art.imagen %}
    <img
      src="{{ art.imagen }}"
      alt="{{ art.titulo }}"
      loading="eager"
      fetchpriority="high"
      style="display:block;width:100%;height:auto;max-height:440px;object-fit:cover;border-radius:12px;margin:20px 0;"
    >
    {% endif %}
'''

if contenido.count(ancla) != 1:
    raise SystemExit("ERROR: no se encontró exactamente el lugar para insertar la portada.")

contenido = contenido.replace(ancla, imagen_html, 1)

# Crear respaldos
respaldo_json = archivo_json.with_name("articulos.json.backup_20261225_portada")
respaldo_tpl = archivo_tpl.with_name("articulo.html.backup_20261225_portada")

if respaldo_json.exists() or respaldo_tpl.exists():
    raise SystemExit("ERROR: ya existe un respaldo con ese nombre. No se sobrescribió.")

shutil.copy2(archivo_json, respaldo_json)
shutil.copy2(archivo_tpl, respaldo_tpl)

try:
    # Actualizar únicamente la descripción del artículo objetivo
    articulo["descripcion"] = descripcion

    temporal_json = archivo_json.with_suffix(".json.tmp")
    temporal_json.write_text(
        json.dumps(articulos, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

    json.loads(temporal_json.read_text(encoding="utf-8"))
    temporal_json.replace(archivo_json)

    archivo_tpl.write_text(contenido, encoding="utf-8")

    # Verificaciones
    json_final = json.loads(archivo_json.read_text(encoding="utf-8"))
    final = next(a for a in json_final if a.get("slug") == slug_objetivo)
    tpl_final = archivo_tpl.read_text(encoding="utf-8")

    assert final["descripcion"] == descripcion
    assert len(final["descripcion"]) <= 155
    assert 'property="og:image"' in tpl_final
    assert 'name="twitter:image"' in tpl_final
    assert 'src="{{ art.imagen }}"' in tpl_final
    assert archivo_json.exists() and archivo_tpl.exists()

    print("CAMBIOS APLICADOS CORRECTAMENTE")
    print(f"Descripción SEO: {len(descripcion)} caracteres")
    print(f"Imagen: {final['imagen']}")
    print("Metadatos Open Graph: presentes")
    print("Metadatos Twitter Card: presentes")
    print("Portada dentro del artículo: configurada")
    print(f"Respaldo JSON: {respaldo_json}")
    print(f"Respaldo plantilla: {respaldo_tpl}")

except Exception:
    shutil.copy2(respaldo_json, archivo_json)
    shutil.copy2(respaldo_tpl, archivo_tpl)
    raise