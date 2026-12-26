$ErrorActionPreference = "Stop"

$archivo = "data\articulos.json"
$slug = "certificar-ingles-c1-gratis-home-office"

if (-not (Test-Path $archivo)) {
    throw "No se encontró data/articulos.json"
}

# 1. Leer y localizar artículo
$json = Get-Content $archivo -Raw -Encoding UTF8
$articulos = ConvertFrom-Json $json

$articulo = $articulos | Where-Object {
    $_.slug -eq $slug
} | Select-Object -First 1

if (-not $articulo) {
    throw "No se encontró el artículo solicitado."
}

# 2. Crear respaldo
$fecha = Get-Date -Format "yyyyMMdd_HHmmss"
$backup = "$archivo.$fecha.bak"

Copy-Item $archivo $backup

Write-Host "Respaldo creado: $backup" -ForegroundColor Green

# 3. Nuevo contenido
$contenido = @"
<img src="/static/portada-ingles-c1.jfif" alt="Cómo certificar tu nivel de inglés gratis y mejorar tus oportunidades de trabajo remoto" style="width:100%; height:auto; border-radius:12px; margin-bottom:24px; display:block;">

<p>¿Tienes un nivel intermedio o avanzado de inglés y quieres aprovecharlo para conseguir un empleo remoto? Contar con un buen dominio del idioma puede abrirte oportunidades en atención al cliente internacional, soporte técnico, ventas, asistencia virtual y otras áreas. Pero hay una diferencia importante entre decir que sabes inglés y poder demostrarlo.</p>

<p>En esta guía encontrarás una ruta práctica para <strong>medir tu nivel actual, estudiar contenidos avanzados sin pagar y presentar tus habilidades de forma profesional en tu CV y LinkedIn</strong>. También veremos qué significa realmente alcanzar C1 y cómo prepararte para entrevistas laborales en inglés.</p>

<p><strong>Importante:</strong> ninguna prueba o curso garantiza que consigas un empleo. El objetivo es que puedas identificar tu nivel real, mejorar tus competencias y presentar evidencias claras ante los reclutadores.</p>

<h2>1. B2 y C1: ¿qué nivel de inglés necesitas para trabajar remotamente?</h2>

<p>Los niveles B2 y C1 pertenecen al Marco Común Europeo de Referencia para las Lenguas (MCER). No representan títulos de un curso específico, sino descripciones de lo que una persona puede hacer con el idioma.</p>

<ul>
<li><strong>B2 – Intermedio alto:</strong> puedes comprender las ideas principales de textos complejos, participar en conversaciones con cierta fluidez y explicar tus opiniones sobre temas diversos, incluidos asuntos profesionales.</li>
<li><strong>C1 – Avanzado:</strong> puedes comprender textos extensos y exigentes, captar significados implícitos, expresarte con fluidez y utilizar el idioma con flexibilidad en contextos profesionales, académicos y sociales.</li>
</ul>

<p>En una vacante remota, el nivel requerido depende del puesto. Algunas posiciones de soporte escrito pueden valorar especialmente la comprensión lectora y la redacción; otras, como atención telefónica, ventas o asistencia virtual, requieren hablar con claridad y comprender distintos acentos.</p>

<p>Por eso, no conviene elegir una vacante únicamente por la etiqueta B2 o C1. Lee los requisitos y comprueba qué habilidades tendrás que utilizar durante la jornada laboral.</p>

<p>Consulta la <a href="https://www.coe.int/en/web/common-european-framework-reference-languages/table-1-cefr-3.3-common-reference-levels-global-scale/" target="_blank" rel="noopener noreferrer">descripción oficial de los niveles del MCER del Consejo de Europa</a>.</p>

<h2>2. Mide tu nivel y consigue un certificado gratuito con EF SET</h2>

<p>Antes de invertir tiempo en un curso, conviene tener una referencia de tu nivel actual. <strong>EF SET</strong> ofrece pruebas gratuitas en línea cuyos resultados se relacionan con los niveles del MCER. Según la prueba que elijas, puedes obtener un certificado personalizado para compartir en tu currículum o perfil de LinkedIn.</p>

<h3>¿Qué pruebas puedes realizar?</h3>

