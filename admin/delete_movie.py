"""Delete a movie completely: the document, its links and its archived poster.

/deletemovie  language -> movie -> confirm with yes
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue
from config import POSTER_CHANNEL_ID

from .common import LANGUAGES, admin_only, find_movie

D_LANG, D_MOVIE, D_CONFIRM = range(3)


def _what_will_go(movie):
    count = len(movie.get("qualities", []))
    poster = ("the archived photo" if movie.get("poster_message_id")
              else (movie.get("poster") or "no poster"))
    return (f"title: {movie.get('title', '')}\n"
            f"local title: {movie.get('title_local') or '(none)'}\n"
            f"tag: {movie.get('title_tag') or '(none)'}\n"
            f"links: {count}\n"
            f"poster: {poster}")


async def _remove(bot, lang, movie):
    """Delete the document, then the archived poster message if there is one."""
    catalogue.delete_movie(lang, movie["id"])
    note = ""
    if movie.get("poster_message_id"):
        chat_id = movie.get("poster_chat") or POSTER_CHANNEL_ID
        try:
            await bot.delete_message(chat_id=chat_id, message_id=movie["poster_message_id"])
            note = "\nThe archived poster was removed from the channel too."
        except Exception as exc:
            note = f"\nThe document is gone, but the poster could not be removed: {exc}"
    return note


@admin_only
async def a_delete(update, context):
    if len(context.args) >= 3 and context.args[2].lower() == "yes":
        lang, movie_id = context.args[0].lower(), context.args[1]
        movie = catalogue.get_movie(lang, movie_id) if lang in LANGUAGES else None
        if not movie:
            await update.message.reply_text(f"{movie_id} is not in the {lang.upper()} folder.")
            return ConversationHandler.END
        note = await _remove(context.bot, lang, movie)
        await update.message.reply_text(f"Deleted {movie_id} from {lang.upper()}.{note}")
        return ConversationHandler.END

    context.user_data["delete"] = {}
    await update.message.reply_text(
        "Step 1 of 3 - send the language.\n"
        "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")
    return D_LANG


async def d_lang(update, context):
    value = (update.message.text or "").strip().lower()
    if value not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return D_LANG

    context.user_data["delete"]["language"] = value
    await update.message.reply_text(
        f"Language: {value.upper()}\n\n"
        "Step 2 of 3 - send the movie id, or the movie title.")
    return D_MOVIE


async def d_movie(update, context):
    text = (update.message.text or "").strip()
    lang = context.user_data["delete"]["language"]
    movie = find_movie(lang, text)
    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return D_MOVIE

    context.user_data["delete"]["movie"] = movie
    await update.message.reply_text(
        f"About to delete this from {lang.upper()} only:\n\n"
        + _what_will_go(movie)
        + "\n\nStep 3 of 3 - send yes to delete, or anything else to cancel.")
    return D_CONFIRM


async def d_confirm(update, context):
    answer = (update.message.text or "").strip().lower()
    data = context.user_data["delete"]
    movie = data["movie"]
    lang = data["language"]

    if answer not in ("yes", "y", "ok", "confirm"):
        context.user_data.pop("delete", None)
        await update.message.reply_text("Cancelled. Nothing was deleted.")
        return ConversationHandler.END

    try:
        note = await _remove(context.bot, lang, movie)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not deleted: {exc}")
        return ConversationHandler.END

    context.user_data.pop("delete", None)
    await update.message.reply_text(
        f"Deleted {movie['title']} from {lang.upper()}.\n"
        f"Its {len(movie.get('qualities', []))} links and its titles are gone.{note}")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.pop("delete", None)
    await update.message.reply_text("Cancelled. Nothing was deleted.")
    return ConversationHandler.END


def build_delete_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("deletemovie", a_delete)],
        states={
            D_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, d_lang)],
            D_MOVIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, d_movie)],
            D_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, d_confirm)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
