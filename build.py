import json
import shutil
from datetime import date, datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

SITE_URL = "https://vacantes-home-office-latam.com"
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
DIST_DIR = BASE_DIR / "dist"

CATEGORIAS = {
    "sin-experiencia": "Sin experiencia",
    "espanol": "Solo español",
    "bilingues": "Bilingües (ES/EN)",
    "atencion-al-cliente": "Atención al cliente y soporte",
    "chat-asistencia-virtual": "Chat support y asistencia virtual",
    "call-center": "Call center remoto",
    "freelance": "Freelance",
    "estudiantes": "Para estudiantes",
    "internacionales": "Internacionales para LATAM",
}

PAGINAS_LEGALES = [
    {
        "slug": "sobre-nosotros",
        "titulo": "Sobre Nosotros y Criterios Editoriales",
        "meta_description": "Conoce quién publica Vacantes Home Office LATAM, nuestra finalidad informativa, criterios editoriales y relación con las empresas anunciantes.",
        "contenido_html": """
        <p><strong>Vacantes Home Office LATAM</strong> es un portal informativo independiente impulsado junto a nuestra comunidad en Facebook (<em>Vacantes Home Office Reales LATAM</em>, con más de 1,200 integrantes), creado para organizar oportunidades de trabajo remoto y guías prácticas de empleabilidad para personas en México y Latinoamérica.</p>

        <h2>Finalidad del portal</h2>
        <p>Reunimos en un solo sitio ofertas laborales remotas o híbridas publicadas abiertamente en Internet y elaboramos guías propias sobre preparación de currículum, evaluación de inglés, herramientas de oficina y prevención de fraudes laborales.</p>
        <p>No somos una agencia de reclutamiento, bolsa de colocación pagada ni representantes de las empresas anunciantes.</p>

        <h2>Criterios editoriales y manejo de vacantes</h2>
        <ul>
          <li><strong>Fuentes de postulación:</strong> Priorizamos enlaces que dirijan a la convocatoria original de la empresa, su sistema de reclutamiento (ATS) o la publicación pública del reclutador responsable.</li>
          <li><strong>Respeto a los datos originales:</strong> Conservamos los países elegibles, requisitos, idiomas, modalidad y condiciones tal como figuran en la convocatoria consultada, indicando cuando un dato (como salario u horario) no fue especificado por el anunciante.</li>
          <li><strong>Revisión periódica de vigencia:</strong> Revisamos de forma periódica la disponibilidad técnica de los enlaces publicados para retirar convocatorias vencidas o dadas de baja; cuando un sitio externo impide comprobar automáticamente su estado, se aparta para revisión manual antes de decidir su baja.</li>
          <li><strong>Gratuidad para el lector:</strong> Consultar este portal y acceder a los enlaces de postulación no tiene costo. Tampoco solicitamos pagos, depósitos ni comisiones por ningún proceso.</li>
        </ul>

        <h2>Limitaciones importantes</h2>
        <p>Dado que las convocatorias pertenecen a terceros ajenos a este portal, no podemos asegurar que una oferta continúe abierta al momento de tu consulta ni certificar los procesos internos de cada empleador. Recomendamos revisar nuestra <a href="/blog/como-evitar-estafas-trabajo-remoto-latam/">guía para identificar señales de alerta en ofertas de trabajo remoto</a> antes de compartir información personal.</p>
        """,
    },
    {
        "slug": "contacto",
        "titulo": "Contacto",
        "meta_description": "Canales oficiales de contacto de Vacantes Home Office LATAM para reportar enlaces caídos, vacantes cerradas o consultas editoriales.",
        "contenido_html": """
        <p>Si detectaste un enlace caído, una convocatoria que ya cerró, una publicación con datos inexactos o deseas comunicarte con la administración editorial de <strong>Vacantes Home Office LATAM</strong>, puedes escribirnos por nuestros canales oficiales.</p>

        <h2>Canales de comunicación</h2>
        <ul>
          <li><strong>Correo electrónico editorial:</strong> <a href="mailto:info@vacantes-home-office-latam.com">info@vacantes-home-office-latam.com</a></li>
          <li><strong>Comunidad oficial en Facebook:</strong> <em>Vacantes Home Office Reales LATAM</em>.</li>
        </ul>

        <h2>Qué solicitudes atendemos por correo</h2>
        <ul>
          <li>Reporte de enlaces rotos, vacantes vencidas o anuncios que soliciten cobros indebidos para proceder a su revisión o retiro.</li>
          <li>Correcciones o solicitudes de baja por parte de empresas titulares sobre fichas recopiladas en el portal.</li>
          <li>Consultas relacionadas con nuestras guías editoriales, avisos legales o <a href="/politica-de-privacidad/">política de privacidad</a>.</li>
        </ul>

        <p><strong>Aclaración importante para candidatos:</strong> No somos la empresa contratante, no realizamos entrevistas para las ofertas listadas ni recibimos currículums por correo electrónico. Para postularte a una vacante, utiliza directamente el enlace de la convocatoria original incluido dentro de cada ficha.</p>
        """,
    },
    {
        "slug": "politica-de-privacidad",
        "titulo": "Política de Privacidad",
        "meta_description": "Política de privacidad, uso de cookies, enlaces externos y transparencia publicitaria de Vacantes Home Office LATAM.",
        "contenido_html": """
        <p>En <strong>Vacantes Home Office LATAM</strong> respetamos la privacidad de nuestros visitantes. Este sitio web tiene carácter estrictamente informativo: no exige registro de cuentas de usuario y no solicita ni almacena currículums, documentos de identidad, contraseñas ni datos bancarios.</p>

        <h2>1. Información de contacto voluntaria</h2>
        <p>Si decides escribirnos por correo electrónico a <a href="mailto:info@vacantes-home-office-latam.com">info@vacantes-home-office-latam.com</a>, utilizaremos tu dirección y el contenido de tu mensaje únicamente para responder a tu consulta o atender el reporte enviado, sin cederlos ni venderlos a terceros con fines comerciales.</p>

        <h2>2. Enlaces a sitios y plataformas de terceros</h2>
        <p>Las fichas de empleo y las guías editoriales incluyen enlaces externos hacia portales de empresas contratantes, plataformas educativas o fuentes oficiales. Una vez que sigues un enlace externo y abandonas <code>vacantes-home-office-latam.com</code>, la recopilación y el tratamiento de tus datos quedan sujetos exclusivamente a los términos y políticas de privacidad del sitio de destino.</p>

        <h2>3. Cookies, analítica y publicidad (Google AdSense)</h2>
        <p>Este sitio puede emplear cookies técnicas necesarias para su funcionamiento y servicios de terceros para medición de tráfico o visualización de anuncios publicitarios, incluido <strong>Google AdSense</strong>.</p>
        <ul>
          <li>Los proveedores externos, incluido Google, utilizan cookies para mostrar anuncios basados en las visitas anteriores de un usuario a este sitio web o a otros sitios en Internet.</li>
          <li>El uso de cookies de publicidad permite a Google y a sus socios mostrar anuncios basados en las visitas realizadas a nuestros contenidos u otros sitios de Internet.</li>
          <li>Los usuarios pueden inhabilitar la publicidad personalizada visitando la página de <a href="https://adssettings.google.com/" target="_blank" rel="noopener noreferrer">Configuración de anuncios de Google</a> o consultando <a href="https://www.aboutads.info/choices/" target="_blank" rel="noopener noreferrer">www.aboutads.info</a>. Asimismo, es posible bloquear o eliminar las cookies desde los ajustes del navegador web.</li>
        </ul>

        <h2>4. Enlaces de afiliado</h2>
        <p>Algunas guías formativas incluyen enlaces con identificadores de afiliado hacia plataformas educativas o herramientas para trabajo remoto (por ejemplo, Alison, Airtm o Binance), los cuales se señalan expresamente en el propio artículo. Si el lector adquiere un producto opcional elegible tras seguir esos enlaces, el portal puede recibir una comisión sin costo adicional para el usuario.</p>

        <h2>5. Contacto sobre privacidad</h2>
        <p>Para cualquier duda relacionada con esta política o solicitud de revisión de contenidos, puedes comunicarte a <a href="mailto:info@vacantes-home-office-latam.com">info@vacantes-home-office-latam.com</a>.</p>
        <p><em>Última actualización: 25 de diciembre de 2026.</em></p>
        """,
    },
    {
        "slug": "aviso-legal",
        "titulo": "Aviso Legal y Términos de Uso",
        "meta_description": "Aviso legal, términos de uso, transparencia comercial y limitación de responsabilidad de Vacantes Home Office LATAM.",
        "contenido_html": """
        <p>El acceso y uso de <strong>Vacantes Home Office LATAM</strong> (<code>https://vacantes-home-office-latam.com/</code>) se rige por las presentes condiciones informativas.</p>

        <h2>1. Naturaleza informativa e independencia</h2>
        <p>Este portal opera exclusivamente como un directorio informativo y espacio de orientación laboral que recopila convocatorias públicas de trabajo remoto y elabora guías propias. No actuamos como empleadores, intermediarios laborales ni representantes oficiales de las compañías citadas.</p>

        <h2>2. Propiedad intelectual y marcas de terceros</h2>
        <p>Los nombres comerciales, marcas o denominaciones de empresas y plataformas mencionadas en las fichas de empleo o en los artículos pertenecen a sus respectivos titulares y se citan con fines estrictamente descriptivos e informativos para identificar la fuente de cada convocatoria o recurso.</p>
        <p>La redacción original, compilación y guías editoriales propias del sitio pertenecen a Vacantes Home Office LATAM.</p>

        <h2>3. Condiciones de las ofertas publicadas</h2>
        <ul>
          <li>Los requisitos, países admitidos, horarios, remuneración, vigencia y decisiones de selección dependen en su totalidad de la empresa o entidad anunciante y pueden modificarse o cerrarse sin previo aviso.</li>
          <li>La presencia de una oferta en este sitio no constituye promesa de contratación ni aval sobre la solvencia o prácticas internas del anunciante.</li>
          <li>Recomendamos a toda persona interesada comprobar por su cuenta la autenticidad del proceso directamente en los canales oficiales del empleador y abstenerse de realizar pagos para participar en procesos de selección.</li>
        </ul>

        <h2>4. Transparencia comercial</h2>
        <p>El sostenimiento del portal puede apoyarse en espacios publicitarios identificados y en enlaces de afiliado dentro de artículos formativos seleccionados, declarados de forma visible en cada publicación donde apliquen.</p>

        <h2>5. Reportes y rectificaciones</h2>
        <p>Cualquier usuario o representante de empresa puede solicitar la actualización o retiro de una ficha escribiendo a <a href="mailto:info@vacantes-home-office-latam.com">info@vacantes-home-office-latam.com</a>.</p>
        <p><em>Última actualización: 25 de diciembre de 2026.</em></p>
        """,
    },
]


