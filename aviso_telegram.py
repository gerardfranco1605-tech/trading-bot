"""Envía el resumen diario a Telegram."""
import html
import json
import urllib.parse
import urllib.request

EMOJI = {"fav": "🟢", "neu": "⚪", "desf": "🔴"}


def _api(token, metodo, datos=None):
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    with urllib.request.urlopen(url, data=cuerpo, timeout=20) as r:
        return json.loads(r.read())


def descubrir_chat(token):
    """Si no hay TELEGRAM_CHAT_ID, usa el último chat que escribió al bot."""
    r = _api(token, "getUpdates")
    for u in reversed(r.get("result", [])):
        msg = u.get("message") or u.get("channel_post")
        if msg:
            return str(msg["chat"]["id"])
    return None


def _linea(r, h1):
    e = html.escape
    s = r["senal"]
    p = r["prob"][h1]["prob_combinada"] * 100
    return f"{EMOJI[s['clase']]} <b>{e(r['ticker'])}</b> {e(r['nombre'])} · {s['total']:+.2f} · P {p:.0f}%"


def resumen(res, evaluacion, web_url=None, n=5):
    e = html.escape
    h1 = 21 if 21 in res["horizontes"] else res["horizontes"][0]
    rs = res["resultados"]
    fav = sum(r["senal"]["clase"] == "fav" for r in rs)
    desf = sum(r["senal"]["clase"] == "desf" for r in rs)
    lineas = [f"<b>📊 Informe de mercado · {e(res['fecha'])}</b>",
              f"{len(rs)} activos analizados · 🟢 {fav} favorables · 🔴 {desf} desfavorables", ""]
    m = res["macro"]
    lineas.append(f"<b>Contexto macro:</b> {m['puntuacion']:+.2f}")
    lineas += [f"• {e(x)}" for x in m["motivos"][:3]]
    lineas += ["", f"<b>⬆️ Más favorables</b> (P = prob. de subir en {h1} días)"]
    lineas += [_linea(r, h1) for r in rs[:n]]
    lineas += ["", "<b>⬇️ Más desfavorables</b>"]
    lineas += [_linea(r, h1) for r in rs[-n:][::-1]]
    if evaluacion:
        pct = evaluacion["aciertos"] / evaluacion["total"] * 100
        lineas += ["", f"🎯 Aciertos de señales pasadas: {evaluacion['aciertos']}/{evaluacion['total']} ({pct:.0f}%)"]
    if web_url:
        lineas += ["", f'🔗 <a href="{e(web_url)}">Ver informe completo y simulador</a>']
    lineas += ["", "<i>Herramienta de apoyo, no recomendación de inversión. Decides tú.</i>"]
    return "\n".join(lineas)


def enviar(token, chat_id, texto):
    return _api(token, "sendMessage", {"chat_id": chat_id, "text": texto, "parse_mode": "HTML",
                                       "disable_web_page_preview": "true"})
