import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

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
    await update.message.reply_text("ಹಲೋ! ಮೂವಿ ಹೆಸರು ಟೈಪ್ ಮಾಡಿ.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    
    # ----------------------------------------------------
    # KARAVALI MOVIE
    # ----------------------------------------------------
    if 'karavali' in text:
        photo_url = "https://t.me/gowdruvlogs/14"
        
        # 360p, 480p, 720p Quality Links
        keyboard = [
            [
                InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"),
                InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")
            ],
            [
                InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        try:
            await update.message.reply_photo(
                photo=photo_url,
                caption="🎬 *Karavali Movie*\n\nದಯವಿಟ್ಟು ನಿಮ್ಮಿಷ್ಟದ Quality Select ಮಾಡಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ:",
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
        except Exception:
            await update.message.reply_text(
                "🎬 *Karavali Movie*\n\nದಯವಿಟ್ಟು ನಿಮ್ಮಿಷ್ಟದ Quality Select ಮಾಡಿ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ:",
                parse_mode="Markdown",
                reply_markup=reply_markup
            )
        
    else:
        await update.message.reply_text("ಸಾರಿ, ಈ ಮೂವಿ ಇನ್ನು ಸಿಕ್ಕಿಲ್ಲ.")

def main():
    threading.Thread(target=run_web_server, daemon=True).start()
    
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Bot starting...")
    app.run_polling()

if __name__ == '__main__':
    main()
