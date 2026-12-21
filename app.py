"""Cinema Station - public bot, private admin bot and the mini app.

Storage is Firestore only, split by language (see catalogue.py).
Nothing about a movie lives in this file.
"""

import asyncio
import os
import re
import threading

from flask import Flask, jsonify, request
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, ConversationHandler, MessageHandler, filters)

import catalogue

# ------------------------------------------------------------------ secrets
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

WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# Private channel where posters are archived. Private channel ids look like
# -1001234567890. Without it, posters have to be links.
_poster_raw = (os.environ.get("POSTER_CHANNEL_ID") or "").strip()
POSTER_CHANNEL_ID = int(_poster_raw) if _poster_raw.lstrip("-").isdigit() else None

LANGUAGES = catalogue.LANGUAGES

web_app = Flask(__name__)


# -------------------------------------------------------------------- mini app
HTML_PAGE = HTML_PAGE = """<!DOCTYPE html>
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
    <!--__TABS__-->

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


def _tabs():
    buttons = ['<button class="tab-btn active" onclick="filterCategory(\'all\', this)">All Movies</button>']
    for lang in LANGUAGES:
        buttons.append(
            f'<button class="tab-btn" onclick="filterCategory(\'{lang}\', this)">{lang.capitalize()}</button>')
    return '    <div class="tabs">\n        ' + "\n        ".join(buttons) + '\n    </div>'


def _cards():
    cards = []
    for lang in LANGUAGES:
        try:
            items = catalogue.movies(lang)
        except catalogue.CatalogueError:
            continue
        for movie in items:
            title = movie.get("title", "Untitled")
            trailer = movie.get("trailer") or ""
            trailer_btn = (f'<a class="btn btn-trailer" href="{trailer}" target="_blank">Trailer</a>'
                           if trailer else "")
            cards.append(
                f'    <div class="movie-card" data-category="{lang}" data-title="{title}">\n'
                f'        <img src="{movie.get("poster", "")}" class="poster" alt="{title}">\n'
                f'        <div class="details">\n'
                f'            <div class="title">{title}</div>\n'
                f'            <div class="meta"><span>{lang.capitalize()}</span></div>\n'
                f'            <div class="btn-container">\n'
                f'                {trailer_btn}\n'
                f'                <button class="btn" onclick="openModal(\'{lang}__{movie.get("id")}\')">Get Movie</button>\n'
                f'            </div>\n'
                f'        </div>\n'
                f'    </div>')
    if not cards:
        cards.append('    <div class="movie-card"><div class="details">'
                     '<div class="title">No movies yet</div>'
                     '<div class="synopsis">Nothing has been added to the catalogue yet.</div>'
                     '</div></div>')
    return "\n\n".join(cards)


def _links_js():
    entries = []
    for lang in LANGUAGES:
        try:
            items = catalogue.movies(lang)
        except catalogue.CatalogueError:
            continue
        for movie in items:
            lines = [f'                <a class="quality-btn" href="{q["url"]}" target="_blank">'
                     f'{q.get("icon", "")} {q["label"]}</a>'
                     for q in movie.get("qualities", [])]
            entries.append(f'            {lang}__{movie.get("id")}: `\n' + "\n".join(lines) + '\n            `')
    return ",\n".join(entries)


def build_html_page():
    return (HTML_PAGE
            .replace("<!--__TABS__-->", _tabs())
            .replace("<!--__MOVIE_CARDS__-->", _cards())
            .replace("__MOVIE_LINKS__", _links_js()))


@web_app.route("/")
def home():
    return build_html_page(), 200


@web_app.route("/status")
def status_route():
    return jsonify(catalogue.status()), 200


# ------------------------------------------------------------------ admin API
def _api_key_ok():
    if not ADMIN_API_KEY:
        return False
    given = (request.headers.get("X-Admin-Key")
             or request.args.get("key")
             or (request.get_json(silent=True) or {}).get("key")
             or "")
    return given.strip() == ADMIN_API_KEY


def _api_guard():
    if not ADMIN_API_KEY:
        return jsonify({"ok": False, "error": "ADMIN_API_KEY is not set on the server"}), 503
    if not _api_key_ok():
        return jsonify({"ok": False, "error": "unauthorised"}), 401
    return None


def _fail(exc):
    return jsonify({"ok": False, "error": str(exc)}), 400


@web_app.route("/admin/movies", methods=["GET"])
def api_list():
    blocked = _api_guard()
    if blocked:
        return blocked
    lang = request.args.get("lang")
    try:
        if lang:
            return jsonify({"ok": True, "language": lang, "movies": catalogue.movies(lang, force=True)})
        return jsonify({"ok": True, "languages": catalogue.all_movies(force=True)})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies", methods=["POST"])
def api_add():
    blocked = _api_guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    try:
        saved = catalogue.save_movie(body.get("language", ""), body)
        return jsonify({"ok": True, "movie": saved}), 201
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>", methods=["PATCH"])
def api_edit(lang, movie_id):
    blocked = _api_guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    body.pop("key", None)
    try:
        return jsonify({"ok": True, "movie": catalogue.update_movie(lang, movie_id, body)})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>/link", methods=["PATCH"])
def api_link(lang, movie_id):
    blocked = _api_guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    try:
        movie = catalogue.update_link(lang, movie_id, body.get("number"), body.get("url"))
        return jsonify({"ok": True, "movie": movie})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>", methods=["DELETE"])
def api_delete(lang, movie_id):
    blocked = _api_guard()
    if blocked:
        return blocked
    try:
        catalogue.delete_movie(lang, movie_id)
        return jsonify({"ok": True, "deleted": f"{lang}/{movie_id}"})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


def run_flask():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)


# ----------------------------------------------------------------- public bot
def language_keyboard(movie_id=""):
    if not movie_id:
        rows = [[InlineKeyboardButton(name.upper(), callback_data=f"lang_{name}")
                 for name in LANGUAGES[i:i + 2]] for i in range(0, len(LANGUAGES), 2)]
        rows.append([InlineKeyboardButton("All Movies", callback_data="show_all")])
        return rows

    present = catalogue.languages_for(movie_id)
    cells = []
    for lang in LANGUAGES:
        mark = "\u2714\ufe0f" if lang in present else "\u274c"
        cells.append(InlineKeyboardButton(f"{lang.upper()} {mark}",
                                          callback_data=f"movielang_{movie_id}_{lang}"))
    return [cells[0:2], cells[2:4], [cells[4], InlineKeyboardButton("All Movies", callback_data="show_all")]]


def movie_keyboard(lang, movie, movie_id):
    rows = []
    if movie.get("trailer"):
        rows.append([InlineKeyboardButton("Watch Trailer", url=movie["trailer"])])
    quality_buttons = [InlineKeyboardButton(f"{q.get('icon', '')} {q['label']}".strip(), url=q["url"])
                       for q in movie.get("qualities", [])]
    rows.extend([quality_buttons[i:i + 2] for i in range(0, len(quality_buttons), 2)])
    rows.append([InlineKeyboardButton("Choice Movie Language", callback_data=f"change_movie_lang_{movie_id}")])
    return rows


async def deliver_movie(bot, chat_id, lang, movie):
    """Poster from the archive channel if we have one, else the link, else text."""
    caption = f"*{movie['title']}*\nLanguage: {lang.upper()}\n\nSelect quality:"
    keyboard = InlineKeyboardMarkup(movie_keyboard(lang, movie, movie.get("id")))

    if movie.get("poster_message_id"):
        try:
            await bot.copy_message(
                chat_id=chat_id,
                from_chat_id=movie.get("poster_chat") or POSTER_CHANNEL_ID,
                message_id=movie["poster_message_id"],
                caption=caption, parse_mode="Markdown", reply_markup=keyboard)
            return
        except Exception as exc:
            print("copy_message failed, falling back:", exc)

    if (movie.get("poster") or "").startswith("http"):
        try:
            await bot.send_photo(chat_id=chat_id, photo=movie["poster"], caption=caption,
                                 parse_mode="Markdown", reply_markup=keyboard)
            return
        except Exception as exc:
            print("send_photo failed, falling back to text:", exc)

    await bot.send_message(chat_id=chat_id, text=caption, parse_mode="Markdown", reply_markup=keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")],
    ]
    await update.message.reply_text(
        "Welcome to Cinema Station Bot!\n\nPlease select an option below:",
        reply_markup=InlineKeyboardMarkup(keyboard))


async def show_language_movies(query, lang):
    try:
        items = catalogue.movies(lang)
    except catalogue.CatalogueError as exc:
        await query.message.reply_text(f"Catalogue unavailable: {exc}")
        return

    if items:
        keyboard = [[InlineKeyboardButton(m["title"], callback_data=f"show_{lang}_{m['id']}")] for m in items]
        text = f"*Available {lang.upper()} Movies:*"
    else:
        keyboard = []
        text = f"No movies added in {lang.upper()} yet."

    keyboard.append([InlineKeyboardButton("Choice Language", callback_data="open_language_menu")])
    await query.message.reply_text(text=text, parse_mode="Markdown",
                                   reply_markup=InlineKeyboardMarkup(keyboard))


async def send_all_movies(send_func):
    buttons = []
    for lang in LANGUAGES:
        try:
            items = catalogue.movies(lang)
        except catalogue.CatalogueError:
            continue
        for movie in items:
            buttons.append(InlineKeyboardButton(f"{movie['title']} ({lang.upper()})",
                                                callback_data=f"show_{lang}_{movie['id']}"))
    if not buttons:
        await send_func(text="No movies have been added yet.")
        return
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    await send_func(text="*Available Movies List:*", parse_mode="Markdown",
                    reply_markup=InlineKeyboardMarkup(rows))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    try:
        hits = catalogue.find_by_name(text)
        chosen = (context.user_data.get("lang") if context is not None else None)
        if chosen and len(hits) > 1:
            preferred = [(lang, movie) for lang, movie in hits if lang == chosen]
            if preferred:
                hits = preferred
        empty = all(not catalogue.movies(lang) for lang in LANGUAGES)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Catalogue unavailable: {exc}")
        return

    if not hits:
        if empty:
            await update.message.reply_text("No movies have been added yet.")
        else:
            await update.message.reply_text(
                "Sorry, this movie is not available yet. Please use /start to view the options.")
        return

    if len(hits) == 1:
        lang, movie = hits[0]
        await deliver_movie(context.bot, update.effective_chat.id, lang, movie)
        return

    buttons = [InlineKeyboardButton(lang.upper(), callback_data=f"show_{lang}_{movie['id']}")
               for lang, movie in hits]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    await update.message.reply_text(
        f"{hits[0][1]['title']} is available in {len(hits)} languages. Which one?",
        reply_markup=InlineKeyboardMarkup(rows))


async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data == "open_language_menu":
        await query.message.reply_text("Select Language:",
                                       reply_markup=InlineKeyboardMarkup(language_keyboard()))
    elif data == "prompt_search_movie":
        await query.message.reply_text("Type the movie name in chat to search.")
    elif data == "show_all":
        await send_all_movies(query.message.reply_text)
    elif data.startswith("lang_"):
        chosen = data[len("lang_"):]
        if context is not None:
            context.user_data["lang"] = chosen
        await show_language_movies(query, chosen)
    elif data.startswith("change_movie_lang_"):
        movie_id = data[len("change_movie_lang_"):]
        await query.message.reply_text("Select Language:",
                                       reply_markup=InlineKeyboardMarkup(language_keyboard(movie_id)))
    elif data.startswith("movielang_"):
        movie_id, _, lang = data[len("movielang_"):].rpartition("_")
        movie = catalogue.get_movie(lang, movie_id) if lang in LANGUAGES else None
        if movie:
            await deliver_movie(context.bot, query.message.chat_id, lang, movie)
        else:
            await query.message.reply_text("This movie is not in that language yet.")
    elif data.startswith("show_"):
        rest = data[len("show_"):]
        lang, _, movie_id = rest.partition("_")
        if lang in LANGUAGES:
            movie = catalogue.get_movie(lang, movie_id)
            if movie:
                await deliver_movie(context.bot, query.message.chat_id, lang, movie)


# ------------------------------------------------------------------ admin bot
A_LANG, A_TITLE, A_LOCAL, A_POSTER, A_LINKS, A_CONFIRM = range(6)
LINK_RE = re.compile(r"^\s*(.+?)\s*\|\s*(https?://\S+)\s*$")

RULEBOOK = """CINEMA STATION ADMIN - INSTRUCTIONS

