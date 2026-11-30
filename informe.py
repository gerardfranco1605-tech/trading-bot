"""Genera el informe diario en HTML (se abre con cualquier navegador)."""
import html
import pandas as pd

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:1000px;margin:24px auto;padding:0 16px;color:#1f2328;background:#fafafa}
h1{margin-bottom:0}h2{margin-top:36px;border-bottom:1px solid #ddd;padding-bottom:6px}
.sub{color:#666;margin-top:4px}
.aviso{background:#fff7e0;border:1px solid #f0d58c;padding:10px 14px;border-radius:8px;font-size:14px}
table{border-collapse:collapse;width:100%;margin:10px 0;font-size:14px;background:#fff}
th,td{padding:7px 9px;border-bottom:1px solid #eee;text-align:right}th{background:#f3f3f3}
td:first-child,th:first-child{text-align:left}
.card{background:#fff;border:1px solid #e3e3e3;border-radius:10px;padding:16px 20px;margin:18px 0}
.badge{display:inline-block;padding:4px 10px;border-radius:14px;font-weight:600;font-size:13px}
.fav{background:#dcf5e3;color:#14632e}.desf{background:#fde2e1;color:#8a1c17}.neu{background:#ececec;color:#444}
.pos{color:#14632e}.neg{color:#b3261e}
.barra{display:inline-block;height:9px;border-radius:4px;background:#ccc;width:110px;position:relative;vertical-align:middle}
.barra span{position:absolute;top:0;height:9px;border-radius:4px}
ul{margin:6px 0;padding-left:20px}li{margin:2px 0;font-size:14px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}
a{color:#0b57d0;text-decoration:none}
"""


def _pct(x, dec=1):
    if x is None:
        return "–"
    c = "pos" if x > 0 else "neg" if x < 0 else ""
    return f'<span class="{c}">{x*100:+.{dec}f}%</span>'


def _barra(v):
    """Barra de -1 a +1 centrada en 0."""
    ancho = abs(v) * 50
    izq = 50 if v >= 0 else 50 - ancho
    color = "#2e9d50" if v >= 0 else "#d0453a"
    return (f'<span class="barra"><span style="left:{izq}%;width:{ancho}%;background:{color}"></span></span>'
            f' {v:+.2f}')


def _lista(items):
    return "<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>" if items else ""


def _titulares(ns, cls):
    return "".join(f'<li class="{cls}"><a href="{html.escape(n["enlace"])}" target="_blank">'
                   f'{html.escape(n["titulo"])}</a></li>' for n in ns)


def generar(resultados, macro, contexto, cartera_filas, realizado, evaluacion, horizontes, demo=False):
    hoy = pd.Timestamp.now().strftime("%d/%m/%Y %H:%M")
    h = [f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'>"
         f"<title>Informe de mercado {hoy}</title><style>{CSS}</style></head><body>",
         f"<h1>Informe diario de mercado</h1><p class='sub'>{hoy}"
         + (" · <b>MODO DEMO: datos inventados</b>" if demo else "") + "</p>",
         "<p class='aviso'>Este informe es una herramienta de apoyo, no una recomendación de inversión. "
         "Las probabilidades salen de datos pasados y el futuro puede ser muy distinto. "
         "La decisión final y el riesgo son tuyos.</p>"]

    # Resumen
    h.append("<h2>Resumen de señales</h2><table><tr><th>Valor</th><th>Precio</th><th>Señal</th>"
             "<th>Puntuación</th><th>Confianza</th>"
             + "".join(f"<th>P(sube) {d}d</th>" for d in horizontes) + "</tr>")
    for r in sorted(resultados, key=lambda r: -r["senal"]["total"]):
        s = r["senal"]
        h.append(f"<tr><td><b>{r['ticker']}</b> {html.escape(r['nombre'])}</td>"
                 f"<td>{r['tecnico']['precio']:.2f}</td>"
                 f"<td><span class='badge {s['clase']}'>{s['texto'].split(' ·')[0]}</span></td>"
                 f"<td>{_barra(s['total'])}</td><td>{s['confianza']}</td>"
                 + "".join(f"<td>{r['prob'][d]['prob_combinada']*100:.0f}%</td>" for d in horizontes)
                 + "</tr>")
    h.append("</table>")

    # Contexto macro y noticias generales
    h.append(f"<h2>Contexto económico, político y social</h2><div class='card'>"
             f"<p><b>Puntuación macro:</b> {_barra(macro['puntuacion'])}</p>{_lista(macro['motivos'])}"
             "<table><tr><th>Indicador</th><th>Valor</th><th>Cambio 1 mes</th></tr>")
    from datos import MACRO
    for f in macro["tabla"]:
        h.append(f"<tr><td>{MACRO.get(f['ticker'], f['ticker'])}</td><td>{f['valor']:.2f}</td>"
                 f"<td>{_pct(f['cambio_1m'])}</td></tr>")
    h.append("</table>")
    for clave, titulo in [("economia", "Economía"), ("politica", "Política y geopolítica"), ("social", "Social")]:
        c = contexto.get(clave)
        if not c:
            continue
        h.append(f"<p><b>{titulo}</b> ({c['n']} titulares, 7 días): {_barra(c['puntuacion'])}</p>"
                 f"<ul>{_titulares(c['negativos'], 'neg')}{_titulares(c['positivos'], 'pos')}</ul>")
    h.append("</div>")

    # Detalle por valor
    h.append("<h2>Detalle por valor</h2>")
    for r in resultados:
        t, s = r["tecnico"], r["senal"]
        h.append(f"<div class='card'><h3>{r['ticker']} · {html.escape(r['nombre'])} "
                 f"<span class='badge {s['clase']}'>{s['texto']}</span></h3>")
        h.append("<div class='cols'><div><b>Puntuaciones</b><table>"
                 + "".join(f"<tr><td>{k.capitalize()}</td><td>{_barra(v)}</td></tr>"
                           for k, v in r["puntuaciones"].items() if v is not None)
                 + f"<tr><th>Total</th><th>{_barra(s['total'])}</th></tr></table></div>")
        sma200 = "–" if t["sma200"] != t["sma200"] else f"{t['sma200']:.2f}"
        h.append(f"<div><b>Técnico</b><table>"
                 f"<tr><td>Precio</td><td>{t['precio']:.2f}</td></tr>"
                 f"<tr><td>Media 50 / 200 días</td><td>{t['sma50']:.2f} / {sma200}</td></tr>"
                 f"<tr><td>RSI (14)</td><td>{t['rsi']:.0f}</td></tr>"
                 f"<tr><td>Rentabilidad 3 / 6 meses</td><td>{_pct(t['mom3'])} / {_pct(t['mom6'])}</td></tr>"
                 f"<tr><td>Volatilidad anual</td><td>{t['volatilidad']*100:.0f}%</td></tr>"
                 f"<tr><td>Distancia al máximo de 1 año</td><td>{_pct(t['caida_max'])}</td></tr>"
                 f"</table></div></div>{_lista(t['motivos'])}")

        h.append("<b>Escenarios a futuro (simulación de 10.000 caminos + casos históricos parecidos)</b>"
                 "<table><tr><th>Horizonte</th><th>P(sube)</th><th>Escenario central</th>"
                 "<th>Malo (5%)</th><th>Bueno (95%)</th><th>P(+10%)</th><th>P(−10%)</th>"
                 "<th>Histórico parecido</th></tr>")
        for d in horizontes:
            p = r["prob"][d]; mc = p["montecarlo"]; an = p["analogos"]
            hist = (f"sube {an['prob_sube']*100:.0f}% de las veces ({an['casos']} casos)" if an else "pocos datos")
            h.append(f"<tr><td>{d} días</td><td><b>{p['prob_combinada']*100:.0f}%</b></td>"
                     f"<td>{_pct(mc['mediana'])}</td><td>{_pct(mc['p5'])}</td><td>{_pct(mc['p95'])}</td>"
                     f"<td>{mc['prob_mas10']*100:.0f}%</td><td>{mc['prob_menos10']*100:.0f}%</td>"
                     f"<td>{hist}</td></tr>")
        h.append("</table>")

        n = r["noticias"]
        h.append(f"<b>Noticias de la empresa y su entorno político/regulatorio</b> ({n['n']} titulares): "
                 f"{_barra(n['puntuacion'])}<ul>{_titulares(n['negativos'], 'neg')}"
                 f"{_titulares(n['positivos'], 'pos')}</ul></div>")

    # Cartera
    h.append("<h2>Mi cartera (operaciones registradas)</h2>")
    if cartera_filas:
        h.append("<table><tr><th>Valor</th><th>Cantidad</th><th>Precio medio</th><th>Precio actual</th>"
                 "<th>Valor</th><th>Ganancia</th><th>%</th></tr>")
        for f in cartera_filas:
            pa = f"{f['precio_actual']:.2f}" if f["precio_actual"] else "–"
            v = f"{f['valor']:.2f}" if f["valor"] is not None else "–"
            g = f"{f['ganancia']:+.2f}" if f["ganancia"] is not None else "–"
            h.append(f"<tr><td>{f['ticker']}</td><td>{f['cantidad']:g}</td><td>{f['precio_medio']:.2f}</td>"
                     f"<td>{pa}</td><td>{v}</td><td>{g}</td><td>{_pct(f['ganancia_pct'])}</td></tr>")
        h.append(f"</table><p>Ganancia ya realizada con ventas: <b>{realizado:+.2f}</b></p>")
    else:
        h.append("<p>Aún no has registrado operaciones. Usa <code>python main.py registrar ...</code></p>")

    if evaluacion:
        pct = evaluacion["aciertos"] / evaluacion["total"] * 100
        h.append(f"<h2>¿Aciertan las señales?</h2><p>De {evaluacion['total']} señales pasadas "
                 f"(favorable/desfavorable) evaluadas a 21 días, acertaron la dirección "
                 f"<b>{evaluacion['aciertos']} ({pct:.0f}%)</b>. Por debajo del 55% no aportan "
                 f"ventaja real.</p>")

    h.append("</body></html>")
    return "\n".join(h)
