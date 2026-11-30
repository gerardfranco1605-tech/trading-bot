"""Análisis técnico, fundamental, macro, de noticias y predicción probabilística."""
import numpy as np
import pandas as pd


def _clip(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return 0.0
    if np.isnan(x):
        return 0.0
    return float(max(-1.0, min(1.0, x)))


def _ret(s, n):
    return float(s.iloc[-1] / s.iloc[-n - 1] - 1) if len(s) > n else None


# ------------------------------- TÉCNICO -------------------------------

def rsi(s, n=14):
    d = s.diff()
    sube = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    baja = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + sube / baja.replace(0, np.nan))


def tecnico(s, volumen=None, referencia=None):
    precio = float(s.iloc[-1])
    sma20 = float(s.rolling(20).mean().iloc[-1])
    sma50 = float(s.rolling(50).mean().iloc[-1])
    sma200 = float(s.rolling(200).mean().iloc[-1]) if len(s) >= 200 else np.nan
    r = float(rsi(s).iloc[-1])

    ema12, ema26 = s.ewm(span=12, adjust=False).mean(), s.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_senal = macd.ewm(span=9, adjust=False).mean()
    macd_hist = float((macd - macd_senal).iloc[-1])

    std20 = float(s.rolling(20).std().iloc[-1])
    boll_b = (precio - (sma20 - 2 * std20)) / (4 * std20) if std20 > 0 else 0.5

    lr = np.log(s).diff().dropna()
    vol = float(lr.iloc[-252:].std() * np.sqrt(252))
    media_anual = float(lr.iloc[-252:].mean() * 252)
    sharpe = media_anual / vol if vol > 0 else 0.0

    ult = s.iloc[-252:]
    max52, min52 = float(ult.max()), float(ult.min())
    dd = s / s.cummax() - 1
    inicio_anyo = s[s.index.year == s.index[-1].year]
    ytd = float(precio / s[s.index < inicio_anyo.index[0]].iloc[-1] - 1) if len(s[s.index < inicio_anyo.index[0]]) else None

    beta = correl = None
    if referencia is not None:
        rr = np.log(referencia).diff()
        j = pd.concat([lr, rr], axis=1, join="inner").dropna().iloc[-252:]
        if len(j) > 60 and j.iloc[:, 1].var() > 0:
            beta = float(j.iloc[:, 0].cov(j.iloc[:, 1]) / j.iloc[:, 1].var())
            correl = float(j.iloc[:, 0].corr(j.iloc[:, 1]))

    vol_rel = None
    if volumen is not None and len(volumen) > 25 and volumen.iloc[-21:-1].mean() > 0:
        vol_rel = float(volumen.iloc[-1] / volumen.iloc[-21:-1].mean())

    mom3, mom6 = _ret(s, 63) or 0.0, _ret(s, 126) or 0.0
    puntos, motivos = 0.0, []
    if not np.isnan(sma200):
        if precio > sma200:
            puntos += 0.25; motivos.append("Precio por encima de la media de 200 días (tendencia alcista de fondo)")
        else:
            puntos -= 0.25; motivos.append("Precio por debajo de la media de 200 días (tendencia bajista de fondo)")
    if precio > sma50:
        puntos += 0.15; motivos.append("Por encima de la media de 50 días")
    else:
        puntos -= 0.15; motivos.append("Por debajo de la media de 50 días")
    if macd_hist > 0:
        puntos += 0.1; motivos.append("MACD positivo: impulso alcista a corto plazo")
    else:
        puntos -= 0.1; motivos.append("MACD negativo: impulso bajista a corto plazo")
    if r > 70:
        puntos -= 0.2; motivos.append(f"RSI {r:.0f}: sobrecompra, posible corrección")
    elif r < 30:
        puntos += 0.2; motivos.append(f"RSI {r:.0f}: sobreventa, posible rebote")
    if boll_b > 1:
        motivos.append("Por encima de la banda de Bollinger superior (movimiento extremo)")
    elif boll_b < 0:
        motivos.append("Por debajo de la banda de Bollinger inferior (movimiento extremo)")
    if vol_rel and vol_rel > 2:
        motivos.append(f"Volumen {vol_rel:.1f} veces superior a la media: interés inusual")
    puntos += _clip(mom3 * 2) * 0.15 + _clip(mom6) * 0.15

    return {
        "precio": precio, "sma20": sma20, "sma50": sma50, "sma200": sma200, "rsi": r,
        "macd_hist": macd_hist, "bollinger_b": float(boll_b),
        "r1s": _ret(s, 5), "r1m": _ret(s, 21), "mom3": mom3, "mom6": mom6, "ytd": ytd,
        "r1a": _ret(s, 252), "r3a": _ret(s, 756), "r5a": _ret(s, 1250),
        "volatilidad": vol, "sharpe": sharpe, "max52": max52, "min52": min52,
        "caida_max": precio / max52 - 1, "sobre_min": precio / min52 - 1,
        "drawdown_1a": float(dd.iloc[-252:].min()), "drawdown_5a": float(dd.min()),
        "beta": beta, "correlacion": correl, "volumen_relativo": vol_rel,
        "puntuacion": _clip(puntos), "motivos": motivos,
    }


