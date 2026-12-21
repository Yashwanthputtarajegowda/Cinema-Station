"""Wires every admin command into one Application."""

from telegram.ext import Application, CommandHandler

from config import ADMIN_TOKEN

from . import add_movie, delete_movie, edit_movie, list_movies, status
from .common import admin_only, rulebook_text


@admin_only
async def a_start(update, context):
    await update.message.reply_text(rulebook_text())


def build_admin_app():
    app = Application.builder().token(ADMIN_TOKEN).build()
    app.add_handler(add_movie.build_handler())
    app.add_handler(CommandHandler("start", a_start))
    app.add_handler(CommandHandler("listmovies", list_movies.a_list))
    app.add_handler(CommandHandler("editlink", edit_movie.a_editlink))
    app.add_handler(CommandHandler("editmovie", edit_movie.a_editmovie))
    app.add_handler(CommandHandler("deletemovie", delete_movie.a_delete))
    app.add_handler(CommandHandler("status", status.a_status))
    return app
