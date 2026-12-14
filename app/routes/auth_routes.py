from flask import Blueprint, jsonify
from sqlalchemy.exc import IntegrityError

from app.auth import generate_token
from app.extensions import db
from app.models import VALID_ROLES, User
from app.validators import (
    get_json_body,
    validate_email,
    validate_enum,
    validate_non_empty_str,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.post("/register")
def register():
    """Register a new Customer or Admin user."""
    data = get_json_body()
    name = validate_non_empty_str(data.get("name"), "name", max_length=120)
    email = validate_email(data.get("email"))
    password = validate_non_empty_str(
        data.get("password"), "password", min_length=6, max_length=128
    )
    role = (
        validate_enum(data["role"], VALID_ROLES, "role")
        if "role" in data and data["role"] is not None
        else "Customer"
    )

    if User.query.filter_by(email=email).first() is not None:
        return (
            jsonify(
                {
                    "error": "Conflict",
                    "message": "An account with this email already exists.",
                }
            ),
            409,
        )

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return (
            jsonify(
                {
                    "error": "Conflict",
                    "message": "An account with this email already exists.",
                }
            ),
            409,
        )

    return (
        jsonify(
            {
                "message": "User registered successfully.",
                "user": user.to_dict(),
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    """Authenticate user credentials and return a JWT access token."""
    data = get_json_body()
    email = validate_email(data.get("email"))
    password = validate_non_empty_str(data.get("password"), "password")

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        return (
            jsonify(
                {
                    "error": "Unauthorized",
                    "message": "Invalid email or password.",
                }
            ),
            401,
        )

    access_token = generate_token(user)
    return (
        jsonify(
            {
                "message": "Login successful.",
                "access_token": access_token,
                "token_type": "Bearer",
                "user": user.to_dict(),
            }
        ),
        200,
    )
