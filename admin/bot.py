"""Wires every admin command into one Application."""

from telegram import LinkPreviewOptions
from telegram.ext import Application, CommandHandler, Defaults

from config import ADMIN_TOKEN

from . import (add_link, add_movie, delete_movie, edit_movie, list_movies,
               movie_details, status)


def build_admin_app():
    app = (Application.builder()
           .token(ADMIN_TOKEN)
           .defaults(Defaults(link_preview_options=LinkPreviewOptions(is_disabled=True)))
           .build())
    app.add_handler(add_movie.build_handler())
    app.add_handler(list_movies.build_list_handler())
    app.add_handler(movie_details.build_details_handler())
    app.add_handler(add_link.build_addlink_handler())
    app.add_handler(edit_movie.build_editlink_handler())
    app.add_handler(edit_movie.build_editmovie_handler())
    app.add_handler(delete_movie.build_delete_handler())
    app.add_handler(CommandHandler("status", status.a_status))
    return app
