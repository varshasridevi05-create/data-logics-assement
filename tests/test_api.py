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
            "MASTER_ADMIN_NAME": "Master Admin",
            "MASTER_ADMIN_EMAIL": "master@example.com",
            "MASTER_ADMIN_PASSWORD": "MasterPassword123!",
        }
    )
    yield test_app
    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def register_user(client, name, email, password, role=None):
    payload = {"name": name, "email": email, "password": password}
    if role is not None:
        payload["role"] = role
    return client.post("/auth/register", json=payload)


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
    assert "My User Profile" in html
    assert "Account Role" not in html

    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_customer_registration_and_password_hashing(client, app):
    res = register_user(client, "Alice", "alice@example.com", "secret123")
    assert res.status_code == 201
    data = res.get_json()
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["role"] == "Customer"
    assert data["user"]["is_master_admin"] is False
    assert "password_hash" not in data["user"]

    with app.app_context():
        stored = User.query.filter_by(email="alice@example.com").first()
        assert stored is not None
        assert stored.password_hash != "secret123"
        assert stored.check_password("secret123")


def test_admin_self_registration_blocked_and_duplicate_email_409(client):
    register_user(client, "Alice", "alice@example.com", "secret123")

    blocked_admin = register_user(
        client, "Fake Admin", "fake@example.com", "secret123", role="Admin"
    )
    assert blocked_admin.status_code == 403

    dup = register_user(client, "Alice Clone", "ALICE@example.com", "secret123")
    assert dup.status_code == 409


def test_login_and_jwt_authentication(client, app):
    register_user(client, "Bob", "bob@example.com", "password123")

    assert login_user(client, "bob@example.com", "wrongpass").status_code == 401

    ok = login_user(client, "bob@example.com", "password123")
    assert ok.status_code == 200
    body = ok.get_json()
    assert body["token_type"] == "Bearer"
    assert body["access_token"]

    assert client.get("/tickets").status_code == 401
    assert client.get("/tickets", headers={"Authorization": "Token abc"}).status_code == 401
    assert client.get("/tickets", headers=auth_header("invalid.jwt.token")).status_code == 401

    with app.app_context():
        expired = jwt.encode(
            {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=5)},
            app.config["JWT_SECRET_KEY"],
            algorithm="HS256",
        )
    assert client.get("/tickets", headers=auth_header(expired)).status_code == 401


def test_master_admin_grant_and_revoke_admin_access(client):
    register_user(client, "Bob", "bob@example.com", "pass1234")
    register_user(client, "Carol", "carol@example.com", "pass1234")

    master_login = login_user(client, "master@example.com", "MasterPassword123!").get_json()
    assert master_login["user"]["role"] == "Admin"
    assert master_login["user"]["is_master_admin"] is True
    master_token = master_login["access_token"]
    master_id = master_login["user"]["id"]

    bob_login = login_user(client, "bob@example.com", "pass1234").get_json()
    bob_id, bob_token = bob_login["user"]["id"], bob_login["access_token"]
    carol_id = login_user(client, "carol@example.com", "pass1234").get_json()["user"]["id"]

    assert client.put(f"/users/{carol_id}/role", headers=auth_header(bob_token), json={"role": "Admin"}).status_code == 403

    grant = client.put(f"/users/{bob_id}/role", headers=auth_header(master_token), json={"role": "Admin"})
    assert grant.status_code == 200
    assert grant.get_json()["user"]["role"] == "Admin"

    assert client.put(f"/users/{carol_id}/role", headers=auth_header(bob_token), json={"role": "Admin"}).status_code == 403
    assert client.put(f"/users/{master_id}/role", headers=auth_header(master_token), json={"role": "Customer"}).status_code == 400

    revoke = client.put(f"/users/{bob_id}/role", headers=auth_header(master_token), json={"role": "Customer"})
    assert revoke.status_code == 200
    assert revoke.get_json()["user"]["role"] == "Customer"


