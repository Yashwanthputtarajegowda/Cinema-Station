"""Shared pieces for the admin bot: the guard, the draft and the rulebook."""

from telegram.ext import ConversationHandler

import catalogue
from config import ADMIN_ID

LANGUAGES = catalogue.LANGUAGES

RULEBOOK = """CINEMA STATION ADMIN - INSTRUCTIONS

Text only, no buttons. Send one message per step.

ADD A MOVIE - /addmovie
  Step 1 of 4   language    one of: {LANGUAGES}
  Step 2 of 4   title       first line: English title
                            second line: the same title in its own script
  Step 3 of 4   poster      send the picture itself, or an image link
  Step 4 of 4   qualities   one at a time:  LABEL | LINK
                            after each one send another, or reply SKIP
  SKIP saves the movie.

REPLACE ONE QUALITY LINK
  /editlink <LANGUAGE> <movie id> <number> <new link>
  The number is the position of that quality on the movie.

CHANGE A TITLE OR THE POSTER
  /editmovie <LANGUAGE> <movie id> <field> <value>
  fields: title, title_local, poster, trailer

DELETE
  /deletemovie <LANGUAGE> <movie id>
  then the same line with  yes  at the end.

CHECK
  /listmovies               everything
  /listmovies <LANGUAGE>    one language
  /status                   counts"""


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


def draft(context):
    return context.user_data.setdefault("draft", {"qualities": []})
