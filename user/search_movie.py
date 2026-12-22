"""Search Movie Name: the user types a title and gets that movie."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import catalogue

from .common import LANGUAGES, deliver_movie, esc, quality_reply


async def handle_message(update, context):
    text = update.message.text or ""

    if text.strip().isdigit() and context is not None:
        last = context.user_data.get("last")
        if last:
            lang, movie_id = last
            movie = catalogue.get_movie(lang, movie_id)
            if movie:
                count = len(movie.get("qualities", []))
                reply = quality_reply(movie, int(text.strip()))
                if reply:
                    await update.message.reply_text(reply, disable_web_page_preview=True)
                else:
                    await update.message.reply_text(
                        f"Send a number from 1 to {count}.")
                return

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
            await update.message.reply_text("<b>No movies have been added yet.</b>", parse_mode="HTML")
        else:
            await update.message.reply_text(
                "<b>Sorry, this movie is not available yet.</b>\n\n"
                "Please use /start to view the options.", parse_mode="HTML")
        return

    if len(hits) == 1:
        lang, movie = hits[0]
        if context is not None:
            context.user_data["last"] = (lang, movie["id"])
        await deliver_movie(context.bot, update.effective_chat.id, lang, movie)
        return

    buttons = [InlineKeyboardButton(lang.upper(), callback_data=f"show_{lang}_{movie['id']}")
               for lang, movie in hits]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]

    languages = {lang for lang, _ in hits}
    if len(languages) == len(hits):
        headline = f"<b>{esc(hits[0][1]['title'])}</b> is available in {len(hits)} languages."
    else:
        headline = "More than one movie matches."
    await update.message.reply_text(
        f"{headline} Which one?",
        reply_markup=InlineKeyboardMarkup(rows), parse_mode="HTML")
