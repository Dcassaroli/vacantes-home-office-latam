import json
import shutil
import subprocess
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path

ARCHIVO = Path("data/articulos.json")
SLUG = "como-evitar-estafas-trabajo-remoto-latam"
DIRECTORIO_DIST = Path("dist")

NUEVA_DESCRIPCION = (
    "Aprende a reconocer falsas ofertas de home office, estafas por "
    "WhatsApp y Telegram, falsas tareas y solicitudes de dinero. "
    "Incluye pasos para verificar empresas y proteger tus datos."
)

NUEVO_CONTENIDO = r'''
<p>Buscar trabajo remoto puede abrir oportunidades en México y otros países de Latinoamérica, pero también exige precaución. Los estafadores aprovechan la necesidad de conseguir empleo para publicar vacantes falsas, hacerse pasar por reclutadores o prometer ingresos rápidos a cambio de depósitos y datos personales.</p>

<p>Esta guía reúne señales de alerta y pasos concretos para evaluar una oferta antes de postularte. Ninguna señal aislada permite juzgar todos los casos: lo importante es revisar el contexto, comprobar la identidad de quien contacta y no entregar dinero ni información sensible sin una razón legítima y verificable.</p>

<h2>1. Nunca pagues para conseguir un empleo</h2>
<p>Desconfía de cualquier proceso que condicione la contratación a un depósito, transferencia o pago previo. Algunas falsas ofertas solicitan dinero para supuestos trámites de selección, cursos obligatorios, exámenes, activación de cuentas, uniformes o equipos que nunca llegan.</p>

<p>También son frecuentes los mensajes que aseguran que tienes un pago retenido y que debes abonar una cantidad para liberarlo. Una empresa seria debe explicar por escrito las condiciones de contratación y no utilizar pagos inesperados como requisito para entregarte un salario.</p>

<p>Hay situaciones legítimas en las que una persona compra sus propias herramientas para trabajar por cuenta propia, pero eso es distinto de pagar a un supuesto empleador para obtener una vacante. Si te presionan para transferir dinero a una persona, billetera digital o cuenta sin relación verificable con la empresa, detén el proceso.</p>

<h2>2. Identifica las falsas tareas, los likes y las comisiones</h2>
<p>Una modalidad de fraude comienza con una propuesta sencilla: dar likes, seguir cuentas, calificar productos, ver videos o completar pequeñas tareas desde el teléfono. Al principio pueden mostrar ganancias ficticias o incluso entregar un pago pequeño para generar confianza.</p>

<p>Después solicitan depósitos para desbloquear nuevas tareas, subir de nivel, completar paquetes o retirar un supuesto saldo acumulado. En ocasiones llaman a esos depósitos «recargas», «inversiones» o «comisiones reembolsables».</p>

<p><strong>No transfieras dinero para poder cobrar por un trabajo.</strong> Si la plataforma exige que pagues para liberar tus ganancias o continuar realizando tareas, es una señal de alerta grave. No compartas códigos de verificación ni permitas que otra persona controle tu cuenta bancaria o billetera digital.</p>

<h2>3. Comprueba la empresa y la identidad del reclutador</h2>
<p>Antes de enviar tu currículum, busca la empresa por separado y no dependas únicamente del enlace que te envió el supuesto reclutador. Comprueba lo siguiente:</p>

<ul>
<li><strong>Sitio oficial:</strong> escribe la dirección de la empresa por tu cuenta y localiza su sección de empleo o carreras.</li>
<li><strong>Vacante:</strong> revisa si el puesto aparece también en el portal oficial de contratación o si la empresa puede confirmar que existe.</li>
<li><strong>Correo:</strong> compara el dominio del remitente con el dominio oficial. Un correo gratuito no demuestra por sí solo que exista fraude, pero merece una comprobación adicional.</li>
<li><strong>Reclutador:</strong> verifica su nombre y relación con la compañía mediante un canal de contacto publicado por la propia empresa.</li>
<li><strong>Enlaces:</strong> revisa cuidadosamente el dominio. Una dirección con letras cambiadas, palabras añadidas o dominios que imitan a una marca puede ser una suplantación.</li>
<li><strong>Condiciones:</strong> solicita información clara sobre funciones, remuneración, horario, modalidad, entidad contratante y etapas del proceso.</li>
</ul>

<p>Una página web profesional, un perfil en redes sociales o una dirección de correo corporativa no prueban por sí solos que una oferta sea auténtica. Del mismo modo, una primera conversación por WhatsApp o Telegram no significa automáticamente que sea una estafa. Lo importante es confirmar la identidad por una vía independiente.</p>

<h2>4. Desconfía de la presión y de las promesas poco realistas</h2>
<p>Presta atención si te aseguran que tienes el puesto sin revisar tu experiencia, prometen ingresos extraordinarios por tareas mínimas o exigen una respuesta inmediata para no perder una oportunidad supuestamente irrepetible.</p>

<p>Otras señales que justifican detenerse y verificar son:</p>

<ul>
<li>La descripción del puesto es vaga y no explica qué tareas realizarás.</li>
<li>No identifican claramente a la empresa o a la persona responsable de contratar.</li>
<li>Te piden mover dinero, recibir transferencias o comprar tarjetas de regalo.</li>
<li>Te solicitan instalar aplicaciones de acceso remoto sin una justificación laboral comprobable.</li>
<li>Te envían enlaces para iniciar sesión en servicios bancarios o cuentas personales.</li>
<li>La remuneración, las condiciones o la identidad del empleador cambian durante la conversación.</li>
</ul>

<h2>5. Protege tu currículum y tus documentos personales</h2>
<p>Para una primera postulación suele bastar con un currículum que incluya experiencia, habilidades y datos de contacto profesionales. Evita añadir información que no sea necesaria, como números completos de documentos oficiales, datos bancarios, contraseñas o fotografías de tarjetas.</p>

<p>Antes de compartir identificaciones, comprobantes de domicilio o información fiscal, confirma quién los solicita, para qué trámite se necesitan, cómo serán protegidos y si la solicitud corresponde a una etapa legítima de contratación. Algunas empresas sí necesitan documentación para formalizar una relación laboral; eso no significa que debas enviarla a un contacto cuya identidad no has comprobado.</p>

<p>Comparte documentos únicamente por canales oficiales y seguros. No envíes contraseñas, códigos de un solo uso ni códigos recibidos por SMS. Si te piden abrir una cuenta bancaria a nombre de otra persona, recibir dinero para reenviarlo o facilitar el acceso a tus cuentas, no continúes.</p>

<h2>6. Qué hacer si ya compartiste dinero o documentos</h2>
<p>Si sospechas que participaste en un proceso fraudulento, actúa cuanto antes. No pagues cantidades adicionales aunque te prometan recuperar lo perdido.</p>

<ol>
<li><strong>Detén el contacto:</strong> no realices más depósitos ni sigas instrucciones del supuesto reclutador.</li>
<li><strong>Contacta a tu banco o proveedor de pago:</strong> informa lo ocurrido inmediatamente, solicita que revisen la operación y pregunta si es posible bloquearla o iniciar una reclamación. No se puede garantizar la recuperación del dinero.</li>
<li><strong>Asegura tus cuentas:</strong> cambia las contraseñas afectadas desde un dispositivo confiable, activa la autenticación de dos factores y cierra sesiones desconocidas.</li>
<li><strong>Protege tu identidad:</strong> si compartiste documentos, consulta con las autoridades o instituciones correspondientes qué medidas preventivas puedes tomar en tu país.</li>
<li><strong>Conserva las pruebas:</strong> guarda conversaciones, correos, números telefónicos, direcciones web, comprobantes y datos de las cuentas receptoras.</li>
<li><strong>Denuncia:</strong> utiliza los canales oficiales de policía, fiscalía o protección al consumidor de tu país. Si estás en México, puedes consultar la información de la CONDUSEF cuando el caso involucre servicios financieros.</li>
</ol>

<p>No borres las conversaciones antes de guardar la evidencia. Si instalaste una aplicación por indicación del supuesto reclutador, desconecta el dispositivo de sesiones sospechosas, desinstala el programa y revisa la seguridad del equipo.</p>

<h2>7. Lista de comprobación antes de postularte</h2>
<p>Antes de enviar información o aceptar una oferta, revisa estos puntos:</p>

<ul>
<li>¿Puedo identificar a la empresa y encontrar su sitio oficial por mi cuenta?</li>
<li>¿La vacante y sus condiciones están descritas con claridad?</li>
<li>¿Puedo confirmar que el reclutador trabaja para esa empresa?</li>
<li>¿El proceso evita depósitos, pagos para liberar comisiones y transferencias sospechosas?</li>
<li>¿El enlace de postulación pertenece a un dominio legítimo?</li>
<li>¿Estoy compartiendo únicamente los datos necesarios para esta etapa?</li>
<li>¿Tengo por escrito las condiciones antes de aceptar una oferta?</li>
</ul>

<p>Si no puedes verificar varios de estos puntos, pausa la postulación. No tienes obligación de continuar una conversación que te genera dudas o en la que te presionan para actuar rápidamente.</p>

<h2>8. Preguntas frecuentes sobre estafas de trabajo remoto</h2>

<h3>¿Todas las ofertas que llegan por WhatsApp o Telegram son falsas?</h3>
<p>No. Algunas empresas y reclutadores utilizan aplicaciones de mensajería para comunicarse. Sin embargo, debes confirmar la identidad del contacto y la existencia de la vacante mediante canales independientes y oficiales.</p>

<h3>¿Una empresa con página web y correo corporativo es confiable?</h3>
<p>No necesariamente. Los sitios web y correos pueden ser falsificados o utilizados para suplantar a una compañía real. Comprueba el dominio, busca la vacante en el portal oficial y contacta a la empresa usando datos obtenidos de una fuente independiente.</p>

<h3>¿Es normal que me pidan documentos personales?</h3>
<p>Puede ser necesario entregar documentación durante la formalización de una contratación. Antes de hacerlo, verifica la identidad del empleador, la finalidad de la solicitud y el canal de recepción. No compartas contraseñas, códigos de seguridad ni información bancaria de acceso.</p>

<h3>¿Qué hago si me ofrecen dinero por dar likes o completar tareas?</h3>
<p>Investiga quién opera la plataforma y cuáles son sus condiciones. Si te solicitan depósitos, recargas o pagos para desbloquear tareas o retirar ganancias, no envíes dinero. Conserva los mensajes y reporta el caso por los canales oficiales de tu país.</p>

<h3>¿Las vacantes publicadas en este portal están garantizadas como legítimas?</h3>
<p>No. Vacantes Home Office LATAM recopila y organiza oportunidades para facilitar su consulta, pero no contrata, no representa a las empresas anunciantes y no puede garantizar que una oferta permanezca activa o libre de riesgos. Antes de compartir tus datos, verifica siempre la vacante y el proceso directamente con el empleador.</p>

<h2>Fuentes y recursos de orientación</h2>
<ul>
<li><a href="https://consumer.ftc.gov/articles/job-scams" target="_blank" rel="noopener noreferrer">Federal Trade Commission: información para reconocer estafas de empleo</a>.</li>
<li><a href="https://www.gob.mx/condusef" target="_blank" rel="noopener noreferrer">CONDUSEF: orientación e información para personas usuarias de servicios financieros en México</a>.</li>
</ul>

<h2>Encuentra oportunidades y postúlate con precaución</h2>
<p>Una búsqueda de empleo segura empieza por verificar cada oportunidad y proteger tu información. Consulta las <a href="/empleos/">vacantes de trabajo remoto disponibles en México y Latinoamérica</a>, revisa las condiciones de cada publicación y continúa el proceso únicamente a través de los canales oficiales del empleador.</p>

<p>También puedes consultar nuestra <a href="/blog/cursos-gratis-ingles-excel-cv-trabajo-remoto-2027/">ruta de recursos gratuitos para mejorar tu perfil profesional</a> y prepararte para futuras oportunidades.</p>
'''.strip()


