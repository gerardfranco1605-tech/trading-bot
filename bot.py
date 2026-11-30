"""
BOT DIARIO · lo ejecuta GitHub Actions cada mañana (lunes a viernes):
  1. Analiza todos los valores de config.yaml
  2. Genera la página web en la carpeta web/
  3. Guarda las señales del día para medir aciertos
  4. Envía el resumen por Telegram (si hay TELEGRAM_TOKEN)

También se puede ejecutar a mano:  python bot.py   ·   python bot.py --demo
"""
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aviso_telegram as telegram  # noqa: E402
import diario, motor, web  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))


def main():
    demo = "--demo" in sys.argv
    with open(os.path.join(BASE, "config.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    res = motor.analizar(cfg, demo=demo)
    if not res["resultados"]:
        print("No se pudo analizar ningún valor.")
        sys.exit(1)

    evaluacion, primera_del_dia = None, False
    if not demo:
        primera_del_dia = diario.guardar_senales(res["resultados"])
        evaluacion = diario.evaluar_senales(res["series"])

    ruta = web.generar(res, evaluacion, os.path.join(BASE, "web"))
    print(f"Web generada: {ruta}")

    token = os.environ.get("TELEGRAM_TOKEN", "").strip()
    if token and not primera_del_dia:
        print("Telegram: ya se envió el resumen de hoy.")
    elif token:
        chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip() or telegram.descubrir_chat(token)
        if chat:
            telegram.enviar(token, chat, telegram.resumen(res, evaluacion, os.environ.get("WEB_URL")))
            print(f"Telegram enviado al chat {chat}")
        else:
            print("Telegram: no encuentro tu chat. Escribe cualquier mensaje a tu bot y vuelve a ejecutar.")
    else:
        print("Telegram desactivado (falta TELEGRAM_TOKEN).")


if __name__ == "__main__":
    main()