<ul>
<li><strong>Prueba de 50 minutos:</strong> evalúa comprensión lectora (reading) y auditiva (listening). Al completarla puedes obtener un certificado gratuito con los resultados de esas dos habilidades.</li>
<li><strong>Prueba de 90 minutos:</strong> evalúa las cuatro habilidades: lectura, escucha, escritura (writing) y expresión oral (speaking). Es una opción más completa si quieres mostrar una evaluación amplia de tu inglés.</li>
<li><strong>Prueba de práctica:</strong> sirve para familiarizarte con el formato y obtener una referencia aproximada, pero no emite certificado.</li>
</ul>

<p>Si buscas demostrar tu capacidad para un puesto que incluye llamadas o reuniones, la evaluación de cuatro habilidades puede darte una visión más completa que una prueba centrada solamente en lectura y escucha.</p>

<p><a href="https://www.efset.org/es/english-certificate/" target="_blank" rel="noopener noreferrer"><strong>Realizar una prueba gratuita y obtener tu certificado EF SET</strong></a></p>

<h3>Cómo agregar el resultado a tu CV y LinkedIn</h3>

<ol>
<li>Completa la prueba elegida siguiendo las instrucciones de EF SET.</li>
<li>Consulta el resultado y descarga o guarda el certificado disponible.</li>
<li>Conserva el enlace personalizado para compartirlo.</li>
<li>Agrega el resultado a la sección de certificaciones de LinkedIn.</li>
<li>Incluye en tu CV el nivel obtenido y las habilidades que fueron evaluadas.</li>
</ol>

<p><strong>Ejemplo para tu currículum:</strong></p>

<p><em>Inglés: B2 – nivel alineado al MCER. Evaluación EF SET en comprensión lectora y auditiva. Certificado: [enlace].</em></p>

<p>Si realizaste la prueba de cuatro habilidades, indícalo expresamente. No presentes un resultado de lectura y escucha como si también hubiera evaluado tu expresión oral y escrita.</p>

<h2>3. Estudia inglés avanzado gratis con la diplomatura C1 de Alison</h2>

<p>Una vez que conozcas tu nivel, puedes organizar tu formación. Una alternativa es la <strong>Diplomatura en inglés – Nivel C1 de Alison</strong>, un curso en línea que aborda gramática y vocabulario avanzado.</p>

<p>La plataforma indica una duración estimada de <strong>15 a 20 horas</strong> y presenta el curso como acreditado por CPD. Entre los contenidos y objetivos de aprendizaje se encuentran:</p>

<ul>
<li>Adjetivos, adverbios y estructuras de comparación.</li>
<li>Conjunciones y conectores.</li>
<li>Uso de gerundios e infinitivos.</li>
<li>Condicionales y oraciones complejas.</li>
<li>Cláusulas relativas.</li>
<li>Expresiones idiomáticas y colocaciones.</li>
<li>Verbos frasales, prefijos y sufijos.</li>
<li>Tiempos verbales y estructuras avanzadas.</li>
</ul>

<p><a href="https://alison.com/es/curso/diplomatura-en-ingles-nivel-c1?utm_source=alison_user&amp;utm_medium=affiliate&amp;utm_campaign=61903151" target="_blank" rel="noopener noreferrer"><strong>Acceder a la diplomatura de inglés C1 en Alison</strong></a></p>

<h3>¿El curso y el diploma son gratuitos?</h3>

<p>Es importante distinguir entre estudiar y obtener una credencial descargable:</p>

<ul>
<li><strong>Estudiar el curso:</strong> Alison permite acceder al contenido y completar las actividades de aprendizaje gratuitamente.</li>
<li><strong>Registro de aprendizaje:</strong> puedes obtener un registro gratuito de los cursos completados y los resultados alcanzados.</li>
<li><strong>Diploma o certificado descargable:</strong> la plataforma ofrece la posibilidad de adquirirlo mediante pago. El precio puede variar según el curso y el tipo de credencial.</li>
</ul>

<p>Por lo tanto, puedes aprovechar el material sin pagar, pero no debes asumir que el diploma descargable está incluido sin costo.</p>

<p>Además, completar esta diplomatura no significa automáticamente que hayas alcanzado un nivel C1. El curso sirve como recurso de formación; tu dominio real debe evaluarse mediante pruebas de competencia lingüística y, especialmente, mediante tu capacidad para comunicarte.</p>

<h2>4. Ruta práctica de 30 días para mejorar tu inglés profesional</h2>

