"""Descarga de datos: precios, volumen, fundamentales, indicadores macro y noticias."""
import time
import urllib.parse

import numpy as np
import pandas as pd

# Indicadores de mercado que reflejan el contexto económico y político global
MACRO = {
    "^GSPC": "S&P 500 (EEUU)",
    "^IXIC": "Nasdaq (EEUU)",
    "^STOXX50E": "Euro Stoxx 50",
    "^IBEX": "IBEX 35",
    "^VIX": "Índice de miedo (VIX)",
    "^TNX": "Bono EEUU 10 años (%)",
    "DX-Y.NYB": "Índice dólar",
    "EURUSD=X": "Euro / dólar",
    "CL=F": "Petróleo WTI",
    "GC=F": "Oro",
    "BTC-USD": "Bitcoin (USD)",
}

# Consultas de noticias de contexto (Google News, últimos 7 días)
CONSULTAS_CONTEXTO = {
    "economia": ("Economía", 'economy OR inflation OR recession OR GDP OR "jobs report"'),
    "bancos": ("Bancos centrales y tipos", '"Federal Reserve" OR ECB OR "interest rates" OR "rate cut" OR "rate hike"'),
    "politica": ("Política y geopolítica", 'geopolitics OR election OR tariffs OR sanctions OR "trade war" OR "trade deal"'),
    "social": ("Social y consumo", '"consumer confidence" OR unemployment OR strikes OR protests OR "consumer spending"'),
    "tecnologia": ("Tecnología e IA", '"artificial intelligence" OR semiconductors OR "big tech" stocks'),
    "energia": ("Energía y materias primas", 'oil OR OPEC OR "natural gas" OR gold OR commodities prices'),
    "cripto": ("Criptomonedas", 'bitcoin OR ethereum OR crypto market'),
    "europa": ("Europa y España", '"Ibex 35" OR "European stocks" OR "Spain economy" OR eurozone'),
    "mercados": ("Mercados en general", '"stock market" OR "Wall Street" OR stocks rally OR sell-off'),
}

CAMPOS_FUNDAMENTALES = [
    "longName", "sector", "industry", "country", "currency", "quoteType", "exchange",
    "marketCap", "enterpriseValue", "trailingPE", "forwardPE", "trailingPegRatio", "priceToBook",
    "priceToSalesTrailing12Months", "enterpriseToEbitda", "trailingAnnualDividendYield",
    "payoutRatio", "beta", "fiftyTwoWeekHigh", "fiftyTwoWeekLow", "averageVolume",
    "targetMeanPrice", "targetHighPrice", "targetLowPrice", "targetMedianPrice",
    "recommendationKey", "recommendationMean", "numberOfAnalystOpinions",
    "revenueGrowth", "earningsGrowth", "earningsQuarterlyGrowth", "grossMargins",
    "operatingMargins", "profitMargins", "returnOnEquity", "returnOnAssets", "debtToEquity",
    "currentRatio", "totalRevenue", "totalCash", "totalDebt", "freeCashflow", "ebitda",
    "trailingEps", "forwardEps", "sharesOutstanding", "shortPercentOfFloat",
    "heldPercentInstitutions", "heldPercentInsiders", "fullTimeEmployees",
    "earningsTimestamp", "exDividendDate",
    # Fondos / ETFs
    "totalAssets", "fundFamily", "category", "netExpenseRatio", "ytdReturn",
    "threeYearAverageReturn", "fiveYearAverageReturn", "yield",
    # Cripto
    "circulatingSupply", "volume24Hr",
]


def precios(tickers, periodo="5y"):
    """Devuelve (cierres, volúmenes) como diccionarios de series."""
    import yfinance as yf
    cierres, volumenes = {}, {}
    for t in tickers:
        for intento in range(2):
            try:
                df = yf.download(t, period=periodo, auto_adjust=True, progress=False)
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                s = df["Close"].dropna()
                if len(s) > 60:
                    cierres[t] = s
                    if "Volume" in df and df["Volume"].sum() > 0:
                        volumenes[t] = df["Volume"].reindex(s.index).fillna(0)
                else:
                    print(f"  ! Pocos datos para {t}, se omite")
                break
            except Exception as e:
                if intento:
                    print(f"  ! Error descargando {t}: {e}")
                time.sleep(1)
    return cierres, volumenes


def fundamentales(ticker):
    import yfinance as yf
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception as e:
        print(f"  ! Sin fundamentales para {ticker}: {e}")
        return {}
    f = {k: info[k] for k in CAMPOS_FUNDAMENTALES if info.get(k) not in (None, "", "Infinity")}
    resumen = info.get("longBusinessSummary")
    if resumen:
        f["resumen"] = resumen[:600] + ("…" if len(resumen) > 600 else "")
    return f


