import ast
import copy
import inspect
import json
import re
import shutil
import subprocess
import sys
import unicodedata
import webbrowser
from datetime import date, datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox


def _slugify(texto: str) -> str:
    txt = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode("ascii")
    txt = re.sub(r"[^a-zA-Z0-9]+", "-", txt.lower()).strip("-")
    return re.sub(r"-{2,}", "-", txt)


def calibrar_ficha_dict(v: dict) -> bool:
    """Corrige patrones reales detectados en lotes (empresa=puesto, reclutador:, paises en ingles, Indeed MX)."""
    if not isinstance(v, dict):
        return False
    cambio = False

    k_tit = "titulo" if "titulo" in v else ("puesto" if "puesto" in v else "titulo")
    k_emp = "empresa"
    k_ubi = "ubicacion" if "ubicacion" in v else ("pais_region" if "pais_region" in v else "ubicacion")
    k_url = "enlace" if "enlace" in v else ("url" if "url" in v else "enlace")

    tit = str(v.get(k_tit) or "").strip()
    emp = str(v.get(k_emp) or "").strip()
    ubi = str(v.get(k_ubi) or "").strip()
    sal = str(v.get("salario") or "").strip()
    url = str(v.get(k_url) or "").strip()
    raw = str(v.get("texto_original") or v.get("texto_bruto") or v.get("raw_text") or v.get("descripcion_completa") or "")

    # 1. Limpiar cortes iniciales como 'ob: Virtual Assistant'
    nuevo_tit = re.sub(r"^(?:ob|uesto|acante)\s*:\s*", "", tit, flags=re.IGNORECASE).strip()

    # 2. Si Puesto == Empresa (ej. IZA CONBSULTORES), buscar VACANTE: / PUESTO: en el texto bruto
    if nuevo_tit and emp and nuevo_tit.lower() == emp.lower() and raw:
        m_vac = re.search(r"(?:VACANTE|PUESTO|CARGO|POSICI[ÓO]N|JOB\s*TITLE|ROLE)\s*:\s*([^\n\r•🎯📌💼]+)", raw, flags=re.IGNORECASE)
        if m_vac:
            extraido = m_vac.group(1).strip(" -–—:\t")
            if len(extraido) >= 4:
                nuevo_tit = extraido.title() if extraido.isupper() else extraido

    if nuevo_tit != tit and nuevo_tit:
        v[k_tit] = nuevo_tit
        tit = nuevo_tit
        cambio = True

    # 3. Limpiar 'reclutador: Nombre' / 'reclutadora: Nombre' y typos conocidos
    nuevo_emp = re.sub(
        r"^reclutador(a)?\s*:\s*",
        lambda m: f"Reclutador{'a' if m.group(1) else ''} ",
        emp,
        flags=re.IGNORECASE,
    ).strip()
    nuevo_emp = re.sub(r"\bCONBSULTORES\b", "Consultores", nuevo_emp, flags=re.IGNORECASE)
    if nuevo_emp.isupper() and len(nuevo_emp) > 10 and " " in nuevo_emp:
        partes = [p if len(p) <= 3 else p.capitalize() for p in nuevo_emp.split()]
        nuevo_emp = " ".join(partes)

    if nuevo_emp != emp and nuevo_emp:
        v[k_emp] = nuevo_emp
        emp = nuevo_emp
        cambio = True

    # 4. Normalizar paises en ingles / truncados ('Colombia, Costa Rica, or Mexico,')
    nueva_ubi = ubi
    if nueva_ubi:
        nueva_ubi = re.sub(r",\s*or\s+", ", ", nueva_ubi, flags=re.IGNORECASE)
        nueva_ubi = re.sub(r"\s+or\s+", ", ", nueva_ubi, flags=re.IGNORECASE)
        nueva_ubi = re.sub(r",\s*and\s+", ", ", nueva_ubi, flags=re.IGNORECASE)
        nueva_ubi = re.sub(r"\bMexico\b", "México", nueva_ubi)
        nueva_ubi = re.sub(r"\bPeru\b", "Perú", nueva_ubi)
        nueva_ubi = re.sub(r"\bPanama\b", "Panamá", nueva_ubi)
        nueva_ubi = nueva_ubi.strip(" ,;/")

    # 5. Si viene de mx.indeed.com o sueldo MXN y quedo en LATAM generico, asignar Mexico
    es_mx_claro = ("mx.indeed.com" in url.lower() or ".com.mx" in url.lower() or "mxn" in sal.lower())
    otros_paises = any(p in raw.lower() for p in ("colombia", "argentina", "perú", "peru", "chile", "costa rica", "venezuela"))
    if es_mx_claro and nueva_ubi.upper() in ("", "LATAM", "REMOTO", "POR CONFIRMAR") and not otros_paises:
        nueva_ubi = "México"

    if nueva_ubi != ubi and nueva_ubi:
        v[k_ubi] = nueva_ubi
        if isinstance(v.get("paises"), list) and nueva_ubi == "México":
            v["paises"] = ["México"]
        cambio = True

    # 6. Regenerar slug/id si tenia duplicado empresa-empresa o 'reclutadora-' sucio
    slug_actual = str(v.get("slug") or v.get("id") or "")
    emp_slug = _slugify(emp)
    if tit and emp and (not slug_actual or f"{emp_slug}-{emp_slug}" in slug_actual or "conbsultores" in slug_actual):
        nuevo_slug = _slugify(f"{tit}-{emp}")[:95].strip("-")
        if nuevo_slug:
            if "slug" in v:
                v["slug"] = nuevo_slug
            if "id" in v:
                v["id"] = nuevo_slug
            cambio = True

    return cambio


