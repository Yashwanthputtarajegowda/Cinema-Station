import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

TOKEN = '8603453505:AAHvokAwmYwgnPlAhc2WXUF9D41y_ZWrgH8'

# 🌐 ಸೋಶಿಯಲ್ ಮೀಡಿಯಾ ಲಿಂಕ್‌ಗಳು
YOUTUBE_LINK = "https://youtube.com/@gowdruvlogs2?si=VbKrOTlffI3Z-swa"
INSTAGRAM_LINK = "https://www.instagram.com/gowdruvlogs?igsh=anlnY2d2N3V4YWQw"
FACEBOOK_LINK = "https://www.facebook.com/share/1DFYPXuxbv/"
THREADS_LINK = "https://www.threads.com/@gowdruvlogs"
TELEGRAM_LINK = "https://t.me/gowdruvlogs"

# Dummy Web Server to keep Render Web Service happy
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running live!")

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(('0.0.0.0', port), SimpleHTTPRequestHandler)
    server.serve_forever()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Welcome to Movie Bot! 🎬\nType any movie name to search")

# ----------------------------------------------------
# SOCIAL MEDIA BUTTONS WITH EMOJIS (AT THE END)
# ----------------------------------------------------
def get_social_buttons():
    return [
        [
            InlineKeyboardButton("🔴 YouTube", url=YOUTUBE_LINK),
            InlineKeyboardButton("📸 Instagram", url=INSTAGRAM_LINK)
        ],
        [
            InlineKeyboardButton("🔵 Facebook", url=FACEBOOK_LINK),
            InlineKeyboardButton("🧵 Threads", url=THREADS_LINK)
        ],
        [
            InlineKeyboardButton("📢 Telegram Channel", url=TELEGRAM_LINK)
        ]
    ]

# ----------------------------------------------------
# 1. KARAVALI MOVIE FUNCTION
# ----------------------------------------------------
async def send_karavali(send_func):
    photo_url = "https://t.me/gowdruvlogs/14"
    
    keyboard = [
        # 1. Trailer
        [InlineKeyboardButton("🎬 Watch Trailer", url="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy")],
        
        # 2. Quality Links (Text Only)
        [
            InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"),
            InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")
        ],
        [
            InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")
        ],
        
        # 3. Suggestions
        [
            InlineKeyboardButton("🔥 JanaNayagan ➡️", callback_data="show_jananayagan"),
            InlineKeyboardButton("🔥 Con City ➡️", callback_data="show_con_city")
        ],
        [
            InlineKeyboardButton("🎬 Watch All Movies ➡️", callback_data="show_all_movies")
        ],
        
        # 4. Social Media Buttons
        *get_social_buttons()
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = (
        "🎬 *Karavali Movie*\n"
        "⭐ *IMDb Rating:* 8.5/10\n"
        "🎭 *Genre:* Action / Drama\n\n"
        "Please select your preferred quality to download:"
    )

    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

# ----------------------------------------------------
# 2. JANANAYAGAN MOVIE FUNCTION
# ----------------------------------------------------
async def send_jananayagan(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    
    keyboard = [
        # 1. Trailer
        [InlineKeyboardButton("🎬 Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        
        # 2. Quality Links (Text Only)
        [
            InlineKeyboardButton("Telugu 720p HD", url="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA"),
            InlineKeyboardButton("Tamil 720p HD", url="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng")
        ],
        
        # 3. Suggestions
        [
            InlineKeyboardButton("🔥 Karavali ➡️", callback_data="show_karavali"),
            InlineKeyboardButton("🔥 Con City ➡️", callback_data="show_con_city")
        ],
        [
            InlineKeyboardButton("🎬 Watch All Movies ➡️", callback_data="show_all_movies")
        ],
        
        # 4. Social Media Buttons
        *get_social_buttons()
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = (
        "🎬 *JanaNayagan Movie*\n"
        "⭐ *IMDb Rating:* 8.0/10\n"
        "🎭 *Genre:* Action / Thriller\n\n"
        "Please select your preferred language quality:"
    )

    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

# ----------------------------------------------------
# 3. CON CITY MOVIE FUNCTION
# ----------------------------------------------------
async def send_con_city(send_func):
    photo_url = "https://t.me/gowdruvlogs/12"
    
    keyboard = [
        # 1. Trailer
        [InlineKeyboardButton("🎬 Watch Trailer", url="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU")],
        
        # 2. Quality Links (Text Only)
        [
            InlineKeyboardButton("400 MB", url="https://1024terabox.com/s/19SF9rxwtWoZH0iWynGaxdQ"),
            InlineKeyboardButton("700 MB", url="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ")
        ],
        [
            InlineKeyboardButton("1.1 GB", url="https://1024terabox.com/s/1SNDuRV3we-NtpdVNDK4IKQ"),
            InlineKeyboardButton("1.6 GB", url="https://1024terabox.com/s/13FM9Zqz8EA5vgrlpwk29YA")
        ],
        [
            InlineKeyboardButton("2.3 GB", url="https://1024terabox.com/s/1HaWc9mnoSdbdz8rVtDlokQ"),
            InlineKeyboardButton("3.1 GB", url="https://1024terabox.com/s/1A9W0b-KDqiqCGmnsuqmMJA")
        ],
        
        # 3. Suggestions
        [
            InlineKeyboardButton("🔥 Karavali ➡️", callback_data="show_karavali"),
            InlineKeyboardButton("🔥 JanaNayagan ➡️", callback_data="show_jananayagan")
        ],
        [
            InlineKeyboardButton("🎬 Watch All Movies ➡️", callback_data="show_all_movies")
        ],
        
        # 4. Social Media Buttons
        *get_social_buttons()
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = (
        "🎬 *Con City Movie*\n"
        "⭐ *IMDb Rating:* 7.8/10\n"
        "🎭 *Genre:* Crime / Thriller\n\n"
        "Please select your preferred file size to download:"
    )

    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

# ----------------------------------------------------
# ALL MOVIES LIST FUNCTION
# ----------------------------------------------------
async def send_all_movies(send_func):
    keyboard = [
        [
            InlineKeyboardButton("Karavali", callback_data="show_karavali"),
            InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan")
        ],
        [
            InlineKeyboardButton("Con City", callback_data="show_con_city")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await send_func(text="📌 *Available Movies List:*\nClick on any movie below to view links.", parse_mode="Markdown", reply_markup=reply_markup)

# ----------------------------------------------------
# TEXT MESSAGES HANDLER
# ----------------------------------------------------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    
    if 'karavali' in text:
        await send_karavali(update.message.reply_photo)
    elif 'jananayagan' in text or 'jana nayagan' in text:
        await send_jananayagan(update.message.reply_photo)
    elif 'con city' in text or 'concity' in text or 'cool city' in text:
        await send_con_city(update.message.reply_photo)
    else:
        await update.message.reply_text("Sorry, this movie is not available yet. Please check the spelling or try another movie.")

# ----------------------------------------------------
# BUTTON CLICK HANDLER
# ----------------------------------------------------
async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "show_karavali":
        await send_karavali(query.message.reply_photo)
    elif query.data == "show_jananayagan":
        await send_jananayagan(query.message.reply_photo)
    elif query.data == "show_con_city":
        await send_con_city(query.message.reply_photo)
    elif query.data == "show_all_movies":
        await send_all_movies(query.message.reply_text)

def main():
    threading.Thread(target=run_web_server, daemon=True).start()
    
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_button_click))
    
    print("Bot starting...")
    app.run_polling()

if __name__ == '__main__':
    main()
