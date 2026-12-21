"""List what is in the catalogue, one language or all of them."""

import catalogue

from .common import LANGUAGES, admin_only


@admin_only
async def a_list(update, context):
    lang = (context.args[0].lower() if context.args else "")
    if lang and lang not in LANGUAGES:
        await update.message.reply_text(
            "Unknown language. One of: " + ", ".join(l.upper() for l in LANGUAGES))
        return

    lines = []
    for name in ([lang] if lang else LANGUAGES):
        try:
            items = catalogue.movies(name, force=True)
        except catalogue.CatalogueError as exc:
            lines.append(f"{name.upper()}: {exc}")
            continue
        if not items:
            lines.append(f"{name.upper()}: (empty)")
            continue
        lines.append(f"{name.upper()}:")
        for movie in items:
            lines.append(f"  {movie['id']} - {movie['title']} "
                         f"({len(movie.get('qualities', []))} links)")
    await update.message.reply_text("\n".join(lines) or "Nothing yet.")