def _walk_widgets(w):
    yield w
    try:
        for ch in w.winfo_children():
            yield from _walk_widgets(ch)
    except Exception:
        pass


def _detectar_app_y_metadatos(root, ctx_objs):
    candidatos = [root] + list(ctx_objs)
    app = None
    src_clase = ""
    for obj in candidatos:
        if obj is None or isinstance(obj, (int, float, str, bool, dict, list, tuple, set)):
            continue
        try:
            cls = obj.__class__
            if cls.__module__ == "tkinter" or cls.__module__.startswith("tkinter."):
                continue
            s = inspect.getsource(cls)
            if any(k in s for k in ("Autorizar", "Vigencia", "vacantes en el lote", "Lista")):
                app = obj
                src_clase = s
                break
        except Exception:
            continue
    return app, src_clase


def _obtener_lista_lote(app, src_clase, tree=None):
    if app is None:
        return None
    # Buscar nombres de atributos usados junto a 'Estás autorizando integrar' o 'vacantes en el lote'
    candidatos_attr = []
    for m in re.finditer(r"self\.([a-zA-Z_][a-zA-Z0-9_]*)", src_clase or ""):
        nombre = m.group(1)
        if nombre not in candidatos_attr:
            val = getattr(app, nombre, None)
            if isinstance(val, list) and (not val or isinstance(val[0], dict)):
                candidatos_attr.append(nombre)

    # Priorizar listas con longitud cercana al Treeview o con nombres de lote
    n_tree = len(tree.get_children()) if tree is not None else -1
    mejor = None
    mejor_score = -1
    for nombre in candidatos_attr:
        lst = getattr(app, nombre, None)
        if not isinstance(lst, list):
            continue
        score = 0
        if any(p in nombre.lower() for p in ("lote", "batch", "pend", "import", "vacantes")):
            score += 5
        if lst and isinstance(lst[0], dict):
            score += 10
        if n_tree > 0 and len(lst) == n_tree:
            score += 20
        if score > mejor_score:
            mejor_score = score
            mejor = lst
    return mejor


def _detectar_reglas_confirmacion(src_clase: str, lote: list):
    """Descubre automaticamente que campos diferencian 'Lista ✓' de 'Confirmar' en la clase del gestor."""
    set_true = set()
    set_false = set()
    set_str = {}

    if src_clase:
        for k in re.findall(r"\[\s*['\"]([a-zA-Z0-9_]*(?:confirm|verific|aprob|lista|elegib)[a-zA-Z0-9_]*)['\"]\s*\]\s*=\s*True", src_clase, flags=re.I):
            set_true.add(k)
        for k in re.findall(r"\[\s*['\"]([a-zA-Z0-9_]*(?:confirm|verific|pendient|requier)[a-zA-Z0-9_]*)['\"]\s*\]\s*=\s*False", src_clase, flags=re.I):
            set_false.add(k)
        for k1, k2, val in re.findall(
            r"(?:\.get\(\s*['\"](\w+)['\"][^)]*\)|\[\s*['\"](\w+)['\"]\s*\])\s*==\s*['\"](Lista[^'\"]*|lista|confirmad[ao]|aprobad[ao])['\"]",
            src_clase,
        ):
            set_str[k1 or k2] = val
        for k, val in re.findall(
            r"\[\s*['\"](\w+)['\"]\s*\]\s*=\s*['\"](Lista[^'\"]*|lista|confirmad[ao]|aprobad[ao])['\"]",
            src_clase,
        ):
            set_str[k] = val

    # Comparar tambien contra fichas que ya esten aprobadas en el lote actual
    if lote:
        ejemplos_true = {}
        ejemplos_false = {}
        for item in lote:
            if not isinstance(item, dict):
                continue
            for k, val in item.items():
                kl = k.lower()
                if isinstance(val, bool) and any(t in kl for t in ("confirm", "verific", "aprob", "lista", "elegib", "pendient", "requier")):
                    if val is True:
                        ejemplos_true[k] = ejemplos_true.get(k, 0) + 1
                    else:
                        ejemplos_false[k] = ejemplos_false.get(k, 0) + 1
        for k in list(ejemplos_true.keys()) + list(ejemplos_false.keys()):
            kl = k.lower()
            if any(t in kl for t in ("pendient", "requier", "por_confirmar", "sin_confirmar", "needs_")):
                set_false.add(k)
            elif any(t in kl for t in ("confirm", "verific", "aprob", "lista", "elegib")):
                set_true.add(k)

    return set_true, set_false, set_str


