# Service Ticket Management System

A full-stack, role-based **Service Ticket Management System** built with **Python**, **Flask**, **SQLAlchemy ORM**, and **JWT Authentication**. The platform streamlines customer support workflows from ticket submission through assignment, triage, and resolution.

**Live Application Website:** https://data-logics-assement-1.onrender.com/



## High-Level Overview

The application connects a responsive web portal and RESTful API backend to a relational database (`SQLite` or `MySQL`). Every user action is authenticated using signed **JSON Web Tokens (JWT)** and governed by strict role-based access control (**Customer**, **Admin**, and a single **Master Admin**).

### Architecture

- **Web Portal (`app/templates/`, `app/static/`):** Single-page interface served at `/` where end users register and log in to raise tickets, Admins assign and resolve tickets, and the Master Admin manages Admin role access.
- **API Layer (`app/routes/`):** Modular Flask blueprints (`auth_routes`, `ticket_routes`, `user_routes`) handling registration, authentication, ticket lifecycle operations, assignment, and role governance.
- **Security & Auth (`app/auth.py`, `app/validators.py`):** Passwords are stored exclusively as cryptographic hashes (`Werkzeug`), JWTs carry signed identity and role claims, and centralized validators enforce input integrity and proper HTTP status codes (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `500`).
- **Data Layer (`app/models.py`, `database/schema.sql`):** SQLAlchemy ORM models (`User`, `Ticket`) backed by environment-configured database credentials (`DATABASE_URL`).

---

## Roles & Governance

| Role | Capabilities |
| :--- | :--- |
| **Customer (End User)** | Self-registers via `POST /auth/register`, logs in, raises service tickets, views own tickets, and tracks status and assigned Admin. Public self-registration is strictly limited to Customer accounts. |
| **Admin** | Views all customer tickets, filters by status/priority/assignee, assigns tickets to an Admin, updates ticket details and status (`Open`, `In Progress`, `Closed`), and deletes tickets. |
| **Master Admin** | Single protected administrator configured via environment variables. Holds exclusive authority to **grant** Admin access to a Customer or **revoke** Admin access back to Customer (`PUT /users/{id}/role`). |

---

## Ticket Data Model & Assignment

Each ticket stores:
- **Ticket ID** (auto-generated primary key)
- **Customer Name** & **Email**
- **Subject** & **Description**
- **Priority** (`Low`, `Medium`, `High`)
- **Status** (`Open`, `In Progress`, `Closed`)
- **Assigned To** (optional reference to an Admin user)
- **Created Date** (UTC ISO-8601 timestamp)

---

## API Endpoints Summary

| Method | Endpoint | Access | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Serves the Web Portal (browsers) or JSON status (API clients) |
| `GET` | `/api/health` | Public | Service health check & endpoint directory |
| `POST` | `/auth/register` | Public | End-user (Customer) registration |
| `POST` | `/auth/login` | Public | Authenticate and receive a Bearer JWT token |
| `POST` | `/tickets` | Customer, Admin | Create a new service ticket |
| `GET` | `/tickets` | Customer, Admin | List own tickets (Customer) or all tickets (Admin) with filters |
| `GET` | `/tickets/{id}` | Customer (own), Admin | View full ticket details |
| `PUT` | `/tickets/{id}` | Admin | Update details, priority, status, or assign ticket to an Admin |
| `DELETE` | `/tickets/{id}` | Admin | Delete a ticket |
| `GET` | `/users/me` | Customer, Admin | View own user profile and ticket statistics |
| `PUT` | `/users/me` | Customer, Admin | Update own name, email, or password (role locked) |
| `GET` | `/users` | Admin | List users (filterable by `?role=Admin` or `Customer`) |
| `PUT` | `/users/{id}/role` | Master Admin only | Grant or revoke Admin access (`{"role": "Admin" \| "Customer"}`) |

---

## Security & Repository Hygiene

- Sensitive credentials (`JWT_SECRET_KEY`, `DATABASE_URL`, `MASTER_ADMIN_EMAIL`, `MASTER_ADMIN_PASSWORD`) are read strictly from environment variables and never stored in source control.
- All environment files, local virtual environments, caches, and dot-folders are excluded via `.gitignore`.
- Automated verification is provided in `tests/test_api.py` (`pytest`), and an importable API suite is included in `postman/Service_Ticket_Management_System.postman_collection.json`.
