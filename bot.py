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
    
    # 1. Karavali Movie
    if 'karavali' in text:
        keyboard = [
            [
                InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"),
                InlineKeyboardButton("420p Quality", url="https://1024terabox.com/s/1ljQn04JuvIYbb1PK9jbPTw")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("Karavali Movie Quality Select ಮಾಡಿ:", reply_markup=reply_markup)
        
    # 2. Kantara Movie
    elif 'kantara' in text:
        keyboard = [
            [
                InlineKeyboardButton("480p Quality", url="https://t.me/your_480p_link"),
                InlineKeyboardButton("1080p Quality", url="https://t.me/your_1080p_link")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("Kantara Movie Quality Select ಮಾಡಿ:", reply_markup=reply_markup)
        
    else:
        await update.message.reply_text("ಸಾರಿ, ಈ ಮೂವಿ ಇನ್ನು ಸಿಕ್ಕಿಲ್ಲ.")

def main():
    # Start Web Server in background thread for Render Port Check
    threading.Thread(target=run_web_server, daemon=True).start()
    
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Bot starting...")
    app.run_polling()

if __name__ == '__main__':
    main()