# ------------------------------- ANALISTAS / FUNDAMENTAL -------------------------------

def analistas(f, precio):
    """Puntuación a partir del precio objetivo y la recomendación media de los analistas."""
    if not f:
        return None, []
    pts, peso, motivos = 0.0, 0.0, []
    obj = f.get("targetMeanPrice")
    if obj and precio:
        pot = obj / precio - 1
        pts += _clip(pot * 2.5) * 0.6; peso += 0.6
        motivos.append(f"Precio objetivo medio de analistas {obj:.2f} ({pot*100:+.0f}% de potencial)")
    rec = f.get("recommendationMean")
    if rec:
        pts += _clip((3 - rec) / 2) * 0.4; peso += 0.4
        motivos.append(f"Recomendación media {rec:.1f} (1 = compra fuerte, 5 = venta) de "
                       f"{f.get('numberOfAnalystOpinions') or '?'} analistas")
    pe = f.get("trailingPE")
    if pe:
        if pe > 60:
            motivos.append(f"PER {pe:.0f}: valoración muy exigente")
        elif 0 < pe < 12:
            motivos.append(f"PER {pe:.0f}: valoración baja")
    if peso == 0:
        return None, motivos
    return _clip(pts / peso), motivos


# ------------------------------- MACRO -------------------------------

def macro(series):
    puntos, motivos, tabla = 0.0, [], []
    for t, s in series.items():
        v = float(s.iloc[-1])
        tabla.append({"ticker": t, "valor": v, "cambio_1m": _ret(s, 21) or 0.0,
                      "cambio_1a": _ret(s, 252)})
    vix = series.get("^VIX")
    if vix is not None:
        v = float(vix.iloc[-1])
        if v < 16:
            puntos += 0.3; motivos.append(f"VIX {v:.1f}: mercado tranquilo")
        elif v > 28:
            puntos -= 0.4; motivos.append(f"VIX {v:.1f}: miedo elevado en el mercado")
        else:
            motivos.append(f"VIX {v:.1f}: nerviosismo moderado")
    for t, nombre in [("^GSPC", "S&P 500"), ("^STOXX50E", "Euro Stoxx 50")]:
        s = series.get(t)
        if s is not None and len(s) >= 200:
            if s.iloc[-1] > s.rolling(200).mean().iloc[-1]:
                puntos += 0.2; motivos.append(f"{nombre} en tendencia alcista")
            else:
                puntos -= 0.2; motivos.append(f"{nombre} en tendencia bajista")
    tnx = series.get("^TNX")
    if tnx is not None and len(tnx) > 63:
        d = float(tnx.iloc[-1] - tnx.iloc[-63])
        if d > 0.4:
            puntos -= 0.2; motivos.append(f"Tipos a 10 años subiendo (+{d:.2f} pp en 3 meses): presión sobre bolsa")
        elif d < -0.4:
            puntos += 0.1; motivos.append(f"Tipos a 10 años bajando ({d:.2f} pp en 3 meses)")
    oil = series.get("CL=F")
    if oil is not None and len(oil) > 21 and oil.iloc[-1] / oil.iloc[-21] - 1 > 0.15:
        puntos -= 0.1; motivos.append("Petróleo dispara (+15% en un mes): riesgo inflacionario o geopolítico")
    return {"puntuacion": _clip(puntos), "motivos": motivos, "tabla": tabla}


# ------------------------------- NOTICIAS -------------------------------

_vader = None


def puntuar(texto):
    global _vader
    if _vader is None:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        _vader = SentimentIntensityAnalyzer()
    return _vader.polarity_scores(texto)["compound"]


