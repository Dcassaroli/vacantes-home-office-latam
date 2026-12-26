import json

with open("data/articulos.json", encoding="utf-8") as f:
    datos = json.load(f)

slug = "como-evitar-estafas-trabajo-remoto-latam"

def buscar(obj):
    if isinstance(obj, dict):
        if obj.get("slug") == slug:
            return obj
        for v in obj.values():
            r = buscar(v)
            if r:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = buscar(v)
            if r:
                return r

art = buscar(datos)

if not art:
    raise SystemExit("No se encontró el artículo.")

print("Campos del artículo:")
for k, v in art.items():
    if isinstance(v, str):
        print(f"{k}: {len(v)} caracteres | {v[:100].replace(chr(10), ' ')}")
    else:
        print(f"{k}: {type(v).__name__}")