def test_user_profile_view_and_update(client):
    register_user(client, "Profile User", "prof@example.com", "pass1234")
    register_user(client, "Other User", "other@example.com", "pass1234")
    token = login_user(client, "prof@example.com", "pass1234").get_json()["access_token"]

    assert client.post("/tickets", headers=auth_header(token), json={"subject": "Profile Ticket", "description": "Check counts"}).status_code == 201

    me = client.get("/users/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.get_json()["user"]["tickets_created"] == 1
    assert "password_hash" not in me.get_json()["user"]

    assert client.put("/users/me", headers=auth_header(token), json={"role": "Admin"}).status_code == 403
    assert client.put("/users/me", headers=auth_header(token), json={"email": "other@example.com"}).status_code == 409
    assert client.put("/users/me", headers=auth_header(token), json={"current_password": "wrong", "new_password": "newpass123"}).status_code == 401

    upd = client.put("/users/me", headers=auth_header(token), json={"name": "Profile Updated", "current_password": "pass1234", "new_password": "newpass123"})
    assert upd.status_code == 200
    assert upd.get_json()["user"]["name"] == "Profile Updated"
    assert login_user(client, "prof@example.com", "newpass123").status_code == 200


def test_ticket_creation_and_priority_status_validation(client):
    register_user(client, "Cust", "cust@example.com", "pass1234")
    token = login_user(client, "cust@example.com", "pass1234").get_json()["access_token"]

    ok = client.post("/tickets", headers=auth_header(token), json={"subject": "VPN Issue", "description": "Cannot connect", "priority": "high"})
    assert ok.status_code == 201
    t = ok.get_json()["ticket"]
    assert t["ticket_id"] == t["id"]
    assert t["priority"] == "High"
    assert t["status"] == "Open"
    assert t["created_date"]

    assert client.post("/tickets", headers=auth_header(token), json={"subject": "Bad", "description": "Test", "priority": "Urgent"}).status_code == 400
    assert client.post("/tickets", headers=auth_header(token), json={"subject": "Bad", "description": "Test", "status": "Pending"}).status_code == 400


def test_customer_and_admin_ticket_visibility_and_filters(client):
    register_user(client, "Customer One", "c1@example.com", "pass1234")
    register_user(client, "Customer Two", "c2@example.com", "pass1234")
    c1_token = login_user(client, "c1@example.com", "pass1234").get_json()["access_token"]
    c2_token = login_user(client, "c2@example.com", "pass1234").get_json()["access_token"]
    master_token = login_user(client, "master@example.com", "MasterPassword123!").get_json()["access_token"]

    t1_id = client.post("/tickets", headers=auth_header(c1_token), json={"subject": "Outage", "description": "Down", "priority": "High"}).get_json()["ticket"]["id"]
    t2_id = client.post("/tickets", headers=auth_header(c2_token), json={"subject": "Invoice", "description": "Copy", "priority": "Low"}).get_json()["ticket"]["id"]

    c1_list = client.get("/tickets", headers=auth_header(c1_token)).get_json()
    assert c1_list["count"] == 1
    assert c1_list["tickets"][0]["id"] == t1_id

    assert client.get("/tickets", headers=auth_header(master_token)).get_json()["count"] == 2
    assert client.get("/tickets?priority=High", headers=auth_header(master_token)).get_json()["count"] == 1
    assert client.get("/tickets?assigned_to_id=unassigned", headers=auth_header(master_token)).get_json()["count"] == 2

    assert client.get(f"/tickets/{t2_id}", headers=auth_header(c1_token)).status_code == 403
    assert client.get(f"/tickets/{t1_id}", headers=auth_header(c1_token)).status_code == 200


def test_ticket_assignment_and_admin_update(client):
    c1_id = register_user(client, "Cust", "c1@example.com", "pass1234").get_json()["user"]["id"]
    admin_id = register_user(client, "Support Admin", "support@example.com", "pass1234").get_json()["user"]["id"]
    master_token = login_user(client, "master@example.com", "MasterPassword123!").get_json()["access_token"]
    assert client.put(f"/users/{admin_id}/role", headers=auth_header(master_token), json={"role": "Admin"}).status_code == 200

    c1_token = login_user(client, "c1@example.com", "pass1234").get_json()["access_token"]
    admin_token = login_user(client, "support@example.com", "pass1234").get_json()["access_token"]

    t_id = client.post("/tickets", headers=auth_header(c1_token), json={"subject": "Setup", "description": "Help"}).get_json()["ticket"]["id"]

    assert client.put(f"/tickets/{t_id}", headers=auth_header(c1_token), json={"status": "Closed"}).status_code == 403
    assert client.put(f"/tickets/{t_id}", headers=auth_header(admin_token), json={"assigned_to_id": c1_id}).status_code == 400

    upd = client.put(f"/tickets/{t_id}", headers=auth_header(admin_token), json={"status": "In Progress", "priority": "High", "assigned_to_id": admin_id})
    assert upd.status_code == 200
    assert upd.get_json()["ticket"]["assigned_to_id"] == admin_id
    assert upd.get_json()["ticket"]["assigned_to_name"] == "Support Admin"

    unassign = client.put(f"/tickets/{t_id}", headers=auth_header(admin_token), json={"assigned_to_id": None})
    assert unassign.status_code == 200
    assert unassign.get_json()["ticket"]["assigned_to_id"] is None


def test_ticket_deletion_permissions_and_not_found(client):
    register_user(client, "Cust", "c1@example.com", "pass1234")
    c1_token = login_user(client, "c1@example.com", "pass1234").get_json()["access_token"]
    master_token = login_user(client, "master@example.com", "MasterPassword123!").get_json()["access_token"]

    t_id = client.post("/tickets", headers=auth_header(c1_token), json={"subject": "Delete Me", "description": "Test"}).get_json()["ticket"]["id"]

    assert client.delete(f"/tickets/{t_id}", headers=auth_header(c1_token)).status_code == 403
    assert client.delete(f"/tickets/{t_id}", headers=auth_header(master_token)).status_code == 200
    assert client.get(f"/tickets/{t_id}", headers=auth_header(master_token)).status_code == 404
    assert client.delete("/tickets/99999", headers=auth_header(master_token)).status_code == 404


def test_security_headers_and_invalid_input_errors(client):
    assert client.post("/auth/register", json={"name": "", "email": "bad-email", "password": "123"}).status_code == 400
    assert client.post("/auth/register", data="not-json", content_type="text/plain").status_code == 400

    login_res = login_user(client, "master@example.com", "MasterPassword123!")
    assert login_res.headers.get("X-Content-Type-Options") == "nosniff"
    assert login_res.headers.get("X-Frame-Options") == "DENY"
    assert login_res.headers.get("Cache-Control") == "no-store"
    token = login_res.get_json()["access_token"]

    t_id = client.post("/tickets", headers=auth_header(token), json={"subject": "Valid", "description": "Details"}).get_json()["ticket"]["id"]
    assert client.put(f"/tickets/{t_id}", headers=auth_header(token), json={}).status_code == 400
    assert client.put(f"/tickets/{t_id}", headers=auth_header(token), json={"status": "Done"}).status_code == 400
    assert client.put("/users/99999/role", headers=auth_header(token), json={"role": "Admin"}).status_code == 404
