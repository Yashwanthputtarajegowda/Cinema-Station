"""Choice Language: the language menu, the per-language lists and every button."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import catalogue

from .common import LANGUAGES, deliver_movie, esc, language_keyboard, quality_reply


async def show_language_movies(query, lang):
    try:
        items = catalogue.movies(lang)
    except catalogue.CatalogueError as exc:
        await query.message.reply_text(f"Catalogue unavailable: {exc}")
        return

    if items:
        keyboard = [[InlineKeyboardButton(m["title"], callback_data=f"show_{lang}_{m['id']}")]
                    for m in items]
        text = f"<b>Available {lang.upper()} Movies</b>"
    else:
        keyboard = []
        text = f"<b>No movies added in {lang.upper()} yet.</b>"

    keyboard.append([InlineKeyboardButton("Choice Language", callback_data="open_language_menu")])
    await query.message.reply_text(text=text, parse_mode="HTML",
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
    await send_func(text="<b>Available Movies List</b>", parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(rows))


async def handle_callback(update, context):
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data.startswith("q_"):
        rest = data[len("q_"):]
        lang, _, tail = rest.partition("_")
        movie_id, _, number = tail.rpartition("_")
        movie = catalogue.get_movie(lang, movie_id) if lang in LANGUAGES else None
        text = quality_reply(movie, int(number)) if movie and number.isdigit() else None
        if text:
            if context is not None:
                context.user_data["last"] = (lang, movie_id)
            await query.message.reply_text(text, disable_web_page_preview=True)
        else:
            await query.message.reply_text("That link is not there any more.")
        return

    if data == "open_language_menu":
        await query.message.reply_text(
            "<b>Select Language</b>", reply_markup=InlineKeyboardMarkup(language_keyboard()),
            parse_mode="HTML")

    elif data == "prompt_search_movie":
        await query.message.reply_text(
            "<b>Search your movie.</b>\n\n"
            "Type the movie name and send it - English or the movie's own script.",
            parse_mode="HTML")

    elif data == "show_all":
        await send_all_movies(query.message.reply_text)

    elif data.startswith("lang_"):
        chosen = data[len("lang_"):]
        if context is not None:
            context.user_data["lang"] = chosen
        await show_language_movies(query, chosen)

    elif data.startswith("change_movie_lang_"):
        movie_id = data[len("change_movie_lang_"):]
        await query.message.reply_text(
            "<b>Select Language</b>", reply_markup=InlineKeyboardMarkup(language_keyboard(movie_id)),
            parse_mode="HTML")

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
                if context is not None:
                    context.user_data["lang"] = lang
                    context.user_data["last"] = (lang, movie_id)
                await deliver_movie(context.bot, query.message.chat_id, lang, movie)
