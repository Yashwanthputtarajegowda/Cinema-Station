"""Cinema Station - starts the mini app server and both bots.

Nothing about a movie lives here. See:
  admin/   the private admin bot and the admin API
  user/    the public bot and the mini app
  catalogue.py   Firestore storage
"""

import asyncio
import threading

import catalogue
import config
import admin.api          # registers the /admin routes
import user.mini_app      # registers the mini app routes
from admin.bot import build_admin_app
from user.bot import build_public_app
from web import web_app


def run_flask():
    port = int(__import__("os").environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)


async def start_bot(label, builder):
    """Start one bot. A failure here must never stop the other bot."""
    try:
        application = builder()
    except Exception as exc:
        print("!" * 70)
        print(f"{label} could not be created: {type(exc).__name__}: {exc}")
        print("The token for this bot is wrong. Fix it in the environment variables.")
        print("!" * 70)
        return None

    try:
        await application.initialize()
        await application.start()
        await application.updater.start_polling(drop_pending_updates=True)
        print(f"{label} is polling as @{application.bot.username}")
        return application
    except Exception as exc:
        print("!" * 70)
        print(f"{label} failed to start: {type(exc).__name__}: {exc}")
        if "Conflict" in type(exc).__name__ or "Conflict" in str(exc):
            print("Telegram says another process is already polling this token.")
        print("!" * 70)
        return None


async def run_bots():
    started = []

    public = await start_bot("Public bot", build_public_app)
    if public:
        started.append(public)

    if not config.ADMIN_TOKEN:
        print("ADMIN_BOT_TOKEN not set - the admin bot is not running.")
    elif config.ADMIN_TOKEN == config.TOKEN:
        print("ADMIN_BOT_TOKEN is the SAME as TELEGRAM_BOT_TOKEN - not starting the admin bot.")
    elif config.ADMIN_ID is None:
        print("ADMIN_ID is not set (or is not a number) - the admin bot is NOT running.")
    else:
        admin = await start_bot("Admin bot", build_admin_app)
        if admin:
            started.append(admin)
            print("Admin bot enabled for user id", config.ADMIN_ID)

    if not config.ADMIN_API_KEY:
        print("ADMIN_API_KEY not set - the admin API will answer 503.")
    if not config.POSTER_CHANNEL_ID:
        print("POSTER_CHANNEL_ID not set - posters must be links, photos cannot be archived.")
    else:
        print("Poster archive channel:", config.POSTER_CHANNEL_ID)

    if not started:
        print("NO BOT IS POLLING - nothing will answer in Telegram.")

    print(f"Polling {len(started)} bot(s) | catalogue backend: {catalogue.backend()}")
    await asyncio.Event().wait()


if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    asyncio.run(run_bots())
