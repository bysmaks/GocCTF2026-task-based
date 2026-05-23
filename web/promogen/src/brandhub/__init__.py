from flask import Flask

from .routes import register_routes
from .token_routes import register_token_routes


def create_app() -> Flask:
    app = Flask(__name__)
    register_routes(app)
    register_token_routes(app)
    return app
