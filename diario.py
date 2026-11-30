"""Diario de operaciones (las que TÚ haces en Trade Republic) e historial de señales."""
import os
import pandas as pd

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historial")
OPERACIONES = os.path.join(CARPETA, "mis_operaciones.csv")
SENALES = os.path.join(CARPETA, "historial_senales.csv")


def _asegurar():
    os.makedirs(CARPETA, exist_ok=True)


def registrar(tipo, ticker, cantidad, precio, comision=1.0, nota=""):
    _asegurar()
    fila = pd.DataFrame([{
        "fecha": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "tipo": tipo.lower(),
        "ticker": ticker.upper(), "cantidad": float(cantidad), "precio": float(precio),
        "comision": float(comision), "nota": nota,
    }])
    fila.to_csv(OPERACIONES, mode="a", header=not os.path.exists(OPERACIONES), index=False)


def operaciones():
    if not os.path.exists(OPERACIONES):
        return pd.DataFrame(columns=["fecha", "tipo", "ticker", "cantidad", "precio", "comision", "nota"])
    return pd.read_csv(OPERACIONES)


def cartera(precios_actuales):
    """Posiciones abiertas con precio medio y ganancia/pérdida latente."""
    ops = operaciones()
    pos = {}
    realizado = 0.0
    for _, o in ops.iterrows():
        p = pos.setdefault(o.ticker, {"cantidad": 0.0, "coste": 0.0})
        if o.tipo == "compra":
            p["cantidad"] += o.cantidad
            p["coste"] += o.cantidad * o.precio + o.comision
        else:
            medio = p["coste"] / p["cantidad"] if p["cantidad"] else 0
            realizado += o.cantidad * (o.precio - medio) - o.comision
            p["coste"] -= medio * o.cantidad
            p["cantidad"] -= o.cantidad
    filas = []
    for t, p in pos.items():
        if p["cantidad"] <= 1e-9:
            continue
        medio = p["coste"] / p["cantidad"]
        actual = precios_actuales.get(t)
        valor = actual * p["cantidad"] if actual else None
        filas.append({"ticker": t, "cantidad": p["cantidad"], "precio_medio": medio,
                      "precio_actual": actual, "valor": valor,
                      "ganancia": (valor - p["coste"]) if valor is not None else None,
                      "ganancia_pct": (actual / medio - 1) if actual else None})
    return filas, realizado


def guardar_senales(resultados):
    """Guarda las señales de la primera ejecución de cada día. Devuelve True si es la primera del día."""
    _asegurar()
    hoy = pd.Timestamp.now(tz="Europe/Madrid").strftime("%Y-%m-%d")
    viejo = pd.read_csv(SENALES) if os.path.exists(SENALES) else pd.DataFrame(columns=["fecha"])
    if (viejo["fecha"].astype(str) == hoy).any():
        return False
    filas = [{"fecha": hoy, "ticker": r["ticker"], "precio": r["tecnico"]["precio"],
              "puntuacion": r["senal"]["total"], "senal": r["senal"]["clase"]} for r in resultados]
    pd.concat([viejo, pd.DataFrame(filas)]).to_csv(SENALES, index=False)
    return True


def evaluar_senales(precios, dias=21):
    """¿Acertaron las señales pasadas? Compara cada señal con lo que hizo el precio después."""
    if not os.path.exists(SENALES):
        return None
    h = pd.read_csv(SENALES, parse_dates=["fecha"])
    aciertos, total = 0, 0
    for _, r in h.iterrows():
        s = precios.get(r.ticker)
        if s is None or r.senal == "neu":
            continue
        despues = s[s.index > r.fecha]
        if len(despues) < dias:
            continue
        cambio = despues.iloc[dias - 1] / r.precio - 1
        total += 1
        aciertos += (cambio > 0) == (r.senal == "fav")
    return {"aciertos": aciertos, "total": total} if total else None
