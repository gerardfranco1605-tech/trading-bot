"""Descarga de datos: precios, indicadores macro y noticias."""
import urllib.parse
import numpy as np
import pandas as pd

# Indicadores de mercado que reflejan el contexto económico y político global
MACRO = {
    "^GSPC": "S&P 500 (EEUU)",
    "^STOXX50E": "Euro Stoxx 50",
    "^VIX": "Índice de miedo (VIX)",
    "^TNX": "Bono EEUU 10 años (%)",
    "DX-Y.NYB": "Índice dólar",
    "CL=F": "Petróleo WTI",
    "GC=F": "Oro",
}

# Consultas de noticias de contexto general
CONSULTAS_CONTEXTO = {
    "economia": "economy OR inflation OR \"interest rates\" OR \"central bank\"",
    "politica": "geopolitics OR election OR tariffs OR sanctions OR \"government policy\" markets",
    "social": "\"consumer confidence\" OR unemployment OR strikes OR protests",
}


def precios(tickers, periodo="5y"):
    import yfinance as yf
    out = {}
    for t in tickers:
        try:
            df = yf.download(t, period=periodo, auto_adjust=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            s = df["Close"].dropna()
            if len(s) > 60:
                out[t] = s
            else:
                print(f"  ! Pocos datos para {t}, se omite")
        except Exception as e:
            print(f"  ! Error descargando {t}: {e}")
    return out


def noticias(consulta, max_n=25):
    import feedparser
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(consulta + " when:7d")
           + "&hl=en-US&gl=US&ceid=US:en")
    try:
        feed = feedparser.parse(url)
        return [{"titulo": e.title, "enlace": e.link, "fecha": e.get("published", "")}
                for e in feed.entries[:max_n]]
    except Exception as e:
        print(f"  ! Error leyendo noticias '{consulta}': {e}")
        return []


# ---------------- Modo demostración (datos inventados, sin internet) ----------------

def _serie_falsa(semilla, inicio=100, deriva=0.0004, vol=0.02, n=1260):
    rng = np.random.default_rng(semilla)
    r = rng.normal(deriva, vol, n)
    fechas = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    return pd.Series(inicio * np.exp(np.cumsum(r)), index=fechas)


def precios_demo(tickers):
    return {t: _serie_falsa(abs(hash(t)) % 10_000, vol=0.015 + (abs(hash(t)) % 30) / 1000)
            for t in tickers}


_TITULARES_DEMO = [
    "{n} beats earnings expectations, shares surge",
    "{n} faces regulatory investigation over practices",
    "Analysts upgrade {n} citing strong growth outlook",
    "{n} announces new partnership, investors cheer",
    "Concerns grow over {n} debt levels",
    "{n} stock falls amid market sell-off",
]


def noticias_demo(consulta, max_n=25):
    rng = np.random.default_rng(abs(hash(consulta)) % 10_000)
    n = consulta.split(" ")[0]
    return [{"titulo": rng.choice(_TITULARES_DEMO).format(n=n), "enlace": "#", "fecha": ""}
            for _ in range(8)]
