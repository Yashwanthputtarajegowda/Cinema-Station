"""The admin HTTP API. Same operations as the bot, for an assistant or a terminal."""

from flask import jsonify, request

import catalogue
from config import ADMIN_API_KEY
from web import web_app


def _key_ok():
    if not ADMIN_API_KEY:
        return False
    given = (request.headers.get("X-Admin-Key")
             or request.args.get("key")
             or (request.get_json(silent=True) or {}).get("key")
             or "")
    return given.strip() == ADMIN_API_KEY


def _guard():
    if not ADMIN_API_KEY:
        return jsonify({"ok": False, "error": "ADMIN_API_KEY is not set on the server"}), 503
    if not _key_ok():
        return jsonify({"ok": False, "error": "unauthorised"}), 401
    return None


def _fail(exc):
    return jsonify({"ok": False, "error": str(exc)}), 400


@web_app.route("/admin/movies", methods=["GET"])
def api_list():
    blocked = _guard()
    if blocked:
        return blocked
    lang = request.args.get("lang")
    try:
        if lang:
            return jsonify({"ok": True, "language": lang,
                            "movies": catalogue.movies(lang, force=True)})
        return jsonify({"ok": True, "languages": catalogue.all_movies(force=True)})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies", methods=["POST"])
def api_add():
    blocked = _guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    try:
        saved = catalogue.save_movie(body.get("language", ""), body)
        return jsonify({"ok": True, "movie": saved}), 201
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>", methods=["PATCH"])
def api_edit(lang, movie_id):
    blocked = _guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    body.pop("key", None)
    try:
        return jsonify({"ok": True, "movie": catalogue.update_movie(lang, movie_id, body)})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>/link", methods=["PATCH"])
def api_link(lang, movie_id):
    blocked = _guard()
    if blocked:
        return blocked
    body = request.get_json(silent=True) or {}
    try:
        movie = catalogue.update_link(lang, movie_id, body.get("number"), body.get("url"))
        return jsonify({"ok": True, "movie": movie})
    except catalogue.CatalogueError as exc:
        return _fail(exc)


@web_app.route("/admin/movies/<lang>/<movie_id>", methods=["DELETE"])
def api_delete(lang, movie_id):
    blocked = _guard()
    if blocked:
        return blocked
    try:
        catalogue.delete_movie(lang, movie_id)
        return jsonify({"ok": True, "deleted": f"{lang}/{movie_id}"})
    except catalogue.CatalogueError as exc:
        return _fail(exc)
