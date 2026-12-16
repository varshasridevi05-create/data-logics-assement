# Service Ticket Management System — Submission & Implementation Report (Section 10)

- **Submitted To:** `manjuhr@datalogicsindia.com` (Backend Team)
- **CC:** `vijaydinesh@datalogicsindia.com` (HR)
- **Submitted By:** Varsha

---

## Section 10 — All 5 Required Submission Deliverables

### 1. GitHub Repository Link & Live Deployed Website
- **GitHub Repository (Public):** https://github.com/varshasridevi05-create/data-logics-assement
- **Live Website & API (Render):** https://data-logics-assement-1.onrender.com/

### 2. Database Schema / SQL File
- **File:** `database/schema.sql`
- Defines the relational `users` and `tickets` tables, `ENUM` constraints (`role`, `priority`, `status`), primary/foreign keys (`ON DELETE CASCADE` on creator `user_id`, `ON DELETE SET NULL` on `assigned_to_id`), unique email constraint, and query indexes (`idx_users_email`, `idx_tickets_user_id`, `idx_tickets_assigned_to`, `idx_tickets_status`, `idx_tickets_priority`).

### 3. README Overview (`README.md`)
- **File:** `README.md`
- Documents the high-level project overview, layered architecture, live website URL, Customer / Admin / Master Admin role matrix, REST API endpoint summary, and environment-variable security model.

### 4. Postman Collection & API Testing Screenshots
- **Postman Collection:** `postman/Service_Ticket_Management_System.postman_collection.json` (19 end-to-end requests with test scripts for automatic token and ID capture).
- **Verification Report & Captures:** `VERIFICATION_REPORT.md` and `docs/screenshots/` (`01_health_check.jpg` – `05_duplicate_email_409.jpg`, `live_render_dashboard.png`, `live_render_profile_modal.png`).

### 5. Detailed Explanation of the Project and Implementation

#### 5.1 Project Objective
The **Service Ticket Management System** is a full-stack Python web application and REST API designed to manage customer support tickets securely from creation to resolution. End users register and raise support tickets, Administrators triage, assign, and update ticket statuses, and a single Master Admin governs Admin role access.

#### 5.2 Modular Project Architecture
The codebase uses Flask's application-factory pattern (`create_app()` in `app/__init__.py`) organized into focused modules:
- **`app/config.py`**: Loads runtime configuration (`DATABASE_URL`, `JWT_SECRET_KEY`, `JWT_EXPIRATION_HOURS`, `MASTER_ADMIN_*`, `MAX_CONTENT_LENGTH = 1 MB`, `SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}`) from environment variables via `python-dotenv`, with zero hardcoded secrets in Git.
- **`app/extensions.py` & `app/models.py`**: Defines the SQLAlchemy ORM `User` and `Ticket` models with `VALID_ROLES` (`Customer`, `Admin`), `VALID_PRIORITIES` (`Low`, `Medium`, `High`), and `VALID_STATUSES` (`Open`, `In Progress`, `Closed`).
- **`app/auth.py`**: Implements HS256 JWT generation (`generate_token`), verification (`decode_token`), and the `@token_required(roles=..., master_only=...)` decorator.
- **`app/validators.py`**: Provides `get_json_body()`, `validate_non_empty_str()`, `validate_email()`, and `validate_enum()` for strict input normalization and validation.
- **`app/routes/auth_routes.py`**: Implements `POST /auth/register` (Customer-only public signup; rejects `"role": "Admin"` with `403` and duplicate emails with `409`) and `POST /auth/login` (verifies Werkzeug password hashes and issues Bearer JWTs).
- **`app/routes/user_routes.py`**: Implements User Profile (`GET /users/me` returning profile + ticket counts, `PUT /users/me` updating name, email, or password while blocking role self-escalation with `403`), Admin user listing (`GET /users`), and Master Admin role governance (`PUT /users/{id}/role` to grant or revoke Admin access).
- **`app/routes/ticket_routes.py`**: Implements `POST /tickets`, `GET /tickets` (scoped to own tickets for Customers, all tickets for Admins, with `?status=`, `?priority=`, and `?assigned_to_id=` filters), `GET /tickets/{id}`, `PUT /tickets/{id}` (Admin updates + `_resolve_assignee` validation ensuring tickets are assigned only to Admin users), and `DELETE /tickets/{id}` (Admin-only).
- **`app/templates/index.html`, `app/static/styles.css`, `app/static/app.js`**: Implements the responsive **ServiceDesk** web portal served at `GET /` (while API clients receive JSON health data at `GET /` and `GET /api/health`).

#### 5.3 Security, Error Handling & Data Integrity
- **Password & Token Security:** Passwords are hashed using `Werkzeug` (`generate_password_hash` / `check_password_hash`) and never returned in API responses. Expired or invalid JWTs return `401 Unauthorized`.
- **HTTP Security Headers:** `register_security_headers()` attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Cache-Control: no-store` on `/auth/*`, `/users/*`, and `/tickets*`.
- **Centralized Error Handling:** `register_error_handlers()` maps `ValidationError` (`400`), `HTTPException` (`404`/`405`), `IntegrityError` (`409`), and unexpected exceptions (`500` with `db.session.rollback()`) to uniform JSON responses.
- **Schema Evolution & Bootstrap:** On startup, `create_app()` runs `db.create_all()`, `ensure_schema_columns()` (safely adding `is_master_admin` and `assigned_to_id` if upgrading an existing database), and `bootstrap_master_admin()` (seeding the Master Admin from environment variables).

#### 5.4 Verification & Deployment
- **Automated Testing:** `pytest tests -v` passes **`8 passed in 15.64s`** (`tests/test_api.py`), covering health/UI assets, Customer-only registration, duplicate email `409`, Master Admin grant/revoke, JWT validation, ticket CRUD & assignment, invalid inputs, User Profile (`GET/PUT /users/me`), and HTTP security headers.
- **Live Cloud Deployment & E2E Proof:** Deployed on Render with **Gunicorn** (`gunicorn run:app`) at `https://data-logics-assement-1.onrender.com/`, passing **`21/21` live API E2E checks** (`14s`), **19-step Postman collection replay**, and live browser UI verification.
- **Repository Hygiene:** `.gitignore` excludes all dot-files, dot-folders, virtual environments, caches, and local databases (`CLEAN_NO_SECRETS_IN_REPO`).
