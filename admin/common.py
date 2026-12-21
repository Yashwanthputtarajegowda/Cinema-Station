"""Shared pieces for the admin bot: the guard, the draft and the rulebook."""

import html as _html
import re

from telegram.ext import ConversationHandler

import catalogue
from config import ADMIN_ID

LANGUAGES = catalogue.LANGUAGES
LINK_RE = re.compile(r"^\s*(.+?)\s*\|\s*(https?://\S+)\s*$")

RULEBOOK = """<b>CINEMA STATION ADMIN - INSTRUCTIONS</b>

Text only, no buttons. One message per step. This works from a phone or from
an assistant.

<b>WHAT A MOVIE IS</b>
  One movie lives inside one language folder. The same film can exist in
  several folders, each with its own titles, poster and links.

<b>THE THREE TITLES</b>
  title        the English title
  title_local  the same title in its own script
  title_tag    the print or version, for example HD Rip or Kannada Dubbed
  a user can search in any of the three

<b>ADD A MOVIE - /addmovie, or just /start</b>
  Step 1 of 4  language   one word:
                          KANNADA, ENGLISH, TELUGU, TAMIL, HINDI, MALAYALAM,
                          MARATHI, BENGALI, GUJARATI, PUNJABI, ODIA, ASSAMESE,
                          URDU, BHOJPURI
  Step 2 of 4  title      three lines in ONE message, all required:
                            first line  = the English title
                            second line = the same title in its own script
                            third line  = the print or version
  Step 3 of 4  poster     the picture itself, or an image link starting with http
  Step 4 of 4  links      LABEL | LINK, one quality per line
                          the label is free text, there is no fixed list
                          send one line, or several lines in one message
                          reply SKIP when there are no more
  at least one link is required. SKIP, DONE and NO all mean "no more links".
  the bot then answers: All set. <title> is saved in <LANGUAGE>. with the id

<b>SEE ONE MOVIE - /moviedetails</b>
  Step 1 of 2  language   one word
  Step 2 of 2  movie      the movie id, or any of its titles
  the bot prints the three titles, the id, where the poster comes from, and
  every quality link numbered
  one line: /moviedetails <LANGUAGE> <movie id or title>

<b>LIST MOVIES - /listmovies</b>
  Step 1 of 2  language   one word
  the bot answers: <LANGUAGE> - N movies, then each name with its link count
  one line: /listmovies <LANGUAGE>

<b>ADD ONE QUALITY LINK - /addlink</b>
  Step 1 of 3  language   one word
  Step 2 of 3  movie      the movie id, or any of its titles
  Step 3 of 3  link       LABEL | LINK
  the bot answers: Added. <title> (<LANGUAGE>) now has N links.
  one line: /addlink <LANGUAGE> <movie id> LABEL | LINK

<b>REPLACE ONE QUALITY LINK - /editlink</b>
  Step 1 of 4  language   one word
  Step 2 of 4  movie      the movie id, or any of its titles
  Step 3 of 4  number     which link to replace; the bot lists them numbered
  Step 4 of 4  new value  LABEL | LINK, replaces the label and the link
  the bot answers: Updated. Link N of <title> (LANGUAGE) is now: LABEL -> LINK
  one line: /editlink <LANGUAGE> <movie id> <number> LABEL | LINK

<b>CHANGE A TITLE OR THE POSTER - /editmovie</b>
  Step 1 of 4  language   one word
  Step 2 of 4  movie      the movie id, or any of its titles
  Step 3 of 4  what       title or poster - only these two
  Step 4 of 4  new value
               for title: three lines in ONE message, as above
               for poster: the picture itself, or an image link
  the bot answers: Updated. <LANGUAGE>/<movie id> is now: with the new values
  quality links are not changed here - use /addlink or /editlink

<b>DELETE ONE LANGUAGE - /deletemovie</b>
  Step 1 of 3  language   one word
  Step 2 of 3  movie      the movie id, or any of its titles
  Step 3 of 3  confirm    send yes
  the bot shows what will go first: the three titles, the link count, the poster
  it removes the document, every link, and the archived poster message in the
  channel. The channel itself is not touched.
  one line: /deletemovie <LANGUAGE> <movie id> yes

<b>STATUS - /status</b>
  the storage backend and how many movies each language folder holds"""


def rulebook_text():
    return RULEBOOK.replace("{LANGUAGES}", ", ".join(l.upper() for l in LANGUAGES))


def esc(value):
    """Escape anything that came from the catalogue before sending it as HTML."""
    return _html.escape(str(value if value is not None else ""), quote=False)


def b(value):
    return f"<b>{esc(value)}</b>"


def code(value):
    return f"<code>{esc(value)}</code>"


def is_admin(update):
    user = update.effective_user
    return bool(user and ADMIN_ID and user.id == ADMIN_ID)


def admin_only(func):
    """Run the handler only for ADMIN_ID. Anyone else gets one clear answer."""

    async def wrapper(update, context):
        if not is_admin(update):
            user_id = getattr(update.effective_user, "id", "?")
            print(f"Blocked admin command from user {user_id} (ADMIN_ID is {ADMIN_ID})")
            try:
                await update.effective_message.reply_text(
                    f"Sorry, this bot is private.\n\nYour Telegram id is {user_id}.")
            except Exception:
                pass
            return ConversationHandler.END
        return await func(update, context)

    return wrapper


def find_movie(lang, text):
    """A movie by id, or by any of its three titles."""
    movie = catalogue.get_movie(lang, text)
    if movie:
        return movie
    needle = (text or "").strip().lower()
    if not needle:
        return None
    for candidate in catalogue.movies(lang):
        keys = [candidate.get("title", "").lower(),
                candidate.get("title_local", "").lower(),
                candidate.get("title_tag", "").lower()] + [
            k.lower() for k in candidate.get("keywords", [])]
        if any(needle == key for key in keys):
            return candidate
    return None


def draft(context):
    return context.user_data.setdefault("draft", {"qualities": []})