def load_json(path: Path):
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def is_active_job(job: dict, today: date) -> bool:
    estado = (job.get("estado") or "activa").strip().lower()

    if estado in {"pausada", "inactiva", "cerrada"}:
        return False

    limite = (job.get("fecha_limite") or "").strip()
    if not limite:
        return True
    try:
        return datetime.strptime(limite, "%Y-%m-%d").date() >= today
    except ValueError:
        return True


def build_job_schema(v: dict) -> str | None:
    if not (v.get("titulo") and v.get("empresa") and v.get("fecha_publicacion") and v.get("resumen")):
        return None

    paises_validos = {
        "Argentina", "Bahamas", "Bolivia", "Brasil", "Chile",
        "Colombia", "Costa Rica", "Ecuador", "El Salvador",
        "Guatemala", "Guyana", "Honduras", "Jamaica", "México",
        "Nicaragua", "Panamá", "Paraguay", "Perú",
        "República Dominicana", "Santa Lucía", "Surinam",
        "Trinidad y Tobago", "Uruguay", "Venezuela",
    }

    paises_elegibles = [
        pais.strip()
        for pais in v.get("paises", [])
        if isinstance(pais, str) and pais.strip() in paises_validos
    ]

    if not paises_elegibles:
        return None

    schema = {
        "@context": "https://schema.org/",
        "@type": "JobPosting",
        "title": v["titulo"],
        "description": v["resumen"],
        "datePosted": v["fecha_publicacion"],
        "hiringOrganization": {
            "@type": "Organization",
            "name": v["empresa"],
        },
        "jobLocationType": "TELECOMMUTE",
    }

    if paises_elegibles:
        schema["applicantLocationRequirements"] = [
            {"@type": "Country", "name": pais}
            for pais in paises_elegibles
        ]

    if v.get("fecha_limite"):
        schema["validThrough"] = v["fecha_limite"]

    return json.dumps(schema, ensure_ascii=False, indent=2)