def noticias_yahoo(ticker, max_n=15):
    import yfinance as yf
    try:
        out = []
        for n in (yf.Ticker(ticker).news or [])[:max_n]:
            c = n.get("content", n)
            titulo = c.get("title")
            url = (c.get("canonicalUrl") or {}).get("url") or c.get("link") or ""
            fuente = (c.get("provider") or {}).get("displayName") or c.get("publisher") or "Yahoo Finance"
            fecha = c.get("pubDate") or ""
            if titulo:
                out.append({"titulo": titulo, "enlace": url, "fecha": str(fecha)[:16], "fuente": fuente})
        return out
    except Exception:
        return []


def noticias(consulta, max_n=30):
    import feedparser
    url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(consulta + " when:7d")
           + "&hl=en-US&gl=US&ceid=US:en")
    try:
        feed = feedparser.parse(url)
        out = []
        for e in feed.entries[:max_n]:
            titulo, fuente = e.title, ""
            if " - " in titulo:
                titulo, fuente = titulo.rsplit(" - ", 1)
            fecha = ""
            if e.get("published_parsed"):
                fecha = time.strftime("%Y-%m-%d %H:%M", e.published_parsed)
            out.append({"titulo": titulo, "enlace": e.link, "fecha": fecha, "fuente": fuente})
        return out
    except Exception as e:
        print(f"  ! Error leyendo noticias '{consulta}': {e}")
        return []


# ---------------- Modo demostración (datos inventados, sin internet) ----------------

def _serie_falsa(semilla, inicio=100, deriva=0.0004, vol=0.02, n=1260):
    rng = np.random.default_rng(semilla)
    r = rng.normal(deriva, vol, n)
    fechas = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=n)
    return pd.Series(inicio * np.exp(np.cumsum(r)), index=fechas)


def _semilla(t):
    return sum(ord(c) * (i + 1) for i, c in enumerate(t)) % 10_000


def precios_demo(tickers, periodo=None):
    c = {t: _serie_falsa(_semilla(t), vol=0.012 + _semilla(t) % 30 / 1000) for t in tickers}
    v = {t: pd.Series(np.random.default_rng(_semilla(t)).integers(1e5, 1e6, len(s)), index=s.index)
         for t, s in c.items()}
    return c, v


def fundamentales_demo(ticker):
    rng = np.random.default_rng(_semilla(ticker))
    if "-" in ticker or "=" in ticker or ticker.startswith("^"):
        return {"quoteType": "CRYPTOCURRENCY" if "-" in ticker else "INDEX"}
    return {"longName": ticker + " Corp (demo)", "sector": "Technology", "industry": "Software",
            "country": "United States", "currency": "USD", "marketCap": float(rng.integers(1e10, 3e12)),
            "trailingPE": float(rng.uniform(8, 70)), "forwardPE": float(rng.uniform(8, 50)),
            "priceToBook": float(rng.uniform(1, 20)), "trailingAnnualDividendYield": float(rng.uniform(0, 0.05)),
            "beta": float(rng.uniform(0.5, 2)), "targetMeanPrice": float(rng.uniform(60, 160)),
            "recommendationMean": float(rng.uniform(1.5, 3.5)), "recommendationKey": "buy",
            "numberOfAnalystOpinions": int(rng.integers(5, 50)), "revenueGrowth": float(rng.uniform(-0.1, 0.4)),
            "profitMargins": float(rng.uniform(-0.1, 0.4)), "returnOnEquity": float(rng.uniform(-0.1, 0.5)),
            "debtToEquity": float(rng.uniform(0, 200)), "resumen": "Empresa de ejemplo con datos inventados."}


_TITULARES_DEMO = [
    "{n} beats earnings expectations, shares surge",
    "{n} faces regulatory investigation over practices",
    "Analysts upgrade {n} citing strong growth outlook",
    "{n} announces new partnership, investors cheer",
    "Concerns grow over {n} debt levels",
    "{n} stock falls amid market sell-off",
]


def noticias_demo(consulta, max_n=30):
    rng = np.random.default_rng(_semilla(consulta))
    n = consulta.split(" ")[0].strip('"')
    return [{"titulo": f"{rng.choice(_TITULARES_DEMO).format(n=n)} ({i})", "enlace": "https://example.com",
             "fecha": "2026-11-30 08:00", "fuente": "Demo"} for i in range(10)]


def noticias_yahoo_demo(ticker, max_n=15):
    return noticias_demo(ticker, max_n)[:4]
