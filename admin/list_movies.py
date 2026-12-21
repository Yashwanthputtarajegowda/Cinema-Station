"""List the movies in one language: how many, their names, and the qualities.

/listmovies            asks for the language
/listmovies KANNADA    lists it straight away
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue

from .common import LANGUAGES, admin_only, esc

L_LANG = 0


def _listing(lang):
    items = catalogue.movies(lang, force=True)
    if not items:
        return f"{lang.upper()} - no movies yet."

    lines = [f"<b>{lang.upper()} - {len(items)} movie{'s' if len(items) != 1 else ''}</b>", ""]
    for number, movie in enumerate(items, 1):
        count = len(movie.get("qualities", []))
        lines.append(f"{number}. <b>{esc(movie.get('title', 'Untitled'))}</b>  -  {count} link"
                     f"{'s' if count != 1 else ''}")
    return "\n".join(lines)


@admin_only
async def a_list(update, context):
    if context.args:
        lang = context.args[0].lower()
        if lang not in LANGUAGES:
            await update.message.reply_text(
                "Unknown language. One of: " + ", ".join(l.upper() for l in LANGUAGES))
            return ConversationHandler.END
        try:
            await update.message.reply_text(_listing(lang), parse_mode="HTML")
        except catalogue.CatalogueError as exc:
            await update.message.reply_text(f"Catalogue unavailable: {exc}")
        return ConversationHandler.END

    await update.message.reply_text(
        "Step 1 of 2 - send the language.\n"
        "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")
    return L_LANG


async def l_lang(update, context):
    lang = (update.message.text or "").strip().lower()
    if lang not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return L_LANG

    try:
        await update.message.reply_text(_listing(lang), parse_mode="HTML")
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Catalogue unavailable: {exc}")
    return ConversationHandler.END


@admin_only
async def a_cancel(update, context):
    await update.message.reply_text("Cancelled.")
    return ConversationHandler.END


def build_list_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("listmovies", a_list)],
        states={L_LANG: [MessageHandler(filters.TEXT & ~filters.COMMAND, l_lang)]},
        fallbacks=[CommandHandler("cancel", a_cancel)],
        allow_reentry=True,
    )
