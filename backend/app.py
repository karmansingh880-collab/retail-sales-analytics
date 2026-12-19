"""Flask application factory. Serves the JSON API under /api and the pages from static/."""

from pathlib import Path

from flask import Flask, Response, send_from_directory

from backend.cli import register_commands
from backend.config import get_settings
from backend.database import close_session
from backend.error_handlers import register_error_handlers
from backend.routes.auth import auth_bp
from backend.routes.catalog import catalog_bp
from backend.routes.health import health_bp
from backend.routes.reports import reports_bp
from backend.routes.sales import sales_bp

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


# Builds the app: settings, blueprints, error handlers, session cleanup, commands.
def create_app() -> Flask:
    app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="")
    get_settings()
    for blueprint in (health_bp, auth_bp, sales_bp, catalog_bp, reports_bp):
        app.register_blueprint(blueprint)
    register_error_handlers(app)
    app.teardown_appcontext(close_session)
    register_commands(app)

    # Opens the login page at "/".
    @app.get("/")
    def index() -> Response:
        return send_from_directory(STATIC_DIR, "login.html")

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=get_settings().debug)
