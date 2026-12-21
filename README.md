# Cinema Station Bot

Telegram bot + mini app. Flask serves the mini app, python-telegram-bot runs the bot.

## Everything about movies lives in `movies.json`

No movie name, poster, trailer or download link is written inside `app.py` any more.
Both the bot (inline buttons) and the mini app (the HTML page) are built from
`movies.json` when the app starts. To add, edit or remove a movie, edit that file
and push — Render redeploys and both places update together.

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

## Environment variables

- `TELEGRAM_BOT_TOKEN` — the BotFather token. Required; the app stops with a
  clear message if it is missing. Never put the token in the code.

## Files

- `app.py` — bot handlers, mini app, catalogue loader.
- `movies.json` — the catalogue. This is the file you edit.
- `requirements.txt` — flask, python-telegram-bot, gunicorn.
