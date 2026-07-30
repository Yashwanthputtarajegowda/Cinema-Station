from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = '8603453505:AAHvokAwmYwgnPlAhc2WXUF9D41y_ZWrgH8'

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ಹಲೋ! ಮೂವಿ ಹೆಸರು ಟೈಪ್ ಮಾಡಿ.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.lower()
    
    if 'movie' in text or 'kannada' in text:
        keyboard = [
            [
                InlineKeyboardButton("360p Quality", url="https://t.me/your_360p_link"),
                InlineKeyboardButton("480p Quality", url="https://t.me/your_480p_link"),
                InlineKeyboardButton("720p Quality", url="https://t.me/your_720p_link")
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("Movie Quality Select ಮಾಡಿ:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("ಸಾರಿ, ಈ ಮೂವಿ ಇನ್ನು ಅಪ್‌ಲೋಡ್ ಆಗಿಲ್ಲ.")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Bot starting...")
    app.run_polling()

if __name__ == '__main__':
    main()
