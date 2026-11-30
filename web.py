"""Genera la página web (un solo index.html con los datos dentro)."""
import json
import os

from motor import limpiar

PLANTILLA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plantilla.html")


def generar(res, evaluacion, carpeta):
    datos = {k: v for k, v in res.items() if k != "series"}
    datos["evaluacion"] = evaluacion
    js = json.dumps(limpiar(datos), ensure_ascii=False).replace("<", "\\u003c")
    with open(PLANTILLA, encoding="utf-8") as f:
        html = f.read().replace("/*__DATOS__*/", js)
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "index.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(carpeta, ".nojekyll"), "w") as f:
        f.write("")
    return ruta
