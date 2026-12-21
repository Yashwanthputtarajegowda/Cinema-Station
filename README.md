# Cinema Station Bot

Telegram bot + mini app. Flask serves the mini app, python-telegram-bot runs the bot.

## Everything about movies lives in `movies.json`

No movie name, poster, trailer or download link is written inside `app.py` any more.
Both the bot (inline buttons) and the mini app (the HTML page) are built from
`movies.json` when the app starts. To add, edit or remove a movie, edit that file
and push — the service redeploys and both places update together.

One movie looks like this:

```json
{
  "id": "karavali",
  "title": "Karavali",
  "emoji": "🌊",
  "year": "2026",
  "rating": "8.5/10",
  "meta": "Kannada • Action/Drama • 2h 15m",
  "synopsis": "One line shown on the mini app card.",
  "tab": "Kannada",
  "card_image": "https://.../poster.jpg",
  "poster": "https://t.me/yourchannel/14",
  "trailer": "https://youtu.be/...",
  "keywords": ["karavali", "karvali"],
  "versions": [
    {
      "lang_key": "kannada",
      "language": "Kannada",
      "qualities": [
        {"label": "720p HD Quality", "icon": "🔥", "url": "https://1024terabox.com/s/..."}
      ]
    }
  ]
}
```

Field notes:

- `id` — short, lowercase, no spaces. It is used inside Telegram button data,
  so keep it under 20 characters. Changing an id breaks nothing, but old
  buttons in chat stop working.
- `tab` — `Kannada` or `Telugu`; decides which mini app tab the card appears in.
- `keywords` — what a user may type in chat to find this movie.
- `versions` — one entry per language. A movie with two versions gets a
  "Select Version" step in the bot; with one version it opens straight away.
- `lang_key` — one of `kannada`, `telugu`, `tamil`, `hindi`, `english`.
  This drives the ✔️/❌ marks on the language keyboard.
- `qualities` — one row per link, two buttons per row in the bot.

`coming_soon` holds titles that only answer "being uploaded" (KGF 1 and 2).

## Storage: Firestore, with movies.json as the fallback

`catalogue.py` is the only file that talks to storage.

- If `FIREBASE_CREDENTIALS` is set, the catalogue lives in Firestore
  (collection `movies`, one document per movie). `movies.json` is imported
  into an empty Firestore collection once, on the first start.
- If it is not set, or the key is wrong, the app logs a warning and serves
  `movies.json` instead, so the bot never goes down over a bad key.
- Reads are cached in memory for 60 seconds; every admin write clears the
  cache immediately, so a new movie appears in the public bot at once.

## Two bots, one service

- Public bot (`TELEGRAM_BOT_TOKEN`) — what users talk to. Read only.
- Admin bot (`ADMIN_BOT_TOKEN`) — private. Only `ADMIN_ID` can use it; every
  other user is ignored. Commands: `/newmovie` (guided: title, language,
  rating, poster link, quality links one per line as `label | url`, then
  `/done` and Save), `/listmovies`, `/deletemovie <id>`, `/status`.

A photo sent to the admin bot cannot be reused by the public bot, because a
Telegram `file_id` belongs to one bot. Send a `t.me` post link or an image URL.

`/status` on the web service reports the storage backend and movie count.

## Environment variables

- `TELEGRAM_BOT_TOKEN` — public bot token. Required; the app stops with a
  clear message if it is missing. Never put the token in the code.
- `ADMIN_BOT_TOKEN` — private bot token. Optional; without it only the public
  bot runs.
- `FIREBASE_CREDENTIALS` — the Firebase service account JSON, pasted whole
  (or base64). Optional; without it the catalogue comes from `movies.json`.

## Files

- `app.py` — public bot, admin bot, mini app.
- `catalogue.py` — storage layer (Firestore or movies.json) and cache.
- `movies.json` — seed data and the fallback catalogue.
- `requirements.txt` — flask, python-telegram-bot, gunicorn.
