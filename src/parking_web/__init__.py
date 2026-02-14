from __future__ import annotations

from flask import Flask

from .config import Config
from .routes.api import api_bp
from .routes.pages import pages_bp
from .storage.json_store import JsonStore


def create_app(config: Config | None = None) -> Flask:
    app = Flask(__name__)
    cfg = config or Config.from_env()
    app.config["PARKING_CONFIG"] = cfg

    store = JsonStore(cfg.data_path)
    store.ensure_initialized(cfg.default_rows, cfg.default_cols, cfg.default_entrances)
    app.extensions["parking_store"] = store

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    return app

