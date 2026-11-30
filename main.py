"""
ASISTENTE DE TRADING · uso:

  python main.py informe            -> genera el informe de hoy y lo abre en el navegador
  python main.py informe --demo     -> igual, con datos inventados (para probar sin internet)
  python main.py registrar compra ASTS 10 25.40      -> anota una compra que hiciste en Trade Republic
  python main.py registrar venta  ASTS 5  31.00 --comision 1 --nota "recojo beneficios"
  python main.py cartera            -> muestra tus posiciones
  python main.py operaciones        -> lista todas tus operaciones registradas
"""
import argparse
import os
import sys
import webbrowser

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datos, diario, informe, motor  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))


def cargar_config():
    with open(os.path.join(BASE, "config.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def hacer_informe(demo=False, abrir=True):
    cfg = cargar_config()
    res = motor.analizar(cfg, demo=demo)
    resultados = res["resultados"]
    if not resultados:
        print("No se pudo analizar ningún valor. ¿Tienes conexión a internet?")
        return
    precios = res["series"]
    actuales = {t: float(s.iloc[-1]) for t, s in precios.items()}
    filas, realizado = diario.cartera(actuales)
    evaluacion = None
    if not demo:
        diario.guardar_senales(resultados)
        evaluacion = diario.evaluar_senales(precios)
    contenido = informe.generar(resultados, res["macro"], res["contexto"], filas, realizado, evaluacion,
                                cfg["horizontes"], demo=demo)
    carpeta = os.path.join(BASE, "informes")
    os.makedirs(carpeta, exist_ok=True)
    import pandas as pd
    ruta = os.path.join(carpeta, f"informe_{pd.Timestamp.now():%Y-%m-%d}{'_demo' if demo else ''}.html")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(contenido)
    print(f"\nInforme guardado en: {ruta}")
    for r in resultados:
        print(f"  {r['ticker']:10} {r['senal']['total']:+.2f}  {r['senal']['texto']}  (confianza {r['senal']['confianza']})")
    if abrir:
        webbrowser.open("file://" + os.path.abspath(ruta))


def main():
    p = argparse.ArgumentParser(description="Asistente de trading: análisis diario para decidir tú.")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("informe"); i.add_argument("--demo", action="store_true")
    i.add_argument("--no-abrir", action="store_true")
    r = sub.add_parser("registrar")
    r.add_argument("tipo", choices=["compra", "venta"]); r.add_argument("ticker")
    r.add_argument("cantidad", type=float); r.add_argument("precio", type=float)
    r.add_argument("--comision", type=float, default=1.0); r.add_argument("--nota", default="")
    sub.add_parser("cartera"); sub.add_parser("operaciones")
    a = p.parse_args()

    if a.cmd == "informe":
        hacer_informe(a.demo, not a.no_abrir)
    elif a.cmd == "registrar":
        diario.registrar(a.tipo, a.ticker, a.cantidad, a.precio, a.comision, a.nota)
        print(f"Registrada {a.tipo} de {a.cantidad:g} {a.ticker.upper()} a {a.precio}")
    elif a.cmd == "cartera":
        ops = diario.operaciones()
        precios = datos.precios(list(ops.ticker.unique()), "5d")[0] if len(ops) else {}
        filas, realizado = diario.cartera({t: float(s.iloc[-1]) for t, s in precios.items()})
        for f in filas:
            g = f"{f['ganancia_pct']*100:+.1f}%" if f["ganancia_pct"] is not None else "–"
            print(f"{f['ticker']:10} {f['cantidad']:>8g} @ {f['precio_medio']:.2f}  ahora {f['precio_actual']}  {g}")
        print(f"Ganancia realizada: {realizado:+.2f}")
    elif a.cmd == "operaciones":
        print(diario.operaciones().to_string(index=False))


if __name__ == "__main__":
    main()
