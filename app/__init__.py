import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
DEFAULT_SECRET = "dev-only-change-me"


def create_app(test_config=None):
    app = Flask(__name__)
    uri = os.environ.get("DATABASE_URL", "sqlite:///watches.db")
    if uri.startswith("postgres://"):
        uri = uri.replace("postgres://", "postgresql://", 1)

    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", DEFAULT_SECRET),
        ADMIN_PASSWORD=os.environ.get("ADMIN_PASSWORD", "change-me"),
        SQLALCHEMY_DATABASE_URI=uri,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        SPLIT_BUSINESS=int(os.environ.get("SPLIT_BUSINESS", 50)),
        SPLIT_PERSONAL=int(os.environ.get("SPLIT_PERSONAL", 40)),
        STALE_DAYS=int(os.environ.get("STALE_DAYS", 21)),
    )
    if test_config:
        app.config.update(test_config)

    if os.environ.get("APP_ENV") == "production" and (
        app.config["SECRET_KEY"] == DEFAULT_SECRET
        or app.config["ADMIN_PASSWORD"] == "change-me"
    ):
        raise RuntimeError("Set SECRET_KEY and ADMIN_PASSWORD in production.")

    db.init_app(app)
    from .routes import bp
    app.register_blueprint(bp)
    with app.app_context():
        db.create_all()
    return app