<p>Un curso puede ayudarte a organizar el estudio, pero para desenvolverte en un empleo remoto necesitas practicar situaciones reales. Esta propuesta combina gramática, comprensión, conversación y escritura.</p>

<h3>Semana 1: identifica tus puntos débiles</h3>

<ul>
<li>Realiza una evaluación de nivel y anota tus resultados.</li>
<li>Repasa los tiempos verbales que más dificultades te generan.</li>
<li>Estudia conectores, condicionales y estructuras complejas.</li>
<li>Escucha contenido en inglés durante 20 o 30 minutos al día.</li>
<li>Registra las palabras y expresiones que no comprendas.</li>
</ul>

<h3>Semana 2: desarrolla vocabulario para el trabajo</h3>

<ul>
<li>Estudia expresiones de atención al cliente y soporte.</li>
<li>Practica cómo explicar un problema y proponer una solución.</li>
<li>Lee correos profesionales y respuestas de soporte.</li>
<li>Redacta cinco respuestas breves a consultas habituales de clientes.</li>
<li>Repasa vocabulario relacionado con reuniones, plazos, tareas y herramientas digitales.</li>
</ul>

<h3>Semana 3: practica speaking y listening</h3>

<ul>
<li>Graba una presentación personal de dos minutos en inglés.</li>
<li>Explica tu experiencia laboral y tus responsabilidades.</li>
<li>Escucha entrevistas, reuniones y conversaciones profesionales.</li>
<li>Practica responder preguntas sin leer un guion.</li>
<li>Identifica errores de pronunciación y expresiones que repites demasiado.</li>
</ul>

<h3>Semana 4: simula una entrevista de trabajo remoto</h3>

<ul>
<li>Prepara respuestas para preguntas frecuentes de reclutamiento.</li>
<li>Describe una situación difícil que hayas resuelto en un empleo.</li>
<li>Explica cómo organizarías tu jornada de trabajo desde casa.</li>
<li>Escribe un correo profesional para responder a un reclutador.</li>
<li>Revisa tu progreso y vuelve a practicar las habilidades más débiles.</li>
</ul>

<p>Una rutina realista puede ser de 30 a 45 minutos diarios, cinco días por semana. La constancia y la práctica activa suelen ser más útiles que acumular cursos sin aplicar lo aprendido.</p>

<h2>5. Inglés para entrevistas: preguntas que deberías poder responder</h2>

<p>Si quieres trabajar para una empresa internacional, prepara respuestas claras sobre tu experiencia. No necesitas memorizar discursos extensos: debes poder explicar tus ideas con naturalidad y comprender preguntas de seguimiento.</p>

<p><strong>1. Tell me about yourself.</strong></p>
<p>Prepara una presentación breve sobre tu experiencia, habilidades y tipo de trabajo que buscas.</p>

<p><strong>2. What are your main strengths?</strong></p>
<p>Describe dos o tres fortalezas relacionadas con el puesto y acompáñalas con ejemplos concretos.</p>

<p><strong>3. How do you handle difficult customers?</strong></p>
<p>Explica cómo escuchas, identificas el problema, mantienes una comunicación profesional y buscas una solución.</p>

<p><strong>4. How do you organize your work remotely?</strong></p>
<p>Habla de planificación, cumplimiento de horarios, comunicación con el equipo y seguimiento de tareas.</p>

<p><strong>5. Can you describe a problem you solved at work?</strong></p>
<p>Cuenta una situación real, explica qué hiciste y cuál fue el resultado. Organiza tu respuesta para que el reclutador pueda seguirla fácilmente.</p>

<p>Una buena práctica consiste en grabar tus respuestas, escucharlas y corregir problemas de claridad, gramática y pronunciación.</p>

<h2>6. Cómo presentar tu nivel de inglés en el currículum</h2>

<p>El nivel de idioma debe ser claro, verificable y coherente con tus capacidades. Evita escribir C1 únicamente porque terminaste un curso avanzado o porque obtuviste un diploma de formación.</p>

<p>Utiliza una descripción que refleje lo que realmente puedes hacer:</p>

<ul>
<li><strong>Si obtuviste B2:</strong> Inglés B2 (MCER). Comprensión de textos y conversaciones sobre temas generales y profesionales.</li>
<li><strong>Si obtuviste C1:</strong> Inglés C1 (MCER), siempre que puedas demostrar ese nivel en las habilidades relevantes para el puesto.</li>
<li><strong>Si tu evaluación cubrió solo dos habilidades:</strong> especifica que el resultado corresponde a reading y listening.</li>
<li><strong>Si tienes formación adicional:</strong> agrega el nombre del curso, la institución y la fecha de finalización en una sección separada.</li>
</ul>

