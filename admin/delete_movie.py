"""Delete a movie from one language folder only."""

import catalogue

from .common import LANGUAGES, admin_only


@admin_only
async def a_delete(update, context):
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /deletemovie <LANGUAGE> <movie id>\n"
            "It deletes from that one language folder only.\n"
            "Add the word yes at the end to confirm.")
        return

    lang, movie_id = context.args[0].lower(), context.args[1]
    confirmed = len(context.args) > 2 and context.args[2].lower() == "yes"
    movie = catalogue.get_movie(lang, movie_id) if lang in LANGUAGES else None
    if not movie:
        await update.message.reply_text(f"{movie_id} is not in the {lang.upper()} folder.")
        return

    if not confirmed:
        await update.message.reply_text(
            f"About to delete {movie['title']} from {lang.upper()} only.\n"
            f"Other languages are not touched.\n\n"
            f"To confirm: /deletemovie {lang.upper()} {movie_id} yes")
        return

    try:
        catalogue.delete_movie(lang, movie_id)
    except catalogue.CatalogueError as exc:
        await update.message.reply_text(f"Not deleted: {exc}")
        return
    await update.message.reply_text(f"Deleted {movie_id} from {lang.upper()}.")
