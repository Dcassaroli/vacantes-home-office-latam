import json
import shutil
from pathlib import Path
from datetime import datetime

archivo = Path("data/articulos.json")
slug = "cursos-gratis-ingles-excel-cv-trabajo-remoto-2027"

with archivo.open("r", encoding="utf-8") as f:
    articulos = json.load(f)

articulo = next((a for a in articulos if a.get("slug") == slug), None)

if articulo is None:
    raise SystemExit("ERROR: No se encontro el articulo.")

titulo = "4 recursos gratuitos para mejorar tu perfil y conseguir trabajo remoto en 2027"

descripcion = (
    "Mejora tu inglés, aprende Excel y crea un CV profesional con estos "
    "4 recursos gratuitos. Incluye certificado EF SET, cursos Alison y una ruta práctica."
)

contenido_html = r'''<p>¿Quieres encontrar un empleo remoto en 2027, pero sientes que todavía te falta algo para destacar entre tantos candidatos? Antes de pagar una academia, comprar programas o inscribirte en cursos costosos, hay algo que puedes hacer: aprovechar recursos gratuitos para mejorar tres habilidades que aparecen con frecuencia en las ofertas de trabajo desde casa: inglés, Excel y presentación profesional de tu experiencia.</p>

<p>En esta guía reunimos cuatro herramientas que puedes empezar a utilizar desde México o cualquier país de Latinoamérica. Encontrarás una evaluación de inglés con certificado gratuito, cursos para estudiar inglés B2 y C1, formación práctica de Excel y un creador de currículum que permite descargar archivos PDF sin costo.</p>

<p><strong>Lo mejor:</strong> puedes avanzar a tu propio ritmo, desde una computadora o un teléfono, y organizar tu aprendizaje según el tiempo que tengas disponible.</p>

<h2>¿Qué necesitas mejorar para competir por un empleo remoto?</h2>

<p>No todas las vacantes solicitan los mismos conocimientos. Sin embargo, hay tres áreas que pueden ayudarte a ampliar tus oportunidades:</p>

<ul>
<li><strong>Inglés:</strong> puede abrirte acceso a puestos bilingües de atención al cliente, soporte, ventas y asistencia virtual.</li>
<li><strong>Excel y Google Sheets:</strong> son herramientas habituales en tareas administrativas, captura de datos, logística, cobranza y reportes.</li>
<li><strong>Currículum:</strong> necesitas presentar tu experiencia, habilidades y resultados de manera clara para que un reclutador pueda evaluarlos fácilmente.</li>
</ul>

<p>No necesitas dominar todo antes de comenzar a postularte. Lo importante es identificar qué te hace falta y trabajar en ello sin dejar de buscar oportunidades.</p>

<h2>1. Evalúa tu inglés y consigue un certificado gratuito con EF SET</h2>

<p>Si estás buscando vacantes bilingües, escribir "inglés avanzado" en tu currículum no siempre es suficiente. Lo más recomendable es conocer tu nivel real y poder mostrar un resultado que respalde lo que declaras.</p>

<p><strong><a href="https://www.efset.org/es/" target="_blank" rel="noopener noreferrer">EF SET</a></strong> ofrece evaluaciones gratuitas de inglés alineadas con el Marco Común Europeo de Referencia para las Lenguas (MCER). Al completar una prueba certificable puedes obtener un resultado personalizado que puedes compartir en tu currículum o perfil de LinkedIn.</p>

<h3>¿Qué prueba deberías elegir?</h3>

<ul>
<li><strong>Prueba de 50 minutos:</strong> evalúa comprensión lectora y auditiva (reading y listening). Es una opción práctica para conocer tu desempeño en esas dos habilidades.</li>
<li><strong>Prueba de 90 minutos:</strong> evalúa las cuatro habilidades: lectura, escucha, escritura y expresión oral. Es una evaluación más completa.</li>
<li><strong>Prueba de práctica:</strong> sirve para familiarizarte con el formato, pero no emite un certificado.</li>
</ul>

<p><strong>Accede aquí:</strong> <a href="https://www.efset.org/es/" target="_blank" rel="noopener noreferrer">Realizar la evaluación gratuita de inglés en EF SET</a>.</p>

<p><strong>Consejo para tu CV:</strong> coloca el nivel que realmente obtuviste y, si tienes el certificado, agrega su enlace. No declares B2 o C1 únicamente porque sea el nivel que solicita una vacante.</p>

<p><em>Importante:</em> el certificado EF SET es una evaluación de dominio del inglés alineada al MCER. No sustituye automáticamente exámenes como IELTS, TOEFL u otras pruebas específicas que algunas empresas o instituciones pueden exigir. Además, la prueba de 50 minutos no evalúa speaking ni writing.</p>

<h2>2. Estudia inglés B2 o C1 gratis con Alison</h2>

<p>Una vez que conozcas tu nivel, puedes organizar un plan de estudio. Si todavía estás consolidando las bases para comunicarte en un entorno laboral, puedes comenzar por contenidos de nivel B2. Si ya tienes una buena comprensión y expresión en inglés, puedes trabajar en contenidos más avanzados de C1.</p>

<p><strong><a href="https://alison.com/es/" target="_blank" rel="noopener noreferrer">Alison</a></strong> cuenta con cursos y diplomaturas en línea que puedes estudiar gratuitamente después de crear una cuenta.</p>

<ul>
<li><strong>Inglés B2:</strong> <a href="https://alison.com/es/curso/diplomatura-en-ingles-nivel-b2?utm_source=alison_user&amp;utm_medium=affiliate&amp;utm_campaign=61903151" target="_blank" rel="noopener noreferrer sponsored">Consultar la diplomatura de inglés nivel B2</a>. Una alternativa para reforzar vocabulario, comprensión y comunicación de nivel intermedio alto.</li>
<li><strong>Inglés C1:</strong> <a href="https://alison.com/es/curso/diplomatura-en-ingles-nivel-c1?utm_source=alison_user&amp;utm_medium=affiliate&amp;utm_campaign=61903151" target="_blank" rel="noopener noreferrer sponsored">Consultar la diplomatura de inglés nivel C1</a>. Recomendada para quienes ya tienen una base sólida y quieren avanzar hacia un uso más preciso y fluido del idioma.</li>
</ul>

<h3>¿Realmente son gratuitos los cursos de Alison?</h3>

<p>Sí, puedes registrarte, estudiar y completar los cursos sin pagar. Sin embargo, hay una diferencia importante: los certificados y diplomas oficiales de Alison son productos opcionales de pago. Si no deseas comprarlos, puedes descargar tu registro de aprendizaje gratuito desde tu cuenta, donde aparecen los cursos completados y los resultados obtenidos.</p>

<p>Por eso, antes de inscribirte, revisa las condiciones del curso y decide si necesitas adquirir el certificado o si el registro gratuito es suficiente para tus objetivos.</p>

<h2>3. Aprende fórmulas y funciones de Excel para trabajos desde casa</h2>

<p>Excel no es exclusivo de contadores o analistas. También puede ser una habilidad importante para quienes buscan empleo como capturistas, asistentes administrativos, auxiliares de logística, personal de cobranza o agentes que deben elaborar reportes.</p>

<p>Aprender a organizar información y utilizar funciones básicas e intermedias puede ayudarte a resolver tareas comunes de oficina con mayor rapidez.</p>

<p>Una buena opción para comenzar es el curso de Alison:</p>

<p><strong><a href="https://alison.com/es/curso/formulas-y-funciones-de-microsoft-excel?utm_source=alison_user&amp;utm_medium=affiliate&amp;utm_campaign=61903151" target="_blank" rel="noopener noreferrer sponsored">Curso de Fórmulas y Funciones de Microsoft Excel</a></strong>.</p>

<h3>¿Qué deberías aprender primero?</h3>

<ul>
<li>Ordenar y filtrar bases de datos.</li>
<li>Utilizar SUMA, PROMEDIO, CONTAR y otras funciones frecuentes.</li>
<li>Aplicar funciones condicionales como SI.</li>
<li>Buscar información en tablas y organizar registros.</li>
<li>Crear tablas y reportes sencillos.</li>
</ul>

<p><strong>Ejercicio práctico:</strong> crea una hoja de cálculo con una lista ficticia de clientes, fechas de contacto, estados de seguimiento y observaciones. Practica filtros y fórmulas para encontrar registros pendientes. Este pequeño ejercicio puede ayudarte a prepararte para tareas de captura de datos y administración.</p>

<p>Recuerda que estudiar un curso no reemplaza la práctica. Lo ideal es abrir Excel o Google Sheets y aplicar lo aprendido con ejercicios propios.</p>

<h2>4. Crea un currículum profesional gratis con Alison</h2>

<p>Tu currículum es una de las primeras referencias que puede tener una empresa sobre ti. Un documento desordenado, con información repetida o sin relación con el puesto puede dificultar que el reclutador identifique tus fortalezas.</p>

<p>Para crear una versión clara y profesional puedes utilizar el <strong><a href="https://alison.com/resume-builder?utm_source=alison_user&amp;utm_medium=affiliate&amp;utm_campaign=61903151" target="_blank" rel="noopener noreferrer sponsored">Resume Builder gratuito de Alison</a></strong>, que ofrece plantillas para organizar tu experiencia y descargar el currículum en PDF.</p>

<h3>Antes de enviar tu currículum, revisa estos puntos</h3>

<ul>
<li><strong>Datos de contacto:</strong> utiliza un correo profesional y verifica que esté escrito correctamente.</li>
<li><strong>Experiencia:</strong> describe tus responsabilidades y, cuando sea posible, incluye resultados concretos.</li>
<li><strong>Habilidades:</strong> menciona herramientas que realmente sabes utilizar, como Excel, Google Sheets o plataformas de atención al cliente.</li>
<li><strong>Idiomas:</strong> indica tu nivel real y agrega el certificado o resultado disponible, si corresponde.</li>
<li><strong>Claridad:</strong> utiliza títulos reconocibles, texto legible y una estructura sencilla.</li>
<li><strong>Formato:</strong> guarda el documento en el formato que solicite la empresa. Algunas aceptan PDF y otras piden DOCX.</li>
</ul>

<p>Si quieres profundizar en este tema, consulta también nuestra guía sobre <strong><a href="/articulos/como-hacer-curriculum-formato-ats-trabajo-remoto/">cómo preparar un currículum compatible con sistemas ATS</a></strong>.</p>

<p><em>Un detalle importante:</em> utilizar una plantilla sencilla puede facilitar la lectura de tu CV, pero ningún diseño garantiza superar los filtros ATS. Adapta el contenido a cada vacante y utiliza palabras clave que correspondan con tu experiencia real.</p>

<h2>Plan de 30 días para mejorar tu perfil laboral</h2>

<p>No necesitas estudiar durante horas todos los días. Una rutina constante puede ayudarte a avanzar sin abandonar tus postulaciones. Este es un ejemplo que puedes adaptar a tus horarios:</p>

<ul>
<li><strong>Semana 1 — Diagnóstico y organización:</strong> realiza la evaluación de inglés, identifica tus áreas débiles y prepara una primera versión de tu currículum.</li>
<li><strong>Semana 2 — Inglés:</strong> comienza el curso B2 o C1 que corresponda a tu nivel. Dedica tiempo a escuchar, leer y practicar la comunicación.</li>
<li><strong>Semana 3 — Excel:</strong> estudia fórmulas y funciones, y realiza ejercicios con bases de datos ficticias.</li>
<li><strong>Semana 4 — Preparación para postularte:</strong> revisa tu CV, practica preguntas de entrevistas y comienza a enviar solicitudes adaptadas a cada oferta.</li>
</ul>

<p>Este calendario es una guía para organizarte, no una promesa de alcanzar un nivel de inglés o dominar Excel en 30 días. El progreso dependerá de tus conocimientos iniciales, la práctica y el tiempo que puedas dedicar.</p>

<h2>¿Qué empleos remotos puedes buscar con estas habilidades?</h2>

<p>Una vez que hayas comenzado a fortalecer tu perfil, puedes explorar puestos relacionados con tus conocimientos y experiencia. Algunas categorías que vale la pena revisar son:</p>

<ul>
<li><strong>Atención al cliente:</strong> soporte por chat, correo electrónico o teléfono.</li>
<li><strong>Asistencia virtual:</strong> organización de agendas, seguimiento de tareas y gestión de información.</li>
<li><strong>Captura de datos:</strong> actualización de registros, revisión de información y elaboración de reportes.</li>
<li><strong>Administración:</strong> apoyo operativo, control documental y seguimiento de procesos.</li>
<li><strong>Soporte bilingüe:</strong> atención a clientes de habla inglesa, cuando el nivel de idioma y los requisitos del puesto lo permitan.</li>
</ul>

<p>Los requisitos cambian según la empresa. Algunas vacantes solicitan experiencia previa, horarios específicos, conexión estable o conocimientos adicionales. Lee siempre la descripción completa antes de postularte.</p>

<h2>Preguntas frecuentes sobre estos recursos gratuitos</h2>

<h3>¿Puedo obtener un certificado de inglés gratis?</h3>
<p>Sí. EF SET ofrece pruebas certificables gratuitas alineadas al MCER. Puedes elegir una evaluación de dos habilidades o una más completa de cuatro habilidades.</p>

<h3>¿Los cursos de Alison son gratuitos?</h3>
<p>Puedes estudiar y completar los cursos sin pagar. Los certificados y diplomas oficiales son opcionales y tienen costo. También puedes obtener un registro gratuito de aprendizaje.</p>

<h3>¿Necesito saber Excel para trabajar desde casa?</h3>
<p>No todas las vacantes lo solicitan, pero conocer hojas de cálculo puede ser una ventaja en puestos administrativos, captura de datos, logística y elaboración de reportes.</p>

<h3>¿Puedo crear y descargar mi currículum gratis?</h3>
<p>El Resume Builder de Alison anuncia la creación de currículums y descargas PDF gratuitas. Revisa las condiciones de la herramienta al utilizarla.</p>

<h3>¿Estos recursos garantizan que conseguiré un empleo remoto?</h3>
<p>No. Son herramientas de formación y preparación. Conseguir empleo también depende de tu experiencia, habilidades, disponibilidad, desempeño en entrevistas y requisitos de cada empresa.</p>

<h2>Empieza a mejorar tu perfil y encuentra nuevas oportunidades</h2>

<p>Un mejor perfil profesional no se construye de un día para otro, pero tampoco necesitas gastar una fortuna para comenzar. Puedes evaluar tu inglés, estudiar nuevas habilidades, practicar Excel y preparar un currículum más claro utilizando los recursos de esta guía.</p>

<p>El siguiente paso es convertir esa preparación en oportunidades reales. Revisa las ofertas disponibles, comprueba los requisitos y postúlate directamente en los sitios oficiales de las empresas.</p>

<p><strong><a href="/empleos/">Explora las vacantes de trabajo remoto disponibles en México y Latinoamérica →</a></strong></p>

<p>Guarda esta guía para consultar los recursos mientras avanzas con tu preparación y vuelve a visitarnos para descubrir nuevas oportunidades de empleo home office.</p>

<p><small><strong>Transparencia:</strong> algunos enlaces de Alison incluidos en esta guía contienen identificadores de afiliado. Si realizas una acción elegible a través de ellos, el sitio podría recibir una comisión, sin que esto implique un costo adicional para ti. La selección de los recursos responde a su utilidad para los lectores.</small></p>'''

