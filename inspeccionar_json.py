import json
from pathlib import Path
from pprint import pprint

data = json.loads(Path("data/vacantes.json").read_text(encoding="utf-8-sig"))

print("TIPO DE DATOS:", type(data).__name__)

if isinstance(data, dict):
    print("\nCLAVES PRINCIPALES:")
    print(list(data.keys()))

    for key, value in data.items():
        if isinstance(value, list):
            print(f"\nLISTA: {key} | REGISTROS: {len(value)}")
            if value and isinstance(value[0], dict):
                print("CLAVES DEL PRIMER REGISTRO:")
                print(list(value[0].keys()))
                print("\nPRIMER REGISTRO:")
                pprint(value[0])
            break

elif isinstance(data, list):
    print("REGISTROS:", len(data))
    if data:
        print("CLAVES DEL PRIMER REGISTRO:")
        print(list(data[0].keys()))
        pprint(data[0])
