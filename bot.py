import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

TOKEN = '8603453505:AAHvokAwmYwgnPlAhc2WXUF9D41y_ZWrgH8'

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
    await update.message.reply_text("ಹಲೋ! ಮೂವಿ ಹೆಸರು ಟೈಪ್ ಮಾಡಿ (ಉದಾಹರಣೆಗೆ: karavali, jananayagan, con city).")

# ----------------------------------------------------
# 1. KARAVALI MOVIE FUNCTION
# ----------------------------------------------------
async def send_karavali(send_func):
    photo_url = "https://t.me/gowdruvlogs/14"
    
    keyboard = [
        [
            InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"),
            InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")
        ],
        [
            InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")
        ],
        [
            InlineKeyboardButton("🔥 JanaNayagan Movie ನೋಡಿ ➡️", callback_data="show_jananayagan")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "🎬 *Karavali Movie*\n\nದಯವಿಟ್ಟು ನಿಮ್ಮಿಷ್ಟದ Quality Select ಮಾಡಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ:"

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
        [
            InlineKeyboardButton("Telugu 720p HD", url="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA")
        ],
        [
            InlineKeyboardButton("Tamil 720p HD", url="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng")
        ],
        [
            InlineKeyboardButton("🔥 Con City Movie ನೋಡಿ ➡️", callback_data="show_con_city")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "🎬 *JanaNayagan Movie*\n\nನಿಮಗೆ ಬೇಕಾದ ಭಾಷೆಯ (Language) Quality ಬಟನ್ ಸೆಲೆಕ್ಟ್ ಮಾಡಿ:"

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
        [
            InlineKeyboardButton("🔥 Karavali Movie ನೋಡಿ ➡️", callback_data="show_karavali")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "🎬 *Con City Movie*\n\nದಯವಿಟ್ಟು ನಿಮ್ಮಿಷ್ಟದ Size Select ಮಾಡಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ:"

    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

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
        await update.message.reply_text("ಸಾರಿ, ಈ ಮೂವಿ ಇನ್ನು ಸಿಕ್ಕಿಲ್ಲ.")

# ----------------------------------------------------
# BUTTON CLICK (SUGGESTION) HANDLER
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