def write_page(rel_path: str, html: str):
    target = DIST_DIR / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")



def get_recommended_articles(v: dict, articulos: list) -> list:
    if not articulos:
        return []
    idioma_txt = (v.get("idioma") or "").lower()
    cats = [c.lower() for c in v.get("categorias", [])]
    es_ingles = ("ingl" in idioma_txt) or ("biling" in idioma_txt) or ("ingles" in cats) or ("bilingues" in cats)

    def score(art):
        texto = f"{art.get('slug', '')} {art.get('titulo', '')}".lower()
        if es_ingles and ("ingles" in texto or "b2" in texto or "c1" in texto):
            return 0
        if "curriculum" in texto or "ats" in texto or "cv" in texto:
            return 1
        if "estafa" in texto:
            return 2
        return 3

    return sorted(articulos, key=score)[:3]

def main():
    today = date.today()
    year = today.year

    # Limpiar dist/ y recrear
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # Copiar archivos estaticos
    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, DIST_DIR / "static")

    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)

    raw_vacantes = load_json(DATA_DIR / "vacantes.json")
    vacantes = [v for v in raw_vacantes if is_active_job(v, today)]
    vacantes.sort(key=lambda x: (x.get("fecha_publicacion", ""), x.get("destacada", False)), reverse=True)

    articulos = load_json(DATA_DIR / "articulos.json")
    articulos.sort(key=lambda x: x.get("fecha_publicacion", ""), reverse=True)

    common = {
        "site_url": SITE_URL,
        "year": year,
        "categorias_map": CATEGORIAS,
    }

    urls_sitemap = []

    # 1. Pagina de Inicio (/)
    tpl_index = env.get_template("index.html")
    write_page(
        "index.html",
        tpl_index.render(
            **common,
            meta_title="Vacantes Home Office Reales LATAM | Empleos Remotos 2026",
            meta_description="Encuentra vacantes de trabajo remoto y home office reales para México y toda Latinoamérica: sin experiencia, solo en español, bilingües y freelance.",
            canonical_path="/",
            vacantes=vacantes,
            articulos=articulos,
        ),
    )
    urls_sitemap.append(("/", today.isoformat()))

    # 2. Listado general de Empleos (/empleos/)
    tpl_cat = env.get_template("categoria.html")
    write_page(
        "empleos/index.html",
        tpl_cat.render(
            **common,
            meta_title="Todas las Vacantes Remotas en LATAM | Vacantes Home Office Reales",
            meta_description="Explora todas las ofertas activas de empleo remoto y home office disponibles para México y Latinoamérica.",
            canonical_path="/empleos/",
            titulo_pagina="Todas las vacantes remotas disponibles",
            subtitulo_pagina="Ofertas activas actualizadas para trabajar desde casa en México y toda Latinoamérica.",
            vacantes=vacantes,
        ),
    )
    urls_sitemap.append(("/empleos/", today.isoformat()))

    # 3. Paginas por Categoria (/categoria/<slug>/)
    for slug, nombre in CATEGORIAS.items():
        filtradas = [v for v in vacantes if slug in v.get("categorias", [])]
        path = f"/categoria/{slug}/"
        write_page(
            f"categoria/{slug}/index.html",
            tpl_cat.render(
                **common,
                meta_title=f"Vacantes Remotas: {nombre} | Vacantes Home Office LATAM",
                meta_description=f"Ofertas de empleo remoto y home office en la categoría {nombre} para México y Latinoamérica.",
                canonical_path=path,
                titulo_pagina=f"Empleos remotos: {nombre}",
                subtitulo_pagina=f"Vacantes activas filtradas en la categoría {nombre}.",
                vacantes=filtradas,
            ),
        )
        urls_sitemap.append((path, today.isoformat()))

    # 4. Paginas individuales de Vacantes (/empleos/<slug>/)
    tpl_vac = env.get_template("vacante.html")
    for v in vacantes:
        slug = v["slug"]
        path = f"/empleos/{slug}/"
        relacionadas = [r for r in vacantes if r["slug"] != slug][:3]
        write_page(
            f"empleos/{slug}/index.html",
            tpl_vac.render(
                **common,
                meta_title=f"{v['titulo']} en {v['empresa']} | Vacantes Home Office LATAM",
                meta_description=v.get("resumen", "")[:155],
                canonical_path=path,
                og_type="article",
                v=v,
                relacionadas=relacionadas,
                articulos_recomendados=get_recommended_articles(v, articulos),
                job_schema=build_job_schema(v),
            ),
        )
        urls_sitemap.append((path, v.get("fecha_publicacion", today.isoformat())))

    # 5. Blog listado (/blog/) y articulos (/blog/<slug>/)
    tpl_blog = env.get_template("blog.html")
    write_page(
        "blog/index.html",
        tpl_blog.render(
            **common,
            meta_title="Blog y Guías de Trabajo Remoto | Vacantes Home Office LATAM",
            meta_description="Guías prácticas para conseguir empleo remoto, preparar tu CV formato ATS y evitar estafas laborales en Latinoamérica.",
            canonical_path="/blog/",
            articulos=articulos,
        ),
    )
    urls_sitemap.append(("/blog/", today.isoformat()))

    tpl_art = env.get_template("articulo.html")
    for art in articulos:
        slug = art["slug"]
        path = f"/blog/{slug}/"
        write_page(
            f"blog/{slug}/index.html",
            tpl_art.render(
                **common,
                meta_title=f"{art['titulo']} | Vacantes Home Office LATAM",
                meta_description=art.get("descripcion", "")[:155],
                canonical_path=path,
                og_type="article",
                art=art,
            ),
        )
        urls_sitemap.append((path, art.get("fecha_publicacion", today.isoformat())))

    # 6. Paginas legales e institucionales
    tpl_legal = env.get_template("legal.html")
    for pag in PAGINAS_LEGALES:
        path = f"/{pag['slug']}/"
        write_page(
            f"{pag['slug']}/index.html",
            tpl_legal.render(
                **common,
                meta_title=f"{pag['titulo']} | Vacantes Home Office LATAM",
                meta_description=pag["meta_description"],
                canonical_path=path,
                titulo=pag["titulo"],
                contenido_html=pag["contenido_html"],
            ),
        )
        urls_sitemap.append((path, today.isoformat()))

    # 7. Generar sitemap.xml
    sitemap_items = "\n".join(
        f"  <url>\n    <loc>{SITE_URL}{path}</loc>\n    <lastmod>{lastmod}</lastmod>\n  </url>"
        for path, lastmod in urls_sitemap
    )
    sitemap_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sitemap_items}\n</urlset>\n'
    write_page("sitemap.xml", sitemap_xml)

    # 8. Generar robots.txt
    robots_txt = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    write_page("robots.txt", robots_txt)

    # 9. Archivo de verificacion de Google Search Console
    write_page("googlea25b83810ea4f0df.html", "google-site-verification: googlea25b83810ea4f0df.html")

    # 10. Pagina 404 real (desactiva fallback SPA en Cloudflare Pages y evita Soft 404)
    tpl_404 = env.get_template("404.html")
    write_page(
        "404.html",
        tpl_404.render(
            **common,
            meta_title="Página no encontrada | Vacantes Home Office LATAM",
            meta_description="La página solicitada no está disponible en Vacantes Home Office LATAM.",
            canonical_path="/404.html",
        ),
    )

    # 11. Redirecciones 301 para rutas antiguas (/articulo/*.html, /vacante/*.html y /vacantes/*)
    reglas_redirects = [
        "/vacantes/social-media-assistant-mexico-wing-assistant.html /empleos/social-media-assistant-mexico-wing-assistant/ 301",
        "/vacantes/* /empleos/:splat 301",
        "/vacantes /empleos/ 301",
        "/articulo /blog/ 301",
        "/vacante /empleos/ 301",
    ]
    # Redirecciones 301 automaticas para vacantes retiradas por vigencia
    import json as _json_h
    from pathlib import Path as _Path_h
    _hp = _Path_h('data/vacantes_eliminadas_historico.json')
    if _hp.exists():
        _hraw = _json_h.loads(_hp.read_text(encoding='utf-8'))
        _vact = _json_h.loads(_Path_h('data/vacantes.json').read_text(encoding='utf-8'))
        _sact = {x.get('slug') for x in _vact if x.get('slug')}
        _hitems = _hraw if isinstance(_hraw, list) else (_hraw.get('vacantes') or _hraw.get('eliminadas') or _hraw.get('items') or [])
        _nuevas_301, _vistos_301 = [], set()
        for _it in _hitems:
            _sh = _it.get('slug') if isinstance(_it, dict) else str(_it)
            if _sh and _sh not in _sact and _sh not in _vistos_301:
                _vistos_301.add(_sh)
                _nuevas_301.append(f'/empleos/{_sh}/ /empleos/ 301')
                _nuevas_301.append(f'/empleos/{_sh} /empleos/ 301')
        reglas_redirects[0:0] = _nuevas_301
    for art in articulos:
        s = art["slug"]
        reglas_redirects.append(f"/articulo/{s}.html /blog/{s}/ 301")
    for v in vacantes:
        s = v["slug"]
        reglas_redirects.append(f"/vacante/{s}.html /empleos/{s}/ 301")

    write_page("_redirects", "\n".join(reglas_redirects) + "\n")

    # Evitar indexacion del subdominio tecnico .pages.dev sin usar redirecciones
    (DIST_DIR / "_headers").write_text(
        "https://vacantes-home-office-latam.pages.dev/*\n"
        "  X-Robots-Tag: noindex, nofollow\n\n"
        "https://*.vacantes-home-office-latam.pages.dev/*\n"
        "  X-Robots-Tag: noindex, nofollow\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Sitio generado correctamente en {DIST_DIR} ({len(vacantes)} vacantes activas, {len(articulos)} articulos, {len(urls_sitemap)} URLs en sitemap).")


if __name__ == "__main__":
    main()

