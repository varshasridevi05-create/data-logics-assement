from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import current_app, g, jsonify, request

from app.extensions import db
from app.models import User


def generate_token(user: User) -> str:
    """Create a signed JWT token for an authenticated user."""
    now = datetime.now(timezone.utc)
    hours = current_app.config.get("JWT_EXPIRATION_HOURS", 24)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "name": user.name,
        "role": user.role,
        "is_master_admin": bool(user.is_master_admin),
        "iat": now,
        "exp": now + timedelta(hours=hours),
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm="HS256",
    )


def decode_token(token: str) -> dict:
    """Decode and verify a JWT token."""
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=["HS256"],
    )


def token_required(roles: tuple[str, ...] | None = None, master_only: bool = False):
    """Protect an endpoint with JWT authentication and role/master-admin authorization."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                return (
                    jsonify(
                        {
                            "error": "Unauthorized",
                            "message": "Authorization header must be in 'Bearer <token>' format.",
                        }
                    ),
                    401,
                )

            token = parts[1]
            try:
                payload = decode_token(token)
                user_id = int(payload["sub"])
            except jwt.ExpiredSignatureError:
                return (
                    jsonify({"error": "Unauthorized", "message": "Token has expired."}),
                    401,
                )
            except (jwt.InvalidTokenError, KeyError, ValueError):
                return (
                    jsonify(
                        {
                            "error": "Unauthorized",
                            "message": "Invalid authentication token.",
                        }
                    ),
                    401,
                )

            user = db.session.get(User, user_id)
            if user is None:
                return (
                    jsonify({"error": "Unauthorized", "message": "User account not found."}),
                    401,
                )

            if roles is not None and user.role not in roles:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "message": "You do not have permission to perform this action.",
                        }
                    ),
                    403,
                )

            if master_only and not user.is_master_admin:
                return (
                    jsonify(
                        {
                            "error": "Forbidden",
                            "message": "Only the Master Admin can perform this action.",
                        }
                    ),
                    403,
                )

            g.current_user = user
            return fn(*args, **kwargs)

        return wrapper

    return decorator
