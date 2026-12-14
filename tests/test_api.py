from datetime import datetime, timedelta, timezone
import jwt
import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture()
def app():
    test_app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "JWT_SECRET_KEY": "test-secret-key-at-least-32-bytes-long",
            "JWT_EXPIRATION_HOURS": 1,
        }
    )
    yield test_app
    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register_user(client, name, email, password, role="Customer"):
    return client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )


def login_user(client, email, password):
    return client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_health_check(client):
    res = client.get("/")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"

    api_health = client.get("/api/health")
    assert api_health.status_code == 200
    assert api_health.get_json()["status"] == "ok"


def test_frontend_ui_and_static_assets(client):
    page = client.get("/", headers={"Accept": "text/html"})
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert "ServiceDesk" in html
    assert "Raise Service Ticket" in html

    css = client.get("/static/styles.css")
    assert css.status_code == 200
    js = client.get("/static/app.js")
    assert js.status_code == 200


def test_user_registration_and_duplicate_email_prevention(client, app):
    res = register_user(client, "Alice", "alice@example.com", "secret123")
    assert res.status_code == 201
    data = res.get_json()
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["role"] == "Customer"
    assert "password_hash" not in data["user"]

    with app.app_context():
        stored = User.query.filter_by(email="alice@example.com").first()
        assert stored is not None
        assert stored.password_hash != "secret123"
        assert stored.check_password("secret123")

    dup = register_user(client, "Alice Clone", "ALICE@example.com", "secret123")
    assert dup.status_code == 409


def test_login_and_jwt_authentication(client, app):
    register_user(client, "Bob", "bob@example.com", "password123")

    bad = login_user(client, "bob@example.com", "wrongpass")
    assert bad.status_code == 401

    ok = login_user(client, "bob@example.com", "password123")
    assert ok.status_code == 200
    body = ok.get_json()
    assert body["token_type"] == "Bearer"
    assert body["access_token"]

    # Missing, malformed, invalid, and expired tokens must fail with 401
    assert client.get("/tickets").status_code == 401
    assert client.get("/tickets", headers={"Authorization": "Token abc"}).status_code == 401
    assert client.get("/tickets", headers=auth_header("invalid.jwt.token")).status_code == 401

    with app.app_context():
        expired = jwt.encode(
            {
                "sub": "1",
                "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
            },
            app.config["JWT_SECRET_KEY"],
            algorithm="HS256",
        )
    assert client.get("/tickets", headers=auth_header(expired)).status_code == 401


def test_ticket_lifecycle_and_role_permissions(client):
    register_user(client, "Customer One", "c1@example.com", "pass1234", "Customer")
    register_user(client, "Customer Two", "c2@example.com", "pass1234", "Customer")
    register_user(client, "Admin User", "admin@example.com", "admin1234", "Admin")

    c1_token = login_user(client, "c1@example.com", "pass1234").get_json()["access_token"]
    c2_token = login_user(client, "c2@example.com", "pass1234").get_json()["access_token"]
    admin_token = login_user(client, "admin@example.com", "admin1234").get_json()["access_token"]

    # Customer 1 creates a ticket
    create_c1 = client.post(
        "/tickets",
        headers=auth_header(c1_token),
        json={
            "subject": "Internet outage",
            "description": "Router has no WAN connection since morning.",
            "priority": "High",
        },
    )
    assert create_c1.status_code == 201
    t1 = create_c1.get_json()["ticket"]
    assert t1["ticket_id"] == t1["id"]
    assert t1["customer_name"] == "Customer One"
    assert t1["email"] == "c1@example.com"
    assert t1["priority"] == "High"
    assert t1["status"] == "Open"
    assert t1["created_date"]

    # Customer 2 creates a ticket
    create_c2 = client.post(
        "/tickets",
        headers=auth_header(c2_token),
        json={
            "subject": "Billing question",
            "description": "Need invoice copy for November.",
            "priority": "Low",
        },
    )
    assert create_c2.status_code == 201
    t2_id = create_c2.get_json()["ticket"]["id"]

    # Customer 1 sees only their own ticket; Admin sees all tickets
    c1_list = client.get("/tickets", headers=auth_header(c1_token)).get_json()
    assert c1_list["count"] == 1
    assert c1_list["tickets"][0]["id"] == t1["id"]

    admin_list = client.get("/tickets", headers=auth_header(admin_token)).get_json()
    assert admin_list["count"] == 2

    # Filter support
    high_only = client.get(
        "/tickets?priority=High", headers=auth_header(admin_token)
    ).get_json()
    assert high_only["count"] == 1

    # Customer cannot view another customer's ticket
    assert (
        client.get(f"/tickets/{t2_id}", headers=auth_header(c1_token)).status_code == 403
    )
    assert (
        client.get(f"/tickets/{t1['id']}", headers=auth_header(c1_token)).status_code == 200
    )

    # Customer cannot update or delete tickets
    assert (
        client.put(
            f"/tickets/{t1['id']}",
            headers=auth_header(c1_token),
            json={"status": "Closed"},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/tickets/{t1['id']}", headers=auth_header(c1_token)
        ).status_code
        == 403
    )

    # Admin updates ticket details and status
    updated = client.put(
        f"/tickets/{t1['id']}",
        headers=auth_header(admin_token),
        json={"status": "In Progress", "priority": "Medium"},
    )
    assert updated.status_code == 200
    assert updated.get_json()["ticket"]["status"] == "In Progress"
    assert updated.get_json()["ticket"]["priority"] == "Medium"

    # Admin deletes ticket
    deleted = client.delete(
        f"/tickets/{t1['id']}", headers=auth_header(admin_token)
    )
    assert deleted.status_code == 200
    assert (
        client.get(f"/tickets/{t1['id']}", headers=auth_header(admin_token)).status_code
        == 404
    )


def test_invalid_inputs_and_error_responses(client):
    # Invalid registration inputs
    assert (
        client.post(
            "/auth/register",
            json={"name": "", "email": "bad-email", "password": "123"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/auth/register",
            json={
                "name": "Eve",
                "email": "eve@example.com",
                "password": "password123",
                "role": "SuperUser",
            },
        ).status_code
        == 400
    )

    register_user(client, "Admin", "adm@example.com", "admin123", "Admin")
    admin_token = login_user(client, "adm@example.com", "admin123").get_json()[
        "access_token"
    ]

    # Invalid priority & status on ticket creation
    assert (
        client.post(
            "/tickets",
            headers=auth_header(admin_token),
            json={
                "subject": "Bad priority",
                "description": "Test",
                "priority": "Urgent",
            },
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/tickets",
            headers=auth_header(admin_token),
            json={
                "subject": "Bad status",
                "description": "Test",
                "status": "Pending",
            },
        ).status_code
        == 400
    )

    # Create valid ticket, then test invalid update & missing ID
    t_id = client.post(
        "/tickets",
        headers=auth_header(admin_token),
        json={"subject": "Valid", "description": "Details"},
    ).get_json()["ticket"]["id"]

    assert (
        client.put(
            f"/tickets/{t_id}",
            headers=auth_header(admin_token),
            json={},
        ).status_code
        == 400
    )
    assert (
        client.put(
            f"/tickets/{t_id}",
            headers=auth_header(admin_token),
            json={"status": "Done"},
        ).status_code
        == 400
    )
    assert (
        client.get("/tickets/99999", headers=auth_header(admin_token)).status_code == 404
    )
    assert (
        client.delete("/tickets/99999", headers=auth_header(admin_token)).status_code
        == 404
    )
