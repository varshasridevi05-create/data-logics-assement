from flask import Blueprint, g, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.auth import token_required
from app.extensions import db
from app.models import VALID_ROLES, Ticket, User
from app.validators import (
    ValidationError,
    get_json_body,
    validate_email,
    validate_enum,
    validate_non_empty_str,
)

users_bp = Blueprint("users", __name__, url_prefix="/users")


def _profile_payload(user: User) -> dict:
    """Build user profile payload including ticket summary counts."""
    data = user.to_dict()
    data["tickets_created"] = Ticket.query.filter_by(user_id=user.id).count()
    data["tickets_assigned"] = Ticket.query.filter_by(assigned_to_id=user.id).count()
    return data


@users_bp.get("/me")
@token_required()
def get_my_profile():
    """Return the authenticated user's profile and ticket statistics."""
    return jsonify({"user": _profile_payload(g.current_user)}), 200


@users_bp.put("/me")
@token_required()
def update_my_profile():
    """Update the authenticated user's name, email, or password."""
    current_user = g.current_user
    data = get_json_body()

    if "role" in data or "is_master_admin" in data:
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": "You cannot modify your own role or privilege level.",
                }
            ),
            403,
        )

    updatable = ("name", "email", "new_password")
    if not any(field in data for field in updatable):
        raise ValidationError(
            "Provide at least one field to update: name, email, new_password."
        )

    if "name" in data:
        current_user.name = validate_non_empty_str(
            data["name"], "name", max_length=120
        )

    if "email" in data:
        new_email = validate_email(data["email"])
        existing = User.query.filter_by(email=new_email).first()
        if existing is not None and existing.id != current_user.id:
            return (
                jsonify(
                    {
                        "error": "Conflict",
                        "message": "An account with this email already exists.",
                    }
                ),
                409,
            )
        current_user.email = new_email

    if "new_password" in data and data["new_password"] is not None:
        current_pw = validate_non_empty_str(
            data.get("current_password"), "current_password"
        )
        if not current_user.check_password(current_pw):
            return (
                jsonify(
                    {
                        "error": "Unauthorized",
                        "message": "Current password is incorrect.",
                    }
                ),
                401,
            )
        new_pw = validate_non_empty_str(
            data["new_password"], "new_password", min_length=6, max_length=128
        )
        current_user.set_password(new_pw)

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
                "message": "Profile updated successfully.",
                "user": _profile_payload(current_user),
            }
        ),
        200,
    )


@users_bp.get("")
@token_required(roles=("Admin",))
def list_users():
    """List users (Admin+) with optional role filter for ticket assignment and governance."""
    query = User.query
    role_filter = request.args.get("role")
    if role_filter is not None:
        query = query.filter_by(role=validate_enum(role_filter, VALID_ROLES, "role"))

    users = query.order_by(User.id.asc()).all()
    return (
        jsonify(
            {
                "count": len(users),
                "users": [user.to_dict() for user in users],
            }
        ),
        200,
    )


@users_bp.put("/<int:user_id>/role")
@token_required(roles=("Admin",), master_only=True)
def update_user_role(user_id: int):
    """Grant or revoke Admin access for a user (Master Admin only)."""
    target_user = db.session.get(User, user_id)
    if target_user is None:
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": f"User {user_id} was not found.",
                }
            ),
            404,
        )

    if target_user.is_master_admin or target_user.id == g.current_user.id:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Master Admin role cannot be modified or revoked.",
                }
            ),
            400,
        )

    data = get_json_body()
    new_role = validate_enum(data.get("role"), VALID_ROLES, "role")
    target_user.role = new_role
    db.session.commit()

    action = "granted Admin access" if new_role == "Admin" else "revoked to Customer"
    return (
        jsonify(
            {
                "message": f"User {target_user.email} {action}.",
                "user": target_user.to_dict(),
            }
        ),
        200,
    )
