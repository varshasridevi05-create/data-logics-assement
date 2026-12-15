from flask import Blueprint, g, jsonify, request

from app.auth import token_required
from app.extensions import db
from app.models import VALID_ROLES, User
from app.validators import get_json_body, validate_enum

users_bp = Blueprint("users", __name__, url_prefix="/users")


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
