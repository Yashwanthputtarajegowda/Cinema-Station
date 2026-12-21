"""Shared pieces for the admin bot: the guard, the draft and the rulebook."""

import re

from telegram.ext import ConversationHandler

import catalogue
from config import ADMIN_ID

LANGUAGES = catalogue.LANGUAGES
LINK_RE = re.compile(r"^\s*(.+?)\s*\|\s*(https?://\S+)\s*$")

RULEBOOK = """CINEMA STATION ADMIN - INSTRUCTIONS

Text only, no buttons. One message per step. This works from a phone or from
an assistant.

WHAT A MOVIE IS
  One movie lives inside one language folder. The same film can exist in
  several folders, each with its own title, poster and links.

ADD A MOVIE - send /addmovie, or just /start
  Step 1  language    one word:
                      KANNADA, ENGLISH, TELUGU, TAMIL, HINDI, MALAYALAM,
                      MARATHI, BENGALI, GUJARATI, PUNJABI, ODIA, ASSAMESE,
                      URDU, BHOJPURI
  Step 2  title       three lines in ONE message, all required:
                        first line  = the English title
                        second line = the same title in its own script
                        third line  = the print or version, for example
                                      HD Rip, Kannada Dubbed, Theatre Print
                      a user can search in any of the three
  Step 3  poster      the picture itself, or an image link starting with http
  Step 4  qualities   LABEL | LINK, one quality per line
                      the label is free text - write whatever the quality is
                      called, there is no fixed list of qualities
                      send one line, or several lines in one message
                      reply SKIP when there are no more

  A quality line is the label first, a pipe, then the link:
        <label> | https://example.com/xxxx

  At least one quality is required. SKIP saves the movie and prints its id.
  SKIP, DONE and NO all mean "no more qualities".

WHAT THE BOT REPLIES
  after step 1     Language: KANNADA, then the step 2 prompt
  after step 2     Title, Local title, and the id it will use
  after step 3     Poster saved, then the step 4 prompt
  after qualities  Quality N saved: LABEL, then "Is that all, or are there more?"
  after SKIP       All set. <title> is saved in <LANGUAGE>. with the id

REPLACE ONE QUALITY LINK - /editlink
  Step 1 of 4  language    one word, as above
  Step 2 of 4  movie       the movie id, or the title
  Step 3 of 4  number      which link to replace; the bot lists them numbered
  Step 4 of 4  new value   LABEL | LINK, replaces the label and the link
  the bot answers: Updated. Link N of <title> (LANGUAGE) is now: LABEL -> LINK

  the same thing in one line, for an assistant:
  /editlink <LANGUAGE> <movie id> <number> LABEL | LINK

CHANGE A TITLE OR THE POSTER - /editmovie
  Step 1 of 4  language    one word, as above
  Step 2 of 4  movie       the movie id, or the title
  Step 3 of 4  what        title or poster - only these two
  Step 4 of 4  new value
               for title: three lines in ONE message
                 first line  = the English title
                 second line = the same title in its own script
                 third line  = the print or version
               for poster: the picture itself, or an image link
  the bot answers: Updated. <LANGUAGE>/<movie id> is now: with the new values

  quality links are not changed here - use /editlink for those

DELETE ONE LANGUAGE - /deletemovie
  Step 1 of 3  language    one word, as above
  Step 2 of 3  movie       the movie id, or the title
  Step 3 of 3  confirm     send yes
  the bot shows what will go before you confirm: the three titles, the
  number of links, and the poster
  it deletes the document, every quality link, the titles, and the archived
  poster message in the channel. The channel itself is not touched.

CHECK
  /listmovies                asks for the language, then lists it
  /listmovies <LANGUAGE>     lists it straight away
  the list shows how many movies that folder has, each name, and its qualities
  /status                    storage backend and how many movies per folder"""


def rulebook_text():
    return RULEBOOK.replace("{LANGUAGES}", ", ".join(l.upper() for l in LANGUAGES))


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