<p>También puedes consultar nuestra <a href="/blog/como-hacer-curriculum-formato-ats-trabajo-remoto/"><strong>guía para crear un currículum compatible con sistemas ATS</strong></a> y organizar mejor tus certificaciones, experiencia y habilidades.</p>

<h2>7. ¿Qué empleos remotos pueden aprovechar tu inglés?</h2>

<p>El dominio del inglés puede ser útil en diferentes áreas. Algunas posiciones requieren conversación constante, mientras que otras se enfocan en comunicación escrita o tareas administrativas.</p>

<ul>
<li><strong>Atención al cliente bilingüe:</strong> resolver consultas por teléfono, chat o correo electrónico.</li>
<li><strong>Soporte técnico:</strong> orientar a usuarios, documentar incidencias y explicar procedimientos.</li>
<li><strong>Asistente virtual:</strong> gestionar agendas, correos, documentación y tareas administrativas.</li>
<li><strong>Ventas y desarrollo comercial:</strong> contactar prospectos, presentar servicios y dar seguimiento a clientes.</li>
<li><strong>Moderación y soporte de contenido:</strong> revisar información y atender solicitudes de usuarios.</li>
<li><strong>Captura y validación de datos:</strong> trabajar con registros, bases de datos y documentación en inglés.</li>
</ul>

<p>Los requisitos cambian según la empresa. Algunas vacantes solicitan B2, otras C1 y otras evalúan directamente el desempeño durante una entrevista o prueba. Revisa siempre las condiciones específicas antes de postularte.</p>

<h2>Preguntas frecuentes sobre certificar inglés gratis</h2>

<h3>¿Puedo obtener un certificado de inglés gratis?</h3>
<p>Sí. EF SET ofrece pruebas gratuitas que generan un certificado personalizado alineado con el MCER. Puedes elegir una evaluación de dos o de cuatro habilidades.</p>

<h3>¿El test de 15 minutos de EF SET entrega certificado?</h3>
<p>No. La prueba breve es una herramienta de práctica y orientación. Para obtener un certificado debes completar una de las evaluaciones de certificación disponibles.</p>

<h3>¿Alison entrega gratis el diploma de inglés C1?</h3>
<p>El contenido del curso se puede estudiar gratuitamente. El diploma descargable es una credencial de pago; también puedes obtener un registro de aprendizaje gratuito al completar el curso.</p>

<h3>¿Cuánto tiempo se necesita para pasar de B2 a C1?</h3>
<p>No existe un plazo universal. Depende de tu nivel real en cada habilidad, la frecuencia de práctica y la exposición al idioma. Un curso de 15 a 20 horas puede reforzar conocimientos, pero no garantiza por sí solo pasar de B2 a C1.</p>

<h3>¿Un certificado EF SET garantiza que una empresa me contratará?</h3>
<p>No. El certificado puede servir como evidencia complementaria de tu nivel, pero cada empleador decide qué pruebas acepta y puede realizar sus propias evaluaciones.</p>

<h3>¿Debo incluir el nivel de inglés en LinkedIn?</h3>
<p>Sí, si refleja tus habilidades reales. Puedes añadir el certificado en la sección de licencias y certificaciones o compartir el enlace de tu resultado en tu perfil.</p>

<h2>Conclusión: demuestra tu inglés y prepárate para nuevas oportunidades</h2>

<p>Mejorar tu inglés para trabajar desde casa no consiste únicamente en conseguir un certificado. Necesitas comprender instrucciones, escribir con claridad, participar en conversaciones y resolver situaciones laborales en ese idioma.</p>

<p>Empieza midiendo tu nivel con EF SET, utiliza los recursos gratuitos de Alison para reforzar tus conocimientos y dedica tiempo a practicar entrevistas y situaciones profesionales. Después, presenta tus resultados con honestidad en tu currículum y LinkedIn.</p>

<p><strong>¿Ya tienes tu CV preparado?</strong> Explora las <a href="/empleos/"><strong>vacantes Home Office disponibles en nuestro portal</strong></a> y revisa los requisitos de inglés de cada oportunidad antes de postularte.</p>

