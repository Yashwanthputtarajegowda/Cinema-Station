import asyncio
import os
import re
import threading
from datetime import date
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (Application, CommandHandler, MessageHandler, CallbackQueryHandler,
                          ConversationHandler, filters, ContextTypes)

# 🔑 API Token (loaded from Render environment variables, never hardcoded)
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
if not TOKEN:
    raise RuntimeError(
        "TELEGRAM_BOT_TOKEN is not set. Add it in Render -> Environment -> "
        "TELEGRAM_BOT_TOKEN = <your BotFather token>, then redeploy."
    )

# 👤 Admin ID - from Render env var ADMIN_ID, not from this file.
# The admin bot refuses to start unless this is set, so a missing value can
# never silently open the bot to everyone.
_admin_raw = (os.environ.get("ADMIN_ID") or "").strip()
ADMIN_ID = int(_admin_raw) if _admin_raw.isdigit() else None

# --- MOVIE CATALOGUE -------------------------------------------------------
# Storage lives in catalogue.py: Firestore when FIREBASE_CREDENTIALS is set,
# otherwise movies.json. This file only asks it for the catalogue.
import catalogue

LANGUAGES = [("kannada", "Kannada"), ("telugu", "Telugu"), ("tamil", "Tamil"),
             ("hindi", "Hindi"), ("english", "English")]

