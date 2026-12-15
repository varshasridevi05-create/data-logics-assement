from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

VALID_ROLES = ("Customer", "Admin")
VALID_PRIORITIES = ("Low", "Medium", "High")
VALID_STATUSES = ("Open", "In Progress", "Closed")


class User(db.Model):
    """Registered user with Customer or Admin role (and optional Master Admin flag)."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="Customer")
    is_master_admin = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    tickets = db.relationship(
        "Ticket",
        back_populates="user",
        foreign_keys="Ticket.user_id",
        cascade="all, delete-orphan",
    )
    assigned_tickets = db.relationship(
        "Ticket",
        back_populates="assignee",
        foreign_keys="Ticket.assigned_to_id",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "is_master_admin": bool(self.is_master_admin),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Ticket(db.Model):
    """Customer service ticket managed and assigned by Admins."""

    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assigned_to_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    customer_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), nullable=False, default="Medium")
    status = db.Column(db.String(20), nullable=False, default="Open")
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    user = db.relationship(
        "User", back_populates="tickets", foreign_keys=[user_id]
    )
    assignee = db.relationship(
        "User", back_populates="assigned_tickets", foreign_keys=[assigned_to_id]
    )

    def to_dict(self) -> dict:
        return {
            "ticket_id": self.id,
            "id": self.id,
            "user_id": self.user_id,
            "assigned_to_id": self.assigned_to_id,
            "assigned_to_name": self.assignee.name if self.assignee else None,
            "assigned_to_email": self.assignee.email if self.assignee else None,
            "customer_name": self.customer_name,
            "email": self.email,
            "subject": self.subject,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "created_date": self.created_at.isoformat() if self.created_at else None,
        }
