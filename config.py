"""Environment variables and shared settings. Nothing secret is written here."""

import os

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError(
        "TELEGRAM_BOT_TOKEN is not set. Add TELEGRAM_BOT_TOKEN = <your BotFather "
        "token> to the environment variables of this service, then restart it.")

ADMIN_TOKEN = os.environ.get("ADMIN_BOT_TOKEN", "").strip()

_admin_raw = (os.environ.get("ADMIN_ID") or "").strip()
ADMIN_ID = int(_admin_raw) if _admin_raw.isdigit() else None

ADMIN_API_KEY = (os.environ.get("ADMIN_API_KEY")
                 or os.environ.get("ADMIN_KEY")
                 or os.environ.get("API_KEY")
                 or "").strip()

_poster_raw = (os.environ.get("POSTER_CHANNEL_ID") or "").strip()
POSTER_CHANNEL_ID = int(_poster_raw) if _poster_raw.lstrip("-").isdigit() else None

WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"