# WEB APP URL
WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# --- FLASK WEB SERVER (For Mini App) ---
web_app = Flask(__name__)

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>Cinema Station App</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        body { font-family: Arial, sans-serif; background-color: #141414; color: white; margin: 0; padding: 15px; padding-bottom: 50px; }
        .header { text-align: center; padding: 10px 0; }
        .header h1 { color: #E50914; margin: 0; font-size: 24px; text-transform: uppercase; }
        /* Changed Red to Blue */
        .header h1 { color: #007BFF; margin: 0; font-size: 24px; text-transform: uppercase; }
        .header p { color: #aaa; font-size: 13px; margin-top: 5px; }

        /* Search & Tabs */
        .search-box { width: 100%; padding: 12px; border-radius: 8px; border: none; background: #333; color: white; margin-bottom: 15px; box-sizing: border-box; font-size: 14px;}
        .search-box:focus { outline: 1px solid #E50914; }
        /* Changed Red outline to Blue */
        .search-box:focus { outline: 1px solid #007BFF; }
        .tabs { display: flex; gap: 10px; overflow-x: auto; margin-bottom: 20px; padding-bottom: 5px; }
        .tab-btn { background: #222; color: white; border: 1px solid #444; padding: 8px 15px; border-radius: 20px; cursor: pointer; white-space: nowrap; font-size: 13px;}
        .tab-btn.active { background: #E50914; border-color: #E50914; font-weight: bold; }
        /* Changed Red background to Blue */
        .tab-btn.active { background: #007BFF; border-color: #007BFF; font-weight: bold; }

        /* Movie Cards */
        .movie-card { background: #1f1f1f; border-radius: 12px; overflow: hidden; margin-bottom: 20px; border: 1px solid #333; display: flex; flex-direction: column; }
        .poster { width: 100%; height: 200px; object-fit: cover; }
        .details { padding: 15px; text-align: left; }
        .title { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px; }
        .meta { font-size: 12px; color: #aaa; margin-bottom: 8px; display: flex; justify-content: space-between; }
        .synopsis { font-size: 12px; color: #888; margin-bottom: 12px; line-height: 1.4; }
        .rating { color: #f3ce13; font-weight: bold; }

        /* Buttons */
        .btn-container { display: flex; gap: 10px; }
        .btn { flex: 1; background-color: #E50914; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; cursor: pointer; }
        /* Changed Red button to Blue */
        .btn { flex: 1; background-color: #007BFF; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; cursor: pointer; }
        .btn-trailer { background-color: #333; }

        /* Modal (Popup) */
        .modal { display: none; position: fixed; z-index: 10; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.8); align-items: center; justify-content: center; backdrop-filter: blur(5px); }
        .modal-content { background-color: #1f1f1f; padding: 20px; border-radius: 12px; width: 85%; max-width: 400px; border: 1px solid #333; }
        .modal-header { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: white; text-align: center; }
        .quality-btn { display: block; width: 100%; background: #333; color: white; padding: 12px; margin-bottom: 10px; border-radius: 6px; text-align: center; text-decoration: none; font-weight: bold; font-size: 14px; }
        .quality-btn:hover { background: #E50914; }
        /* Changed Red hover to Blue */
        .quality-btn:hover { background: #007BFF; }
        .close-btn { background: transparent; color: #aaa; border: 1px solid #aaa; padding: 10px; width: 100%; border-radius: 6px; margin-top: 5px; cursor: pointer; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Cinema Station</h1>
        <p>Select your movie and watch / download instantly!</p>
    </div>

    <!-- Search Bar -->
    <input type="text" id="searchInput" class="search-box" placeholder="🔍 Search for movies..." onkeyup="filterMovies()">

    <!-- Category Tabs -->
    <div class="tabs">
        <button class="tab-btn active" onclick="filterCategory('All', this)">All Movies</button>
        <button class="tab-btn" onclick="filterCategory('Kannada', this)">Kannada</button>
        <button class="tab-btn" onclick="filterCategory('Telugu', this)">Telugu / Tamil</button>
    </div>

    <!--__MOVIE_CARDS__-->

    <!-- Quality Selection Popup Modal -->
    <div id="qualityModal" class="modal">
        <div class="modal-content">
            <div class="modal-header" id="modalTitle">Select Download Quality</div>
            <div id="modalLinks"></div>
            <button class="close-btn" onclick="closeModal()">Close</button>
        </div>
    </div>

    <script>
        // Store quality links for each movie
        const movieLinks = {__MOVIE_LINKS__};

        // Search Logic
        function filterMovies() {
            let input = document.getElementById('searchInput').value.toLowerCase();
            let cards = document.getElementsByClassName('movie-card');
            for (let i = 0; i < cards.length; i++) {
                let title = cards[i].getAttribute('data-title').toLowerCase();
                cards[i].style.display = title.includes(input) ? "flex" : "none";
            }
        }

        // Tab Filter Logic
        function filterCategory(category, btn) {
            let tabs = document.getElementsByClassName('tab-btn');
            for (let i = 0; i < tabs.length; i++) { tabs[i].classList.remove('active'); }
            btn.classList.add('active');

            let cards = document.getElementsByClassName('movie-card');
            for (let i = 0; i < cards.length; i++) {
                let cardCat = cards[i].getAttribute('data-category');
                if (category === 'All' || cardCat === category) {
                    cards[i].style.display = "flex";
                } else {
                    cards[i].style.display = "none";
                }
            }
            document.getElementById('searchInput').value = ''; // Reset search on tab click
            document.getElementById('searchInput').value = ''; 
        }

        // Modal Popup Logic
        function openModal(movieId) {
            document.getElementById('modalLinks').innerHTML = movieLinks[movieId];
            document.getElementById('qualityModal').style.display = 'flex';
        }
        function closeModal() {
            document.getElementById('qualityModal').style.display = 'none';
        }
    </script>
</body>
</html>"""

def build_movie_cards():
    cards = []
    for m in catalogue.movies():
        cards.append(
            f'    <div class="movie-card" data-category="{m["tab"]}" data-title="{m["title"]}">\n'
            f'        <img src="{m["card_image"]}" class="poster" alt="{m["title"]}">\n'
            f'        <div class="details">\n'
            f'            <div class="title">{m["emoji"]} {m["title"]} ({m["year"]})</div>\n'
            f'            <div class="meta">\n'
            f'                <span>{m["meta"]}</span>\n'
            f'                <span class="rating">\u2b50 {m["rating"]}</span>\n'
            f'            </div>\n'
            f'            <div class="synopsis">{m["synopsis"]}</div>\n'
            f'            <div class="btn-container">\n'
            f'                <a class="btn btn-trailer" href="{m["trailer"]}" target="_blank">Trailer</a>\n'
            f'                <button class="btn" onclick="openModal(\'{m["id"]}\')">Get Movie</button>\n'
            f'            </div>\n'
            f'        </div>\n'
            f'    </div>'
        )
    return "\n\n".join(cards)


def build_movie_links_js():
    entries = []
    for m in catalogue.movies():
        lines = []
        for v in m.get("versions", []):
            for q in v.get("qualities", []):
                lines.append(f'                <a class="quality-btn" href="{q["url"]}" '
                             f'target="_blank">{q.get("icon", "")} {q["label"]}</a>')
        body = "\n".join(lines)
        entries.append(f'            {m["id"]}: `\n{body}\n            `')
    return ",\n".join(entries)


def build_html_page():
    return (HTML_PAGE
            .replace("<!--__MOVIE_CARDS__-->", build_movie_cards())
            .replace("__MOVIE_LINKS__", build_movie_links_js()))


@web_app.route('/')
def home():
    return build_html_page(), 200


@web_app.route('/status')
def status_route():
    return catalogue.status(), 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)

# --- CATALOGUE HELPERS ---
def movie_versions(movie):
    return movie.get("versions", [])


def find_version(movie, lang_key):
    for v in movie_versions(movie):
        if v["lang_key"] == lang_key:
            return v
    return None


def movie_callback(movie):
    """Callback that opens a movie: straight to it if one version, else a chooser."""
    if len(movie_versions(movie)) > 1:
        return f"show_{movie['id']}_select"
    return f"show_{movie['id']}"


def version_buttons(movie):
    buttons = [InlineKeyboardButton(v["language"], callback_data=f"show_{movie['id']}_{v['lang_key']}")
               for v in movie_versions(movie)]
    return [buttons[i:i + 2] for i in range(0, len(buttons), 2)]


def quality_rows(qualities, per_row=2):
    buttons = [InlineKeyboardButton(f"{q.get('icon', '')} {q['label']}".strip(), url=q["url"])
               for q in qualities]
    return [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]


def build_keyboard(movie, version):
    rows = []
    if movie.get("trailer"):
        rows.append([InlineKeyboardButton("Watch Trailer", url=movie["trailer"])])
    rows.extend(quality_rows(version.get("qualities", [])))

    others = [m for m in catalogue.movies() if m["id"] != movie["id"]]
    if others:
        nav = [InlineKeyboardButton(m["title"], callback_data=movie_callback(m)) for m in others]
        rows.extend([nav[i:i + 2] for i in range(0, len(nav), 2)])

    rows.append([InlineKeyboardButton("Choice Movie Language",
                                      callback_data=f"change_movie_lang_{movie['id']}")])
    return rows


async def send_version(movie, version, send_func):
    caption = (f"*{movie['title']} Movie*\nIMDb Rating: {movie['rating']}\n"
               f"Language: {version['language']}\n\nSelect quality:")
    keyboard = InlineKeyboardMarkup(build_keyboard(movie, version))
    try:
        await send_func(photo=movie["poster"], caption=caption, parse_mode="Markdown", reply_markup=keyboard)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=keyboard)


async def ask_version(query, movie):
    await query.message.reply_text("Select Version:", reply_markup=InlineKeyboardMarkup(version_buttons(movie)))


# --- KEYBOARD SETUP ---
def get_language_keyboard(movie_id=""):
    if not movie_id:
        return [
            [InlineKeyboardButton("Kannada", callback_data="lang_kannada"), InlineKeyboardButton("Telugu", callback_data="lang_telugu")],
            [InlineKeyboardButton("Tamil", callback_data="lang_tamil"), InlineKeyboardButton("Hindi", callback_data="lang_hindi")],
            [InlineKeyboardButton("English", callback_data="lang_english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
        ]

    movie = catalogue.get_movie(movie_id)
    cells = []
    for key, name in LANGUAGES:
        mark = "\u2714\ufe0f" if movie and find_version(movie, key) else "\u274c"
        cells.append(InlineKeyboardButton(f"{name} {mark}", callback_data=f"movielang_{movie_id}_{key}"))

    return [cells[0:2], cells[2:4], [cells[4], InlineKeyboardButton("All Movies", callback_data="show_all_movies")]]


# --- START COMMAND ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("\U0001f4f1 Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")]
    ]
    await update.message.reply_text("Welcome to Cinema Station Bot!\n\nPlease select an option below:", reply_markup=InlineKeyboardMarkup(keyboard))


# --- MOVIE LISTS ---
async def show_language_movies(query, lang_key):
    name = dict(LANGUAGES).get(lang_key, lang_key.title())
    buttons = []
    for movie in catalogue.movies():
        version = find_version(movie, lang_key)
        if not version:
            continue
        data = f"show_{movie['id']}" if len(movie_versions(movie)) == 1 else f"show_{movie['id']}_{lang_key}"
        buttons.append(InlineKeyboardButton(f"{movie['title']} ({version['language']})", callback_data=data))

    if buttons:
        keyboard = [[b] for b in buttons]
        text = f"*Available {name} Movies:*"
    else:
        keyboard = []
        text = "\u274c *No file / Movie not uploaded yet for this language.*"

    keyboard.append([InlineKeyboardButton("Choice Language", callback_data="open_language_menu")])
    await query.message.reply_text(text=text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))


async def send_all_movies(send_func):
    buttons = []
    for movie in catalogue.movies():
        for version in movie_versions(movie):
            if len(movie_versions(movie)) == 1:
                data = f"show_{movie['id']}"
            else:
                data = f"show_{movie['id']}_{version['lang_key']}"
            buttons.append(InlineKeyboardButton(f"{movie['title']} ({version['language']})", callback_data=data))
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    await send_func(text="*Available Movies List:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(rows))


# --- MESSAGE HANDLER ---
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower().strip()

    for item in catalogue.coming_soon():
        if any(k in text for k in item.get("keywords", [])):
            await update.message.reply_text(f"\U0001f3ac *{item['title']}* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
            return

    for movie in catalogue.movies():
        if any(k in text for k in movie.get("keywords", [])):
            await update.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard(movie["id"])))
            return

    await update.message.reply_text("Sorry, this movie is not available yet. Please use /start to view available options.")


# --- BUTTON HANDLER ---
async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data == "open_language_menu":
        await query.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard()))

    elif data == "prompt_search_movie":
        await query.message.reply_text("Type movie name in chat to search.")

    elif data == "show_all_movies":
        await send_all_movies(query.message.reply_text)

    elif data.startswith("change_movie_lang_"):
        movie_id = data[len("change_movie_lang_"):]
        if catalogue.get_movie(movie_id):
            await query.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard(movie_id)))

    elif data.startswith("movielang_"):
        movie_id, _, lang_key = data[len("movielang_"):].rpartition("_")
        movie = catalogue.get_movie(movie_id)
        version = find_version(movie, lang_key) if movie else None
        if version:
            await send_version(movie, version, query.message.reply_photo)
        else:
            await query.message.reply_text("\u274c *Movie not uploaded yet in this language.*", parse_mode="Markdown")

    elif data.startswith("lang_"):
        await show_language_movies(query, data[len("lang_"):])

    elif data.startswith("show_"):
        rest = data[len("show_"):]
        if rest.endswith("_select"):
            movie = catalogue.get_movie(rest[:-len("_select")])
            if movie:
                await ask_version(query, movie)
        elif catalogue.get_movie(rest):
            movie = catalogue.get_movie(rest)
            versions = movie_versions(movie)
            if len(versions) == 1:
                await send_version(movie, versions[0], query.message.reply_photo)
            elif versions:
                await ask_version(query, movie)
        else:
            for movie in catalogue.movies():
                prefix = f"{movie['id']}_"
                if rest.startswith(prefix):
                    version = find_version(movie, rest[len(prefix):])
                    if version:
                        await send_version(movie, version, query.message.reply_photo)
                    break


# =========================================================================
# ADMIN BOT - private. You send the poster and the quality links here and it
# writes them straight into the catalogue. Only ADMIN_ID can use it.
# =========================================================================
ADMIN_TOKEN = os.environ.get("ADMIN_BOT_TOKEN", "").strip()

A_TITLE, A_LANG, A_RATING, A_POSTER, A_LINKS, A_CONFIRM = range(6)
LINK_RE = re.compile(r"^\s*(.+?)\s*\|\s*(https?://\S+)\s*$")


def is_admin(update):
    user = update.effective_user
    return bool(user and user.id == ADMIN_ID)


def admin_only(func):
    """Run the handler only for ADMIN_ID. Anyone else gets one clear answer,
    so a wrong ADMIN_ID looks different from a bot that is not running."""
    async def wrapper(update, context):
        if not is_admin(update):
            user_id = getattr(update.effective_user, "id", "?")
            print(f"Blocked admin command from user {user_id} (ADMIN_ID is {ADMIN_ID})")
            try:
                await update.effective_message.reply_text(
                    f"Not authorised.\n\nYour Telegram id is {user_id}.\n"
                    f"If you are the admin, set ADMIN_ID = {user_id} in Render and redeploy."
                )
            except Exception:
                pass
            return ConversationHandler.END
        return await func(update, context)
    return wrapper


def _draft(context):
    return context.user_data.setdefault("draft", {"qualities": []})


def _build_doc(draft):
    lang_key, lang_name = draft["lang"]
    title = draft["title"]
    return {
        "id": catalogue.slug(title),
        "title": title,
        "emoji": "\U0001f3ac",
        "year": str(date.today().year),
        "rating": draft.get("rating") or "-",
        "meta": f"{lang_name} \u2022 Cinema Station",
        "synopsis": "",
        "tab": "Kannada" if lang_key == "kannada" else "Telugu",
        "card_image": draft["poster"],
        "poster": draft["poster"],
        "trailer": "",
        "keywords": [title.lower()],
        "versions": [{"lang_key": lang_key, "language": lang_name,
                      "qualities": draft["qualities"]}],
    }


@admin_only
async def a_start(update, context):
    await update.message.reply_text(
        "Cinema Station admin bot\n\n"
        "/newmovie - add a movie (title, language, rating, poster, quality links)\n"
        "/listmovies - what is in the catalogue\n"
        "/deletemovie <id> - remove one\n"
        "/status - storage backend and movie count")


@admin_only
async def a_newmovie(update, context):
    context.user_data["draft"] = {"qualities": []}
    await update.message.reply_text("New movie - step 1 of 5\n\nSend the title:\n\n/cancel to stop")
    return A_TITLE


async def a_title(update, context):
    _draft(context)["title"] = update.message.text.strip()
    buttons = [[InlineKeyboardButton(name, callback_data=f"alang_{key}")] for key, name in LANGUAGES]
    await update.message.reply_text("Step 2 of 5 - pick the language:",
                                    reply_markup=InlineKeyboardMarkup(buttons))
    return A_LANG


async def a_lang(update, context):
    query = update.callback_query
    await query.answer()
    key = query.data[len("alang_"):]
    name = dict(LANGUAGES).get(key, key.title())
    _draft(context)["lang"] = (key, name)
    await query.message.reply_text(f"Step 3 of 5 - rating for this {name} version "
                                   "(for example 8.5/10), or /skip")
    return A_RATING


async def a_rating(update, context):
    text = (update.message.text or "").strip()
    _draft(context)["rating"] = "" if text.lower().startswith("/skip") else text
    await update.message.reply_text(
        "Step 4 of 5 - poster link.\n\n"
        "Send the https://t.me/... post link or an image URL.\n"
        "A photo sent to this bot cannot be reused by the public bot, so it needs to be a link.")
    return A_POSTER


async def a_poster(update, context):
    if update.message.photo:
        await update.message.reply_text("That is a photo. Send the link instead - a t.me post link or an image URL.")
        return A_POSTER
    url = (update.message.text or "").strip()
    if not url.startswith("http"):
        await update.message.reply_text("It needs to start with http. Send the poster link again.")
        return A_POSTER
    _draft(context)["poster"] = url
    await update.message.reply_text(
        "Step 5 of 5 - quality links, one per line:\n\n"
        "720p HD | https://1024terabox.com/s/xxxx\n"
        "480p | https://1024terabox.com/s/yyyy\n\n"
        "Send /done when finished.")
    return A_LINKS


async def a_links(update, context):
    text = update.message.text or ""
    if text.strip().lower().startswith("/done"):
        if not _draft(context)["qualities"]:
            await update.message.reply_text("No links yet. Send at least one as: label | url")
            return A_LINKS
        return await a_preview(update, context)

    draft = _draft(context)
    added = 0
    for line in text.splitlines():
        match = LINK_RE.match(line)
        if match:
            label = match.group(1)
            draft["qualities"].append({
                "label": label,
                "icon": "\U0001f525" if "hd" in label.lower() else "\U0001f4fa",
                "url": match.group(2),
            })
            added += 1

    if added:
        await update.message.reply_text(f"Added {added}. Total {len(draft['qualities'])}. "
                                        "Send more, or /done.")
    else:
        await update.message.reply_text("Could not read that. Use: label | https://link")
    return A_LINKS


async def a_preview(update, context):
    draft = _draft(context)
    doc = _build_doc(draft)
    lines = [f"{doc['title']} ({doc['versions'][0]['language']})",
             f"id: {doc['id']}",
             f"rating: {doc['rating']}",
             f"poster: {doc['poster']}",
             "", "buttons:"]
    for q in draft["qualities"]:
        lines.append(f"  {q['label']}  ->  {q['url']}")
    buttons = [[InlineKeyboardButton("Save", callback_data="asave"),
                InlineKeyboardButton("Cancel", callback_data="acancel")]]
    await update.message.reply_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(buttons),
                                    disable_web_page_preview=True)
    return A_CONFIRM


async def a_save(update, context):
    query = update.callback_query
    await query.answer()
    if query.data == "acancel":
        context.user_data.clear()
        await query.message.reply_text("Cancelled. Nothing was saved.")
        return ConversationHandler.END

    doc = _build_doc(_draft(context))
    saved = catalogue.save_movie(doc)
    context.user_data.clear()
    await query.message.reply_text(f"Saved {saved['id']}. It is live in Cinema Station now - "
                                   "check with /start in the public bot.")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.clear()
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


@admin_only
async def a_list(update, context):
    items = catalogue.movies(force=True)
    if not items:
        await update.message.reply_text("The catalogue is empty.")
        return
    lines = [f"{len(items)} movies (backend: {catalogue.backend()})", ""]
    for m in items:
        langs = ", ".join(v.get("language", "?") for v in m.get("versions", []))
        lines.append(f"{m['id']} - {m['title']} ({langs})")
    await update.message.reply_text("\n".join(lines))


@admin_only
async def a_delete(update, context):
    if not context.args:
        await update.message.reply_text("Usage: /deletemovie <id>")
        return
    movie_id = context.args[0].strip()
    if not catalogue.get_movie(movie_id):
        await update.message.reply_text(f"No movie with id {movie_id}. See /listmovies.")
        return
    catalogue.delete_movie(movie_id)
    await update.message.reply_text(f"Deleted {movie_id}.")


@admin_only
async def a_status(update, context):
    info = catalogue.status()
    await update.message.reply_text(
        f"backend: {info['backend']}\nmovies: {info['movies']}\nerror: {info['error'] or 'none'}")


def build_admin_app():
    admin_app = Application.builder().token(ADMIN_TOKEN).build()
    admin_app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("newmovie", a_newmovie)],
        states={
            A_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_title)],
            A_LANG: [CallbackQueryHandler(a_lang, pattern=r"^alang_")],
            A_RATING: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_rating),
                       CommandHandler("skip", a_rating)],
            A_POSTER: [MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, a_poster)],
            A_LINKS: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_links),
                      CommandHandler("done", a_links)],
            A_CONFIRM: [CallbackQueryHandler(a_save, pattern=r"^(asave|acancel)$")],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    ))
    admin_app.add_handler(CommandHandler("start", a_start))
    admin_app.add_handler(CommandHandler("listmovies", a_list))
    admin_app.add_handler(CommandHandler("deletemovie", a_delete))
    admin_app.add_handler(CommandHandler("status", a_status))
    return admin_app


# =========================================================================
def build_public_app():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_button_click))
    return app


async def start_bot(label, builder):
    """Start one bot. A failure here must never stop the other bot."""
    try:
        application = builder()
    except Exception as exc:
        print("!" * 70)
        print(f"{label} could not be created: {type(exc).__name__}: {exc}")
        print("The token for this bot is wrong. Fix it in Render -> Environment.")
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
            print("Same token in two places, or two Render services running.")
        print("!" * 70)
        return None


async def run_bots():
    started = []

    public = await start_bot("Public bot", build_public_app)
    if public:
        started.append(public)

    if not ADMIN_TOKEN:
        print("ADMIN_BOT_TOKEN not set - the admin bot is not running.")
    elif ADMIN_TOKEN == TOKEN:
        print("!" * 70)
        print("ADMIN_BOT_TOKEN is the SAME as TELEGRAM_BOT_TOKEN.")
        print("Two pollers on one token do not work - Telegram blocks both.")
        print("Put the admin bot's own token in ADMIN_BOT_TOKEN and redeploy.")
        print("!" * 70)
    elif ADMIN_ID is None:
        print("!" * 70)
        print("ADMIN_ID is not set (or is not a number) - the admin bot is NOT running.")
        print("Add ADMIN_ID = your Telegram user id in Render -> Environment, then redeploy.")
        print("!" * 70)
    else:
        admin = await start_bot("Admin bot", build_admin_app)
        if admin:
            started.append(admin)
            print("Admin bot enabled for user id", ADMIN_ID)

    if not started:
        print("!" * 70)
        print("NO BOT IS POLLING - nothing will answer in Telegram.")
        print("Fix the tokens in Render -> Environment and redeploy.")
        print("!" * 70)

    print(f"Polling {len(started)} bot(s) | catalogue backend: {catalogue.backend()}")
    await asyncio.Event().wait()


if __name__ == '__main__':
    threading.Thread(target=run_flask, daemon=True).start()
    catalogue.seed_firestore()
    asyncio.run(run_bots())
