"""The mini app page and the public routes that serve it."""

from flask import jsonify

import catalogue
from web import web_app

LANGUAGES = catalogue.LANGUAGES

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
    <title>Cinema Station App</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="https://telegram.org/js/telegram-web-app.js"></script>
    <style>
        body { font-family: Arial, sans-serif; background-color: #141414; color: white; margin: 0; padding: 15px; padding-bottom: 50px; }
        .header { text-align: center; padding: 10px 0; }
        .header h1 { color: #E50914; margin: 0; font-size: 24px; text-transform: uppercase; }
        /* Changed Red to Blue */
        .header h1 { color: #007BFF; margin: 0; font-size: 24px; text-transform: uppercase; }
        .header p { color: #aaa; font-size: 13px; margin-top: 5px; }

        /* Search & Tabs */
        .search-box { width: 100%; padding: 12px; border-radius: 8px; border: none; background: #333; color: white; margin-bottom: 15px; box-sizing: border-box; font-size: 14px;}
        .search-box:focus { outline: 1px solid #E50914; }
        /* Changed Red outline to Blue */
        .search-box:focus { outline: 1px solid #007BFF; }
        .tabs { display: flex; gap: 10px; overflow-x: auto; margin-bottom: 20px; padding-bottom: 5px; }
        .tab-btn { background: #222; color: white; border: 1px solid #444; padding: 8px 15px; border-radius: 20px; cursor: pointer; white-space: nowrap; font-size: 13px;}
        .tab-btn.active { background: #E50914; border-color: #E50914; font-weight: bold; }
        /* Changed Red background to Blue */
        .tab-btn.active { background: #007BFF; border-color: #007BFF; font-weight: bold; }

        /* Movie Cards */
        .movie-card { background: #1f1f1f; border-radius: 12px; overflow: hidden; margin-bottom: 20px; border: 1px solid #333; display: flex; flex-direction: column; }
        .poster { width: 100%; height: 200px; object-fit: cover; }
        .details { padding: 15px; text-align: left; }
        .title { font-size: 18px; font-weight: bold; color: #fff; margin-bottom: 5px; }
        .meta { font-size: 12px; color: #aaa; margin-bottom: 8px; display: flex; justify-content: space-between; }
        .synopsis { font-size: 12px; color: #888; margin-bottom: 12px; line-height: 1.4; }
        .rating { color: #f3ce13; font-weight: bold; }

        /* Buttons */
        .btn-container { display: flex; gap: 10px; }
        .btn { flex: 1; background-color: #E50914; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; cursor: pointer; }
        /* Changed Red button to Blue */
        .btn { flex: 1; background-color: #007BFF; color: white; border: none; padding: 10px; font-size: 13px; font-weight: bold; border-radius: 6px; text-align: center; text-decoration: none; cursor: pointer; }
        .btn-trailer { background-color: #333; }

        /* Modal (Popup) */
        .modal { display: none; position: fixed; z-index: 10; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.8); align-items: center; justify-content: center; backdrop-filter: blur(5px); }
        .modal-content { background-color: #1f1f1f; padding: 20px; border-radius: 12px; width: 85%; max-width: 400px; border: 1px solid #333; }
        .modal-header { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: white; text-align: center; }
        .quality-btn { display: block; width: 100%; background: #333; color: white; padding: 12px; margin-bottom: 10px; border-radius: 6px; text-align: center; text-decoration: none; font-weight: bold; font-size: 14px; }
        .quality-btn:hover { background: #E50914; }
        /* Changed Red hover to Blue */
        .quality-btn:hover { background: #007BFF; }
        .close-btn { background: transparent; color: #aaa; border: 1px solid #aaa; padding: 10px; width: 100%; border-radius: 6px; margin-top: 5px; cursor: pointer; font-weight: bold; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎬 Cinema Station</h1>
        <p>Select your movie and watch / download instantly!</p>
    </div>

    <!-- Search Bar -->
    <input type="text" id="searchInput" class="search-box" placeholder="🔍 Search for movies..." onkeyup="filterMovies()">

    <!-- Category Tabs -->
    <!--__TABS__-->

    <!--__MOVIE_CARDS__-->

    <!-- Quality Selection Popup Modal -->
    <div id="qualityModal" class="modal">
        <div class="modal-content">
            <div class="modal-header" id="modalTitle">Select Download Quality</div>
            <div id="modalLinks"></div>
            <button class="close-btn" onclick="closeModal()">Close</button>
        </div>
    </div>

    <script>
        // Store quality links for each movie
        const movieLinks = {__MOVIE_LINKS__};

        // Search Logic
        function filterMovies() {
            let input = document.getElementById('searchInput').value.toLowerCase();
            let cards = document.getElementsByClassName('movie-card');
            for (let i = 0; i < cards.length; i++) {
                let title = cards[i].getAttribute('data-title').toLowerCase();
                cards[i].style.display = title.includes(input) ? "flex" : "none";
            }
        }

        // Tab Filter Logic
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
            document.getElementById('searchInput').value = ''; // Reset search on tab click
            document.getElementById('searchInput').value = ''; 
        }

        // Modal Popup Logic
        function openModal(movieId) {
            document.getElementById('modalLinks').innerHTML = movieLinks[movieId];
            document.getElementById('qualityModal').style.display = 'flex';
        }
        function closeModal() {
            document.getElementById('qualityModal').style.display = 'none';
        }
    </script>
</body>
</html>"""


def _tabs():
    buttons = ['<button class="tab-btn active" onclick="filterCategory(\'all\', this)">All Movies</button>']
    for lang in LANGUAGES:
        buttons.append(
            f'<button class="tab-btn" onclick="filterCategory(\'{lang}\', this)">{lang.upper()}</button>')
    return '    <div class="tabs">\n        ' + "\n        ".join(buttons) + '\n    </div>'


def _cards():
    cards = []
    for lang in LANGUAGES:
        try:
            items = catalogue.movies(lang)
        except catalogue.CatalogueError:
            continue
        for movie in items:
            title = movie.get("title", "Untitled")
            trailer = movie.get("trailer") or ""
            trailer_btn = (f'<a class="btn btn-trailer" href="{trailer}" target="_blank">Trailer</a>'
                           if trailer else "")
            cards.append(
                f'    <div class="movie-card" data-category="{lang}" data-title="{title}">\n'
                f'        <img src="{movie.get("poster", "")}" class="poster" alt="{title}">\n'
                f'        <div class="details">\n'
                f'            <div class="title">{title}</div>\n'
                f'            <div class="meta"><span>{lang.upper()}</span></div>\n'
                f'            <div class="btn-container">\n'
                f'                {trailer_btn}\n'
                f'                <button class="btn" onclick="openModal(\'{lang}__{movie.get("id")}\')">Get Movie</button>\n'
                f'            </div>\n'
                f'        </div>\n'
                f'    </div>')
    if not cards:
        cards.append('    <div class="movie-card"><div class="details">'
                     '<div class="title">No movies yet</div>'
                     '<div class="synopsis">Nothing has been added to the catalogue yet.</div>'
                     '</div></div>')
    return "\n\n".join(cards)


def _links_js():
    entries = []
    for lang in LANGUAGES:
        try:
            items = catalogue.movies(lang)
        except catalogue.CatalogueError:
            continue
        for movie in items:
            lines = [f'                <a class="quality-btn" href="{q["url"]}" target="_blank">'
                     f'{q.get("icon", "")} {q["label"]}</a>'
                     for q in movie.get("qualities", [])]
            entries.append(f'            {lang}__{movie.get("id")}: `\n' + "\n".join(lines) + '\n            `')
    return ",\n".join(entries)


def build_html_page():
    return (HTML_PAGE
            .replace("<!--__TABS__-->", _tabs())
            .replace("<!--__MOVIE_CARDS__-->", _cards())
            .replace("__MOVIE_LINKS__", _links_js()))


@web_app.route("/")
def home():
    return build_html_page(), 200


@web_app.route("/status")
def status_route():
    return jsonify(catalogue.status()), 200
