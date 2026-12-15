# Service Ticket Management System — Implementation & Verification Report

- **Live Website:** https://data-logics-assement-1.onrender.com/
- **GitHub Repository:** https://github.com/varshasridevi05-create/data-logics-assement
- **Tech Stack:** Python 3.14 · Flask · SQLAlchemy ORM · PyJWT (HS256) · Werkzeug Security · Gunicorn · SQLite / MySQL · pytest · Postman
- **Verification Summary:** `7/7` automated `pytest` tests passed (`7.88s`) · `18/18` live Render E2E API checks passed (`14s`) · Live Browser UI & Postman runs verified.

---

## 1. Executive Summary

The **Service Ticket Management System** is a deployed REST API and interactive web portal for customer support operations:
- **Customer-Only Public Registration:** `POST /auth/register` creates `Customer` accounts only; attempting to self-register as `Admin` is rejected with `403 Forbidden`.
- **Master Admin Governance:** A single environment-configured **Master Admin** (`MASTER_ADMIN_EMAIL` / `MASTER_ADMIN_PASSWORD`) holds exclusive authority to grant `Admin` access to a Customer or revoke `Admin` access back to `Customer` (`PUT /users/{id}/role`).
- **Ticket Lifecycle & Assignment:** Customers raise service tickets and track their own requests; Admins view all tickets, filter by status/priority/assignee, assign tickets to Admin users (`assigned_to_id`), update details and status (`Open`, `In Progress`, `Closed`), and delete tickets.

---

## 2. Automated Test Suite (`pytest`)

Ran `pytest tests -v` -> **`7 passed in 7.88s`**:

1. `test_health_check`
2. `test_frontend_ui_and_static_assets`
3. `test_customer_only_registration_and_duplicate_email_prevention`
4. `test_master_admin_grant_and_revoke_admin_access`
5. `test_login_and_jwt_authentication`
6. `test_ticket_lifecycle_assignment_and_role_permissions`
7. `test_invalid_inputs_and_error_responses`

---

## 3. Live Render End-to-End API Verification (`18/18` Passed in `14s`)

Executed against **`https://data-logics-assement-1.onrender.com`**:

| Step | Endpoint & Action | Status | Verified Result |
| :-: | :--- | :---: | :--- |
| **01** | `GET /api/health` | `200` | Live service health confirmed |
| **02** | `POST /auth/register` (Customer 1) | `201` | Registered end-user as `Customer` |
| **03** | `POST /auth/register` (Customer 2) | `201` | Registered second end-user |
| **04** | `POST /auth/register` (`"role": "Admin"`) | `403` | Blocked self-registration as `Admin` |
| **05** | `POST /auth/register` (Duplicate email) | `409` | Prevented duplicate email registration |
| **06** | `POST /auth/login` (Master Admin) | `200` | Authenticated Master Admin (`is_master_admin: true`) |
| **07** | `PUT /users/{id}/role` (`"role": "Admin"`) | `200` | Master Admin granted `Admin` access |
| **08** | `POST /auth/login` (Customer 1) | `200` | Issued Customer Bearer JWT |
| **09** | `POST /auth/login` (Promoted Admin) | `200` | Issued Promoted Admin Bearer JWT |
| **10** | `POST /tickets` (Customer 1) | `201` | Created ticket with `Open` status & `created_date` |
| **11** | `POST /tickets` (Priority `"Critical"`) | `400` | Rejected invalid priority |
| **12** | `GET /tickets` (Customer 1) | `200` | Returned only Customer's own tickets |
| **13** | `GET /tickets` (Admin) | `200` | Returned all system tickets |
| **14** | `PUT /tickets/{id}` (Customer 1) | `403` | Blocked Customer modification |
| **15** | `PUT /tickets/{id}` (Admin assign & update) | `200` | Assigned Admin (`assigned_to_id`), set `status: "In Progress"`, `priority: "Medium"` |
| **16** | `PUT /users/{id}/role` (`"role": "Customer"`) | `200` | Master Admin revoked Admin access back to `Customer` |
| **17** | `DELETE /tickets/{id}` (Master Admin) | `200` | Deleted ticket cleanly |
| **18** | `GET /tickets/{id}` (Post-delete check) | `404` | Confirmed deleted ticket no longer exists |

---

## 4. Live Browser UI Verification

Verified directly on **`https://data-logics-assement-1.onrender.com/`**:
- Confirmed **Register** tab permits Customer self-registration only.
- Logged in as **Master Admin**, created a test ticket, assigned it via `Manage Ticket`, updated status to `In Progress`, and deleted the test ticket.

![Live Render Master Admin Dashboard](docs/screenshots/live_render_dashboard.png)

---

## 5. Postman Verification Screenshots (Live Render Deployment)

### 01. Health Check (`200 OK`)
![01. Health Check](docs/screenshots/01_health_check.jpg)

### 02. Register Customer (`201 Created`)
![02. Register Customer](docs/screenshots/02_register_customer.jpg)

### 03. Register Second End User (`201 Created`)
![03. Register Second End User](docs/screenshots/03_register_second_user.jpg)

### 04. Self-Register Admin Blocked (`403 Forbidden`)
![04. Self-Register Admin Blocked](docs/screenshots/04_admin_signup_blocked_403.jpg)

### 05. Register Duplicate Email (`409 Conflict`)
![05. Register Duplicate Email](docs/screenshots/05_duplicate_email_409.jpg)
