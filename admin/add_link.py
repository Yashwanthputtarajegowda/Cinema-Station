"""Add one more quality link to a movie that already exists.

/addlink   language -> movie -> LABEL | LINK
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue

from .common import LANGUAGES, LINK_RE, admin_only, find_movie

N_LANG, N_MOVIE, N_VALUE = range(3)


@admin_only
async def a_addlink(update, context):
    if len(context.args) >= 4:
        lang, movie_id = context.args[0].lower(), context.args[1]
        match = LINK_RE.match(" ".join(context.args[2:]))
        if not match:
            await update.message.reply_text(
                "Usage: /addlink <LANGUAGE> <movie id> LABEL | LINK")
            return ConversationHandler.END
        try:
            movie = catalogue.add_link(lang, movie_id, match.group(1), match.group(2))
        except catalogue.CatalogueError as exc:
            await update.message.reply_text(f"Not added: {exc}")
            return ConversationHandler.END
        await update.message.reply_text(
            f"Added. {movie['title']} ({lang.upper()}) now has "
            f"{len(movie['qualities'])} links.")
        return ConversationHandler.END

    context.user_data["addlink"] = {}
    await update.message.reply_text(
        "Step 1 of 3 - send the language.\n"
        "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")
    return N_LANG


async def n_lang(update, context):
    lang = (update.message.text or "").strip().lower()
    if lang not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return N_LANG
    context.user_data["addlink"]["language"] = lang
    await update.message.reply_text(
        f"Language: {lang.upper()}\n\nStep 2 of 3 - send the movie id, or the movie title.")
    return N_MOVIE


async def n_movie(update, context):
    text = (update.message.text or "").strip()
    lang = context.user_data["addlink"]["language"]
    movie = find_movie(lang, text)
    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return N_MOVIE

    context.user_data["addlink"]["movie"] = movie
    count = len(movie.get("qualities", []))
    await update.message.reply_text(
        f"{movie['title']} in {lang.upper()} has {count} link(s) now.\n\n"
        "Step 3 of 3 - send the new link as:\n\nLABEL | LINK")
    return N_VALUE


async def n_value(update, context):
    match = LINK_RE.match((update.message.text or "").strip())
    if not match:
        await update.message.reply_text(
            "Could not read that. Send the label, a pipe, then the link:\n\n"
            "LABEL | https://example.com/xxxx", disable_web_page_preview=True)
        return N_VALUE

    data = context.user_data["addlink"]
    try:
        movie = catalogue.add_link(data["language"], data["movie"]["id"],
                                   match.group(1), match.group(2))
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not added: {exc}")
        return ConversationHandler.END

    context.user_data.pop("addlink", None)
    await update.message.reply_text(
        f"Added. {movie['title']} ({data['language'].upper()}) now has "
        f"{len(movie['qualities'])} links.")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.pop("addlink", None)
    await update.message.reply_text("Cancelled. Nothing was added.")
    return ConversationHandler.END


def build_addlink_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("addlink", a_addlink)],
        states={
            N_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, n_lang)],
            N_MOVIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, n_movie)],
            N_VALUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, n_value)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
