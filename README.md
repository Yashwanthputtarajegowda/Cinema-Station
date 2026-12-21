# Cinema Station Bot

Telegram bot, private admin bot and a mini web app. Flask serves the mini app,
python-telegram-bot runs the two bots, all in one service.

Nothing about a movie lives in this repository. The catalogue is in Firestore.

## Storage: one folder per language

```
languages/<language>/movies/<movie id>
```

Languages: `kannada`, `telugu`, `tamil`, `hindi`, `english`.

Each document is one movie in one language, with its own title, poster,
trailer and quality links. Because the folders are separate, deleting or
editing a movie in one language can never touch another language.

There is no file fallback. If the credentials are wrong the bot says the
catalogue is unavailable and `/status` names the error, instead of serving
stale data.

## Adding a movie

Language first, then title, poster and links. Either of two ways:

**Telegram admin bot** (`ADMIN_BOT_TOKEN`, only `ADMIN_ID` can use it)

```
/addmovie                 step by step: language, title, poster, links, /done
/editlink <lang> <id> <number> <new link>
/editmovie <lang> <id> <field> <value>     field: title, poster, trailer
/deletemovie <lang> <id>                   then repeat with yes
/listmovies [lang]
/status
```

`/start` in the admin bot prints the whole rulebook, so both a person and an
assistant can read how it works.

**Admin API** — the same operations over HTTP, for an assistant or a terminal.
See `API.md`.

```
GET    /admin/movies?lang=kannada
POST   /admin/movies
PATCH  /admin/movies/<lang>/<id>
PATCH  /admin/movies/<lang>/<id>/link
DELETE /admin/movies/<lang>/<id>
```

Every `/admin` call needs `?key=<ADMIN_API_KEY>` or an `X-Admin-Key` header.

## Files

- `app.py` — public bot, admin bot, mini app, admin API.
- `catalogue.py` — Firestore storage layer and the in-memory cache.
- `API.md` — the admin API, endpoint by endpoint.
- `requirements.txt` — flask, python-telegram-bot, firebase-admin, gunicorn.

## Environment variables

| Name | Needed | What it is |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | yes | public bot token; the app stops without it |
| `ADMIN_BOT_TOKEN` | yes | private admin bot token |
| `ADMIN_ID` | yes | your Telegram user id; the admin bot refuses everyone else |
| `FIREBASE_CREDENTIALS` | yes | Firebase service account JSON, whole file or base64 |
| `ADMIN_API_KEY` | yes | key for the `/admin` endpoints |

Reads are cached for 60 seconds; every write clears that language's cache
immediately, so a new movie is visible to users at once.
