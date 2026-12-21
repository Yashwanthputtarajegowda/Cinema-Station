"""Storage for the movie catalogue.

Firestore is used when FIREBASE_CREDENTIALS is set in the environment,
otherwise the repo's movies.json is used.  Both bots and the mini app read
through this module, so there is exactly one source of truth.

An in-memory cache keeps Firestore reads down: reads are served from memory
for CACHE_TTL seconds, and every write clears the cache immediately.
"""

import base64
import json
import os
import re
import threading
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEED_FILE = os.path.join(BASE_DIR, "movies.json")

COLLECTION = "movies"
META_DOC = ("meta", "state")
CACHE_TTL = 60

_lock = threading.RLock()
_cache = None
_cache_time = 0.0
_backend = "file"
_db = None
_init_error = None


# ---------------------------------------------------------------- connection
def _init_firestore():
    """Connect to Firestore if credentials are present. Never raises."""
    global _db, _backend, _init_error
    raw = (os.environ.get("FIREBASE_CREDENTIALS") or "").strip()
    if not raw:
        _backend = "file"
        return
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if raw.startswith("{"):
            info = json.loads(raw)
        else:
            info = json.loads(base64.b64decode(raw).decode("utf-8"))

        if not firebase_admin._apps:
            firebase_admin.initialize_app(credentials.Certificate(info))

        _db = firestore.client()
        _db.collection(COLLECTION).limit(1).get()  # fail now, not on first click
        _backend = "firestore"
        print("Catalogue backend: Firestore (project %s)" % info.get("project_id"))
    except Exception as exc:  # bad key, no network, wrong project ...
        _init_error = "%s: %s" % (type(exc).__name__, exc)
        _db = None
        _backend = "file"
        print("!" * 70)
        print("FIRESTORE NOT AVAILABLE - falling back to movies.json")
        print("Reason:", _init_error)
        print("Fix FIREBASE_CREDENTIALS in Render, then redeploy.")
        print("!" * 70)


def backend():
    return _backend


def status():
    return {"backend": _backend, "movies": len(movies()), "error": _init_error}


# ---------------------------------------------------------------- seed data
def _seed():
    try:
        with open(SEED_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"movies": [], "coming_soon": []}


# ---------------------------------------------------------------- reading
def _fetch_firestore():
    docs = _db.collection(COLLECTION).stream()
    out = []
    for doc in docs:
        data = doc.to_dict() or {}
        data.setdefault("id", doc.id)
        if data.get("hidden"):
            continue
        out.append(data)
    out.sort(key=lambda m: m.get("order", 0))
    return out


def movies(force=False):
    """The catalogue, as a list of movie dicts."""
    global _cache, _cache_time
    with _lock:
        fresh = _cache is not None and (time.time() - _cache_time) < CACHE_TTL
        if fresh and not force:
            return list(_cache)

        if _backend == "firestore" and _db is not None:
            try:
                _cache = _fetch_firestore()
                _cache_time = time.time()
                return list(_cache)
            except Exception as exc:
                print("Firestore read failed, serving last known catalogue:", exc)

        if _cache is None:
            _cache = _seed().get("movies", [])
            _cache_time = time.time()
        return list(_cache)


def get_movie(movie_id):
    for movie in movies():
        if movie.get("id") == movie_id:
            return movie
    return None


def coming_soon():
    if _backend == "firestore" and _db is not None:
        try:
            snap = _db.document(*META_DOC).get()
            if snap.exists:
                return (snap.to_dict() or {}).get("coming_soon", [])
        except Exception as exc:
            print("Firestore coming_soon read failed:", exc)
    return _seed().get("coming_soon", [])


# ---------------------------------------------------------------- writing
def slug(text, fallback="movie"):
    slug_text = re.sub(r"[^a-z0-9]+", "_", (text or "").lower()).strip("_")
    return (slug_text or fallback)[:20]


def save_movie(movie):
    """Insert or update one movie. Returns the saved dict."""
    movie = dict(movie)
    movie["id"] = movie.get("id") or slug(movie.get("title"))
    if _backend == "firestore" and _db is not None:
        _db.collection(COLLECTION).document(movie["id"]).set(movie)
    else:
        _save_to_seed_file(movie)
    invalidate()
    return movie


def delete_movie(movie_id):
    if _backend == "firestore" and _db is not None:
        _db.collection(COLLECTION).document(movie_id).delete()
    else:
        _save_to_seed_file(None, delete_id=movie_id)
    invalidate()


def invalidate():
    global _cache, _cache_time
    with _lock:
        _cache = None
        _cache_time = 0.0


def _save_to_seed_file(movie, delete_id=None):
    """Fallback store: rewrite movies.json in place (lost on redeploy)."""
    data = _seed()
    items = data.setdefault("movies", [])
    if delete_id:
        items = [m for m in items if m.get("id") != delete_id]
    else:
        replaced = False
        for i, m in enumerate(items):
            if m.get("id") == movie["id"]:
                items[i] = movie
                replaced = True
                break
        if not replaced:
            items.append(movie)
    data["movies"] = items
    with open(SEED_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def seed_firestore():
    """Copy movies.json into an empty Firestore collection, once."""
    if _backend != "firestore" or _db is None:
        return 0
    try:
        state = _db.document(*META_DOC).get()
        if state.exists and (state.to_dict() or {}).get("seeded"):
            return 0
        seed = _seed()
        count = 0
        for movie in seed.get("movies", []):
            _db.collection(COLLECTION).document(movie["id"]).set(movie)
            count += 1
        _db.document(*META_DOC).set(
            {"seeded": True, "coming_soon": seed.get("coming_soon", [])}, merge=True
        )
        invalidate()
        if count:
            print("Seeded %d movies into Firestore from movies.json" % count)
        return count
    except Exception as exc:
        print("Seeding skipped:", exc)
        return 0


_init_firestore()
