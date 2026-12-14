from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.extensions import db
from app.routes import auth_bp, tickets_bp
from app.validators import ValidationError


def create_app(config_overrides: dict | None = None) -> Flask:
    """Application factory for the Service Ticket Management System."""
    app = Flask(__name__)
    app.config.from_object(Config)

    if config_overrides:
        app.config.update(config_overrides)

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(tickets_bp)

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
                        "create_ticket": "POST /tickets",
                        "list_tickets": "GET /tickets",
                        "get_ticket": "GET /tickets/<id>",
                        "update_ticket": "PUT /tickets/<id>",
                        "delete_ticket": "DELETE /tickets/<id>",
                    },
                }
            ),
            200,
        )

    with app.app_context():
        db.create_all()

    return app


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