# Comprobar que se actualiza solo el articulo solicitado.
if not isinstance(articulo, dict):
    raise SystemExit("ERROR: El articulo encontrado no tiene el formato esperado.")

# Crear respaldo antes de modificar.
respaldo = archivo.with_name(
    f"articulos.json.{datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
)
shutil.copy2(archivo, respaldo)

articulo["titulo"] = titulo
articulo["descripcion"] = descripcion
articulo["lectura"] = "8 min de lectura"
articulo["contenido_html"] = contenido_html

# Guardar JSON en UTF-8 sin BOM.
temporal = archivo.with_suffix(".json.tmp")
with temporal.open("w", encoding="utf-8", newline="\n") as f:
    json.dump(articulos, f, ensure_ascii=False, indent=2)
    f.write("\n")

temporal.replace(archivo)

# Validar el archivo guardado.
with archivo.open("r", encoding="utf-8") as f:
    comprobacion = json.load(f)

actualizado = next((a for a in comprobacion if a.get("slug") == slug), None)

if not actualizado:
    raise SystemExit("ERROR: No se pudo recuperar el articulo actualizado.")

assert actualizado["titulo"] == titulo
assert actualizado["descripcion"] == descripcion
assert actualizado["lectura"] == "8 min de lectura"
assert len(actualizado["contenido_html"]) > 5000
assert "Transparencia:" in actualizado["contenido_html"]
assert "EF SET" in actualizado["contenido_html"]
assert "Resume Builder" in actualizado["contenido_html"]
assert "\ufffd" not in actualizado["contenido_html"]
assert actualizado["fecha_publicacion"] == "2026-12-02"
assert actualizado["categoria"] == "Recursos gratuitos"
assert actualizado["imagen"] == "/static/portada-ruta-2027.jpg"

print("OK - Respaldo creado:", respaldo)
print("OK - JSON valido")
print("OK - Titulo actualizado")
print("OK - Descripcion actualizada")
print("OK - Contenido HTML actualizado")
print("OK - Lectura actualizada")
print("OK - Slug, fecha, categoria e imagen conservados")
print("OK - Sin caracteres de reemplazo")
print("TOTAL: 9 comprobaciones correctas")
print("NO se modificaron otros articulos.")