"""Análisis técnico, macro, de noticias y predicción probabilística."""
import numpy as np
import pandas as pd


def _clip(x):
    return float(max(-1.0, min(1.0, x)))


# ------------------------------- TÉCNICO -------------------------------

def rsi(s, n=14):
    d = s.diff()
    sube = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    baja = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + sube / baja.replace(0, np.nan))


def tecnico(s):
    precio = float(s.iloc[-1])
    sma50 = float(s.rolling(50).mean().iloc[-1])
    sma200 = float(s.rolling(200).mean().iloc[-1]) if len(s) >= 200 else np.nan
    r = float(rsi(s).iloc[-1])
    mom3 = precio / float(s.iloc[-63]) - 1 if len(s) > 63 else 0.0
    mom6 = precio / float(s.iloc[-126]) - 1 if len(s) > 126 else 0.0
    vol = float(np.log(s).diff().iloc[-252:].std() * np.sqrt(252))
    caida = precio / float(s.iloc[-252:].max()) - 1

    puntos, motivos = 0.0, []
    if not np.isnan(sma200):
        if precio > sma200:
            puntos += 0.3; motivos.append("Precio por encima de la media de 200 días (tendencia alcista de fondo)")
        else:
            puntos -= 0.3; motivos.append("Precio por debajo de la media de 200 días (tendencia bajista de fondo)")
    if precio > sma50:
        puntos += 0.2; motivos.append("Por encima de la media de 50 días")
    else:
        puntos -= 0.2; motivos.append("Por debajo de la media de 50 días")
    if r > 70:
        puntos -= 0.2; motivos.append(f"RSI {r:.0f}: sobrecompra, posible corrección")
    elif r < 30:
        puntos += 0.2; motivos.append(f"RSI {r:.0f}: sobreventa, posible rebote")
    puntos += _clip(mom3 * 2) * 0.15 + _clip(mom6) * 0.15

    return {
        "precio": precio, "sma50": sma50, "sma200": sma200, "rsi": r,
        "mom3": mom3, "mom6": mom6, "volatilidad": vol, "caida_max": caida,
        "puntuacion": _clip(puntos), "motivos": motivos,
    }


# ------------------------------- MACRO -------------------------------

def macro(series):
    puntos, motivos, tabla = 0.0, [], []
    for t, s in series.items():
        v = float(s.iloc[-1])
        c1m = v / float(s.iloc[-21]) - 1 if len(s) > 21 else 0.0
        tabla.append({"ticker": t, "valor": v, "cambio_1m": c1m})

    def get(t):
        return series.get(t)

    vix = get("^VIX")
    if vix is not None:
        v = float(vix.iloc[-1])
        if v < 16:
            puntos += 0.3; motivos.append(f"VIX {v:.1f}: mercado tranquilo")
        elif v > 28:
            puntos -= 0.4; motivos.append(f"VIX {v:.1f}: miedo elevado en el mercado")
        else:
            motivos.append(f"VIX {v:.1f}: nerviosismo moderado")
    for t, nombre in [("^GSPC", "S&P 500"), ("^STOXX50E", "Euro Stoxx 50")]:
        s = get(t)
        if s is not None and len(s) >= 200:
            if s.iloc[-1] > s.rolling(200).mean().iloc[-1]:
                puntos += 0.2; motivos.append(f"{nombre} en tendencia alcista")
            else:
                puntos -= 0.2; motivos.append(f"{nombre} en tendencia bajista")
    tnx = get("^TNX")
    if tnx is not None and len(tnx) > 63:
        d = float(tnx.iloc[-1] - tnx.iloc[-63])
        if d > 0.4:
            puntos -= 0.2; motivos.append(f"Tipos a 10 años subiendo (+{d:.2f} pp en 3 meses): presión sobre bolsa")
        elif d < -0.4:
            puntos += 0.1; motivos.append(f"Tipos a 10 años bajando ({d:.2f} pp en 3 meses)")
    oil = get("CL=F")
    if oil is not None and len(oil) > 21 and oil.iloc[-1] / oil.iloc[-21] - 1 > 0.15:
        puntos -= 0.1; motivos.append("Petróleo dispara (+15% en un mes): riesgo inflacionario o geopolítico")
    return {"puntuacion": _clip(puntos), "motivos": motivos, "tabla": tabla}


# ------------------------------- NOTICIAS -------------------------------

_vader = None


def sentimiento(titulares):
    """Sentimiento medio de los titulares entre -1 (negativo) y +1 (positivo)."""
    global _vader
    if not titulares:
        return {"puntuacion": 0.0, "n": 0, "positivos": [], "negativos": []}
    if _vader is None:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        _vader = SentimentIntensityAnalyzer()
    puntuados = [(n, _vader.polarity_scores(n["titulo"])["compound"]) for n in titulares]
    media = float(np.mean([p for _, p in puntuados]))
    orden = sorted(puntuados, key=lambda x: x[1])
    return {
        "puntuacion": _clip(media * 1.5), "n": len(puntuados),
        "positivos": [n for n, p in orden[::-1][:3] if p > 0.2],
        "negativos": [n for n, p in orden[:3] if p < -0.2],
    }


# ------------------------------- PROBABILIDADES -------------------------------

def montecarlo(s, dias, n=10_000, semilla=0):
    """Simula miles de futuros posibles remuestreando los rendimientos diarios de los últimos 2 años."""
    r = np.log(s).diff().dropna().iloc[-504:].values
    rng = np.random.default_rng(semilla)
    sim = rng.choice(r, size=(n, dias)).sum(axis=1)
    ret = np.exp(sim) - 1
    return {
        "prob_sube": float((ret > 0).mean()),
        "mediana": float(np.median(ret)),
        "p5": float(np.percentile(ret, 5)),
        "p95": float(np.percentile(ret, 95)),
        "prob_mas10": float((ret > 0.10).mean()),
        "prob_menos10": float((ret < -0.10).mean()),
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
    return {"prob_sube": float((f > 0).mean()), "media": float(f.mean()), "casos": int(len(f))}


def probabilidades(s, horizontes):
    out = {}
    for h in horizontes:
        mc = montecarlo(s, h)
        an = analogos(s, h)
        ps = [mc["prob_sube"]] + ([an["prob_sube"]] if an else [])
        out[h] = {"montecarlo": mc, "analogos": an, "prob_combinada": float(np.mean(ps))}
    # Puntuación: cuánto se aleja la probabilidad de subir del 50%
    p = float(np.mean([v["prob_combinada"] for v in out.values()]))
    return out, _clip((p - 0.5) * 4)


# ------------------------------- COMBINACIÓN -------------------------------

def senal(puntuaciones, pesos, umbral_fav, umbral_desfav):
    total = sum(puntuaciones[k] * pesos[k] for k in pesos)
    if total >= umbral_fav:
        txt, clase = "FAVORABLE · valorar compra", "fav"
    elif total <= umbral_desfav:
        txt, clase = "DESFAVORABLE · valorar reducir o vender", "desf"
    else:
        txt, clase = "NEUTRAL · mantener o esperar", "neu"
    # Acuerdo entre análisis: si todos apuntan al mismo lado, la señal es más fiable
    signos = [np.sign(v) for v in puntuaciones.values() if abs(v) > 0.05]
    acuerdo = abs(sum(signos)) / len(signos) if signos else 0
    confianza = "alta" if acuerdo > 0.75 and abs(total) > 0.35 else "media" if acuerdo >= 0.5 else "baja"
    return {"total": float(total), "texto": txt, "clase": clase, "confianza": confianza}
