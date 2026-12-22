"""Firestore storage for the Cinema Station catalogue.

Layout - one folder per language, one document per movie in that language:

    languages/<language>/movies/<movie_id>

Each document carries its own titles, poster and quality links, so
deleting or editing a movie in one language can never touch another language.

There is no file fallback: Firestore is the only store. If the credentials
are missing or wrong, every operation raises CatalogueError and /status says
exactly what is wrong, instead of serving stale data.
"""

import base64
import json
import os
import re
import threading
import time

LANGUAGES = ["kannada", "english", "telugu", "tamil", "hindi", "malayalam",
             "marathi", "bengali", "gujarati", "punjabi", "odia", "assamese",
             "urdu", "bhojpuri"]
ROOT = "languages"
SUB = "movies"
CACHE_TTL = 60

_lock = threading.RLock()
_cache = {}        # lang -> list of movie dicts
_cache_at = {}     # lang -> timestamp

_db = None
_backend = "none"
_last_error = None


class CatalogueError(Exception):
    """Raised when the catalogue cannot be read or written."""


# ------------------------------------------------------------------ connect
def _init():
    global _db, _backend, _last_error
    raw = (os.environ.get("FIREBASE_CREDENTIALS") or "").strip()
    if not raw:
        _backend = "none"
        _last_error = "FIREBASE_CREDENTIALS is not set"
        print("Catalogue: no FIREBASE_CREDENTIALS - storage is disabled")
        return

    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        info = json.loads(raw) if raw.startswith("{") else json.loads(
            base64.b64decode(raw).decode("utf-8"))
        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(info))
        _db = firestore.client()
        _db.collection(ROOT).limit(1).get()      # fail here, not on a user tap
        _backend = "firestore"
        _last_error = None
        print("Catalogue: Firestore, project", info.get("project_id"))
    except Exception as exc:
        _db = None
        _backend = "none"
        _last_error = f"{type(exc).__name__}: {exc}"
        print("!" * 70)
        print("FIRESTORE NOT AVAILABLE:", _last_error)
        print("!" * 70)


def backend():
    return _backend


def status():
    counts = {}
    try:
        for lang in LANGUAGES:
            counts[lang] = len(movies(lang))
    except CatalogueError as exc:
        counts = {"error": str(exc)}
    return {"backend": _backend, "error": _last_error, "counts": counts}


def _require():
    if _db is None:
        raise CatalogueError(
            "Firestore is not available: " + (_last_error or "not configured"))


def _col(lang):
    return _db.collection(ROOT).document(lang).collection(SUB)


# ------------------------------------------------------------------- reads
def _fetch(lang):
    docs = []
    for doc in _col(lang).stream():
        data = doc.to_dict() or {}
        data.setdefault("id", doc.id)
        data["language"] = lang
        docs.append(data)
    docs.sort(key=lambda m: (m.get("title") or "").lower())
    return docs


def movies(lang, force=False):
    """Every movie in one language folder."""
    if lang not in LANGUAGES:
        raise CatalogueError(f"unknown language: {lang}")
    _require()
    with _lock:
        fresh = (lang in _cache and time.time() - _cache_at.get(lang, 0) < CACHE_TTL)
        if fresh and not force:
            return list(_cache[lang])
        try:
            _cache[lang] = _fetch(lang)
            _cache_at[lang] = time.time()
            return list(_cache[lang])
        except CatalogueError:
            raise
        except Exception as exc:
            raise CatalogueError(f"Firestore read failed: {exc}")


def all_movies(force=False):
    """{language: [movies]} for every language."""
    return {lang: movies(lang, force=force) for lang in LANGUAGES}


def get_movie(lang, movie_id):
    for movie in movies(lang):
        if movie.get("id") == movie_id:
            return movie
    return None


def normalise(text):
    """Lower case, punctuation to spaces, single spaces. Used for matching only."""
    value = (text or "").lower()
    value = re.sub(r"[\(\)\[\]#*_\-\u2013\u2014.,!?:;\'\"]+", " ", value)
    return re.sub(r"\s+", " ", value).strip()


MIN_PARTIAL = 4


def find_by_name(text):
    """[(lang, movie)] for a typed name.

    An exact title wins outright, so "Billa (2025)" can never return another
    film that merely shares a word. Otherwise the query and the titles are
    matched as substrings of each other, so a partial name still works.
    The print tag is never matched - it is a label like "Kannada HDRip" and
    matching it made short tags hit every movie.
    """
    query = normalise(text)
    if not query:
        return []

    exact, partial = [], []
    for lang in LANGUAGES:
        try:
            items = movies(lang)
        except CatalogueError:
            continue
        for movie in items:
            titles = [normalise(movie.get("title")), normalise(movie.get("title_local"))]
            keys = [t for t in titles if t]
            keys += [normalise(k) for k in movie.get("keywords", []) if normalise(k)]

            if query in titles:
                exact.append((lang, movie))
                continue

            for key in keys:
                if query == key:
                    exact.append((lang, movie))
                    break
                if len(query) >= MIN_PARTIAL and query in key:
                    partial.append((lang, movie))
                    break
                if len(key) >= MIN_PARTIAL and key in query:
                    partial.append((lang, movie))
                    break

    return exact or partial


def languages_for(movie_id):
    """Which language folders contain this movie id."""
    found = []
    for lang in LANGUAGES:
        try:
            if any(m.get("id") == movie_id for m in movies(lang)):
                found.append(lang)
        except CatalogueError:
            continue
    return found


