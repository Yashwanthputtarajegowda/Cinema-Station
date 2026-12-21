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

## Posters that cannot break

A `t.me/...` poster link points at one Telegram message. Delete that message and
the poster dies. So a poster can also be a **photo archived in a private
channel**:

1. Make a private channel, add both bots to it (the admin bot as an admin).
2. Put its id in `POSTER_CHANNEL_ID`.
3. In `/addmovie`, send the poster as a photo. The admin bot copies it into the
   channel and Firestore keeps only the channel id and the message id.
4. The public bot then uses `copy_message`, so Telegram hands over the photo
   itself - no `file_id`, which is per-bot and would not transfer.

Delivery order in the public bot: archived photo, then poster link, then plain
text. A broken poster never breaks the card.

The mini app cannot use this: a browser cannot fetch a photo from a Telegram
channel, so the web card shows the poster link only when it is a real image URL.

## Files

```
app.py            starts the mini app server and both bots
config.py         environment variables, nothing secret written down
catalogue.py      Firestore storage and the cache
web.py            the one Flask app object

admin/
  bot.py          wires the admin commands together
  common.py       admin guard, draft, rulebook
  add_movie.py    /addmovie
  edit_movie.py   /editlink and /editmovie
  delete_movie.py /deletemovie
  list_movies.py  /listmovies
  status.py       /status
  api.py          the /admin HTTP endpoints

user/
  bot.py          wires the public bot together
  common.py       keyboards and movie delivery
  mini_app.py     the mini app page and its routes
  choose_language.py  Choice Language and every button
  search_movie.py     Search Movie Name
```

## Environment variables

| Name | Needed | What it is |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | yes | public bot token; the app stops without it |
| `ADMIN_BOT_TOKEN` | yes | private admin bot token |
| `ADMIN_ID` | yes | your Telegram user id; the admin bot refuses everyone else |
| `FIREBASE_CREDENTIALS` | yes | Firebase service account JSON, whole file or base64 |
| `ADMIN_API_KEY` | yes | key for the `/admin` endpoints |
| `POSTER_CHANNEL_ID` | optional | private channel id (like `-1001234567890`) where posters are archived |

Reads are cached for 60 seconds; every write clears that language's cache
immediately, so a new movie is visible to users at once.
