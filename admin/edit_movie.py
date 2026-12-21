"""Edit a movie.

/editlink   language -> movie -> which link number -> new label and link
/editmovie  language -> movie -> title or poster -> new value
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue

from .common import LANGUAGES, LINK_RE, admin_only

E_LANG, E_MOVIE, E_LINK, E_VALUE = range(4)
M_LANG, M_MOVIE, M_FIELD, M_TITLE, M_POSTER = range(4, 9)

LANGUAGE_PROMPT = ("send the language.\n"
                   "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")


def _find_movie(lang, text):
    movie = catalogue.get_movie(lang, text)
    if movie:
        return movie
    needle = (text or "").strip().lower()
    if not needle:
        return None
    for candidate in catalogue.movies(lang):
        keys = [candidate.get("title", "").lower(),
                candidate.get("title_local", "").lower(),
                candidate.get("title_tag", "").lower()] + [
            k.lower() for k in candidate.get("keywords", [])]
        if any(needle == key for key in keys):
            return candidate
    return None


def _links_text(movie):
    lines = []
    for number, quality in enumerate(movie.get("qualities", []), 1):
        lines.append(f"{number}. {quality['label']}  ->  {quality['url']}")
    return "\n".join(lines)


# ------------------------------------------------------------------ editlink
@admin_only
async def a_editlink(update, context):
    if len(context.args) >= 4:
        lang, movie_id, number = context.args[0].lower(), context.args[1], context.args[2]
        rest = " ".join(context.args[3:])
        match = LINK_RE.match(rest)
        url = match.group(2) if match else rest
        label = match.group(1) if match else None
        try:
            catalogue.update_link(lang, movie_id, number, url, label=label)
        except catalogue.CatalogueError as exc:
            await update.message.reply_text(f"Not changed: {exc}")
            return ConversationHandler.END
        await update.message.reply_text(
            f"Updated. Link {number} of {lang.upper()}/{movie_id} is now:\n{label or '(same label)'}  ->  {url}")
        return ConversationHandler.END

    context.user_data["edit"] = {}
    await update.message.reply_text("Step 1 of 4 - " + LANGUAGE_PROMPT)
    return E_LANG


async def e_lang(update, context):
    value = (update.message.text or "").strip().lower()
    if value not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return E_LANG

    context.user_data["edit"]["language"] = value
    await update.message.reply_text(
        f"Language: {value.upper()}\n\n"
        "Step 2 of 4 - send the movie id, or the movie title.")
    return E_MOVIE


async def e_movie(update, context):
    text = (update.message.text or "").strip()
    lang = context.user_data["edit"]["language"]
    movie = _find_movie(lang, text)
    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return E_MOVIE

    context.user_data["edit"]["movie"] = movie
    count = len(movie.get("qualities", []))
    await update.message.reply_text(
        f"{movie['title']} in {lang.upper()} has {count} link(s):\n\n"
        + _links_text(movie)
        + "\n\nStep 3 of 4 - send the number of the link you want to replace.")
    return E_LINK


async def e_link(update, context):
    text = (update.message.text or "").strip()
    data = context.user_data["edit"]
    movie = data["movie"]
    count = len(movie.get("qualities", []))

    if not text.isdigit() or not (1 <= int(text) <= count):
        await update.message.reply_text(f"Send a number from 1 to {count}.")
        return E_LINK

    number = int(text)
    data["number"] = number
    current = movie["qualities"][number - 1]
    await update.message.reply_text(
        f"Link {number} is currently:\n{current['label']}  ->  {current['url']}\n\n"
        "Step 4 of 4 - send the new label and link for it:\n\nLABEL | LINK")
    return E_VALUE


async def e_value(update, context):
    text = (update.message.text or "").strip()
    match = LINK_RE.match(text)
    if not match:
        await update.message.reply_text(
            "Could not read that. Send the label, a pipe, then the link:\n\n"
            "LABEL | https://example.com/xxxx")
        return E_VALUE

    data = context.user_data["edit"]
    label, url = match.group(1), match.group(2)
    try:
        catalogue.update_link(data["language"], data["movie"]["id"], data["number"], url, label=label)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return ConversationHandler.END

    context.user_data.pop("edit", None)
    await update.message.reply_text(
        f"Updated. Link {data['number']} of {data['movie']['title']} "
        f"({data['language'].upper()}) is now:\n{label}  ->  {url}")
    return ConversationHandler.END


# ----------------------------------------------------------------- editmovie
@admin_only
async def a_editmovie(update, context):
    if len(context.args) >= 4:
        lang, movie_id, field = context.args[0].lower(), context.args[1], context.args[2].lower()
        value = " ".join(context.args[3:])
        try:
            movie = catalogue.update_movie(lang, movie_id, {field: value})
        except catalogue.CatalogueError as exc:
            await update.message.reply_text(f"Not changed: {exc}")
            return ConversationHandler.END
        await update.message.reply_text(
            f"{field} of {lang.upper()}/{movie_id} is now:\n{movie.get(field) or '(empty)'}")
        return ConversationHandler.END

    context.user_data["edit"] = {}
    await update.message.reply_text("Step 1 of 4 - " + LANGUAGE_PROMPT)
    return M_LANG


async def m_lang(update, context):
    value = (update.message.text or "").strip().lower()
    if value not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return M_LANG

    context.user_data["edit"]["language"] = value
    await update.message.reply_text(
        f"Language: {value.upper()}\n\n"
        "Step 2 of 4 - send the movie id, or the movie title.")
    return M_MOVIE


async def m_movie(update, context):
    text = (update.message.text or "").strip()
    lang = context.user_data["edit"]["language"]
    movie = _find_movie(lang, text)
    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return M_MOVIE

    context.user_data["edit"]["movie"] = movie
    await update.message.reply_text(
        f"{movie['title']} in {lang.upper()}\n\n"
        f"title: {movie.get('title', '')}\n"
        f"local title: {movie.get('title_local', '')}\n"
        f"tag: {movie.get('title_tag') or '(none)'}\n"
        f"poster: {movie.get('poster') or '(archived photo)'}\n\n"
        "Step 3 of 4 - what do you want to change? Send title or poster.")
    return M_FIELD


async def m_field(update, context):
    choice = (update.message.text or "").strip().lower()
    data = context.user_data["edit"]

    if choice in ("title", "1"):
        await update.message.reply_text(
            "Step 4 of 4 - send the three title lines in ONE message:\n\n"
            "first line  = the English title\n"
            "second line = the same title in its own script\n"
            "third line  = the print or version, for example HD Rip or Kannada Dubbed")
        return M_TITLE

    if choice in ("poster", "2"):
        await update.message.reply_text(
            "Step 4 of 4 - send the poster: the picture itself, or an image link.")
        return M_POSTER

    await update.message.reply_text("Send title or poster.")
    return M_FIELD


async def m_title(update, context):
    lines = [line.strip() for line in (update.message.text or "").splitlines() if line.strip()]
    if len(lines) < 3:
        await update.message.reply_text(
            "Three lines are needed, in one message:\n\n"
            "first line  = the English title\n"
            "second line = the same title in its own script\n"
            "third line  = the print or version")
        return M_TITLE

    data = context.user_data["edit"]
    try:
        movie = catalogue.update_movie(data["language"], data["movie"]["id"], {
            "title": lines[0], "title_local": lines[1], "title_tag": lines[2]})
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return ConversationHandler.END

    context.user_data.pop("edit", None)
    await update.message.reply_text(
        f"Updated. {data['language'].upper()}/{data['movie']['id']} is now:\n"
        f"title: {movie['title']}\n"
        f"local title: {movie['title_local']}\n"
        f"tag: {movie['title_tag']}")
    return ConversationHandler.END


async def m_poster(update, context):
    data = context.user_data["edit"]

    if update.message.photo:
        from config import POSTER_CHANNEL_ID
        if not POSTER_CHANNEL_ID:
            await update.message.reply_text(
                "Photos need the archive channel. Send an image link instead.")
            return M_POSTER
        try:
            archived = await context.bot.copy_message(
                chat_id=POSTER_CHANNEL_ID,
                from_chat_id=update.message.chat_id,
                message_id=update.message.message_id)
        except Exception as exc:
            await update.message.reply_text(
                f"Could not save the picture: {exc}\nSend an image link instead.")
            return M_POSTER
        try:
            catalogue.update_movie(data["language"], data["movie"]["id"],
                                   {"poster": "", "poster_chat": POSTER_CHANNEL_ID,
                                    "poster_message_id": archived.message_id})
        except catalogue.CatalogueError as exc:
            await update.message.reply_text(f"Not changed: {exc}")
            return ConversationHandler.END
        context.user_data.pop("edit", None)
        await update.message.reply_text("Updated. The poster is now the archived photo.")
        return ConversationHandler.END

    url = (update.message.text or "").strip()
    if not url.startswith("http"):
        await update.message.reply_text(
            "Send the picture itself, or an image link that starts with http.")
        return M_POSTER

    try:
        catalogue.update_movie(data["language"], data["movie"]["id"],
                               {"poster": url, "poster_chat": None, "poster_message_id": None})
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return ConversationHandler.END

    context.user_data.pop("edit", None)
    await update.message.reply_text(f"Updated. The poster is now:\n{url}")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.pop("edit", None)
    await update.message.reply_text("Cancelled. Nothing was changed.")
    return ConversationHandler.END


def build_editlink_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("editlink", a_editlink)],
        states={
            E_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, e_lang)],
            E_MOVIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, e_movie)],
            E_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, e_link)],
            E_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, e_value)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )


def build_editmovie_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("editmovie", a_editmovie)],
        states={
            M_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, m_lang)],
            M_MOVIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, m_movie)],
            M_FIELD: [MessageHandler(filters.TEXT & ~filters.COMMAND, m_field)],
            M_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, m_title)],
            M_POSTER: [MessageHandler((filters.TEXT | filters.PHOTO) & ~filters.COMMAND, m_poster)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