def detener(mensaje):
    raise RuntimeError(mensaje)


if not ARCHIVO.exists():
    detener(f"No existe el archivo {ARCHIVO}")

with ARCHIVO.open("r", encoding="utf-8") as f:
    articulos = json.load(f)

if not isinstance(articulos, list):
    detener("La estructura raíz de articulos.json no es un array.")

if len(articulos) != 4:
    detener(f"Se esperaban 4 artículos y se encontraron {len(articulos)}.")

coincidencias = [a for a in articulos if a.get("slug") == SLUG]

if len(coincidencias) != 1:
    detener(f"El slug objetivo aparece {len(coincidencias)} veces.")

articulo = coincidencias[0]

campos_obligatorios = {
    "slug", "titulo", "descripcion", "categoria",
    "lectura", "fecha_publicacion", "contenido_html", "imagen"
}

if not campos_obligatorios.issubset(articulo.keys()):
    detener("El artículo no contiene todos los campos esperados.")

if len(NUEVO_CONTENIDO) < 8000:
    detener("El contenido nuevo no supera la longitud mínima de seguridad.")

# Guardar una copia de los otros tres artículos para comprobar que no cambian.
otros_antes = {
    a["slug"]: deepcopy(a)
    for a in articulos
    if a.get("slug") != SLUG
}