def sentimiento(titulares, guardar=25):
    """Sentimiento medio de los titulares entre -1 (negativo) y +1 (positivo)."""
    vistos, lista = set(), []
    for n in titulares:
        clave = n["titulo"].lower()[:80]
        if clave in vistos:
            continue
        vistos.add(clave)
        lista.append({**n, "p": round(puntuar(n["titulo"]), 3)})
    if not lista:
        return {"puntuacion": 0.0, "n": 0, "positivos": [], "negativos": [], "todas": [],
                "n_pos": 0, "n_neg": 0}
    media = float(np.mean([x["p"] for x in lista]))
    orden = sorted(lista, key=lambda x: x["p"])
    return {
        "puntuacion": _clip(media * 1.5), "n": len(lista),
        "n_pos": sum(x["p"] > 0.2 for x in lista), "n_neg": sum(x["p"] < -0.2 for x in lista),
        "positivos": [x for x in orden[::-1][:5] if x["p"] > 0.2],
        "negativos": [x for x in orden[:5] if x["p"] < -0.2],
        "todas": lista[:guardar],
    }


# ------------------------------- PROBABILIDADES -------------------------------

def montecarlo(s, dias, n=10_000, semilla=0):
    """Simula miles de futuros posibles remuestreando los rendimientos diarios de los últimos 2 años."""
    r = np.log(s).diff().dropna().iloc[-504:].values
    rng = np.random.default_rng(semilla)
    sim = rng.choice(r, size=(n, dias)).sum(axis=1)
    ret = np.exp(sim) - 1
    sube, baja = ret[ret > 0], ret[ret <= 0]
    lo, hi = np.percentile(ret, [1, 99])
    if hi <= lo:
        hi = lo + 1e-6
    cuenta, _ = np.histogram(np.clip(ret, lo, hi), bins=30, range=(lo, hi))
    return {
        "prob_sube": float((ret > 0).mean()),
        "media": float(ret.mean()),
        "mediana": float(np.median(ret)),
        "p5": float(np.percentile(ret, 5)), "p25": float(np.percentile(ret, 25)),
        "p75": float(np.percentile(ret, 75)), "p95": float(np.percentile(ret, 95)),
        "si_sube": float(np.median(sube)) if len(sube) else 0.0,
        "si_baja": float(np.median(baja)) if len(baja) else 0.0,
        "prob_mas10": float((ret > 0.10).mean()),
        "prob_menos10": float((ret < -0.10).mean()),
        "prob_mas20": float((ret > 0.20).mean()),
        "prob_menos20": float((ret < -0.20).mean()),
        "hist": {"desde": float(lo), "hasta": float(hi), "n": cuenta.tolist()},
    }


def analogos(s, dias):
    """¿Qué pasó históricamente en este mismo valor cuando estaba en una situación técnica parecida?"""
    sma200 = s.rolling(200).mean()
    rs = rsi(s)
    zona = pd.cut(rs, [0, 30, 45, 55, 70, 100], labels=False)
    estado = (s > sma200).astype(int) * 10 + zona
    futuro = s.shift(-dias) / s - 1
    actual = estado.iloc[-1]
    if pd.isna(actual):
        return None
    m = (estado == actual) & futuro.notna() & sma200.notna()
    f = futuro[m]
    if len(f) < 30:
        return None
    return {"prob_sube": float((f > 0).mean()), "media": float(f.mean()),
            "mediana": float(f.median()), "casos": int(len(f))}


def probabilidades(s, horizontes):
    out = {}
    for h in horizontes:
        mc = montecarlo(s, h)
        an = analogos(s, h)
        ps = [mc["prob_sube"]] + ([an["prob_sube"]] if an else [])
        out[h] = {"montecarlo": mc, "analogos": an, "prob_combinada": float(np.mean(ps))}
    p = float(np.mean([v["prob_combinada"] for v in out.values()]))
    return out, _clip((p - 0.5) * 4)


# ------------------------------- COMBINACIÓN -------------------------------

def senal(puntuaciones, pesos, umbral_fav, umbral_desfav):
    """Combina las puntuaciones disponibles. Las que faltan (None) no cuentan y se reparte su peso."""
    disponibles = {k: v for k, v in puntuaciones.items() if v is not None and k in pesos}
    peso_total = sum(pesos[k] for k in disponibles) or 1
    total = sum(v * pesos[k] for k, v in disponibles.items()) / peso_total
    if total >= umbral_fav:
        txt, clase = "FAVORABLE · valorar compra", "fav"
    elif total <= umbral_desfav:
        txt, clase = "DESFAVORABLE · valorar reducir o vender", "desf"
    else:
        txt, clase = "NEUTRAL · mantener o esperar", "neu"
    signos = [np.sign(v) for v in disponibles.values() if abs(v) > 0.05]
    acuerdo = abs(sum(signos)) / len(signos) if signos else 0
    confianza = "alta" if acuerdo > 0.75 and abs(total) > 0.35 else "media" if acuerdo >= 0.5 else "baja"
    return {"total": float(total), "texto": txt, "clase": clase, "confianza": confianza}
