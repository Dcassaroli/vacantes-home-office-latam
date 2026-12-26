import json
import shutil
from pathlib import Path
from datetime import datetime

archivo = Path("data/articulos.json")
slug = "como-evitar-estafas-trabajo-remoto-latam"

with archivo.open("r", encoding="utf-8") as f:
    datos = json.load(f)

def buscar(obj):
    if isinstance(obj, dict):
        if obj.get("slug") == slug:
            return obj
        for v in obj.values():
            r = buscar(v)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = buscar(v)
            if r is not None:
                return r
    return None

art = buscar(datos)
if not art:
    raise SystemExit("ERROR: artículo no encontrado.")

original = art["contenido_html"]

inicio = original.find("<h2>1.")
if inicio == -1:
    inicio = original.find("<h2>1 ")

segundo = original.find("<h2>5.", inicio)
if inicio == -1 or segundo == -1:
    raise SystemExit("ERROR: No se identificaron los apartados 1 y 5. No se modificó nada.")

nuevo = """<h2>1. Ninguna empresa legítima te pide dinero para contratarte</h2>
<p>Si una supuesta vacante te solicita realizar un depósito para comprar equipo, pagar un curso de capacitación obligatorio, activar una cuenta bancaria o liberar un pago retenido por dar <em>likes</em> en redes sociales, <strong>es una señal clara de alerta y podría tratarse de una estafa</strong>.</p>
<p>En los procesos de contratación legítimos no deberían exigirte pagos para conseguir el puesto, desbloquear supuestas ganancias o recibir tu salario. Si te solicitan dinero, detén el proceso y verifica la información por canales independientes.</p>

<h2>2. Desconfía de ofertas anónimas exclusivamente por WhatsApp o Telegram</h2>
<p>Las empresas y agencias de reclutamiento formales suelen proporcionar información que permite identificar quién contrata, qué funciones tiene el puesto y cuáles son las condiciones laborales.</p>
<p>Una conversación por WhatsApp o Telegram no demuestra por sí sola que una oferta sea fraudulenta, pero tampoco confirma que sea legítima. Comprueba la identidad del reclutador, busca información independiente sobre la empresa y verifica que el proceso de selección exista realmente.</p>

<h2>3. Verifica el dominio oficial de la empresa</h2>
<p>Antes de llenar un formulario, busca el nombre de la compañía y entra directamente a su sección de <em>Careers</em>, <em>Jobs</em> o <em>Trabaja con nosotros</em>. Comprueba que la vacante aparezca en sus canales oficiales y que los datos de contacto coincidan.</p>
<p>Ten cuidado con páginas que imitan el nombre de empresas conocidas, dominios con pequeñas variaciones ortográficas y formularios que solicitan información personal sin explicar quién la recopila ni para qué la utilizará.</p>
<p>Que una página tenga apariencia profesional o utilice un correo corporativo no garantiza por sí solo que el proceso sea auténtico.</p>

<h2>4. Protege tus datos sensibles al inicio del proceso</h2>
<p>Para una primera postulación normalmente basta con tu currículum (CV), correo electrónico y teléfono de contacto.</p>
<p>Evita enviar fotografías de tu identificación oficial por ambos lados, comprobantes de domicilio, contraseñas, códigos de acceso o datos bancarios durante las primeras etapas del proceso.</p>
<p>Si una empresa necesita documentación adicional para formalizar una contratación, primero verifica su identidad, confirma que existe una oferta laboral legítima y utiliza únicamente canales oficiales y seguros.</p>

"""

art["contenido_html"] = original[:inicio] + nuevo + original[segundo:]

respaldo = archivo.with_name(
    archivo.name + ".backup_correccion_" + datetime.now().strftime("%Y%m%d_%H%M%S")
)
shutil.copy2(archivo, respaldo)

with archivo.open("w", encoding="utf-8") as f:
    json.dump(datos, f, ensure_ascii=False, indent=2)
    f.write("\n")

with archivo.open("r", encoding="utf-8") as f:
    comprobacion = json.load(f)

art_verificado = buscar(comprobacion)
assert "es una señal clara de alerta" in art_verificado["contenido_html"]
assert "marcamos claramente cada publicación" not in art_verificado["contenido_html"]

print("CORRECCION APLICADA CORRECTAMENTE")
print("Campo modificado: contenido_html")
print("Apartados 1 al 4: actualizados")
print("Apartados posteriores: conservados")
print("Respaldo:", respaldo)
