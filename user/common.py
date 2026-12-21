"""Pieces shared by the user-facing handlers."""

import html as _html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import catalogue
from config import POSTER_CHANNEL_ID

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
    rows.extend([quality_buttons[i:i + 2] for i in range(0, len(quality_buttons), 2)])
    rows.append([InlineKeyboardButton("Choice Movie Language",
                                      callback_data=f"change_movie_lang_{movie_id}")])
    return rows


async def deliver_movie(bot, chat_id, lang, movie):
    """Poster from the archive channel if we have one, else the link, else text."""
    tag = movie.get("title_tag") or ""
    caption = f"<b>{esc(movie['title'])}</b>"
    if tag:
        caption += f" - {esc(tag)}"
    caption += f"\n<b>Language:</b> {lang.upper()}\n\nSelect quality:"
    keyboard = InlineKeyboardMarkup(movie_keyboard(lang, movie, movie.get("id")))

    if movie.get("poster_message_id"):
        try:
            await bot.copy_message(
                chat_id=chat_id,
                from_chat_id=movie.get("poster_chat") or POSTER_CHANNEL_ID,
                message_id=movie["poster_message_id"],
                caption=caption, parse_mode="HTML", reply_markup=keyboard)
            return
        except Exception as exc:
            print("copy_message failed, falling back:", exc)

    if (movie.get("poster") or "").startswith("http"):
        try:
            await bot.send_photo(chat_id=chat_id, photo=movie["poster"], caption=caption,
                                 parse_mode="Markdown", reply_markup=keyboard)
            return
        except Exception as exc:
            print("send_photo failed, falling back to text:", exc)

    await bot.send_message(chat_id=chat_id, text=caption, parse_mode="HTML",
                           reply_markup=keyboard)
