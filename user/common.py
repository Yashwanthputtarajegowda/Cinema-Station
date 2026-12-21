"""Pieces shared by the user-facing handlers."""

import html as _html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import catalogue

LANGUAGES = catalogue.LANGUAGES


def esc(value):
    return _html.escape(str(value if value is not None else ""), quote=False)


def language_keyboard(movie_id=""):
    if not movie_id:
        rows = [[InlineKeyboardButton(name.upper(), callback_data=f"lang_{name}")
                 for name in LANGUAGES[i:i + 2]] for i in range(0, len(LANGUAGES), 2)]
        rows.append([InlineKeyboardButton("All Movies", callback_data="show_all")])
        return rows

    present = catalogue.languages_for(movie_id)
    cells = []
    for lang in LANGUAGES:
        mark = "\u2714\ufe0f" if lang in present else "\u274c"
        cells.append(InlineKeyboardButton(f"{lang.upper()} {mark}",
                                          callback_data=f"movielang_{movie_id}_{lang}"))
    rows = [cells[i:i + 2] for i in range(0, len(cells), 2)]
    rows.append([InlineKeyboardButton("All Movies", callback_data="show_all")])
    return rows


def movie_keyboard(lang, movie, movie_id):
    rows = []
    quality_buttons = [InlineKeyboardButton(f"{q.get('icon', '')} {q['label']}".strip(), url=q["url"])
                       for q in movie.get("qualities", [])]
    rows.extend([quality_buttons[i:i + 1] for i in range(0, len(quality_buttons), 1)])
    return rows


async def deliver_movie(bot, chat_id, lang, movie):
    """Send the movie as one message: title, tag, then the quality buttons."""
    title = esc(movie.get("title", ""))
    local = esc(movie.get("title_local") or "")
    tag = esc(movie.get("title_tag") or "")

    caption = f"<b>{title}</b>" + (f" ({local})" if local else "")
    if tag:
        caption += f"\n{tag}"
    caption += "\n\nSelect quality:"

    await bot.send_message(chat_id=chat_id, text=caption, parse_mode="HTML",
                           reply_markup=InlineKeyboardMarkup(
                               movie_keyboard(lang, movie, movie.get("id"))))
