from flask import Blueprint, g, jsonify, request

from app.auth import token_required
from app.extensions import db
from app.models import VALID_PRIORITIES, VALID_STATUSES, Ticket, User
from app.validators import (
    ValidationError,
    get_json_body,
    validate_email,
    validate_enum,
    validate_non_empty_str,
)

tickets_bp = Blueprint("tickets", __name__, url_prefix="/tickets")

UPDATABLE_FIELDS = (
    "customer_name",
    "email",
    "subject",
    "description",
    "priority",
    "status",
    "assigned_to_id",
)


def _resolve_assignee(raw_value) -> int | None:
    """Validate an optional Admin assignee user ID (or None to unassign)."""
    if raw_value is None or raw_value == "":
        return None
    if isinstance(raw_value, bool) or not isinstance(raw_value, int):
        raise ValidationError("'assigned_to_id' must be an integer Admin user ID or null.")

    assignee = db.session.get(User, raw_value)
    if assignee is None or assignee.role != "Admin":
        raise ValidationError("Tickets can only be assigned to a valid Admin user.")
    return assignee.id


@tickets_bp.post("")
@token_required()
def create_ticket():
    """Create a new service ticket for the authenticated user."""
    data = get_json_body()
    current_user = g.current_user

    customer_name = (
        validate_non_empty_str(
            data["customer_name"], "customer_name", max_length=120
        )
        if "customer_name" in data and data["customer_name"] is not None
        else current_user.name
    )
    email = (
        validate_email(data["email"])
        if "email" in data and data["email"] is not None
        else current_user.email
    )
    subject = validate_non_empty_str(
        data.get("subject"), "subject", max_length=200
    )
    description = validate_non_empty_str(data.get("description"), "description")
    priority = (
        validate_enum(data["priority"], VALID_PRIORITIES, "priority")
        if "priority" in data and data["priority"] is not None
        else "Medium"
    )
    status = (
        validate_enum(data["status"], VALID_STATUSES, "status")
        if "status" in data and data["status"] is not None
        else "Open"
    )

    assigned_to_id = None
    if "assigned_to_id" in data and data["assigned_to_id"] is not None:
        if current_user.role != "Admin":
            return (
                jsonify(
                    {
                        "error": "Forbidden",
                        "message": "Only Admin users can assign tickets.",
                    }
                ),
                403,
            )
        assigned_to_id = _resolve_assignee(data["assigned_to_id"])

    ticket = Ticket(
        user_id=current_user.id,
        assigned_to_id=assigned_to_id,
        customer_name=customer_name,
        email=email,
        subject=subject,
        description=description,
        priority=priority,
        status=status,
    )
    db.session.add(ticket)
    db.session.commit()

    return (
        jsonify(
            {
                "message": "Ticket created successfully.",
                "ticket": ticket.to_dict(),
            }
        ),
        201,
    )


@tickets_bp.get("")
@token_required()
def list_tickets():
    """List all tickets for Admin or only own tickets for Customer."""
    current_user = g.current_user
    query = Ticket.query

    if current_user.role != "Admin":
        query = query.filter_by(user_id=current_user.id)

    status_filter = request.args.get("status")
    if status_filter is not None:
        query = query.filter_by(
            status=validate_enum(status_filter, VALID_STATUSES, "status")
        )

    priority_filter = request.args.get("priority")
    if priority_filter is not None:
        query = query.filter_by(
            priority=validate_enum(priority_filter, VALID_PRIORITIES, "priority")
        )

    assigned_filter = request.args.get("assigned_to_id")
    if assigned_filter is not None:
        if assigned_filter == "unassigned":
            query = query.filter(Ticket.assigned_to_id.is_(None))
        else:
            try:
                assignee_id = int(assigned_filter)
            except ValueError as exc:
                raise ValidationError(
                    "'assigned_to_id' filter must be an integer user ID or 'unassigned'."
                ) from exc
            query = query.filter_by(assigned_to_id=assignee_id)

    tickets = query.order_by(Ticket.created_at.desc(), Ticket.id.desc()).all()
    return (
        jsonify(
            {
                "count": len(tickets),
                "tickets": [ticket.to_dict() for ticket in tickets],
            }
        ),
        200,
    )


@tickets_bp.get("/<int:ticket_id>")
@token_required()
def get_ticket(ticket_id: int):
    """Retrieve details for a single ticket if Admin or ticket owner."""
    ticket = db.session.get(Ticket, ticket_id)
    if ticket is None:
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": f"Ticket {ticket_id} was not found.",
                }
            ),
            404,
        )

    current_user = g.current_user
    if current_user.role != "Admin" and ticket.user_id != current_user.id:
        return (
            jsonify(
                {
                    "error": "Forbidden",
                    "message": "You can only view your own tickets.",
                }
            ),
            403,
        )

    return jsonify({"ticket": ticket.to_dict()}), 200


@tickets_bp.put("/<int:ticket_id>")
@token_required(roles=("Admin",))
def update_ticket(ticket_id: int):
    """Update ticket details, status, or Admin assignee (Admin only)."""
    ticket = db.session.get(Ticket, ticket_id)
    if ticket is None:
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": f"Ticket {ticket_id} was not found.",
                }
            ),
            404,
        )

    data = get_json_body()
    if not any(field in data for field in UPDATABLE_FIELDS):
        raise ValidationError(
            "Provide at least one field to update: "
            + ", ".join(UPDATABLE_FIELDS)
            + "."
        )

    if "customer_name" in data:
        ticket.customer_name = validate_non_empty_str(
            data["customer_name"], "customer_name", max_length=120
        )
    if "email" in data:
        ticket.email = validate_email(data["email"])
    if "subject" in data:
        ticket.subject = validate_non_empty_str(
            data["subject"], "subject", max_length=200
        )
    if "description" in data:
        ticket.description = validate_non_empty_str(
            data["description"], "description"
        )
    if "priority" in data:
        ticket.priority = validate_enum(
            data["priority"], VALID_PRIORITIES, "priority"
        )
    if "status" in data:
        ticket.status = validate_enum(data["status"], VALID_STATUSES, "status")
    if "assigned_to_id" in data:
        ticket.assigned_to_id = _resolve_assignee(data["assigned_to_id"])

    db.session.commit()
    return (
        jsonify(
            {
                "message": "Ticket updated successfully.",
                "ticket": ticket.to_dict(),
            }
        ),
        200,
    )


@tickets_bp.delete("/<int:ticket_id>")
@token_required(roles=("Admin",))
def delete_ticket(ticket_id: int):
    """Delete a service ticket (Admin only)."""
    ticket = db.session.get(Ticket, ticket_id)
    if ticket is None:
        return (
            jsonify(
                {
                    "error": "Not Found",
                    "message": f"Ticket {ticket_id} was not found.",
                }
            ),
            404,
        )

    db.session.delete(ticket)
    db.session.commit()
    return (
        jsonify({"message": f"Ticket {ticket_id} deleted successfully."}),
        200,
    )
