# Service Ticket Management System

A RESTful Service Ticket Management System built with **Python**, **Flask**, **SQLAlchemy ORM**, and **JWT Authentication**. Customers can register, log in, create service tickets, and view/track their own tickets. Admin users can view, update, change status on, and delete all customer tickets.

---

## Project Structure

```text
service-ticket-management-system/
├── app/
│   ├── __init__.py          # Flask app factory, DB init, JSON error handlers
│   ├── auth.py              # JWT token creation, verification & role decorators
│   ├── config.py            # Environment-driven configuration (.env)
│   ├── extensions.py        # SQLAlchemy instance
│   ├── models.py            # User & Ticket ORM models and allowed enums
│   ├── validators.py        # Request JSON, email, string & enum validation
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth_routes.py   # POST /auth/register, POST /auth/login
│   │   └── ticket_routes.py # Ticket CRUD endpoints (/tickets, /tickets/<id>)
│   ├── static/
│   │   ├── app.js           # Frontend auth, ticket creation & admin management logic
│   │   └── styles.css       # Design tokens & responsive styles
│   └── templates/
│       └── index.html       # Web portal UI (Sign In, Register, Raise & Manage Tickets)
├── database/
│   └── schema.sql           # Relational SQL schema (MySQL-ready)
├── postman/
│   └── Service_Ticket_Management_System.postman_collection.json
├── tests/
│   └── test_api.py          # Automated pytest suite covering all requirements
├── .env.example             # Sample environment configuration (no secrets)
├── .gitignore               # Excludes .env, venv, local DBs, cache files
├── requirements.txt         # Python dependencies
├── run.py                   # Application entrypoint
└── README.md
```

---

## Technologies Used

- **Python 3** & **Flask**
- **SQLAlchemy ORM** (`Flask-SQLAlchemy`)
- **Database**: SQLite (default for instant local run) or **MySQL** via `PyMySQL`
- **JWT Authentication** (`PyJWT`) with Werkzeug password hashing (`scrypt`/`pbkdf2`)
- **pytest** for automated API testing
- **Postman** collection (`postman/Service_Ticket_Management_System.postman_collection.json`)

---

## Setup & Installation

### 1. Create and activate a virtual environment

```bash
python -m venv .venv
```

- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env` and update the values (never commit `.env` to Git):

```bash
cp .env.example .env
```

Environment variables:
- `FLASK_ENV`: `development` or `production`
- `PORT`: Server port (default `5000`)
- `JWT_SECRET_KEY`: Secret key used to sign JWT tokens
- `JWT_EXPIRATION_HOURS`: Token expiry duration in hours (default `24`)
- `DATABASE_URL`:
  - SQLite (default): `sqlite:///service_tickets.db`
  - MySQL: `mysql+pymysql://<user>:<password>@localhost:3306/service_ticket_db`

If using MySQL, create the schema first with `database/schema.sql`:

```bash
mysql -u root -p < database/schema.sql
```

### 4. Run the application

```bash
python run.py
```

The API and web portal start at `http://127.0.0.1:5000`.

- **Web Frontend UI**: Open `http://127.0.0.1:5000/` in your browser to register, sign in, raise service tickets as a Customer, or manage/update/delete all tickets as an Admin.
- **API Health Check**: `GET http://127.0.0.1:5000/api/health` (or `GET /` with `Accept: application/json`).

---

## API Endpoints

| Method | Endpoint | Access | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Service health check & endpoint overview |
| `POST` | `/auth/register` | Public | Register a new `Customer` or `Admin` user |
| `POST` | `/auth/login` | Public | Authenticate with email/password and get JWT |
| `POST` | `/tickets` | Customer, Admin | Create a new service ticket |
| `GET` | `/tickets` | Customer, Admin | View tickets (`Customer`: own only, `Admin`: all; supports `?status=` & `?priority=`) |
| `GET` | `/tickets/{id}` | Customer (own), Admin | View single ticket details |
| `PUT` | `/tickets/{id}` | Admin only | Update ticket details, priority, or status |
| `DELETE` | `/tickets/{id}` | Admin only | Delete a ticket |

### Ticket Fields & Allowed Values
- **Ticket ID**: Auto-generated integer (`ticket_id` / `id`)
- **Customer Name**: `customer_name` (defaults to logged-in user's name if omitted)
- **Email**: `email` (defaults to logged-in user's email if omitted)
- **Subject**: `subject` (required)
- **Description**: `description` (required)
- **Priority**: `Low`, `Medium` (default), `High`
- **Status**: `Open` (default), `In Progress`, `Closed`
- **Created Date**: `created_date` (UTC ISO-8601 timestamp)

---

## Testing

### Run Automated Tests (`pytest`)

```bash
pytest -v
```

### Test with Postman

1. Open **Postman** and click **Import**.
2. Select `postman/Service_Ticket_Management_System.postman_collection.json`.
3. Ensure the server is running (`python run.py`) on `http://127.0.0.1:5000`.
4. Run requests in order (`01` through `14`); login requests automatically save `customer_token` and `admin_token` into collection variables, and ticket creation saves `ticket_id`.
