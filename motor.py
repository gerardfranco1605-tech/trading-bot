"""Motor común: ejecuta todos los análisis y devuelve los resultados."""
import math

import numpy as np
import pandas as pd

import analisis
import datos


def _grafico(s, n=252):
    c = s.iloc[-n:]
    m50 = s.rolling(50).mean().iloc[-n:]
    m200 = s.rolling(200).mean().iloc[-n:]
    r = lambda v: None if pd.isna(v) else float(f"{float(v):.5g}")
    return {
        "fechas": [d.strftime("%Y-%m-%d") for d in c.index],
        "precio": [r(v) for v in c.values],
        "media50": [r(v) for v in m50.values],
        "media200": [r(v) for v in m200.values],
    }


def limpiar(o):
    """Convierte a tipos JSON (NaN -> None, numpy -> Python)."""
    if isinstance(o, dict):
        return {str(k): limpiar(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [limpiar(v) for v in o]
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def analizar(cfg, demo=False, log=print):
    valores = cfg["valores"]
    tickers = [v["ticker"] for v in valores]
    fp = datos.precios_demo if demo else datos.precios
    fn = datos.noticias_demo if demo else datos.noticias
    fy = datos.noticias_yahoo_demo if demo else datos.noticias_yahoo
    ff = datos.fundamentales_demo if demo else datos.fundamentales
    max_n = cfg.get("max_noticias", 30)

    log(f"Descargando precios de {len(tickers)} activos...")
    precios, volumenes = fp(tickers)
    log("Descargando indicadores macro...")
    series_macro, _ = fp(list(datos.MACRO))
    m = analisis.macro(series_macro)
    for f in m["tabla"]:
        f["nombre"] = datos.MACRO.get(f["ticker"], f["ticker"])
    referencia = series_macro.get("^GSPC")

    log("Analizando noticias de contexto...")
    contexto = {}
    for k, (titulo, q) in datos.CONSULTAS_CONTEXTO.items():
        c = analisis.sentimiento(fn(q, max_n), guardar=40)
        c["titulo"] = titulo
        contexto[k] = c
    noticias_ctx = float(np.mean([c["puntuacion"] for c in contexto.values()]))

    resultados = []
    for i, v in enumerate(valores, 1):
        t = v["ticker"]
        if t not in precios:
            continue
        cat = v.get("categoria", "Otros")
        log(f"[{i}/{len(valores)}] {t}...")
        s = precios[t]
        tec = analisis.tecnico(s, volumenes.get(t), referencia)
        prob, p_prob = analisis.probabilidades(s, cfg["horizontes"])
        fund = ff(t)
        p_anal, mot_anal = analisis.analistas(fund, tec["precio"])

        nombre_q = v.get("noticias") or f'"{v["nombre"]}"'
        tit = fn(nombre_q, max_n) + fy(t)
        if cat.startswith("Acciones"):
            tit += fn(f'{nombre_q} regulation OR lawsuit OR government OR tariff OR investigation', max_n // 2)
        nots = analisis.sentimiento(tit)

        punt = {
            "tecnico": tec["puntuacion"],
            "probabilidad": p_prob,
            "noticias": 0.7 * nots["puntuacion"] + 0.3 * noticias_ctx,
            "analistas": p_anal,
            "macro": m["puntuacion"],
        }
        sen = analisis.senal(punt, cfg["pesos"], cfg["umbral_favorable"], cfg["umbral_desfavorable"])
        resultados.append({"ticker": t, "nombre": v["nombre"], "categoria": cat,
                           "tecnico": tec, "prob": prob, "fundamental": fund,
                           "motivos_analistas": mot_anal, "noticias": nots,
                           "puntuaciones": punt, "senal": sen, "grafico": _grafico(s)})
        if not demo:
            import time
            time.sleep(0.1)   # no saturar las fuentes de datos

    resultados.sort(key=lambda r: -r["senal"]["total"])
    categorias = []
    for v in valores:
        c = v.get("categoria", "Otros")
        if c not in categorias:
            categorias.append(c)
    return {
        "fecha": pd.Timestamp.now(tz="Europe/Madrid").strftime("%Y-%m-%d %H:%M"),
        "ts": int(pd.Timestamp.now(tz="UTC").timestamp()),
        "demo": demo,
        "horizontes": cfg["horizontes"],
        "categorias": categorias,
        "resultados": resultados,
        "macro": m,
        "contexto": contexto,
        "series": precios,          # no se exporta a JSON
    }