Send one message per step. Everything below works from a phone or from an
assistant.

WHAT A MOVIE NEEDS
  poster        the poster picture, or an image link
  title         the title in English
  local title   the same title in its own script, or /skip
  qualities     one line per quality:  LABEL | LINK
                for example   720p HD | https://example.com/xxxx
                send as many lines as there are qualities

ADD A MOVIE - /addmovie
  Step 1 of 5   language     KANNADA, TELUGU, TAMIL, HINDI or ENGLISH
  Step 2 of 5   title        English title
  Step 3 of 5   local title  title in its own script, or /skip
  Step 4 of 5   poster       send the picture, or an image link
  Step 5 of 5   qualities    LABEL | LINK one per line, then /done
  Then press Save.

REPLACE ONE QUALITY LINK
  /editlink <LANGUAGE> <movie id> <number> <new link>
  The number is the position of that quality on the movie.

CHANGE A TITLE OR THE POSTER
  /editmovie <LANGUAGE> <movie id> <field> <value>
  fields: title, title_local, poster, trailer

DELETE
  /deletemovie <LANGUAGE> <movie id>
  then the same line with  yes  at the end.

CHECK
  /listmovies               everything
  /listmovies <LANGUAGE>    one language
  /status                   counts"""


def is_admin(update):
    user = update.effective_user
    return bool(user and ADMIN_ID and user.id == ADMIN_ID)


def admin_only(func):
    async def wrapper(update, context):
        if not is_admin(update):
            user_id = getattr(update.effective_user, "id", "?")
            print(f"Blocked admin command from user {user_id} (ADMIN_ID is {ADMIN_ID})")
            try:
                await update.effective_message.reply_text(
                    f"Sorry, this bot is private.\n\nYour Telegram id is {user_id}.")
            except Exception:
                pass
            return ConversationHandler.END
        return await func(update, context)
    return wrapper


def _draft(context):
    return context.user_data.setdefault("draft", {"qualities": []})


def _preview_text(draft):
    lines = [f"language: {draft.get('language')}",
             f"id: {draft.get('id')}",
             f"title: {draft.get('title')}",
             f"local title: {draft.get('title_local') or '(none)'}",
             f"poster: {'archive channel message ' + str(draft['poster_message_id']) if draft.get('poster_message_id') else draft.get('poster')}",
             "",
             "links:"]
    for n, q in enumerate(draft.get("qualities", []), 1):
        lines.append(f"  {n}. {q['label']}  ->  {q['url']}")
    return "\n".join(lines)


@admin_only
async def a_start(update, context):
    await update.message.reply_text(RULEBOOK)


@admin_only
async def a_addmovie(update, context):
    context.user_data["draft"] = {"qualities": []}
    rows = [[InlineKeyboardButton(lang.upper(), callback_data=f"alang_{lang}")]
            for lang in LANGUAGES]
    await update.message.reply_text(
        "Step 1 of 5 - send the language.\n"
        "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop",
        reply_markup=InlineKeyboardMarkup(rows))
    return A_LANG


async def a_lang(update, context):
    if update.callback_query:
        await update.callback_query.answer()
        value = update.callback_query.data[len("alang_"):]
        message = update.callback_query.message
    else:
        value = (update.message.text or "").strip().lower()
        message = update.message

    if value not in LANGUAGES:
        await message.reply_text("That is not a language. Send one of: "
                                 + ", ".join(l.upper() for l in LANGUAGES))
        return A_LANG

    _draft(context)["language"] = value
    await message.reply_text(f"Language: {value.upper()}\n\nStep 2 of 5 - send the title in English.")
    return A_TITLE


async def a_title(update, context):
    title = (update.message.text or "").strip()
    if not title:
        await update.message.reply_text("Send the title as text.")
        return A_TITLE
    draft = _draft(context)
    draft["title"] = title
    draft["id"] = catalogue.slug(title)
    await update.message.reply_text(
        f"Title: {title}\nid will be: {draft['id']}\n\n"
        "Step 3 of 5 - send the title in the movie's own script.\n"
        "Users can then search in either language. Send /skip if there is none.")
    return A_LOCAL


async def a_local(update, context):
    text = (update.message.text or "").strip()
    draft = _draft(context)
    draft["title_local"] = "" if text.lower().startswith("/skip") else text
    shown = draft["title_local"] or "(none)"
    await update.message.reply_text(
        f"Local title: {shown}\n\n"
        "Step 4 of 5 - send the poster as a PHOTO (archived in the private "
        "channel), or send a link.")
    return A_POSTER


async def a_poster(update, context):
    draft = _draft(context)

    if update.message.photo:
        if not POSTER_CHANNEL_ID:
            await update.message.reply_text(
                "Photos need the archive channel. Send the poster as a link instead.")
            return A_POSTER
        try:
            archived = await context.bot.copy_message(
                chat_id=POSTER_CHANNEL_ID,
                from_chat_id=update.message.chat_id,
                message_id=update.message.message_id)
        except Exception as exc:
            await update.message.reply_text(
                f"Could not save the photo to the archive channel: {exc}\n"
                "Send the poster as a link instead.")
            return A_POSTER
        draft["poster"] = ""
        draft["poster_chat"] = POSTER_CHANNEL_ID
        draft["poster_message_id"] = archived.message_id
        await update.message.reply_text("Poster saved.")
        return await _ask_links(update, context)

    url = (update.message.text or "").strip()
    if not url.startswith("http"):
        await update.message.reply_text(
            "Send a photo, or a link that starts with http.")
        return A_POSTER
    draft["poster"] = url
    draft["poster_chat"] = None
    draft["poster_message_id"] = None
    return await _ask_links(update, context)


async def _ask_links(update, context):
    await update.message.reply_text(
        "Step 5 of 5 - send the quality links, one per line:\n\n"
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
        buttons = [[InlineKeyboardButton("Save", callback_data="asave"),
                    InlineKeyboardButton("Cancel", callback_data="acancel")]]
        await update.message.reply_text(_preview_text(_draft(context)),
                                        reply_markup=InlineKeyboardMarkup(buttons),
                                        disable_web_page_preview=True)
        return A_CONFIRM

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
        await update.message.reply_text(
            f"Added {added}. Total {len(draft['qualities'])}. Send more, or /done.")
    else:
        await update.message.reply_text("Could not read that. Use: label | https://link")
    return A_LINKS


async def a_save(update, context):
    query = update.callback_query
    await query.answer()
    if query.data == "acancel":
        context.user_data.clear()
        await query.message.reply_text("Cancelled. Nothing was saved.")
        return ConversationHandler.END

    draft = _draft(context)
    try:
        saved = catalogue.save_movie(draft["language"], draft)
    except catalogue.CatalogueError as exc:
        await query.message.reply_text(f"Not saved: {exc}")
        return ConversationHandler.END

    context.user_data.clear()
    await query.message.reply_text(
        f"Saved {saved['language']}/{saved['id']}. It is live for users now.")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.clear()
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


@admin_only
async def a_list(update, context):
    lang = (context.args[0].lower() if context.args else "")
    if lang and lang not in LANGUAGES:
        await update.message.reply_text("Unknown language. One of: " + ", ".join(LANGUAGES))
        return

    langs = [lang] if lang else LANGUAGES
    lines = []
    for name in langs:
        try:
            items = catalogue.movies(name, force=True)
        except catalogue.CatalogueError as exc:
            lines.append(f"{name}: {exc}")
            continue
        if not items:
            lines.append(f"{name}: (empty)")
            continue
        lines.append(f"{name}:")
        for movie in items:
            lines.append(f"  {movie['id']} - {movie['title']} ({len(movie.get('qualities', []))} links)")
    await update.message.reply_text("\n".join(lines) or "Nothing yet.")


@admin_only
async def a_editlink(update, context):
    if len(context.args) < 4:
        await update.message.reply_text(
            "Usage: /editlink <LANGUAGE> <movie id> <number> <new link>\n"
            "Example: /editlink KANNADA <movie id> 2 https://example.com/new\n\n"
            "See the ids and the numbers with /listmovies <LANGUAGE>")
        return
    lang, movie_id, number = context.args[0].lower(), context.args[1], context.args[2]
    url = context.args[3]
    try:
        movie = catalogue.update_link(lang, movie_id, number, url)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return
    await update.message.reply_text(f"Link {number} of {lang}/{movie_id} is now:\n{url}")


@admin_only
async def a_editmovie(update, context):
    if len(context.args) < 4:
        await update.message.reply_text(
            "Usage: /editmovie <LANGUAGE> <movie id> <field> <value>\n"
            "field is one of: title, title_local, poster, trailer\n"
            "Example: /editmovie KANNADA <movie id> title New Title")
        return
    lang, movie_id, field = context.args[0].lower(), context.args[1], context.args[2].lower()
    value = " ".join(context.args[3:])
    try:
        movie = catalogue.update_movie(lang, movie_id, {field: value})
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return
    await update.message.reply_text(f"{field} of {lang}/{movie_id} is now:\n{movie.get(field) or '(empty)'}")


@admin_only
async def a_delete(update, context):
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /deletemovie <LANGUAGE> <movie id>\n"
            "It deletes from that one language folder only.\n"
            "Add the word yes at the end to confirm.")
        return

    lang, movie_id = context.args[0].lower(), context.args[1]
    confirmed = len(context.args) > 2 and context.args[2].lower() == "yes"
    movie = catalogue.get_movie(lang, movie_id) if lang in LANGUAGES else None
    if not movie:
        await update.message.reply_text(f"{movie_id} is not in the {lang} folder.")
        return

    if not confirmed:
        await update.message.reply_text(
            f"About to delete {movie['title']} from {lang} only.\n"
            f"Other languages are not touched.\n\n"
            f"To confirm: /deletemovie {lang} {movie_id} yes")
        return

    try:
        catalogue.delete_movie(lang, movie_id)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not deleted: {exc}")
        return
    await update.message.reply_text(f"Deleted {movie_id} from {lang}.")


@admin_only
async def a_status(update, context):
    info = catalogue.status()
    lines = [f"backend: {info['backend']}", f"error: {info['error'] or 'none'}", ""]
    for lang, count in info["counts"].items():
        lines.append(f"{lang}: {count}")
    await update.message.reply_text("\n".join(lines))


def build_admin_app():
    admin_app = Application.builder().token(ADMIN_TOKEN).build()
    admin_app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("addmovie", a_addmovie)],
        states={
            A_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_lang),
                     CallbackQueryHandler(a_lang, pattern=r"^alang_")],
            A_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_title)],
            A_LOCAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, a_local),
                      CommandHandler("skip", a_local)],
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
    admin_app.add_handler(CommandHandler("editlink", a_editlink))
    admin_app.add_handler(CommandHandler("editmovie", a_editmovie))
    admin_app.add_handler(CommandHandler("deletemovie", a_delete))
    admin_app.add_handler(CommandHandler("status", a_status))
    return admin_app


# --------------------------------------------------------------------- runner
def build_public_app():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_button_click))
    return app


async def start_bot(label, builder):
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

    if not ADMIN_TOKEN:
        print("ADMIN_BOT_TOKEN not set - the admin bot is not running.")
    elif ADMIN_TOKEN == TOKEN:
        print("ADMIN_BOT_TOKEN is the SAME as TELEGRAM_BOT_TOKEN - not starting the admin bot.")
    elif ADMIN_ID is None:
        print("ADMIN_ID is not set (or is not a number) - the admin bot is NOT running.")
    else:
        admin = await start_bot("Admin bot", build_admin_app)
        if admin:
            started.append(admin)
            print("Admin bot enabled for user id", ADMIN_ID)

    if not ADMIN_API_KEY:
        print("ADMIN_API_KEY not set - the admin API will answer 503.")
    if not POSTER_CHANNEL_ID:
        print("POSTER_CHANNEL_ID not set - posters must be links, photos cannot be archived.")
    else:
        print("Poster archive channel:", POSTER_CHANNEL_ID)

    if not started:
        print("NO BOT IS POLLING - nothing will answer in Telegram.")

    print(f"Polling {len(started)} bot(s) | catalogue backend: {catalogue.backend()}")
    await asyncio.Event().wait()


if __name__ == "__main__":
    threading.Thread(target=run_flask, daemon=True).start()
    asyncio.run(run_bots())
