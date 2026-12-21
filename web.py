"""The one Flask application object. Every route module adds routes to it."""

from flask import Flask

web_app = Flask(__name__)
