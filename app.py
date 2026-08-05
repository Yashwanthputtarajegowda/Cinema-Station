import os
import threading
import re
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

# 🔑 API Token & Settings (Fetched securely from Render Environment Variables)
TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", 8272078292))

# 📢 3 Log Channels
NEW_USER_CHANNEL = int(os.getenv("NEW_USER_CHANNEL", -1004338597379))   
USER_MSG_CHANNEL = int(os.getenv("USER_MSG_CHANNEL", -1004358952087))   
BUTTON_ACT_CHANNEL = int(os.getenv("BUTTON_ACT_CHANNEL", -1004310630779)) 

# WEB APP URL
WEB_APP_URL = "https://my-telegram-bot-czk6.onrender.com"

# --- FLASK WEB SERVER (For Mini App) ---
web_app = Flask(__name__)

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>Cinema Station App</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        body { font-family: Arial, sans-serif; background-color: #141414; color: white; margin: 0; padding: 15px; padding-bottom: 50px; }
        .header { text-align: center; padding: 10px 0; }
        .header h1 { color: #007BFF; margin: 0; font-size: 24px; text-transform: uppercase; }
        .header p { color: #aaa; font-size: 13px; margin-top: 5px; }
        .search-box { width: 100%; padding: 12px; border-radius: 8px; border: none; background: #333; color: white; margin-bottom: 15px; box-sizing: border-box; font-size: 14px;}
        .search-box:focus { outline: 1px solid #007BFF; }
        .tabs { display: flex; gap: 10px; overflow-x: auto; margin-bottom: 20px; padding-bottom: 5px; }
        .tab-btn { background: #222; color: white; border: 1px solid #444; padding: 8px 15px; border-radius: 20px; cursor: pointer; white-space: nowrap; font-size: 13px;}
        .tab-btn.active { background: #007BFF; border-color: #007BFF; font-weight: bold; }
        .movie-card { background: #1f1f1f; border-radius: 12px; overflow: hidden; margin-bottom: 20px; border: 1px solid #333; display: flex; flex-direction: column; }
        .poster { width: 100%; height: 200px; object-fit: cover; }
        .details { padding: 15px; text-align: left; }
        .title { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px; }
        .meta { font-size: 12px; color: #aaa; margin-bottom: 8px; display: flex; justify-content: space-between; }
        .synopsis { font-size: 12px; color: #888; margin-bottom: 12px; line-height: 1.4; }
        .rating { color: #f3ce13; font-weight: bold; }
        .btn-container { display: flex; gap: 10px; }
        .btn { flex: 1; background-color: #007BFF; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; cursor: pointer; }
        .btn-trailer { background-color: #333; }
        .modal { display: none; position: fixed; z-index: 10; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.8); align-items: center; justify-content: center; backdrop-filter: blur(5px); }
        .modal-content { background-color: #1f1f1f; padding: 20px; border-radius: 12px; width: 85%; max-width: 400px; border: 1px solid #333; }
        .modal-header { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: white; text-align: center; }
        .quality-btn { display: block; width: 100%; background: #333; color: white; padding: 12px; margin-bottom: 10px; border-radius: 6px; text-align: center; text-decoration: none; font-weight: bold; font-size: 14px; }
        .quality-btn:hover { background: #007BFF; }
        .close-btn { background: transparent; color: #aaa; border: 1px solid #aaa; padding: 10px; width: 100%; border-radius: 6px; margin-top: 5px; cursor: pointer; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Cinema Station</h1>
        <p>Select your movie and watch / download instantly!</p>
    </div>
    <input type="text" id="searchInput" class="search-box" placeholder="🔍 Search for movies..." onkeyup="filterMovies()">
    <div class="tabs">
        <button class="tab-btn active" onclick="filterCategory('All', this)">All Movies</button>
        <button class="tab-btn" onclick="filterCategory('Kannada', this)">Kannada</button>
        <button class="tab-btn" onclick="filterCategory('Telugu', this)">Telugu / Tamil</button>
    </div>
    
    <div class="movie-card" data-category="Kannada" data-title="Gatta Kusthi 2">
        <img src="https://fakeimg.pl/600x300/1f1f1f/E50914/?text=GATTA+KUSTHI+2&font=bebas" class="poster" alt="Gatta Kusthi 2">
        <div class="details">
            <div class="title">🤼 ಗಟ್ಟಾ ಕುಸ್ತಿ 2 (Gatta Kusthi 2)</div>
            <div class="meta">
                <span>Kannada • Action / Sports</span>
                <span class="rating">⭐ New</span>
            </div>
            <div class="synopsis">A thrilling sports action drama full of entertainment.</div>
            <div class="btn-container">
                <button class="btn" onclick="openModal('gattakusthi2')" style="width: 100%;">Get Movie</button>
            </div>
        </div>
    </div>
    
    <div class="movie-card" data-category="Kannada" data-title="Karavali">
        <img src="https://i.postimg.cc/8cw83tgv/MV5BMz-Y3ZTIw-Yjgt-Mm-Q0Ni00Zj-A1LWFm-Nz-Mt-YTY0OGIy-Mzg5NGJh-Xk-Ey-Xk-Fqc-Gc-V1.jpg" class="poster" alt="Karavali">
        <div class="details">
            <div class="title">🌊 Karavali (2026)</div>
            <div class="meta">
                <span>Kannada • Action/Drama • 2h 15m</span>
                <span class="rating">⭐ 8.5/10</span>
            </div>
            <div class="synopsis">An intense coastal drama unfolding in the heart of Karnataka.</div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy" target="_blank">Trailer</a>
                <button class="btn" onclick="openModal('karavali')">Get Movie</button>
            </div>
        </div>
    </div>
    
    <div class="movie-card" data-category="Telugu" data-title="JanaNayagan">
        <img src="https://fakeimg.pl/600x300/1f1f1f/E50914/?text=JANANAYAGAN&font=bebas" class="poster" alt="JanaNayagan">
        <div class="details">
            <div class="title">🔥 JanaNayagan (2026)</div>
            <div class="meta">
                <span>Telugu/Tamil • Thriller • 2h 20m</span>
                <span class="rating">⭐ 8.0/10</span>
            </div>
            <div class="synopsis">A gripping political thriller that changes the course of a state.</div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o" target="_blank">Trailer</a>
                <button class="btn" onclick="openModal('jananayagan')">Get Movie</button>
            </div>
        </div>
    </div>
    
    <div class="movie-card" data-category="Kannada" data-title="Con City">
        <img src="https://fakeimg.pl/600x300/1f1f1f/E50914/?text=CON+CITY&font=bebas" class="poster" alt="Con City">
        <div class="details">
            <div class="title">🌃 Con City (2026)</div>
            <div class="meta">
                <span>Kannada Dubbed • Crime/Action • 2h 10m</span>
                <span class="rating">⭐ 7.8/10</span>
            </div>
            <div class="synopsis">Welcome to the city where deception is the only rule of survival.</div>
            <div class="btn-container">
                <a class="btn btn-trailer" href="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU" target="_blank">Trailer</a>
                <button class="btn" onclick="openModal('concity')">Get Movie</button>
            </div>
        </div>
    </div>
    
    <div id="qualityModal" class="modal">
        <div class="modal-content">
            <div class="modal-header" id="modalTitle">Select Download Quality</div>
            <div id="modalLinks"></div>
            <button class="close-btn" onclick="closeModal()">Close</button>
        </div>
    </div>
    
    <script>
        const movieLinks = {
            gattakusthi2: `
                <a class="quality-btn" href="https://1024terabox.com/s/18Uua7Oz20JR-_Bw2TwdOTw" target="_blank">📺 450 MB Quality</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1vPB6S0JN8nxs6nboBQnRTA" target="_blank">📺 750 MB Quality</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1MRnKbyobz6VjFU1sfYAVyA" target="_blank">🔥 1 GB HD Quality</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1nZFpA_O-AQV0JImb68cVdg" target="_blank">💎 2 GB Ultra Quality</a>
            `,
            karavali: `
                <a class="quality-btn" href="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA" target="_blank">📺 360p Quality</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw" target="_blank">📺 480p Quality</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ" target="_blank">🔥 720p HD Quality</a>
            `,
            jananayagan: `
                <a class="quality-btn" href="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA" target="_blank">🔥 Telugu 720p HD</a>
                <a class="quality-btn" href="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng" target="_blank">🔥 Tamil 720p HD</a>
            `,
            concity: `
                <a class="quality-btn" href="https://1024terabox.com/s/19SF9rxwtWoZH0iWynGaxdQ" target="_blank">📺 400 MB</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ" target="_blank">📺 700 MB</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1SNDuRV3we-NtpdVNDK4IKQ" target="_blank">🔥 1.1 GB</a>
                <a class="quality-btn" href="https://1024terabox.com/s/13FM9Zqz8EA5vgrlpwk29YA" target="_blank">🔥 1.6 GB</a>
                <a class="quality-btn" href="https://1024terabox.com/s/1HaWc9mnoSdbdz8rVtDlokQ" target="_blank">💎 2.3 GB (Ultra)</a>
            `
        };
        function filterMovies() {
            let input = document.getElementById('searchInput').value.toLowerCase();
            let cards = document.getElementsByClassName('movie-card');
            for (let i = 0; i < cards.length; i++) {
                let title = cards[i].getAttribute('data-title').toLowerCase();
                cards[i].style.display = title.includes(input) ? "flex" : "none";
            }
        }
        function filterCategory(category, btn) {
            let tabs = document.getElementsByClassName('tab-btn');
            for (let i = 0; i < tabs.length; i++) { tabs[i].classList.remove('active'); }
            btn.classList.add('active');
            let cards = document.getElementsByClassName('movie-card');
            for (let i = 0; i < cards.length; i++) {
                let cardCat = cards[i].getAttribute('data-category');
                if (category === 'All' || cardCat === category) {
                    cards[i].style.display = "flex";
                } else {
                    cards[i].style.display = "none";
                }
            }
            document.getElementById('searchInput').value = '';
         }
        function openModal(movieId) {
            document.getElementById('modalLinks').innerHTML = movieLinks[movieId];
            document.getElementById('qualityModal').style.display = 'flex';
        }
        function closeModal() {
            document.getElementById('qualityModal').style.display = 'none';
        }
    </script>
</body>
</html>
"""

@web_app.route('/')
def home():
    return HTML_PAGE, 200

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)

# --- KEYBOARD SETUP ---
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
    elif movie_name == "gattakusthi2":
        kn, te, ta, hi, en = "Kannada ✔️", "Telugu ❌", "Tamil ❌", "Hindi ❌", "English ❌"
    else:
        kn, te, ta, hi, en = "Kannada", "Telugu", "Tamil", "Hindi", "English"
    return [
        [InlineKeyboardButton(kn, callback_data=f"{prefix}kannada"), InlineKeyboardButton(te, callback_data=f"{prefix}telugu")],
        [InlineKeyboardButton(ta, callback_data=f"{prefix}tamil"), InlineKeyboardButton(hi, callback_data=f"{prefix}hindi")],
        [InlineKeyboardButton(en, callback_data=f"{prefix}english"), InlineKeyboardButton("All Movies", callback_data="show_all_movies")]
    ]

# --- CHANNEL REPLY HANDLER ---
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
            await context.bot.send_message(chat_id=target_user_id, text=f"📩 *Message from Admin:*\n\n{reply_text}", reply_to_message_id=reply_to_msg_id, parse_mode="Markdown")
        except Exception:
            await context.bot.send_message(chat_id=target_user_id, text=f"📩 *Message from Admin:*\n\n{reply_text}", parse_mode="Markdown")

# --- START COMMAND ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    first_name = user.first_name if user.first_name else "N/A"
    last_name = user.last_name if user.last_name else "N/A"
    username = f"@{user.username}" if user.username else "N/A"
    lang_code = user.language_code if user.language_code else "N/A"
    is_premium = "Yes ⭐" if user.is_premium else "No ❌"
    log_text = (
        f"🚨 *New User Joined Cinema Station Bot!*\n\n"
        f"👤 *First Name:* {first_name}\n"
        f"👥 *Last Name:* {last_name}\n"
        f"🆔 *User ID:* `{user.id}`\n"
        f"🌐 *Username:* {username}\n"
        f"🌍 *Language:* {lang_code}\n"
        f"💎 *Premium User:* {is_premium}\n"
        f"🔗 *Profile:* [Click to Message](tg://user?id={user.id})"
    )
    try:
        await context.bot.send_message(chat_id=NEW_USER_CHANNEL, text=log_text, parse_mode="Markdown")
    except Exception as e:
        print(f"Log Error: {e}")
    
    keyboard = [
        [InlineKeyboardButton("📱 Open Cinema Mini App", web_app=WebAppInfo(url=WEB_APP_URL))],
        [InlineKeyboardButton("Choice Language", callback_data="open_language_menu")],
        [InlineKeyboardButton("Search Movie Name", callback_data="prompt_search_movie")]
    ]
    await update.message.reply_text("Welcome to Cinema Station Bot!\n\nPlease select an option below:", reply_markup=InlineKeyboardMarkup(keyboard))

# --- MOVIE FUNCTIONS ---
async def send_gattakusthi2(send_func):
    photo_url = "https://t.me/gowdruvlogs/20"
    keyboard = [
        [InlineKeyboardButton("450 MB", url="https://1024terabox.com/s/18Uua7Oz20JR-_Bw2TwdOTw"), InlineKeyboardButton("750 MB", url="https://1024terabox.com/s/1vPB6S0JN8nxs6nboBQnRTA")],
        [InlineKeyboardButton("1 GB", url="https://1024terabox.com/s/1MRnKbyobz6VjFU1sfYAVyA"), InlineKeyboardButton("2 GB", url="https://1024terabox.com/s/1nZFpA_O-AQV0JImb68cVdg")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_gattakusthi2")]
    ]
    caption = "*ಗಟ್ಟಾ ಕುಸ್ತಿ 2 (Gatta Kusthi 2)*\nLanguage: Kannada\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_karavali(send_func):
    photo_url = "https://t.me/gowdruvlogs/14"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/DxZ2RuvRrbs?si=CYvAeRd9jFpzgDxy")],
        [InlineKeyboardButton("360p Quality", url="https://1024terabox.com/s/1rQeFDCT21E2-gMmJBJ2clA"), InlineKeyboardButton("480p Quality", url="https://1024terabox.com/s/1ljQnO4JuvIYbb1PK9jbPTw")],
        [InlineKeyboardButton("720p HD Quality", url="https://1024terabox.com/s/1bHkTjOgqniKlvgUl4cbOgQ")],
        [InlineKeyboardButton("JanaNayagan", callback_data="show_jananayagan_select"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_karavali")]
    ]
    caption = "*Karavali Movie*\nIMDb Rating: 8.5/10\nLanguage: Kannada\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_jananayagan_telugu(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Telugu 720p HD Quality", url="https://1024terabox.com/s/1pX6XdwTX4jJWfW61k6LdmA")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")]
    ]
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Telugu\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_jananayagan_tamil(send_func):
    photo_url = "https://t.me/gowdruvlogs/19"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/fJaAYcERf3Y?si=CDjzB6uJlqpkmT7o")],
        [InlineKeyboardButton("Tamil 720p HD Quality", url="https://1024terabox.com/s/18kCLcMvas8vBNa-Ic-MOng")],
        [InlineKeyboardButton("Karavali", callback_data="show_karavali"), InlineKeyboardButton("Con City", callback_data="show_con_city")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_jananayagan")]
    ]
    caption = "*JanaNayagan Movie*\nIMDb Rating: 8.0/10\nLanguage: Tamil\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_con_city(send_func):
    photo_url = "https://t.me/gowdruvlogs/12"
    keyboard = [
        [InlineKeyboardButton("Watch Trailer", url="https://youtu.be/wT2VV6bq6hU?si=NwGjmJY1ioyPHmHU")],
        [InlineKeyboardButton("400 MB", url="https://1024terabox.com/s/19SF9rxwtWoZH0iWynGaxdQ"), InlineKeyboardButton("700 MB", url="https://1024terabox.com/s/1FEuCxWX0yEBQ5-yjUF0TPQ")],
        [InlineKeyboardButton("1.1 GB", url="https://1024terabox.com/s/1SNDuRV3we-NtpdVNDK4IKQ"), InlineKeyboardButton("1.6 GB", url="https://1024terabox.com/s/13FM9Zqz8EA5vgrlpwk29YA")],
        [InlineKeyboardButton("2.3 GB", url="https://1024terabox.com/s/1HaWc9mnoSdbdz8rVtDlokQ")],
        [InlineKeyboardButton("Choice Movie Language", callback_data="change_movie_lang_concity")]
    ]
    caption = "*Con City Movie*\nIMDb Rating: 7.8/10\nLanguage: Kannada Dubbed\n\nSelect quality:"
    try:
        await send_func(photo=photo_url, caption=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))
    except Exception:
        await send_func(text=caption, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def show_language_movies(query, lang_code):
    if lang_code == "kannada":
        keyboard = [[InlineKeyboardButton("ಗಟ್ಟಾ ಕುಸ್ತಿ 2", callback_data="show_gattakusthi2")], [InlineKeyboardButton("Karavali", callback_data="show_karavali")], [InlineKeyboardButton("Con City (Kannada Dubbed)", callback_data="show_con_city")]]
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
    await query.message.reply_text(text=text, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_all_movies(send_func):
    keyboard = [
        [InlineKeyboardButton("ಗಟ್ಟಾ ಕುಸ್ತಿ 2 (Kannada)", callback_data="show_gattakusthi2")],
        [InlineKeyboardButton("Karavali (Kannada)", callback_data="show_karavali")],
        [InlineKeyboardButton("JanaNayagan (Telugu)", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("JanaNayagan (Tamil)", callback_data="show_jananayagan_tamil")],
        [InlineKeyboardButton("Con City (Kannada)", callback_data="show_con_city")]
    ]
    await send_func(text="*Available Movies List:*", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text.lower().strip()
    try:
        await context.bot.send_message(chat_id=USER_MSG_CHANNEL, text=f"💬 *User:* {user.full_name}\n💬 *Typed:* `{update.message.text}`", parse_mode="Markdown")
    except Exception: pass

    movie_key = ""
    if any(k in text for k in ['karaval', 'karavali', 'karvali', 'karawali']): movie_key = "karavali"
    elif any(k in text for k in ['jananagan', 'jananayagan', 'jana nayak']): movie_key = "jananayagan"
    elif any(k in text for k in ['cool city', 'con city', 'concity']): movie_key = "concity"
    elif any(k in text for k in ['gatta', 'kusthi', 'kusti', 'gatta kusthi', 'ಗಟ್ಟಾ ಕುಸ್ತಿ']): movie_key = "gattakusthi2"

    if any(k in text for k in ['kgf 1', 'kgf1']):
        await update.message.reply_text("🎬 *KGF Chapter 1* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return
    elif any(k in text for k in ['kgf 2', 'kgf2']):
        await update.message.reply_text("🎬 *KGF Chapter 2* is currently being uploaded! Please check back soon.", parse_mode="Markdown")
        return

    if movie_key:
        await update.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard(movie_key)))
    else:
        await update.message.reply_text("Sorry, this movie is not available yet. Please use /start to view available options.")

async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    try:
        await context.bot.send_message(chat_id=BUTTON_ACT_CHANNEL, text=f"🔘 *Click:* `{data}` by {update.effective_user.first_name}", parse_mode="Markdown")
    except Exception: pass

    if data == "open_language_menu":
        await query.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard()))
    elif data == "prompt_search_movie":
        await query.message.reply_text("Type movie name in chat to search.")
    elif data.startswith("change_movie_lang_"):
        await query.message.reply_text("Select Language:", reply_markup=InlineKeyboardMarkup(get_language_keyboard(data.replace("change_movie_lang_", ""))))
    elif data.startswith("movielang_"):
        parts = data.split("_")
        movie_key, selected_lang = parts[1], parts[2]
        if movie_key == "karavali":
            if selected_lang == "kannada": await send_karavali(query.message.reply_photo)
            else: await query.message.reply_text("❌ *Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "jananayagan":
            if selected_lang == "telugu": await send_jananayagan_telugu(query.message.reply_photo)
            elif selected_lang == "tamil": await send_jananayagan_tamil(query.message.reply_photo)
            else: await query.message.reply_text("❌ *Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "concity":
            if selected_lang == "kannada": await send_con_city(query.message.reply_photo)
            else: await query.message.reply_text("❌ *Movie not uploaded yet in this language.*", parse_mode="Markdown")
        elif movie_key == "gattakusthi2":
            if selected_lang == "kannada": await send_gattakusthi2(query.message.reply_photo)
            else: await query.message.reply_text("❌ *Movie not uploaded yet in this language.*", parse_mode="Markdown")
    elif data.startswith("lang_"):
        await show_language_movies(query, data.split("_")[1])
    elif data == "show_karavali": await send_karavali(query.message.reply_photo)
    elif data == "show_gattakusthi2": await send_gattakusthi2(query.message.reply_photo)
    elif data == "show_jananayagan_select":
        keyboard = [[InlineKeyboardButton("Telugu", callback_data="show_jananayagan_telugu"), InlineKeyboardButton("Tamil", callback_data="show_jananayagan_tamil")]]
        await query.message.reply_text("Select Version:", reply_markup=InlineKeyboardMarkup(keyboard))
    elif data == "show_jananayagan_telugu": await send_jananayagan_telugu(query.message.reply_photo)
    elif data == "show_jananayagan_tamil": await send_jananayagan_tamil(query.message.reply_photo)
    elif data == "show_con_city": await send_con_city(query.message.reply_photo)
    elif data == "show_all_movies": await send_all_movies(query.message.reply_text)

if __name__ == '__main__':
    threading.Thread(target=run_flask, daemon=True).start()
    
    if not TOKEN:
        print("Error: TOKEN environment variable is missing!")
    
    application = Application.builder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.Chat(USER_MSG_CHANNEL) & filters.REPLY, handle_channel_reply))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(CallbackQueryHandler(handle_button_click))
    
    print("Telegram Bot polling started...")
    application.run_polling(drop_pending_updates=True)
