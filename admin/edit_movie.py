"""Replace one quality link, or change a title, poster or trailer."""

import catalogue

from .common import admin_only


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
        catalogue.update_link(lang, movie_id, number, url)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not changed: {exc}")
        return
    await update.message.reply_text(f"Link {number} of {lang.upper()}/{movie_id} is now:\n{url}")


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
