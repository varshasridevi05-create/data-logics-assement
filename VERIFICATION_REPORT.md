# Service Ticket Management System — Implementation & Verification Report

- **Live Website:** https://data-logics-assement-1.onrender.com/
- **GitHub Repository:** https://github.com/varshasridevi05-create/data-logics-assement
- **Tech Stack:** Python 3.14 · Flask · SQLAlchemy ORM · PyJWT (HS256) · Werkzeug Security · Gunicorn · SQLite / MySQL · pytest · Postman
- **Verification Summary:** `12/12` automated `pytest` tests passed · `21/21` live Render E2E API checks passed (`14s`) · `19/19` Postman collection steps replayed (`01`–`19`) · Live Browser UI & User Profile verified · Secret scan clean (`CLEAN_NO_SECRETS_IN_REPO`).

---

## 1. Executive Summary

The **Service Ticket Management System** is a deployed REST API and interactive web portal for customer support operations:
- **Customer-Only Public Registration:** `POST /auth/register` creates `Customer` accounts only; attempting to self-register as `Admin` is rejected with `403 Forbidden`.
- **Master Admin Governance:** A single environment-configured **Master Admin** grants `Admin` access to Customers or revokes `Admin` access back to `Customer` (`PUT /users/{id}/role`).
- **User Profile Management:** Authenticated users view their profile and ticket statistics (`GET /users/me`) and update their name, email, or password (`PUT /users/me`) with role-escalation protection (`403`).
- **Ticket Lifecycle & Assignment:** Customers raise service tickets and track their own requests; Admins view all tickets, filter by status/priority/assignee, assign tickets to Admin users (`assigned_to_id`), update details/status (`Open`, `In Progress`, `Closed`), and delete tickets.
- **Security Hardening:** Enforces `1 MB` payload cap (`MAX_CONTENT_LENGTH`), HTTP security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store` on auth/user/ticket endpoints), SQLAlchemy `pool_pre_ping`, hashed passwords, and `.gitignore` exclusions for all secrets and dot-folders.

---

## 2. Automated Test Suite (`pytest`) & Secret Scan

Ran `pytest tests -v` -> **`12 passed`** (`git grep` secret scan: **`CLEAN_NO_SECRETS_IN_REPO`**):

1. `test_health_check`
2. `test_frontend_ui_and_static_assets`
3. `test_customer_registration_and_password_hashing`
4. `test_admin_self_registration_blocked_and_duplicate_email_409`
5. `test_login_and_jwt_authentication`
6. `test_master_admin_grant_and_revoke_admin_access`
7. `test_user_profile_view_and_update`
8. `test_ticket_creation_and_priority_status_validation`
9. `test_customer_and_admin_ticket_visibility_and_filters`
10. `test_ticket_assignment_and_admin_update`
11. `test_ticket_deletion_permissions_and_not_found`
12. `test_security_headers_and_invalid_input_errors`

---

## 3. Live Render End-to-End API Verification (`21/21` Passed in `14s`)

Executed against **`https://data-logics-assement-1.onrender.com`**:

| Step | Endpoint & Action | Status | Verified Result |
| :-: | :--- | :---: | :--- |
| **01** | `GET /api/health` | `200` | Live service health + `nosniff` & `DENY` headers verified |
| **02** | `POST /auth/register` (Customer 1) | `201` | Registered end-user as `Customer` |
| **03** | `POST /auth/register` (Customer 2) | `201` | Registered second end-user |
| **04** | `POST /auth/register` (`"role": "Admin"`) | `403` | Blocked self-registration as `Admin` |
| **05** | `POST /auth/register` (Duplicate email) | `409` | Prevented duplicate email registration |
| **06** | `POST /auth/login` (Master Admin) | `200` | Authenticated Master Admin (`is_master_admin: true`) |
| **07** | `PUT /users/{id}/role` (`"role": "Admin"`) | `200` | Master Admin granted `Admin` access |
| **08** | `POST /auth/login` (Customer 1) | `200` | Issued Customer Bearer JWT |
| **09** | `POST /auth/login` (Promoted Admin) | `200` | Issued Promoted Admin Bearer JWT |
| **10** | `GET /users/me` (Customer 1) | `200` | Returned profile + `Cache-Control: no-store` |
| **11** | `PUT /users/me` (Update name) | `200` | Updated profile name cleanly |
| **11b** | `PUT /users/me` (`"role": "Admin"`) | `403` | Blocked self-privilege escalation |
| **12** | `POST /tickets` (Customer 1) | `201` | Created ticket with `Open` status & `created_date` |
| **13** | `POST /tickets` (Priority `"Critical"`) | `400` | Rejected invalid priority |
| **14** | `GET /tickets` (Customer 1) | `200` | Returned only Customer's own tickets |
| **15** | `GET /tickets` (Admin) | `200` | Returned all system tickets |
| **16** | `PUT /tickets/{id}` (Customer 1) | `403` | Blocked Customer modification |
| **17** | `PUT /tickets/{id}` (Admin assign & update) | `200` | Assigned Admin (`assigned_to_id`), set `status: "In Progress"`, `priority: "Medium"` |
| **18** | `PUT /users/{id}/role` (`"role": "Customer"`) | `200` | Master Admin revoked Admin access back to `Customer` |
| **19** | `DELETE /tickets/{id}` (Master Admin) | `200` | Deleted ticket cleanly |
| **20** | `GET /tickets/{id}` (Post-delete check) | `404` | Confirmed deleted ticket no longer exists |

---

## 4. Live Browser UI Verification

Verified directly on **`https://data-logics-assement-1.onrender.com/`**:
- **My Profile Modal:** Verified `My Profile` button in header and `My User Profile` modal displaying `User ID: #1`, `Role: Master Admin`, `Member Since`, `Tickets Created`, `Tickets Assigned`, editable Name/Email, and optional password change fields.
- **Dashboard & Ticket Lifecycle:** Confirmed Customer-only Register tab, ticket creation, Admin assignment via `Manage Ticket`, status update to `In Progress`, and ticket deletion.

![Live Render My User Profile Modal](docs/screenshots/live_render_profile_modal.png)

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
