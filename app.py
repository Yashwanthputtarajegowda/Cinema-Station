import os
import threading
import re
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# 🔑 API Token and Settings (Fetched securely from Render Environment Variables)
TOKEN = os.getenv("TOKEN")

# 👤 Admin ID
ADMIN_ID = int(os.getenv("ADMIN_ID", 8272078292))

# 📢 3 Log Channels
NEW_USER_CHANNEL = int(os.getenv("NEW_USER_CHANNEL", -1004338597379))   
USER_MSG_CHANNEL = int(os.getenv("USER_MSG_CHANNEL", -1004358952087))   
BUTTON_ACT_CHANNEL = int(os.getenv("BUTTON_ACT_CHANNEL", -1004310630779)) 

# WEB APP URL
WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# 🌐 Flask Server Setup for 24/7 Uptime (Render Sleep Prevention)
app = Flask(__name__)

@app.route('/')
def home():
    return "Cinema Station Bot is Alive and Running 24/7!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)

# 🚀 Start Flask in a separate background thread
flask_thread = threading.Thread(target=run_flask)
flask_thread.daemon = True
flask_thread.start()

# --- Telegram Bot Handlers & Logic ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_text = (
        f"ಸ್ವಾಗತ {user.first_name}!\n\n"
        "ನೀವು ಕನ್ನಡ, ತಮಿಳು, ತೆಲುಗು ಮತ್ತು ಇಂಗ್ಲಿಷ್ ಸಿನಿಮಾಗಳನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಲು ಕೆಳಗಿನ ಬಟನ್ ಬಳಸಿ."
    )
    
    keyboard = [[
        InlineKeyboardButton(
            "🎬 Cinema Station Mini App", 
            web_app=WebAppInfo(url=WEB_APP_URL)
        )
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

def main():
    if not TOKEN:
        print("Error: TOKEN environment variable is missing!")
        return

    application = Application.builder().token(TOKEN).build()

    # Handlers
    application.add_handler(CommandHandler("start", start))

    # Start the Bot
    print("Bot is starting...")
    application.run_polling()

if __name__ == '__main__':
    main()