<p><em>Transparencia: este artículo contiene enlaces de afiliado de Alison. Si te registras o utilizas determinados servicios mediante esos enlaces, el portal podría recibir una comisión, sin costo adicional para ti. Las condiciones y precios de las plataformas pueden cambiar; consulta siempre la información oficial antes de contratar una credencial.</em></p>
"@

# 4. Actualizar únicamente los campos editoriales
$articulo.titulo = "Cómo certificar tu inglés gratis y subir de B2 a C1 para vacantes Home Office"

$articulo.descripcion = "Mide tu nivel de inglés con EF SET, estudia gramática avanzada gratis con Alison y sigue una ruta práctica de 30 días para mejorar tu inglés profesional y preparar entrevistas remotas."

$articulo.lectura = "9 min"

$articulo.contenido_html = $contenido

# 5. Guardar JSON como UTF-8 sin BOM
$nuevoJson = ConvertTo-Json -InputObject $articulos -Depth 100

[System.IO.File]::WriteAllText(
    $archivo,
    $nuevoJson,
    [System.Text.UTF8Encoding]::new($false)
)

Write-Host "`nArtículo actualizado en JSON." -ForegroundColor Green

# 6. Validar datos conservados
$validacion = Get-Content $archivo -Raw -Encoding UTF8 | ConvertFrom-Json

$final = $validacion | Where-Object {
    $_.slug -eq $slug
} | Select-Object -First 1

if (-not $final) {
    throw "Error: el artículo no aparece después de guardar."
}

if ($final.fecha_publicacion -ne "2026-11-23") {
    throw "La fecha original fue modificada."
}

if ($final.categoria -ne "Inglés y Certificaciones") {
    throw "La categoría original fue modificada."
}

if ($final.slug -ne $slug) {
    throw "El slug original fue modificado."
}

if ($final.contenido_html -notmatch "EF SET") {
    throw "No se encontró el contenido EF SET."
}

if ($final.contenido_html -notmatch "Alison") {
    throw "No se encontró el contenido Alison."
}

if ($final.contenido_html -notmatch "Preguntas frecuentes") {
    throw "No se encontró la sección de preguntas frecuentes."
}

Write-Host "Metadatos originales conservados." -ForegroundColor Green
Write-Host "Contenido nuevo validado." -ForegroundColor Green

# 7. Generar sitio
Write-Host "`nGenerando sitio..." -ForegroundColor Yellow

python build.py

if ($LASTEXITCODE -ne 0) {
    throw "Falló build.py. El respaldo está disponible en: $backup"
}

# 8. Verificar HTML generado
$htmlPath = "dist\blog\$slug\index.html"

if (-not (Test-Path $htmlPath)) {
    throw "No se encontró el HTML generado: $htmlPath"
}

$html = Get-Content $htmlPath -Raw -Encoding UTF8

$pruebas = @(
    @{Nombre="Título actualizado"; Patron="Cómo certificar tu inglés gratis"},
    @{Nombre="EF SET"; Patron="EF SET"},
    @{Nombre="Alison"; Patron="Alison"},
    @{Nombre="Plan de 30 días"; Patron="30 días"},
    @{Nombre="Preguntas frecuentes"; Patron="Preguntas frecuentes"},
    @{Nombre="Enlace a vacantes"; Patron="/empleos/"},
    @{Nombre="Enlace a guía ATS"; Patron="/blog/como-hacer-curriculum-formato-ats-trabajo-remoto/"},
    @{Nombre="Aviso de afiliación"; Patron="enlaces de afiliado"}
)

$errores = 0

Write-Host "`nVERIFICACIÓN DEL HTML" -ForegroundColor Cyan

foreach ($prueba in $pruebas) {
    if ($html -match [regex]::Escape($prueba.Patron)) {
        Write-Host "OK - $($prueba.Nombre)" -ForegroundColor Green
    }
    else {
        Write-Host "ERROR - $($prueba.Nombre)" -ForegroundColor Red
        $errores++
    }
}

if ($errores -gt 0) {
    throw "El HTML se generó, pero hay $errores comprobaciones pendientes."
}

Write-Host "`n========================================" -ForegroundColor Green
Write-Host " ARTÍCULO ACTUALIZADO Y VALIDADO" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green

Write-Host "Respaldo: $backup"
Write-Host ("Respaldo: " + $backup)
Write-Host ("Articulo: " + $htmlPath)
Start-Process $htmlPath