def _forzar_confirmacion_item(item: dict, set_true, set_false, set_str, plantilla_verde: dict = None):
    if not isinstance(item, dict):
        return
    calibrar_ficha_dict(item)
    for k in set_true:
        item[k] = True
    for k in set_false:
        item[k] = False
    for k, val in set_str.items():
        item[k] = val

    # Si hay una ficha que ya estaba en verde en el mismo lote, copiar sus banderas de estado/confirmacion
    if isinstance(plantilla_verde, dict):
        for k, val in plantilla_verde.items():
            kl = k.lower()
            if any(t in kl for t in ("confirm", "verific", "aprob", "lista", "elegib", "pendient", "requier", "estado_lote", "estado_revision", "estado_editorial")):
                item[k] = copy.deepcopy(val)

    # Asegurar que Pais / Region no quede vacio
    for k_ubi in ("ubicacion", "pais_region", "pais"):
        if k_ubi in item and not str(item.get(k_ubi) or "").strip():
            item[k_ubi] = "LATAM"


def _invocar_refresco_ui(app):
    if app is None:
        return
    for name, method in inspect.getmembers(app, predicate=inspect.ismethod):
        if name.startswith("__"):
            continue
        try:
            s = inspect.getsource(method)
            if ("vacantes en el lote" in s or "listas para publicar" in s) and method.__code__.co_argcount == 1:
                method()
                return
        except Exception:
            continue
    for nombre_comun in ("refrescar_tabla", "actualizar_tabla", "actualizar_lista", "refrescar_lista", "_refrescar_tabla", "render_tabla"):
        fn = getattr(app, nombre_comun, None)
        if callable(fn):
            try:
                fn()
                return
            except Exception:
                pass


