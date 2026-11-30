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


def resumen(res, evaluacion, web_url=None):
    e = html.escape
    h1 = 21 if 21 in res["horizontes"] else res["horizontes"][0]
    lineas = [f"<b>📊 Informe de mercado · {e(res['fecha'])}</b>", ""]
    m = res["macro"]
    lineas.append(f"<b>Contexto macro:</b> {m['puntuacion']:+.2f}")
    for mot in m["motivos"][:3]:
        lineas.append(f"• {e(mot)}")
    lineas.append("")
    lineas.append(f"<b>Señales</b> (P = probabilidad de subir en {h1} días)")
    for r in res["resultados"]:
        s = r["senal"]
        p = r["prob"][h1]["prob_combinada"] * 100
        lineas.append(f"{EMOJI[s['clase']]} <b>{e(r['ticker'])}</b> {s['total']:+.2f} · "
                      f"{e(s['texto'].split(' · ')[1])} · P {p:.0f}% · conf. {s['confianza']}")
    if evaluacion:
        pct = evaluacion["aciertos"] / evaluacion["total"] * 100
        lineas += ["", f"🎯 Aciertos de señales pasadas: {evaluacion['aciertos']}/{evaluacion['total']} ({pct:.0f}%)"]
    if web_url:
        lineas += ["", f'🔗 <a href="{e(web_url)}">Ver informe completo</a>']
    lineas += ["", "<i>Herramienta de apoyo, no recomendación de inversión. Decides tú.</i>"]
    return "\n".join(lineas)


def enviar(token, chat_id, texto):
    return _api(token, "sendMessage", {"chat_id": chat_id, "text": texto, "parse_mode": "HTML",
                                       "disable_web_page_preview": "true"})
