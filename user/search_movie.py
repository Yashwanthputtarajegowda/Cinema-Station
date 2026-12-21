"""Search Movie Name: the user types a title and gets that movie."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import catalogue

from .common import LANGUAGES, deliver_movie


async def handle_message(update, context):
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
