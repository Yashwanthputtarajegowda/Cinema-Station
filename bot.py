import os
import threading
import re
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# 🔑 API Token
TOKEN = '8921935217:AAESIj6KCCcIzmvdJWSeqNYTyEbeH3S44k4'

# 👤 Admin ID
ADMIN_ID = 8272078292

# 📢 3 Log Channels
NEW_USER_CHANNEL = -1004338597379   # Channel 1: New Users
USER_MSG_CHANNEL = -1004358952087   # Channel 2: User Messages (For Reply)
BUTTON_ACT_CHANNEL = -1004310630779 # Channel 3: Button Activity

# WEB APP URL
WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# --- FLASK WEB SERVER ---
web_app = Flask(__name__)

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>Cinema Station App</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        body { font-family: Arial, sans-serif; background-color: #141414; color: white; margin: 0; padding: 15px; }
        .header { text-align: center; padding: 10px 0; }
        .header h1 { color: #E50914; margin: 0; font-size: 24px; text-transform: uppercase; }
        .header p { color: #aaa; font-size: 13px; margin-top: 5px; }
        .movie-card { background: #1f1f1f; border-radius: 12px; overflow: hidden; margin-bottom: 20px; border: 1px solid #333; }
        .details { padding: 15px; text-align: left; }
        .title { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px; }
        .meta { font-size: 12px; color: #aaa; margin-bottom: 12px; display: flex; justify-content: space-between; }
        .rating { color: #f3ce13; font-weight: bold; }
        .btn-container { display: flex; gap: 10px; }
        .btn { flex: 1; background-color: #E50914; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; display: block; }
        .btn-trailer { background-color: #333; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Cinema Station</h1>
        <p>Select your movie and watch / download instantly!</p>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🌊 Karavali (2026)</div>
            <div class="meta">
                <span>Kannada</span>
                <span class="rating">⭐ 8.5/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🔥 JanaNayagan (2026)</div>
            <div class="meta">
                <span>Telugu / Tamil</span>
                <span class="rating">⭐ 8.0/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🌃 Con City (2026)</div>
            <div class="meta">
                <span>Kannada Dubbed</span>
                <span class="rating">⭐ 7.8/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>
</body>
</html>"""

@web_app.route('/')
def home():
    return HTML_PAGE, 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host='0.0.0.0', port=port)

def get_language_keyboard(movie_name=""):
    if not movie_name:
        return [
            [InlineKeyboardButton("Kannada", callback_data="lang_kannada"), InlineKeyboardButton("Telugu", callback_data="lang_telugu")],
            [InlineKeyboardButton("Tamil", callback_data="lang_tamil"), InlineKeyboardButton("Hindi", callback_data="lang_hindi")],
            [InlineKeyboardButton("English", callback_data="lang_english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
        ]

    prefix = f"movielang_{movie_name}_"
    if movie_name == "karavali":
        kn, te, ta, hi, en = "Kannada ✔️", "Telugu ❌", "Tamil ❌", "Hindi ❌", "English ❌"
    elif movie_name == "jananayagan":
        kn, te, ta, hi, en = "Kannada ❌", "Telugu ✔️", "Tamil ✔️", "Hindi ❌", "English ❌"
    elif movie_name == "concity":
        kn, te, ta, hi, en = "Kannada ✔️", "Telugu ❌", "Tamil ❌", "Hindi ❌", "English ❌"
    else:
        kn, te, ta, hi, en = "Kannada", "Telugu", "Tamil", "Hindi", "English"

    return [
        [InlineKeyboardButton(kn, callback_data=f"{prefix}kannada"), InlineKeyboardButton(te, callback_data=f"{prefix}telugu")],
        [InlineKeyboardButton(ta, callback_data=f"{prefix}tamil"), InlineKeyboardButton(hi, callback_data=f"{prefix}hindi")],
        [InlineKeyboardButton(en, callback_data=f"{prefix}english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
    ]

async def handle_channel_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.channel_post or update.message
    if not msg or not msg.reply_to_message:
        return

    original_text = msg.reply_to_message.text or msg.reply_to_message.caption or ""
    user_match = re.search(r"User ID:\s*`?(\d+)`?", original_text) or re.search(r"\(`?(\d+)`?\)", original_text)
    msg_id_match = re.search(r"Message ID:\s*`?(\d+)`?", original_text)

    if user_match:
        target_user_id = int(user_match.group(1))
        reply_text = msg.text
        reply_to_msg_id = int(msg_id_match.group(1)) if msg_id_match else None

        try:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"📩 *Message from Admin:*\n\n{reply_text}",
                reply_to_message_id=reply_to_msg_id,
                parse_mode="Markdown"
            )
        except Exception:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"📩 *Message from Admin:*\n\n{reply_text}",
                parse_mode="Markdown"
            )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    first_name = user.first_name if user.first_name else "N/A"
    last_name = user.last_name if user.last_name else "N/A"
    username = f"@{user.username}" if user.username else "N/A"
    lang_code = user.language_code if user.language_code else "N/A"
    is_premium = "Yes ⭐" if user.is_premium else "No"
    profile_link = f"tg://user?id={user.id}"

    log_text = (
        f"🚨 *New User Joined Cinema Station Bot!*\n\n"
        f"👤 *First Name:* {first_name}\n"
        f"👤 *Last Name:* {last_name}\n"
        f"🆔 *User ID:* `{user.id}`\n"
        f"🌐 *Username:* {username}\n"
        f"🔗 *Profile Link:* [Click to Message]({profile_link})\n"
        f"🌐 *App Language:* `{lang_code}`\n"
        f"⭐ *Telegram Premium:* {is_premium}"
    )
    try:
        await context.bot.send_message(chat_id=NEW_USER_CHANNEL, text=log_text, parse_mode="Markdown")
    except Exception as e:
        print(f"Failed to send log: {e}")

    keyboard = [
        [InlineKeyboardButton("📱 Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Welcome to Cinema Station Bot!\n\nPlease select an option below:", reply_markup=reply_markup)

async def send_karavali(send_func):
    photo_url = "https://t.me/gowdruvlogs/14"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy")],
        [InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"), InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")],
        [InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")],
        [InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan_select"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_karavali")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*Karavali Movie*\nIMDb Rating: 8.5/10\nLanguage: Kannada\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_jananayagan_telugu(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Telugu 720p HD Quality", url="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Telugu\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_jananayagan_tamil(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Tamil 720p HD Quality", url="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Tamil\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_con_city(send_func):
    photo_url = "https://t.me/gowdruvlogs/12"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU")],
        [InlineKeyboardButton("400 MB", url="https://1024terabox.com/s/19SF9rxwtWoZH0iWynGaxdQ"), InlineKeyboardButton("700 MB", url="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ")],
        [InlineKeyboardButton("1.1 GB", url="https://1024terabox.com/s/1SNDuRV3we-NtpdVNDK4IKQ"), InlineKeyboardButton("1.6 GB", url="https://1024terabox.com/s/13FM9Zqz8EA5vgrlpwk29YA")],
        [InlineKeyboardButton("2.3 GB", url="https://1024terabox.com/s/1HaWc9mnoSdbdz8rVtDlokQ"), InlineKeyboardButton("3.1 GB", url="https://1024terabox.com/s/1A9W0b-KDqiqCGmnsuqmMJA")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan_select")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_concity")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*Con City Movie*\nIMDb Rating: 7.8/10\nLanguage: Kannada Dubbed\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def show_language_movies(query, lang_code):
    if lang_code == "kannada":
        keyboard = [[InlineKeyboardButton("Karavali", callback_data="show_karavali")], [InlineKeyboardButton("Con City (Kannada Dubbed)", callback_data="show_con_city")]]
        text = "*Available Kannada Movies:*"
    elif lang_code == "telugu":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu")]]
        text = "*Available Telugu Movies:*"
    elif lang_code == "tamil":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")]]
        text = "*Available Tamil Movies:*"
    else:
        keyboard = []
        text = "❌ *No file / Movie not uploaded yet for this language.*"

    keyboard.append([InlineKeyboardButton("Choice Language", callback_data="open_language_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.reply_text(text=text, parse_mode="Markdown", reply_markup=reply_markup)

async def send_all_movies(send_func):
    keyboard = [
        [InlineKeyboardButton("Karavali (Kannada)", callback_data="show_karavali")],
        [InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")],
        [InlineKeyboardButton("Con City (Kannada)", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await send_func(text="*Available Movies List:*\nClick on any movie below to view links.", parse_mode="Markdown", reply_markup=reply_markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.lower().strip()
    user_msg_id = update.message.message_id

    try:
        await context.bot.send_message(
            chat_id=USER_MSG_CHANNEL,
            text=f"💬 *User Message / Search Activity!*\n👤 *User:* {user.full_name}\n🆔 *User ID:* `{user.id}`\n📌 *Message ID:* `{user_msg_id}`\n💬 *Typed:* `{update.message.text}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to log message: {e}")

    movie_key = ""
    spelling_correction = ""

    karavali_typos = ['karaval', 'karavale', 'karvali', 'karavli', 'karawali', 'karavally', 'karavalu']
    if text == 'karavali':
        movie_key = "karavali"
    elif any(k in text for k in karavali_typos):
        movie_key = "karavali"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    jananayagan_typos = ['jananagan', 'jananayam', 'jananayag', 'jana nayak']
    if text in ['jananayagan', 'jana nayagan']:
        movie_key = "jananayagan"
    elif any(k in text for k in jananayagan_typos):
        movie_key = "jananayagan"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    concity_typos = ['cool city', 'kon city', 'con citi', 'conciti']
    if text in ['con city', 'concity']:
        movie_key = "concity"
    elif any(k in text for k in concity_typos):
        movie_key = "concity"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    kgf1_keywords = ['kgf 1', 'kgf1', 'kdf 1', 'kdf1', 'kfg 1', 'kfg1']
    kgf2_keywords = ['kgf 2', 'kgf2', 'kkf 2', 'kkf2', 'kfg 2', 'kfg2', 'kdf 2', 'kdf2']

    if any(k in text for k in kgf1_keywords):
        await update.message.reply_text("🎬 *KGF Chapter 1* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return
    elif any(k in text for k in kgf2_keywords):
        await update.message.reply_text("🎬 *KGF Chapter 2* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return

    if movie_key:
        if spelling_correction:
            await update.message.reply_text(spelling_correction, parse_mode="Markdown")
        reply_markup = InlineKeyboardMarkup(get_language_keyboard(movie_key))
        await update.message.reply_text("Select Language:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("Sorry, this movie is not available yet. Please use /start to view available options.")

async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user
    await query.answer()

    data = query.data
    try:
        await context.bot.send_message(
            chat_id=BUTTON_ACT_CHANNEL,
            text=f"📊 *User Button Click Activity!*\n👤 *User:* {user.full_name} (`{user.id}`)\n🔘 *Clicked Action:* `{data}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to log button click: {e}")

    if data == "open_language_menu":
        reply_markup = InlineKeyboardMarkup(get_language_keyboard())
        await query.message.reply_text("Select Language:", reply_markup=reply_markup)
    elif data == "prompt_search_movie":
        await query.message.reply_text("Type movie name in chat to search.")
    elif data.startswith("change_movie_lang_"):
        movie_key = data.replace("change_movie_lang_", "")
        reply_markup = InlineKeyboardMarkup(get_language_keyboard(movie_key))
        await query.message.reply_text("Select Language:", reply_markup=reply_markup)
    elif data.startswith("movielang_"):
        parts = data.split("_")
        movie_key, selected_lang = parts[1], parts[2]
        if movie_key == "karavali":
            if selected_lang == "kannada":
                await send_karavali(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "jananayagan":
            if selected_lang in ["telugu", "tamil"]:
                if selected_lang == "telugu":
                    await send_jananayagan_telugu(query.message.reply_photo)
                else:
                    await send_jananayagan_tamil(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "concity":
            if selected_lang == "kannada":
                await send_con_city(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
    elif data.startswith("lang_"):
        lang = data.split("_")[1]
        await show_language_movies(query, lang)
    elif data == "show_karavali":
        await send_karavali(query.message.reply_photo)
    elif data == "show_jananayagan_select":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text("Select JanaNayagan Language Version:", reply_markup=reply_markup)
    elif data == "show_jananayagan_telugu":
        await send_jananayagan_telugu(query.message.reply_photo)
    elif data == "show_jananayagan_tamil":
        await send_jananayagan_tamil(query.message.reply_photo)
    elif data == "show_con_city":
        await send_con_city(query.message.reply_photo)
    elif data == "show_all_movies":
        await send_all_movies(query.message.reply_text)

def main():
    threading.Thread(target=run_flask, daemon=True).start()

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Chat(USER_MSG_CHANNEL) & filters.REPLY, handle_channel_reply))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_button_click))

    print("Bot is polling...")
    app.run_polling()

if __name__ == '__main__':
    main()
 import os
import threading
import re
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# 🔑 API Token
TOKEN = '8921935217:AAESIj6KCCcIzmvdJWSeqNYTyEbeH3S44k4'

# 👤 Admin ID
ADMIN_ID = 8272078292

# 📢 3 Log Channels
NEW_USER_CHANNEL = -1004338597379   # Channel 1: New Users
USER_MSG_CHANNEL = -1004358952087   # Channel 2: User Messages (For Reply)
BUTTON_ACT_CHANNEL = -1004310630779 # Channel 3: Button Activity

# WEB APP URL
WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# --- FLASK WEB SERVER ---
web_app = Flask(__name__)

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>Cinema Station App</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        body { font-family: Arial, sans-serif; background-color: #141414; color: white; margin: 0; padding: 15px; }
        .header { text-align: center; padding: 10px 0; }
        .header h1 { color: #E50914; margin: 0; font-size: 24px; text-transform: uppercase; }
        .header p { color: #aaa; font-size: 13px; margin-top: 5px; }
        .movie-card { background: #1f1f1f; border-radius: 12px; overflow: hidden; margin-bottom: 20px; border: 1px solid #333; }
        .details { padding: 15px; text-align: left; }
        .title { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px; }
        .meta { font-size: 12px; color: #aaa; margin-bottom: 12px; display: flex; justify-content: space-between; }
        .rating { color: #f3ce13; font-weight: bold; }
        .btn-container { display: flex; gap: 10px; }
        .btn { flex: 1; background-color: #E50914; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; display: block; }
        .btn-trailer { background-color: #333; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Cinema Station</h1>
        <p>Select your movie and watch / download instantly!</p>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🌊 Karavali (2026)</div>
            <div class="meta">
                <span>Kannada</span>
                <span class="rating">⭐ 8.5/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🔥 JanaNayagan (2026)</div>
            <div class="meta">
                <span>Telugu / Tamil</span>
                <span class="rating">⭐ 8.0/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>

    <div class="movie-card">
        <div class="details">
            <div class="title">🌃 Con City (2026)</div>
            <div class="meta">
                <span>Kannada Dubbed</span>
                <span class="rating">⭐ 7.8/10</span>
            </div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU" target="_blank">Trailer</a>
                <a class="btn" href="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ" target="_blank">Get Movie</a>
            </div>
        </div>
    </div>
</body>
</html>"""

@web_app.route('/')
def home():
    return HTML_PAGE, 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host='0.0.0.0', port=port)

def get_language_keyboard(movie_name=""):
    if not movie_name:
        return [
            [InlineKeyboardButton("Kannada", callback_data="lang_kannada"), InlineKeyboardButton("Telugu", callback_data="lang_telugu")],
            [InlineKeyboardButton("Tamil", callback_data="lang_tamil"), InlineKeyboardButton("Hindi", callback_data="lang_hindi")],
            [InlineKeyboardButton("English", callback_data="lang_english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
        ]

    prefix = f"movielang_{movie_name}_"
    if movie_name == "karavali":
        kn, te, ta, hi, en = "Kannada ✔️", "Telugu ❌", "Tamil ❌", "Hindi ❌", "English ❌"
    elif movie_name == "jananayagan":
        kn, te, ta, hi, en = "Kannada ❌", "Telugu ✔️", "Tamil ✔️", "Hindi ❌", "English ❌"
    elif movie_name == "concity":
        kn, te, ta, hi, en = "Kannada ✔️", "Telugu ❌", "Tamil ❌", "Hindi ❌", "English ❌"
    else:
        kn, te, ta, hi, en = "Kannada", "Telugu", "Tamil", "Hindi", "English"

    return [
        [InlineKeyboardButton(kn, callback_data=f"{prefix}kannada"), InlineKeyboardButton(te, callback_data=f"{prefix}telugu")],
        [InlineKeyboardButton(ta, callback_data=f"{prefix}tamil"), InlineKeyboardButton(hi, callback_data=f"{prefix}hindi")],
        [InlineKeyboardButton(en, callback_data=f"{prefix}english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
    ]

async def handle_channel_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.channel_post or update.message
    if not msg or not msg.reply_to_message:
        return

    original_text = msg.reply_to_message.text or msg.reply_to_message.caption or ""
    user_match = re.search(r"User ID:\s*`?(\d+)`?", original_text) or re.search(r"\(`?(\d+)`?\)", original_text)
    msg_id_match = re.search(r"Message ID:\s*`?(\d+)`?", original_text)

    if user_match:
        target_user_id = int(user_match.group(1))
        reply_text = msg.text
        reply_to_msg_id = int(msg_id_match.group(1)) if msg_id_match else None

        try:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"📩 *Message from Admin:*\n\n{reply_text}",
                reply_to_message_id=reply_to_msg_id,
                parse_mode="Markdown"
            )
        except Exception:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"📩 *Message from Admin:*\n\n{reply_text}",
                parse_mode="Markdown"
            )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    first_name = user.first_name if user.first_name else "N/A"
    last_name = user.last_name if user.last_name else "N/A"
    username = f"@{user.username}" if user.username else "N/A"
    lang_code = user.language_code if user.language_code else "N/A"
    is_premium = "Yes ⭐" if user.is_premium else "No"
    profile_link = f"tg://user?id={user.id}"

    log_text = (
        f"🚨 *New User Joined Cinema Station Bot!*\n\n"
        f"👤 *First Name:* {first_name}\n"
        f"👤 *Last Name:* {last_name}\n"
        f"🆔 *User ID:* `{user.id}`\n"
        f"🌐 *Username:* {username}\n"
        f"🔗 *Profile Link:* [Click to Message]({profile_link})\n"
        f"🌐 *App Language:* `{lang_code}`\n"
        f"⭐ *Telegram Premium:* {is_premium}"
    )
    try:
        await context.bot.send_message(chat_id=NEW_USER_CHANNEL, text=log_text, parse_mode="Markdown")
    except Exception as e:
        print(f"Failed to send log: {e}")

    keyboard = [
        [InlineKeyboardButton("📱 Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Welcome to Cinema Station Bot!\n\nPlease select an option below:", reply_markup=reply_markup)

async def send_karavali(send_func):
    photo_url = "https://t.me/gowdruvlogs/14"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy")],
        [InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"), InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")],
        [InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")],
        [InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan_select"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_karavali")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*Karavali Movie*\nIMDb Rating: 8.5/10\nLanguage: Kannada\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_jananayagan_telugu(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Telugu 720p HD Quality", url="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Telugu\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_jananayagan_tamil(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Tamil 720p HD Quality", url="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Tamil\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def send_con_city(send_func):
    photo_url = "https://t.me/gowdruvlogs/12"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU")],
        [InlineKeyboardButton("400 MB", url="https://1024terabox.com/s/19SF9rxwtWoZH0iWynGaxdQ"), InlineKeyboardButton("700 MB", url="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ")],
        [InlineKeyboardButton("1.1 GB", url="https://1024terabox.com/s/1SNDuRV3we-NtpdVNDK4IKQ"), InlineKeyboardButton("1.6 GB", url="https://1024terabox.com/s/13FM9Zqz8EA5vgrlpwk29YA")],
        [InlineKeyboardButton("2.3 GB", url="https://1024terabox.com/s/1HaWc9mnoSdbdz8rVtDlokQ"), InlineKeyboardButton("3.1 GB", url="https://1024terabox.com/s/1A9W0b-KDqiqCGmnsuqmMJA")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan_select")],
        [InlineKeyboardButton("Watch All Movies", callback_data="show_all_movies")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_concity")],
        [InlineKeyboardButton("Change to Another Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    caption = "*Con City Movie*\nIMDb Rating: 7.8/10\nLanguage: Kannada Dubbed\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=reply_markup)
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=reply_markup)

async def show_language_movies(query, lang_code):
    if lang_code == "kannada":
        keyboard = [[InlineKeyboardButton("Karavali", callback_data="show_karavali")], [InlineKeyboardButton("Con City (Kannada Dubbed)", callback_data="show_con_city")]]
        text = "*Available Kannada Movies:*"
    elif lang_code == "telugu":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu")]]
        text = "*Available Telugu Movies:*"
    elif lang_code == "tamil":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")]]
        text = "*Available Tamil Movies:*"
    else:
        keyboard = []
        text = "❌ *No file / Movie not uploaded yet for this language.*"

    keyboard.append([InlineKeyboardButton("Choice Language", callback_data="open_language_menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.message.reply_text(text=text, parse_mode="Markdown", reply_markup=reply_markup)

async def send_all_movies(send_func):
    keyboard = [
        [InlineKeyboardButton("Karavali (Kannada)", callback_data="show_karavali")],
        [InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")],
        [InlineKeyboardButton("Con City (Kannada)", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await send_func(text="*Available Movies List:*\nClick on any movie below to view links.", parse_mode="Markdown", reply_markup=reply_markup)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.lower().strip()
    user_msg_id = update.message.message_id

    try:
        await context.bot.send_message(
            chat_id=USER_MSG_CHANNEL,
            text=f"💬 *User Message / Search Activity!*\n👤 *User:* {user.full_name}\n🆔 *User ID:* `{user.id}`\n📌 *Message ID:* `{user_msg_id}`\n💬 *Typed:* `{update.message.text}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to log message: {e}")

    movie_key = ""
    spelling_correction = ""

    karavali_typos = ['karaval', 'karavale', 'karvali', 'karavli', 'karawali', 'karavally', 'karavalu']
    if text == 'karavali':
        movie_key = "karavali"
    elif any(k in text for k in karavali_typos):
        movie_key = "karavali"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    jananayagan_typos = ['jananagan', 'jananayam', 'jananayag', 'jana nayak']
    if text in ['jananayagan', 'jana nayagan']:
        movie_key = "jananayagan"
    elif any(k in text for k in jananayagan_typos):
        movie_key = "jananayagan"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    concity_typos = ['cool city', 'kon city', 'con citi', 'conciti']
    if text in ['con city', 'concity']:
        movie_key = "concity"
    elif any(k in text for k in concity_typos):
        movie_key = "concity"
        spelling_correction = (
            "⚠️ *Spelling Correction Notice:*\n"
            "You typed an incorrect spelling. However, we have recognized it and provided the correct movie file below. Please select your Language! 👇"
        )

    kgf1_keywords = ['kgf 1', 'kgf1', 'kdf 1', 'kdf1', 'kfg 1', 'kfg1']
    kgf2_keywords = ['kgf 2', 'kgf2', 'kkf 2', 'kkf2', 'kfg 2', 'kfg2', 'kdf 2', 'kdf2']

    if any(k in text for k in kgf1_keywords):
        await update.message.reply_text("🎬 *KGF Chapter 1* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return
    elif any(k in text for k in kgf2_keywords):
        await update.message.reply_text("🎬 *KGF Chapter 2* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return

    if movie_key:
        if spelling_correction:
            await update.message.reply_text(spelling_correction, parse_mode="Markdown")
        reply_markup = InlineKeyboardMarkup(get_language_keyboard(movie_key))
        await update.message.reply_text("Select Language:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("Sorry, this movie is not available yet. Please use /start to view available options.")

async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user
    await query.answer()

    data = query.data
    try:
        await context.bot.send_message(
            chat_id=BUTTON_ACT_CHANNEL,
            text=f"📊 *User Button Click Activity!*\n👤 *User:* {user.full_name} (`{user.id}`)\n🔘 *Clicked Action:* `{data}`",
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Failed to log button click: {e}")

    if data == "open_language_menu":
        reply_markup = InlineKeyboardMarkup(get_language_keyboard())
        await query.message.reply_text("Select Language:", reply_markup=reply_markup)
    elif data == "prompt_search_movie":
        await query.message.reply_text("Type movie name in chat to search.")
    elif data.startswith("change_movie_lang_"):
        movie_key = data.replace("change_movie_lang_", "")
        reply_markup = InlineKeyboardMarkup(get_language_keyboard(movie_key))
        await query.message.reply_text("Select Language:", reply_markup=reply_markup)
    elif data.startswith("movielang_"):
        parts = data.split("_")
        movie_key, selected_lang = parts[1], parts[2]
        if movie_key == "karavali":
            if selected_lang == "kannada":
                await send_karavali(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "jananayagan":
            if selected_lang in ["telugu", "tamil"]:
                if selected_lang == "telugu":
                    await send_jananayagan_telugu(query.message.reply_photo)
                else:
                    await send_jananayagan_tamil(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "concity":
            if selected_lang == "kannada":
                await send_con_city(query.message.reply_photo)
            else:
                await query.message.reply_text("❌ *No file / Movie not uploaded yet in this language.*", parse_mode="Markdown")
    elif data.startswith("lang_"):
        lang = data.split("_")[1]
        await show_language_movies(query, lang)
    elif data == "show_karavali":
        await send_karavali(query.message.reply_photo)
    elif data == "show_jananayagan_select":
        keyboard = [[InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.reply_text("Select JanaNayagan Language Version:", reply_markup=reply_markup)
    elif data == "show_jananayagan_telugu":
        await send_jananayagan_telugu(query.message.reply_photo)
    elif data == "show_jananayagan_tamil":
        await send_jananayagan_tamil(query.message.reply_photo)
    elif data == "show_con_city":
        await send_con_city(query.message.reply_photo)
    elif data == "show_all_movies":
        await send_all_movies(query.message.reply_text)

def main():
    threading.Thread(target=run_flask, daemon=True).start()

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Chat(USER_MSG_CHANNEL) & filters.REPLY, handle_channel_reply))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_button_click))

    print("Bot is polling...")
    app.run_polling()

if __name__ == '__main__':
    main()