# Preservar los metadatos que no forman parte de la actualización editorial.
metadatos_protegidos = {
    campo: articulo[campo]
    for campo in ("slug", "titulo", "categoria", "fecha_publicacion", "imagen")
}

marca = datetime.now().strftime("%Y%m%d_%H%M%S")
backup = ARCHIVO.with_name(f"{ARCHIVO.name}.backup_{marca}")
temporal = ARCHIVO.with_name(f"{ARCHIVO.name}.tmp")

shutil.copy2(ARCHIVO, backup)
print(f"Respaldo creado: {backup}")

try:
    articulo["descripcion"] = NUEVA_DESCRIPCION
    articulo["lectura"] = "8 min"
    articulo["contenido_html"] = NUEVO_CONTENIDO

    # Comprobar que los otros artículos siguen idénticos.
    otros_despues = {
        a["slug"]: a
        for a in articulos
        if a.get("slug") != SLUG
    }

    if otros_despues != otros_antes:
        detener("Se detectó un cambio inesperado en otro artículo.")

    for campo, valor in metadatos_protegidos.items():
        if articulo.get(campo) != valor:
            detener(f"Se alteró el metadato protegido: {campo}")

    # Escribir primero en un temporal, nunca directamente sobre el original.
    with temporal.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(articulos, f, ensure_ascii=False, indent=2)
        f.write("\n")

    # Volver a leer y validar el temporal.
    with temporal.open("r", encoding="utf-8") as f:
        comprobacion = json.load(f)

    if not isinstance(comprobacion, list) or len(comprobacion) != 4:
        detener("La validación del archivo temporal falló.")

    verificados = [a for a in comprobacion if a.get("slug") == SLUG]
    if len(verificados) != 1:
        detener("El artículo no aparece exactamente una vez en el temporal.")

    nuevo = verificados[0]

    if nuevo["contenido_html"] != NUEVO_CONTENIDO:
        detener("El contenido no coincide después de guardar.")

    if nuevo["descripcion"] != NUEVA_DESCRIPCION:
        detener("La descripción no coincide después de guardar.")

    if nuevo["lectura"] != "8 min":
        detener("La lectura estimada no coincide después de guardar.")

    # Reemplazo atómico del archivo original.
    temporal.replace(ARCHIVO)

    print("JSON actualizado y validado.")
    print("Los otros tres artículos permanecen sin cambios.")
    print("Slug, título, categoría, fecha e imagen preservados.")

    # Ejecutar la compilación local y comprobar el código de salida.
    print("\nIniciando compilación local...")
    resultado = subprocess.run(
        [sys.executable, "build.py"],
        check=False
    )

    if resultado.returncode != 0:
        detener(f"build.py terminó con código {resultado.returncode}.")

    # Verificar que el contenido nuevo aparece en algún HTML generado.
    frase = "Lista de comprobación antes de postularte"
    html_encontrados = []

    if DIRECTORIO_DIST.exists():
        for archivo in DIRECTORIO_DIST.rglob("*.html"):
            try:
                contenido = archivo.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            if frase in contenido and SLUG in contenido:
                html_encontrados.append(archivo)

    if not html_encontrados:
        detener(
            "La compilación terminó sin error, pero no se encontró "
            "la guía actualizada en el HTML generado."
        )

    print("\nCOMPILACIÓN LOCAL: CORRECTA")
    print("HTML actualizado:")
    for archivo in html_encontrados:
        print(" -", archivo)

    print("\nACTUALIZACIÓN TERMINADA.")
    print("No se hizo commit, push ni despliegue.")
    print("Respaldo disponible:", backup)

except Exception as error:
    print("\nERROR:", error)

    if temporal.exists():
        temporal.unlink()

    if backup.exists():
        shutil.copy2(backup, ARCHIVO)
        print("Se restauró automáticamente el JSON original desde el respaldo.")

    sys.exit(1)