# ------------------------------------------------------------------ writes
def slug(text, fallback="movie"):
    value = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return (value or fallback)[:20]


def _clean_qualities(qualities):
    out = []
    for item in qualities or []:
        label = (item.get("label") or "").strip()
        url = (item.get("url") or "").strip()
        if not label or not url.startswith("http"):
            raise CatalogueError(f"bad quality entry: {item}")
        out.append({"label": label, "icon": item.get("icon") or "\U0001f4fa", "url": url})
    if not out:
        raise CatalogueError("a movie needs at least one quality link")
    return out


def save_movie(lang, data):
    """Create or replace one movie inside one language folder."""
    if lang not in LANGUAGES:
        raise CatalogueError(f"unknown language: {lang}")
    _require()

    title = (data.get("title") or "").strip()
    if not title:
        raise CatalogueError("title is required")

    poster = (data.get("poster") or "").strip()

    movie_id = (data.get("id") or slug(title)).strip()
    doc = {
        "id": movie_id,
        "title": title,
        "title_local": (data.get("title_local") or "").strip(),
        "title_tag": (data.get("title_tag") or "").strip(),
        "poster": poster,
        "qualities": _clean_qualities(data.get("qualities")),
        "keywords": [k.strip().lower() for k in (
            data.get("keywords")
            or [title.lower(), (data.get("title_local") or "").strip().lower()]
        ) if k.strip()],
        "language": lang,
        "updated_at": time.time(),
    }
    try:
        _col(lang).document(movie_id).set(doc)
    except Exception as exc:
        raise CatalogueError(f"Firestore write failed: {exc}")
    invalidate(lang)
    return doc


def update_movie(lang, movie_id, patch):
    """Change a title, the tag or the poster without touching the quality links."""
    _require()
    movie = get_movie(lang, movie_id)
    if not movie:
        raise CatalogueError(f"{movie_id} is not in the {lang} folder")

    allowed = {"title", "title_local", "title_tag", "poster"}
    changed = {}
    for key, value in (patch or {}).items():
        if key not in allowed:
            raise CatalogueError(f"cannot change '{key}' here; use the link command")
        value = (value or "").strip()
        if key == "title" and not value:
            raise CatalogueError("title cannot be empty")
        if key == "poster" and value and not value.startswith("http"):
            raise CatalogueError("poster must be an http(s) link")
        changed[key] = value

    if not changed:
        raise CatalogueError("nothing to change")

    movie = dict(movie)
    movie.update(changed)
    movie["updated_at"] = time.time()
    try:
        _col(lang).document(movie_id).set(movie)
    except Exception as exc:
        raise CatalogueError(f"Firestore write failed: {exc}")
    invalidate(lang)
    return movie


def add_link(lang, movie_id, label, url):
    """Add one more quality link to a movie that already exists."""
    _require()
    movie = get_movie(lang, movie_id)
    if not movie:
        raise CatalogueError(f"{movie_id} is not in the {lang} folder")

    label = (label or "").strip()
    url = (url or "").strip()
    if not label:
        raise CatalogueError("the link needs a label")
    if not url.startswith("http"):
        raise CatalogueError("the link must start with http")

    qualities = list(movie.get("qualities") or [])
    if any(q.get("url") == url for q in qualities):
        raise CatalogueError("that link is already on this movie")
    qualities.append({"label": label,
                      "icon": "\U0001f525" if "hd" in label.lower() else "\U0001f4fa",
                      "url": url})

    movie = dict(movie, qualities=qualities, updated_at=time.time())
    try:
        _col(lang).document(movie_id).set(movie)
    except Exception as exc:
        raise CatalogueError(f"Firestore write failed: {exc}")
    invalidate(lang)
    return movie


def update_link(lang, movie_id, index, url, label=None):
    """Replace one quality link by its 1-based position, and its label if given."""
    _require()
    movie = get_movie(lang, movie_id)
    if not movie:
        raise CatalogueError(f"{movie_id} is not in the {lang} folder")

    qualities = list(movie.get("qualities") or [])
    try:
        position = int(index)
    except (TypeError, ValueError):
        raise CatalogueError("link number must be a number")
    if position < 1 or position > len(qualities):
        raise CatalogueError(
            f"{movie_id} has {len(qualities)} links, so the number must be 1 to {len(qualities)}")

    url = (url or "").strip()
    if not url.startswith("http"):
        raise CatalogueError("the new link must start with http")

    replacement = dict(qualities[position - 1], url=url)
    if label:
        replacement["label"] = label.strip()
    qualities[position - 1] = replacement
    movie = dict(movie, qualities=qualities, updated_at=time.time())
    try:
        _col(lang).document(movie_id).set(movie)
    except Exception as exc:
        raise CatalogueError(f"Firestore write failed: {exc}")
    invalidate(lang)
    return movie


def delete_movie(lang, movie_id):
    """Delete one movie from one language folder only."""
    _require()
    if not get_movie(lang, movie_id):
        raise CatalogueError(f"{movie_id} is not in the {lang} folder")
    try:
        _col(lang).document(movie_id).delete()
    except Exception as exc:
        raise CatalogueError(f"Firestore delete failed: {exc}")
    invalidate(lang)


def invalidate(lang=None):
    with _lock:
        if lang:
            _cache.pop(lang, None)
            _cache_at.pop(lang, None)
        else:
            _cache.clear()
            _cache_at.clear()


_init()
