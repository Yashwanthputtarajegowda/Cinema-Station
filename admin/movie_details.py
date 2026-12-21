"""Show everything stored about one movie.

/moviedetails   language -> movie -> the full record
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue

from .common import LANGUAGES, admin_only, code, esc, find_movie

G_LANG, G_MOVIE = range(2)


def _details(lang, movie):
    lines = [f"<b>{esc(movie.get('title', ''))} in {lang.upper()}</b>", ""]
    lines.append(f"<b>title:</b> {esc(movie.get('title', ''))}")
    lines.append(f"<b>local title:</b> {esc(movie.get('title_local') or '(none)')}")
    lines.append(f"<b>tag:</b> {esc(movie.get('title_tag') or '(none)')}")
    lines.append(f"<b>id:</b> {code(movie.get('id', ''))}")
    if movie.get("poster_message_id"):
        lines.append(f"<b>poster:</b> the archived photo (message {movie['poster_message_id']})")
    else:
        lines.append(f"<b>poster:</b> {esc(movie.get('poster') or '(none)')}")
    count = len(movie.get("qualities", []))
    lines.append(f"<b>links:</b> {count}")
    if count:
        lines.append("")
        for number, quality in enumerate(movie["qualities"], 1):
            lines.append(f"{number}. {esc(quality['label'])}  ->  {code(quality['url'])}")
    return "\n".join(lines)


@admin_only
async def a_details(update, context):
    if len(context.args) >= 2:
        lang, text = context.args[0].lower(), " ".join(context.args[1:])
        if lang not in LANGUAGES:
            await update.message.reply_text(
                "Unknown language. One of: " + ", ".join(l.upper() for l in LANGUAGES))
            return ConversationHandler.END
        movie = find_movie(lang, text)
        if not movie:
            await update.message.reply_text(f"Nothing called '{text}' in {lang.upper()}.")
            return ConversationHandler.END
        await update.message.reply_text(_details(lang, movie), parse_mode="HTML")
        return ConversationHandler.END

    context.user_data["details"] = {}
    await update.message.reply_text(
        "Step 1 of 2 - send the language.\n"
        "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")
    return G_LANG


async def g_lang(update, context):
    lang = (update.message.text or "").strip().lower()
    if lang not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return G_LANG
    context.user_data["details"]["language"] = lang
    await update.message.reply_text(
        f"Language: {lang.upper()}\n\nStep 2 of 2 - send the movie id, or the movie title.")
    return G_MOVIE


async def g_movie(update, context):
    text = (update.message.text or "").strip()
    lang = context.user_data["details"]["language"]
    movie = find_movie(lang, text)
    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return G_MOVIE
    context.user_data.pop("details", None)
    await update.message.reply_text(_details(lang, movie), parse_mode="HTML")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    context.user_data.pop("details", None)
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


def build_details_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("moviedetails", a_details)],
        states={
            G_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, g_lang)],
            G_MOVIE: [MessageHandler(filters.TEXT & ~filters.COMMAND, g_movie)],
        },
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
