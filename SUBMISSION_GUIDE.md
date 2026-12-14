# Interview Assessment Submission Guide & Project Explanation

Use this guide when submitting your assessment. All deliverables are organized inside this folder (`Documents\data logics assement`).

---

## 1. Brief Explanation of the Project & Implementation

**Project:** Service Ticket Management System (REST API)

**Architecture & Implementation Summary:**
- **Framework & ORM:** Built with **Python** and **Flask** using a modular application-factory structure (`app/__init__.py`, `app/models.py`, `app/routes/`, `app/validators.py`, `app/auth.py`, `app/config.py`, `app/templates/`, `app/static/`) backed by **SQLAlchemy ORM**.
- **Web Frontend UI:** Includes a responsive browser portal at `GET /` (`app/templates/index.html`, `app/static/styles.css`, `app/static/app.js`) so users can register, sign in, raise service tickets, filter by status/priority, and manage/update/delete tickets according to their role.
- **Database:** Supports **MySQL** (via `PyMySQL` and `database/schema.sql`) and **SQLite** (default zero-setup fallback) configured via the `DATABASE_URL` environment variable in `.env`.
- **Authentication & Security:** Passwords are securely hashed with Werkzeug (`generate_password_hash` / `check_password_hash`). Successful login (`POST /auth/login`) returns a signed **HS256 JWT** (`PyJWT`) carrying user ID and role claims. Protected routes validate `Authorization: Bearer <token>` via the `@token_required` decorator.
- **Role-Based Access Control (RBAC):**
  - **Customer:** Can register, log in, create service tickets, and view only their own tickets and ticket statuses (`GET /tickets`, `GET /tickets/{id}`). Attempts to view other customers' tickets, update tickets, or delete tickets return `403 Forbidden`.
  - **Admin:** Can view all customer tickets (with optional `?status=` and `?priority=` filters), update ticket details/priority/status (`PUT /tickets/{id}`), and delete tickets (`DELETE /tickets/{id}`).
- **Validation & Error Handling:** Strict request validation checks JSON body structure, required fields, email format, password length, duplicate email prevention (`409 Conflict`), and allowed `Priority` (`Low`, `Medium`, `High`) and `Status` (`Open`, `In Progress`, `Closed`) values, returning consistent JSON errors with proper HTTP status codes (`400`, `401`, `403`, `404`, `409`, `500`).

---

## 2. Included Submission Files

1. **Complete Source Code:** `app/`, `run.py`, `requirements.txt`, `.env.example`, `.gitignore`
2. **Database Schema (SQL file):** `database/schema.sql`
3. **README with Setup & Execution Steps:** `README.md`
4. **Postman Collection:** `postman/Service_Ticket_Management_System.postman_collection.json`
5. **Automated Test Suite & Test Output:** `tests/test_api.py` and `TEST_RESULTS.txt`

---

## 3. How to Push to GitHub (to get your GitHub Repository Link)

A local Git repository is already initialized and committed in this folder (with `.env` and `.venv` safely excluded by `.gitignore`). To publish it to your GitHub account:

1. Create a new empty repository on GitHub (e.g., `service-ticket-management-system`) without initializing a README.
2. Open PowerShell in this folder and run:
   ```powershell
   git branch -M main
   git remote add origin https://github.com/<YOUR_USERNAME>/service-ticket-management-system.git
   git push -u origin main
   ```
3. Copy your GitHub repository URL (`https://github.com/<YOUR_USERNAME>/service-ticket-management-system`) to share in your submission.
