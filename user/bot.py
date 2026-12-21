"""Wires the user-facing bot together."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram import LinkPreviewOptions
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          Defaults, MessageHandler, filters)

from config import TOKEN, WEB_APP_URL

from .choose_language import handle_callback
from .search_movie import handle_message


async def start(update, context):
    keyboard = [
        [InlineKeyboardButton("Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")],
    ]
    await update.message.reply_text(
        "<b>Welcome to Cinema Station Bot!</b>\n\nPlease select an option below:",
        reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML")


def build_public_app():
    app = (Application.builder()
           .token(TOKEN)
           .defaults(Defaults(link_preview_options=LinkPreviewOptions(is_disabled=True)))
           .build())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_callback))
    return app
