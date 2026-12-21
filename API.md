# Cinema Station admin API

Every admin operation is available over HTTP, so an assistant or a terminal can
do exactly what the Telegram admin bot does. Same validation, same storage.

Base URL: `https://my-telegram-bot-czk6.onrender.com`

## Authentication

Every `/admin/...` call needs the admin key, sent either way:

- query string: `?key=<ADMIN_API_KEY>`
- header: `X-Admin-Key: <ADMIN_API_KEY>`

Without it the answer is `401 {"ok": false, "error": "unauthorised"}`.
If the server has no `ADMIN_API_KEY` set at all, the answer is `503`.

`GET /status` is public and needs no key.

## Storage shape

```
languages/<language>/movies/<movie id>
```

Languages: `kannada`, `telugu`, `tamil`, `hindi`, `english`.

A document is one movie in one language:

```json
{
  "id": "karavali",
  "title": "Karavali",
  "title_local": "ಕರಾವಳಿ",
  "poster": "https://t.me/gowdruvlogs/14",
  "trailer": "https://youtu.be/...",
  "qualities": [
    {"label": "720p HD", "icon": "🔥", "url": "https://1024terabox.com/s/..."},
    {"label": "480p", "icon": "📺", "url": "https://1024terabox.com/s/..."}
  ],
  "keywords": ["karavali"],
  "language": "kannada",
  "updated_at": 1766000000.0
}
```

Deleting or editing one language never touches another language. The same film
can exist in several folders, each with its own title, poster and links.

## Endpoints

### List

```
GET /admin/movies?key=KEY                every language
GET /admin/movies?key=KEY&lang=kannada   one language
```

Answer: `{"ok": true, "languages": {"kannada": [...], "telugu": [...]}}` or
`{"ok": true, "language": "kannada", "movies": [...]}`.

### Add a movie (language first)

```
POST /admin/movies?key=KEY
Content-Type: application/json

{
  "language": "kannada",
  "title": "Karavali",
  "title_local": "ಕರಾವಳಿ",
  "poster": "https://t.me/gowdruvlogs/14",
  "trailer": "https://youtu.be/DxZ2RuvRrbs",
  "keywords": ["karavali", "karvali"],
  "qualities": [
    {"label": "720p HD", "url": "https://1024terabox.com/s/aaa"},
    {"label": "480p", "url": "https://1024terabox.com/s/bbb"}
  ]
}
```

`id` is made from the title (`karavali`); send `"id"` to force one.
`title_local` is optional: the title in the movie's own script. Both titles are
searchable, so a user can type `karavali` or `ಕರಾವಳಿ`.

Instead of `"poster"` you may send an archived poster:

```json
{"poster_chat": -1001234567890, "poster_message_id": 777}
```

Either a poster link or an archived message is required.
Answer: `201 {"ok": true, "movie": {...}}`.

Errors: `400` with `"unknown language"`, `"title is required"`,
`"poster must be an http(s) link"`, `"a movie needs at least one quality link"`.

Adding the same film to another language is the same call with a different
`"language"` — it goes to a different folder, nothing is overwritten.

### Replace one quality link

```
PATCH /admin/movies/<lang>/<id>/link?key=KEY
{"number": 2, "url": "https://1024terabox.com/s/new"}
```

`number` is the 1-based position in `qualities`. Only that link changes.
Answer: `200 {"ok": true, "movie": {...}}`.

### Change title, poster or trailer

```
PATCH /admin/movies/<lang>/<id>?key=KEY
{"title": "Karavali (2026)"}
```

Allowed fields: `title`, `poster`, `trailer`. Anything else is rejected —
quality links go through the link endpoint.

### Delete (one language only)

```
DELETE /admin/movies/<lang>/<id>?key=KEY
```

Answer: `200 {"ok": true, "deleted": "kannada/karavali"}`.
The Telugu folder, if it exists, is untouched.

### Status

```
GET /status
```

```json
{"backend": "firestore", "error": null,
 "counts": {"kannada": 1, "telugu": 1, "tamil": 0, "hindi": 0, "english": 0}}
```

## Examples with curl

```bash
KEY=your-admin-api-key
BASE=https://my-telegram-bot-czk6.onrender.com

curl "$BASE/status"

curl -X POST "$BASE/admin/movies?key=$KEY" -H 'Content-Type: application/json' -d '{
  "language":"kannada","title":"Karavali","poster":"https://t.me/gowdruvlogs/14",
  "qualities":[{"label":"720p HD","url":"https://1024terabox.com/s/aaa"}]}'

curl -X PATCH "$BASE/admin/movies/kannada/karavali/link?key=$KEY" \
  -H 'Content-Type: application/json' -d '{"number":1,"url":"https://1024terabox.com/s/new"}'

curl -X DELETE "$BASE/admin/movies/kannada/karavali?key=$KEY"
```

## Telegram admin bot, same operations

| API | Bot |
|---|---|
| `POST /admin/movies` | `/addmovie` |
| `PATCH .../link` | `/editlink <lang> <id> <number> <url>` |
| `PATCH ...` | `/editmovie <lang> <id> <field> <value>` |
| `DELETE ...` | `/deletemovie <lang> <id>` then `yes` |
| `GET /admin/movies` | `/listmovies [lang]` |
| `GET /status` | `/status` |
