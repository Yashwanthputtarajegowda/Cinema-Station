"""Replace one quality link, or change a title, poster or trailer.

/editlink walks through four steps:
  language  ->  movie  ->  which link number  ->  the new label and link
"""

from telegram.ext import CommandHandler, ConversationHandler, MessageHandler, filters

import catalogue

from .common import LANGUAGES, LINK_RE, admin_only, draft

E_LANG, E_MOVIE, E_LINK, E_VALUE = range(4)

LANGUAGE_PROMPT = ("Step 1 of 4 - send the language.\n"
                   "One of: " + ", ".join(l.upper() for l in LANGUAGES) + "\n\n/cancel to stop")


def _edit(context):
    return context.user_data.setdefault("edit", {})


def _links_text(movie):
    lines = []
    for number, quality in enumerate(movie.get("qualities", []), 1):
        lines.append(f"{number}. {quality['label']}  ->  {quality['url']}")
    return "\n".join(lines)


@admin_only
async def a_editlink(update, context):
    """Start the four steps, or do it in one line when the arguments are given."""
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
    await update.message.reply_text(LANGUAGE_PROMPT)
    return E_LANG


async def e_lang(update, context):
    value = (update.message.text or "").strip().lower()
    if value not in LANGUAGES:
        await update.message.reply_text(
            "That is not a language. Send one of: " + ", ".join(l.upper() for l in LANGUAGES))
        return E_LANG

    _edit(context)["language"] = value
    await update.message.reply_text(
        f"Language: {value.upper()}\n\n"
        "Step 2 of 4 - send the movie id, or the movie title.")
    return E_MOVIE


async def e_movie(update, context):
    text = (update.message.text or "").strip()
    lang = _edit(context)["language"]

    movie = catalogue.get_movie(lang, text)
    if not movie:
        needle = text.lower()
        for candidate in catalogue.movies(lang):
            keys = [candidate.get("title", "").lower(),
                    candidate.get("title_local", "").lower()] + [
                k.lower() for k in candidate.get("keywords", [])]
            if any(needle and needle == key for key in keys):
                movie = candidate
                break

    if not movie:
        await update.message.reply_text(
            f"Nothing called '{text}' in {lang.upper()}.\n"
            "Send the movie id or the title. See /listmovies " + lang.upper())
        return E_MOVIE

    _edit(context)["movie"] = movie
    count = len(movie.get("qualities", []))
    await update.message.reply_text(
        f"{movie['title']} in {lang.upper()} has {count} link(s):\n\n"
        + _links_text(movie)
        + "\n\nStep 3 of 4 - send the number of the link you want to replace.")
    return E_LINK


async def e_link(update, context):
    text = (update.message.text or "").strip()
    data = _edit(context)
    movie = data["movie"]
    count = len(movie.get("qualities", []))

    if not text.isdigit() or not (1 <= int(text) <= count):
        await update.message.reply_text(
            f"Send a number from 1 to {count}.")
        return E_LINK

    number = int(text)
    data["number"] = number
    current = movie["qualities"][number - 1]
    await update.message.reply_text(
        f"Link {number} is currently:\n{current['label']}  ->  {current['url']}\n\n"
        "Step 4 of 4 - send the new label and link for it:\n\n"
        "LABEL | LINK")
    return E_VALUE


async def e_value(update, context):
    text = (update.message.text or "").strip()
    match = LINK_RE.match(text)
    if not match:
        await update.message.reply_text(
            "Could not read that. Send the label, a pipe, then the link:\n\n"
            "LABEL | https://example.com/xxxx")
        return E_VALUE

    data = _edit(context)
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
    await update.message.reply_text(
        f"{field} of {lang.upper()}/{movie_id} is now:\n{movie.get(field) or '(empty)'}")
