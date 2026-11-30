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
    return {
        "fechas": [d.strftime("%Y-%m-%d") for d in c.index],
        "precio": [round(float(v), 4) for v in c.values],
        "media50": [None if pd.isna(v) else round(float(v), 4) for v in m50.values],
        "media200": [None if pd.isna(v) else round(float(v), 4) for v in m200.values],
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
    if isinstance(o, np.integer):
        return int(o)
    return o


def analizar(cfg, demo=False, log=print):
    valores = cfg["valores"]
    tickers = [v["ticker"] for v in valores]
    fp = datos.precios_demo if demo else datos.precios
    fn = datos.noticias_demo if demo else datos.noticias

    log("Descargando precios...")
    precios = fp(tickers)
    log("Descargando indicadores macro...")
    series_macro = fp(list(datos.MACRO))
    m = analisis.macro(series_macro)
    for f in m["tabla"]:
        f["nombre"] = datos.MACRO.get(f["ticker"], f["ticker"])

    log("Analizando noticias de contexto...")
    contexto = {k: analisis.sentimiento(fn(q, cfg["max_noticias"]))
                for k, q in datos.CONSULTAS_CONTEXTO.items()}
    noticias_ctx = sum(c["puntuacion"] for c in contexto.values()) / len(contexto)

    resultados = []
    for v in valores:
        t = v["ticker"]
        if t not in precios:
            continue
        log(f"Analizando {t}...")
        s = precios[t]
        tec = analisis.tecnico(s)
        prob, p_prob = analisis.probabilidades(s, cfg["horizontes"])
        tit = fn(f'"{v["nombre"]}"', cfg["max_noticias"]) + \
            fn(f'"{v["nombre"]}" regulation OR government OR lawsuit OR tariff', cfg["max_noticias"] // 2)
        nots = analisis.sentimiento(tit)
        punt = {
            "tecnico": tec["puntuacion"],
            "probabilidad": p_prob,
            "noticias": 0.7 * nots["puntuacion"] + 0.3 * noticias_ctx,
            "macro": m["puntuacion"],
        }
        sen = analisis.senal(punt, cfg["pesos"], cfg["umbral_favorable"], cfg["umbral_desfavorable"])
        resultados.append({"ticker": t, "nombre": v["nombre"], "tecnico": tec, "prob": prob,
                           "noticias": nots, "puntuaciones": punt, "senal": sen, "grafico": _grafico(s)})

    resultados.sort(key=lambda r: -r["senal"]["total"])
    return {
        "fecha": pd.Timestamp.now(tz="Europe/Madrid").strftime("%Y-%m-%d %H:%M"),
        "demo": demo,
        "horizontes": cfg["horizontes"],
        "resultados": resultados,
        "macro": m,
        "contexto": contexto,
        "series": precios,          # no se exporta a JSON
    }
