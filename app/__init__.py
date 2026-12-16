import os
from flask import Flask, jsonify, render_template, request
from sqlalchemy import inspect, text
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.extensions import db
from app.models import User
from app.routes import auth_bp, tickets_bp, users_bp
from app.validators import ValidationError


def create_app(config_overrides: dict | None = None) -> Flask:
    """Application factory for the Service Ticket Management System."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if config_overrides:
        app.config.update(config_overrides)

    app.json.sort_keys = False

    if not app.config.get("TESTING") and not os.getenv("JWT_SECRET_KEY"):
        app.logger.warning(
            "JWT_SECRET_KEY is not set in environment; using ephemeral runtime key."
        )

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)
    app.register_blueprint(users_bp)

    register_security_headers(app)
    register_error_handlers(app)

    @app.get("/")
    def index():
        if request.accept_mimetypes.best_match(["application/json", "text/html"]) == "text/html":
            return render_template("index.html")
        return health_check()

    @app.get("/api/health")
    def health_check():
        return (
            jsonify(
                {
                    "status": "ok",
                    "service": "Service Ticket Management System",
                    "endpoints": {
                        "ui": "GET /",
                        "health": "GET /api/health",
                        "register": "POST /auth/register",
                        "login": "POST /auth/login",
                        "my_profile": "GET /users/me",
                        "update_profile": "PUT /users/me",
                        "create_ticket": "POST /tickets",
                        "list_tickets": "GET /tickets",
                        "get_ticket": "GET /tickets/<id>",
                        "update_ticket": "PUT /tickets/<id>",
                        "delete_ticket": "DELETE /tickets/<id>",
                        "list_users": "GET /users",
                        "update_user_role": "PUT /users/<id>/role",
                    },
                }
            ),
            200,
        )

    with app.app_context():
        db.create_all()
        ensure_schema_columns()
        bootstrap_master_admin(app)

    return app


def register_security_headers(app: Flask) -> None:
    """Attach standard HTTP security headers to all responses."""

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if request.path.startswith(("/auth/", "/users/", "/tickets")):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


def ensure_schema_columns() -> None:
    """Add new columns safely to pre-existing databases created by earlier versions."""
    inspector = inspect(db.engine)
    user_cols = {col["name"] for col in inspector.get_columns("users")}
    if "is_master_admin" not in user_cols:
        db.session.execute(
            text("ALTER TABLE users ADD COLUMN is_master_admin BOOLEAN NOT NULL DEFAULT 0")
        )
        db.session.commit()

    ticket_cols = {col["name"] for col in inspector.get_columns("tickets")}
    if "assigned_to_id" not in ticket_cols:
        db.session.execute(
            text("ALTER TABLE tickets ADD COLUMN assigned_to_id INTEGER NULL")
        )
        db.session.commit()


def bootstrap_master_admin(app: Flask) -> None:
    """Seed or synchronize the single Master Admin account from environment variables."""
    email = (app.config.get("MASTER_ADMIN_EMAIL") or "").strip().lower()
    password = app.config.get("MASTER_ADMIN_PASSWORD") or ""
    name = (app.config.get("MASTER_ADMIN_NAME") or "Master Admin").strip()
    if not email or not password:
        return

    existing_master = User.query.filter_by(is_master_admin=True).first()
    target = User.query.filter_by(email=email).first()

    if existing_master and target and existing_master.id != target.id:
        existing_master.is_master_admin = False

    if target is None:
        if existing_master is not None:
            existing_master.is_master_admin = False
        target = User(name=name, email=email, role="Admin", is_master_admin=True)
        target.set_password(password)
        db.session.add(target)
    else:
        target.role = "Admin"
        target.is_master_admin = True

    db.session.commit()


def register_error_handlers(app: Flask) -> None:
    """Register consistent JSON error handlers for validation, HTTP, and server errors."""

    @app.errorhandler(ValidationError)
    def handle_validation_error(err: ValidationError):
        return jsonify({"error": "Bad Request", "message": str(err)}), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return (
            jsonify({"error": err.name, "message": err.description}),
            err.code or 500,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        db.session.rollback()
        app.logger.exception("Unhandled exception: %s", err)
        return (
            jsonify(
                {
                    "error": "Internal Server Error",
                    "message": "An unexpected error occurred.",
                }
            ),
            500,
        )