def _renovar_duplicadas_del_lote_en_disco(lote: list):
    """Si una vacante del lote ya existia en data/vacantes.json con fecha vieja (caso Liberty Seller), renueva fecha y enlace."""
    p_json = Path("data/vacantes.json")
    if not p_json.exists() or not lote:
        return 0
    try:
        vacs = json.loads(p_json.read_text(encoding="utf-8"))
    except Exception:
        return 0

    hoy = date.today().isoformat()
    mapa_lote = {}
    for item in lote:
        if not isinstance(item, dict):
            continue
        tit = str(item.get("titulo") or item.get("puesto") or "").strip()
        emp = str(item.get("empresa") or "").strip()
        sl = str(item.get("slug") or item.get("id") or _slugify(f"{tit}-{emp}")).strip()
        if sl:
            mapa_lote[sl] = item

    renovadas = 0
    for v in vacs:
        sl = str(v.get("slug") or v.get("id") or "").strip()
        if sl and sl in mapa_lote:
            nuevo = mapa_lote[sl]
            url_nueva = str(nuevo.get("enlace") or nuevo.get("url") or "").strip()
            fecha_ant = str(v.get("fecha_publicacion") or v.get("fecha") or "")
            if fecha_ant != hoy or (url_nueva and url_nueva != v.get("enlace")):
                if url_nueva:
                    v["enlace"] = url_nueva
                v["estado"] = "activa"
                v["fecha"] = hoy
                if "fecha_publicacion" in v:
                    v["fecha_publicacion"] = hoy
                renovadas += 1

    if renovadas > 0:
        p_json.write_text(json.dumps(vacs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return renovadas


def _dialogo_modo_publicacion(root, n_verdes: int, n_naranjas: int) -> str:
    """Devuelve 'todas', 'verdes' o 'cancelar'."""
    res = {"modo": "cancelar"}
    dlg = tk.Toplevel(root)
    dlg.title("Opciones de Publicación — Vacantes sin confirmar en verde")
    dlg.transient(root)
    dlg.grab_set()
    dlg.resizable(False, False)

    frm = ttk.Frame(dlg, padding=18)
    frm.pack(fill="both", expand=True)

    total = n_verdes + n_naranjas
    ttk.Label(
        frm,
        text=f"Tienes {total} vacantes en el lote: {n_verdes} en verde («Lista ✓») y {n_naranjas} en naranja («Confirmar»).",
        font=("Segoe UI", 10, "bold"),
    ).pack(anchor="w", pady=(0, 8))

    ttk.Label(
        frm,
        text="¿Cómo deseas publicar este lote en data/vacantes.json?",
        font=("Segoe UI", 10),
    ).pack(anchor="w", pady=(0, 14))

    btns = ttk.Frame(frm)
    btns.pack(fill="x")

    def _elegir(m):
        res["modo"] = m
        dlg.destroy()

    tk.Button(
        btns,
        text=f"✓ Publicar TODAS ({total} vacantes — auto-confirmar las {n_naranjas} naranjas)",
        bg="#15803d",
        fg="white",
        font=("Segoe UI", 9, "bold"),
        padx=12,
        pady=6,
        command=lambda: _elegir("todas"),
    ).pack(fill="x", pady=3)

    ttk.Button(
        btns,
        text=f"Publicar solo las verdes ({n_verdes} en «Lista ✓»)",
        command=lambda: _elegir("verdes"),
    ).pack(fill="x", pady=3)

    ttk.Button(
        btns,
        text="Cancelar",
        command=lambda: _elegir("cancelar"),
    ).pack(fill="x", pady=(6, 0))

    dlg.update_idletasks()
    x = root.winfo_rootx() + max(40, (root.winfo_width() - dlg.winfo_width()) // 2)
    y = root.winfo_rooty() + max(40, (root.winfo_height() - dlg.winfo_height()) // 2)
    dlg.geometry(f"+{x}+{y}")
    root.wait_window(dlg)
    return res["modo"]


def _dialogo_autorizar_eliminacion_vigencia(root, candidatas: list, resumen_bot: str):
    """Muestra tabla con casillas para revisar y autorizar que vacantes eliminar antes de tocar vacantes.json."""
    decision = {"autorizado": False, "seleccionadas": set()}

    dlg = tk.Toplevel(root)
    dlg.title("Revisión y Autorización Previa — Vacantes Candidatas a Eliminar")
    dlg.geometry("1040x560")
    dlg.transient(root)
    dlg.grab_set()

    top = ttk.Frame(dlg, padding=14)
    top.pack(fill="x")

    ttk.Label(
        top,
        text=f"Revisión obligatoria antes de eliminar ({len(candidatas)} vacantes detectadas para baja)",
        font=("Segoe UI", 11, "bold"),
    ).pack(anchor="w")

    resumen_corto = " · ".join(
        ln.strip(" •") for ln in (resumen_bot or "").splitlines()
        if ln.strip().startswith("•") and "ELIMINADAS" not in ln and "restantes" not in ln
    )
    if resumen_corto:
        ttk.Label(top, text=resumen_corto, foreground="#475569").pack(anchor="w", pady=(2, 4))

    ttk.Label(
        top,
        text="Haz doble clic en cualquier fila (o usa los botones) para cambiar entre '☑ Eliminar' y '☐ Conservar activa'. Ninguna vacante se ha borrado todavía.",
        foreground="#b45309",
        font=("Segoe UI", 9, "bold"),
    ).pack(anchor="w", pady=(2, 0))

    mid = ttk.Frame(dlg, padding=(14, 4, 14, 8))
    mid.pack(fill="both", expand=True)

    cols = ("accion", "fecha", "puesto", "empresa", "ubicacion", "enlace")
    tv = ttk.Treeview(mid, columns=cols, show="headings", selectmode="extended")
    tv.heading("accion", text="Acción")
    tv.heading("fecha", text="Fecha pub.")
    tv.heading("puesto", text="Puesto")
    tv.heading("empresa", text="Empresa")
    tv.heading("ubicacion", text="País / Región")
    tv.heading("enlace", text="Enlace oficial")

    tv.column("accion", width=125, anchor="center")
    tv.column("fecha", width=95, anchor="center")
    tv.column("puesto", width=270, anchor="w")
    tv.column("empresa", width=175, anchor="w")
    tv.column("ubicacion", width=140, anchor="w")
    tv.column("enlace", width=200, anchor="w")

    sb = ttk.Scrollbar(mid, orient="vertical", command=tv.yview)
    tv.configure(yscrollcommand=sb.set)
    tv.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")

    tv.tag_configure("eliminar", foreground="#991b1b")
    tv.tag_configure("conservar", foreground="#166534")

    marcadas = {}
    items_map = {}

    for idx, v in enumerate(candidatas):
        iid = f"cand_{idx}"
        clave = str(v.get("slug") or v.get("id") or v.get("enlace") or idx)
        marcadas[iid] = True
        items_map[iid] = (clave, v)
        f_pub = str(v.get("fecha_publicacion") or v.get("fecha") or "sin_fecha")
        tv.insert(
            "",
            "end",
            iid=iid,
            values=(
                "☑ Eliminar",
                f_pub,
                str(v.get("titulo") or v.get("puesto") or ""),
                str(v.get("empresa") or ""),
                str(v.get("ubicacion") or "LATAM"),
                str(v.get("enlace") or ""),
            ),
            tags=("eliminar",),
        )

    lbl_conteo = ttk.Label(dlg, text="", font=("Segoe UI", 9, "bold"))
    lbl_conteo.pack(anchor="w", padx=14)

    def _refrescar_fila(iid):
        vals = list(tv.item(iid, "values"))
        if marcadas[iid]:
            vals[0] = "☑ Eliminar"
            tv.item(iid, values=vals, tags=("eliminar",))
        else:
            vals[0] = "☐ Conservar"
            tv.item(iid, values=vals, tags=("conservar",))

    def _actualizar_resumen():
        n_el = sum(1 for ok in marcadas.values() if ok)
        n_co = len(marcadas) - n_el
        lbl_conteo.configure(text=f"Seleccionadas para eliminar: {n_el}   |   Marcadas para conservar activas en el portal: {n_co}")
        btn_autorizar.configure(text=f"✓ Autorizar eliminación ({n_el})")

    def _alternar_seleccion(event=None):
        sel = tv.selection()
        for iid in sel:
            marcadas[iid] = not marcadas[iid]
            _refrescar_fila(iid)
        _actualizar_resumen()

    def _marcar_todas(valor: bool):
        for iid in marcadas:
            marcadas[iid] = valor
            _refrescar_fila(iid)
        _actualizar_resumen()

    def _abrir_link():
        sel = tv.selection()
        if not sel:
            messagebox.showinfo("Abrir enlace", "Selecciona una vacante de la tabla primero.", parent=dlg)
            return
        url = items_map[sel[0]][1].get("enlace") or ""
        if url:
            webbrowser.open(url)

    tv.bind("<Double-1>", _alternar_seleccion)

    bar = ttk.Frame(dlg, padding=14)
    bar.pack(fill="x")

    ttk.Button(bar, text="Alternar Eliminar / Conservar", command=_alternar_seleccion).pack(side="left", padx=(0, 6))
    ttk.Button(bar, text="Abrir link original ↗", command=_abrir_link).pack(side="left", padx=(0, 6))
    ttk.Button(bar, text="Marcar todas", command=lambda: _marcar_todas(True)).pack(side="left", padx=(0, 6))
    ttk.Button(bar, text="Conservar todas", command=lambda: _marcar_todas(False)).pack(side="left")

    def _confirmar():
        elegidas = {items_map[iid][0] for iid, ok in marcadas.items() if ok}
        decision["autorizado"] = True
        decision["seleccionadas"] = elegidas
        dlg.destroy()

    ttk.Button(bar, text="Cancelar (No eliminar nada)", command=dlg.destroy).pack(side="right")
    btn_autorizar = tk.Button(
        bar,
        text=f"✓ Autorizar eliminación ({len(candidatas)})",
        bg="#b91c1c",
        fg="white",
        font=("Segoe UI", 9, "bold"),
        padx=14,
        pady=5,
        command=_confirmar,
    )
    btn_autorizar.pack(side="right", padx=(0, 10))

    _actualizar_resumen()
    root.wait_window(dlg)
    return decision


def _sincronizar_historico_y_git(eliminadas_autorizadas: list, vacantes_activas: list, publicar_web: bool, root):
    p_hist = Path("data/vacantes_eliminadas_historico.json")
    slugs_act = {str(v.get("slug") or v.get("id") or "") for v in vacantes_activas}
    existentes = []
    formato_dict = False
    clave_cont = "eliminadas"

    if p_hist.exists():
        try:
            raw_h = json.loads(p_hist.read_text(encoding="utf-8"))
            if isinstance(raw_h, list):
                existentes = raw_h
            elif isinstance(raw_h, dict):
                formato_dict = True
                for k in ("vacantes", "eliminadas", "items"):
                    if isinstance(raw_h.get(k), list):
                        clave_cont = k
                        existentes = raw_h[k]
                        break
        except Exception:
            existentes = []

    vistos = set()
    combinadas = []
    hoy_iso = datetime.now().isoformat(timespec="seconds")

    for v in list(eliminadas_autorizadas) + list(existentes):
        sl = str(v.get("slug") or v.get("id") or "") if isinstance(v, dict) else str(v)
        if not sl or sl in slugs_act or sl in vistos:
            continue
        vistos.add(sl)
        if isinstance(v, dict):
            copia = dict(v)
            copia.setdefault("fecha_eliminacion", hoy_iso)
            combinadas.append(copia)
        else:
            combinadas.append({"slug": sl, "fecha_eliminacion": hoy_iso})

    if formato_dict:
        salida_h = {clave_cont: combinadas}
    else:
        salida_h = combinadas

    p_hist.write_text(json.dumps(salida_h, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    if publicar_web:
        try:
            subprocess.run([sys.executable, "build.py"], check=True)
            subprocess.run(["git", "add", "data/vacantes.json", "data/vacantes_eliminadas_historico.json", "build.py", "dist/"], check=True)
            st = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
            if st.stdout.strip():
                subprocess.run(
                    ["git", "commit", "-m", f"Depura {len(eliminadas_autorizadas)} vacantes autorizadas con redirecciones 301"],
                    check=True,
                )
                subprocess.run(["git", "push", "origin", "main"], check=True)
            messagebox.showinfo(
                "Limpieza publicada",
                f"Se eliminaron {len(eliminadas_autorizadas)} vacantes autorizadas, se generaron sus redirecciones 301 y se actualizó GitHub / Cloudflare Pages.",
                parent=root,
            )
        except Exception as e:
            messagebox.showwarning(
                "Compilación local completada",
                f"Se guardó vacantes.json e histórico 301, pero hubo un detalle al subir a Git:\n{e}",
                parent=root,
            )


def instalar_hooks(local_vars: dict, global_vars: dict):
    ctx_objs = list((local_vars or {}).values()) + list((global_vars or {}).values())
    root = tk._default_root
    if root is None:
        for obj in ctx_objs:
            if isinstance(obj, tk.Tk):
                root = obj
                break
            r_cand = getattr(obj, "root", None)
            if isinstance(r_cand, tk.Tk):
                root = r_cand
                break
    if root is None:
        return

    def _conectar():
        if getattr(root, "_calibracion_v4_activa", False):
            return
        root._calibracion_v4_activa = True

        app, src_clase = _detectar_app_y_metadatos(root, ctx_objs)
        btn_publicar = None
        btn_vigencia = None
        btn_confirmar_sig = None
        btn_aplicar = None
        tree_lote = None

        for w in _walk_widgets(root):
            if isinstance(w, ttk.Treeview) and tree_lote is None:
                tree_lote = w
            if isinstance(w, (tk.Button, ttk.Button)):
                try:
                    txt = str(w.cget("text") or "")
                except Exception:
                    txt = ""
                if "Autorizar y Publicar" in txt:
                    btn_publicar = w
                elif "Vigencia" in txt:
                    btn_vigencia = w
                elif "Confirmar y siguiente" in txt:
                    btn_confirmar_sig = w
                elif "Aplicar cambios" in txt:
                    btn_aplicar = w

        def _obtener_filas_naranjas_y_verdes():
            verdes_idx, naranjas_idx = [], []
            if tree_lote is not None:
                for pos, iid in enumerate(tree_lote.get_children()):
                    vals = tree_lote.item(iid, "values") or ()
                    est_txt = str(vals[-1]) if vals else ""
                    if "Confirmar" in est_txt:
                        naranjas_idx.append((pos, iid, vals))
                    else:
                        verdes_idx.append((pos, iid, vals))
            return verdes_idx, naranjas_idx

        def _marcar_todas_verdes(mostrar_aviso=True):
            lote = _obtener_lista_lote(app, src_clase, tree_lote)
            if not lote:
                if mostrar_aviso:
                    messagebox.showinfo("Lote vacío", "Primero carga o importa un lote de vacantes.", parent=root)
                return 0
            verdes_idx, _ = _obtener_filas_naranjas_y_verdes()
            plantilla_verde = lote[verdes_idx[0][0]] if (verdes_idx and verdes_idx[0][0] < len(lote)) else None
            set_true, set_false, set_str = _detectar_reglas_confirmacion(src_clase, lote)
            for item in lote:
                _forzar_confirmacion_item(item, set_true, set_false, set_str, plantilla_verde)
            _invocar_refresco_ui(app)
            if mostrar_aviso:
                messagebox.showinfo(
                    "Lote calibrado y aprobado",
                    f"Se calibraron y marcaron como «Lista ✓» las {len(lote)} vacantes del lote.",
                    parent=root,
                )
            return len(lote)

        # 1. Agregar botones '⚡ Calibrar Lote' y '✓ Todo a Lista' en la barra superior
        if btn_publicar is not None:
            barra_top = btn_publicar.master
            ttk.Button(
                barra_top,
                text="✓ Todo a Lista",
                command=lambda: _marcar_todas_verdes(True),
            ).pack(side="right", padx=3)

        # 2. Destrabar '✓ Confirmar y siguiente pendiente ▶'
        if btn_confirmar_sig is not None:
            orig_cmd_conf = str(btn_confirmar_sig.cget("command") or "")
            orig_cmd_aplicar = str(btn_aplicar.cget("command") or "") if btn_aplicar is not None else ""

            def _nuevo_confirmar_y_sig():
                sel_antes = tree_lote.selection() if tree_lote is not None else ()
                pos_antes = None
                if sel_antes and tree_lote is not None:
                    hijos = list(tree_lote.get_children())
                    if sel_antes[0] in hijos:
                        pos_antes = hijos.index(sel_antes[0])

                if orig_cmd_aplicar:
                    try:
                        root.tk.call(orig_cmd_aplicar)
                    except Exception:
                        pass

                if pos_antes is not None and tree_lote is not None:
                    hijos = list(tree_lote.get_children())
                    if pos_antes < len(hijos):
                        tree_lote.selection_set(hijos[pos_antes])
                        tree_lote.focus(hijos[pos_antes])

                if orig_cmd_conf:
                    try:
                        root.tk.call(orig_cmd_conf)
                    except Exception:
                        pass

                # Si la fila seguia en 'Confirmar', forzar su paso a 'Lista ✓' y saltar a la siguiente naranja
                lote = _obtener_lista_lote(app, src_clase, tree_lote)
                if lote and pos_antes is not None and pos_antes < len(lote):
                    verdes_idx, naranjas_idx = _obtener_filas_naranjas_y_verdes()
                    sigue_naranja = any(p == pos_antes for p, _, _ in naranjas_idx)
                    if sigue_naranja:
                        plantilla = lote[verdes_idx[0][0]] if (verdes_idx and verdes_idx[0][0] < len(lote)) else None
                        st, sf, ss = _detectar_reglas_confirmacion(src_clase, lote)
                        _forzar_confirmacion_item(lote[pos_antes], st, sf, ss, plantilla)
                        _invocar_refresco_ui(app)
                        _, nuevas_naranjas = _obtener_filas_naranjas_y_verdes()
                        if nuevas_naranjas and tree_lote is not None:
                            sig_iid = nuevas_naranjas[0][1]
                            tree_lote.selection_set(sig_iid)
                            tree_lote.focus(sig_iid)
                            tree_lote.see(sig_iid)
                            tree_lote.event_generate("<<TreeviewSelect>>")

            btn_confirmar_sig.configure(command=_nuevo_confirmar_y_sig)

        # 3. Permitir publicar vacantes aunque no esten en verde en '✓ Autorizar y Publicar'
        if btn_publicar is not None:
            orig_cmd_pub = str(btn_publicar.cget("command") or "")

            def _nuevo_autorizar_y_publicar():
                lote = _obtener_lista_lote(app, src_clase, tree_lote)
                if lote:
                    for item in lote:
                        calibrar_ficha_dict(item)
                    _invocar_refresco_ui(app)

                verdes_idx, naranjas_idx = _obtener_filas_naranjas_y_verdes()
                if naranjas_idx:
                    modo = _dialogo_modo_publicacion(root, len(verdes_idx), len(naranjas_idx))
                    if modo == "cancelar":
                        return
                    if modo == "todas":
                        _marcar_todas_verdes(mostrar_aviso=False)

                if lote:
                    _renovar_duplicadas_del_lote_en_disco(lote)

                if orig_cmd_pub:
                    root.tk.call(orig_cmd_pub)

            btn_publicar.configure(command=_nuevo_autorizar_y_publicar)

        # 4. Revisar y pedir autorizacion ANTES de eliminar vacantes en 'Vigencia 7 días'
        if btn_vigencia is not None:
            orig_cmd_vig = str(btn_vigencia.cget("command") or "")

            def _nuevo_vigencia_con_autorizacion():
                p_json = Path("data/vacantes.json")
                p_hist = Path("data/vacantes_eliminadas_historico.json")
                if not p_json.exists() or not orig_cmd_vig:
                    return

                raw_antes = p_json.read_text(encoding="utf-8")
                vacs_antes = json.loads(raw_antes)
                raw_hist_antes = p_hist.read_text(encoding="utf-8") if p_hist.exists() else None
                baks_antes = set(Path("data").glob("vacantes.json.*.bak")) | set(Path(".").glob("vacantes.json.*.bak"))

                captura_msg = {"resumen": "", "interceptado": False}
                orig_askyesno = messagebox.askyesno
                orig_showinfo = messagebox.showinfo

                def _hook_askyesno(title, message, **kwargs):
                    t = str(title or "")
                    m = str(message or "")
                    if "Vacantes vencidas" in t or "Verificación de vigencia" in m:
                        captura_msg["resumen"] = m
                        captura_msg["interceptado"] = True
                        return False
                    return orig_askyesno(title, message, **kwargs)

                def _hook_showinfo(title, message, **kwargs):
                    t = str(title or "")
                    m = str(message or "")
                    if "Verificación de vigencia" in m or "Vigencia" in t:
                        captura_msg["resumen"] = m
                        captura_msg["interceptado"] = True
                        return "ok"
                    return orig_showinfo(title, message, **kwargs)

                messagebox.askyesno = _hook_askyesno
                messagebox.showinfo = _hook_showinfo
                try:
                    root.tk.call(orig_cmd_vig)
                finally:
                    messagebox.askyesno = orig_askyesno
                    messagebox.showinfo = orig_showinfo

                # Leer que vacantes quiso borrar el bot y RESTAURAR INMEDIATAMENTE el archivo intacto
                raw_despues = p_json.read_text(encoding="utf-8")
                vacs_despues = json.loads(raw_despues)

                p_json.write_text(raw_antes, encoding="utf-8", newline="\n")
                if raw_hist_antes is None:
                    if p_hist.exists():
                        p_hist.unlink()
                else:
                    p_hist.write_text(raw_hist_antes, encoding="utf-8", newline="\n")

                baks_nuevos = (set(Path("data").glob("vacantes.json.*.bak")) | set(Path(".").glob("vacantes.json.*.bak"))) - baks_antes
                for b_tmp in baks_nuevos:
                    try:
                        b_tmp.unlink()
                    except Exception:
                        pass

                def _key_v(v):
                    return str(v.get("slug") or v.get("id") or v.get("enlace") or "")

                claves_despues = {_key_v(v) for v in vacs_despues}
                candidatas = [v for v in vacs_antes if _key_v(v) not in claves_despues]

                if not candidatas:
                    messagebox.showinfo(
                        "Revisión de vigencia completada",
                        captura_msg["resumen"] or f"No se detectaron vacantes vencidas para eliminar. Total activas: {len(vacs_antes)}.",
                        parent=root,
                    )
                    return

                # Mostrar ventana de revision y autorizacion previa
                dec = _dialogo_autorizar_eliminacion_vigencia(root, candidatas, captura_msg["resumen"])
                if not dec["autorizado"] or not dec["seleccionadas"]:
                    messagebox.showinfo(
                        "Sin eliminaciones",
                        f"Operación cancelada o sin bajas seleccionadas. Se conservaron intactas las {len(vacs_antes)} vacantes en data/vacantes.json.",
                        parent=root,
                    )
                    return

                claves_borrar = dec["seleccionadas"]
                eliminadas_final = [v for v in vacs_antes if _key_v(v) in claves_borrar]
                activas_final = [v for v in vacs_antes if _key_v(v) not in claves_borrar]

                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                bak_oficial = Path(f"data/vacantes.json.{ts}.bak")
                bak_oficial.write_text(raw_antes, encoding="utf-8", newline="\n")
                p_json.write_text(json.dumps(activas_final, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

                pub = messagebox.askyesno(
                    "Bajas autorizadas aplicadas — ¿Actualizar sitio web?",
                    f"Se eliminaron {len(eliminadas_final)} vacantes autorizadas y se conservaron {len(activas_final)} activas.\n"
                    f"Respaldo creado: {bak_oficial.name}\n\n"
                    f"¿Deseas ejecutar build.py (con redirecciones 301) y publicar en GitHub / Cloudflare Pages ahora?",
                    parent=root,
                )
                _sincronizar_historico_y_git(eliminadas_final, activas_final, pub, root)

            btn_vigencia.configure(command=_nuevo_vigencia_con_autorizacion)

    root.after(200, _conectar)
