# PulseFit — Smart Gym Management & Fitness Tracking System

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1.3-000000?logo=flask&logoColor=white)
![Oracle SQL](https://img.shields.io/badge/Oracle_Database-python--oracledb-F80000?logo=oracle&logoColor=white)
![Chart.js](https://img.shields.io/badge/Charts-Chart.js_4-FF6384?logo=chartdotjs&logoColor=white)
![UI](https://img.shields.io/badge/UI-Dark_Neumorphism-A3FF5C?labelColor=20242B)
![Mode](https://img.shields.io/badge/Includes-Demo_Mode-FACC15?labelColor=20242B)

A full-stack **Smart Gym Management and Fitness Tracking System** designed with a tactile **Dark Neumorphism (Soft UI)** dashboard and subtle neon-green accents (`#A3FF5C`). It helps gym administrators manage members, trainers, memberships, workout plans, BMI/fitness progress, attendance, payments, and visual analytics — powered by **Python Flask** and **Oracle Database (`python-oracledb`)**, with a separate **in-memory Demo Mode** so anyone can explore the app immediately without configuring Oracle.

---

## Project Overview

PulseFit replaces spreadsheets and disconnected gym registers with a single responsive web application. It supports two strictly separated operating modes:

- **Oracle Database Mode (Production / Live):** Connects to Oracle Database (11g XE through 23ai Free) via `python-oracledb` connection pooling, normalized relational tables, sequences, triggers, indexes, and parameterized SQL queries. No SQLite, MySQL, MongoDB, or Firebase is used.
- **Demo Mode (Instant Exploration):** When Oracle isn't configured yet, users can sign in with the dedicated demo account (`demo` / `Demo@123`). Each demo login receives an isolated, in-memory Python dataset that resets on sign-out and never reads or writes Oracle records.

---

## Key Features

- **Admin Authentication & Security**
  - PBKDF2-SHA256 password hashing (`Werkzeug`), session rotation on login, HTTP-only `Lax` session cookies, CSRF token validation on every `POST` request, security response headers, and parameterized Oracle SQL bind variables.
  - Friendly login screen with **Try Demo Account** autofill button (never auto-submits) and clear **DEMO MODE** badges across the UI when active.
- **Admin Dashboard**
  - Welcome header with live date, global member search bar, quick-alert notification popover, and 6 KPI cards: Total Members, Active Memberships, Total Trainers, Today's Attendance, Monthly Revenue, and Expired Memberships.
  - 4 interactive Chart.js charts: Monthly Revenue, Membership Distribution, Attendance Trends, and Member Growth.
  - Panels for Recent Member Registrations, Today's Attendance, and Upcoming Membership Expirations (next 30 days).
- **Member Management (`/members`)**
  - Full CRUD (add, edit, delete) with search by name/email/phone and filters by gender and status.
  - Displays each member's latest membership plan and active assigned trainer.
- **Trainer Management (`/trainers`)**
  - Raised neumorphic **Trainer Profile Cards** showing avatar initials, specialization, experience, certification, contact details, active client count, and status.
  - Full trainer CRUD plus member-to-trainer assignment management.
- **Membership Management (`/memberships`)**
  - Four membership tiers: Monthly, Quarterly, Half-Yearly, and Yearly (editable pricing, description, and features).
  - Automatic expiry date calculation (`add_months`), atomic signup/renewal payment recording, cancellation, status filters, and 30-day upcoming expiration alerts.
- **Workout Management (`/workouts`)**
  - Create, edit, and delete workout plans with goal, difficulty level, duration (weeks), and lead trainer.
  - Add/remove exercises (target muscle, sets, reps, duration, rest time, coaching notes) and assign routines to members.
- **Fitness Tracking (`/fitness`)**
  - Log weight (kg), height (cm), and optional body fat (%) with automatic server-side **BMI calculation** and live client-side BMI preview.
  - Previous vs. current comparison KPIs, BMI category badges, weight/BMI line charts, and full measurement history.
- **Attendance Management (`/attendance`)**
  - Quick check-in and check-out controls with daily/all-history views and search filters.
  - **Duplicate daily check-in prevention** enforced at both the application layer and Oracle `UNIQUE (member_id, attendance_date)` constraint.
  - CSV report export (`/attendance/export`).
- **Payment Management (`/payments`)**
  - Record Paid, Pending, or Refunded payments linked optionally to memberships (auto-fills plan price).
  - Mark pending invoices as Paid, filter by status/method/search, view Monthly Revenue Summary, and export CSV reports (`/payments/export`).
- **Reports & Analytics (`/reports`)**
  - Interactive Chart.js dashboards for monthly revenue, monthly attendance, active vs. expired memberships, member registration trends, and individual member weight/BMI progress with live member switching.
- **System Settings Modal & Health Check**
  - Sidebar **Settings** modal displaying theme, session mode, signed-in account, currency symbol, DB engine, and security summary.
  - `/api/health` endpoint reporting Oracle connectivity and configuration status without exposing credentials.

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | HTML5, CSS3 (Custom Dark Neumorphism Design System), Vanilla JavaScript |
| **UI Assets** | Chart.js 4.4.4, Font Awesome 6.5.2, Google Fonts (`Inter`, `Space Grotesk`) |
| **Backend** | Python 3.10+, Flask 3.1.3, Werkzeug 3.1.8, `python-dotenv` 1.0.1 |
| **Database** | Oracle Database (11g XE / 12c / 18c / 19c / 21c / 23ai Free) via `python-oracledb` |
| **Demo Mode** | Isolated in-memory Python data structures (`demo_data.py`) — no external DB |

---

## Project Architecture

```mermaid
flowchart LR
    Browser["Browser (HTML5 / CSS3 / JS / Chart.js)"] -->|HTTP + CSRF| Flask["Flask Server (app.py)"]
    Flask --> Config["Environment Config (config.py + .env)"]
    Flask -->|Standard Admin Login| OraclePool["python-oracledb Pool (database.py)"]
    OraclePool --> OracleDB["Oracle SQL Database (12 Tables)"]
    Flask -->|Demo Login only| DemoStore["Isolated In-Memory Store (demo_data.py)"]
```

- Every route validates CSRF tokens and enforces authentication via `@login_required`.
- When `session["is_demo"]` is `True`, routes exclusively use `demo_data.py` and never call `database.py`.
- When logged in with an Oracle admin account, routes execute parameterized SQL through `database.py` with atomic commit/rollback transactions.

---

## Folder Structure

```text
smart-gym-management/
├── app.py                  # Main Flask app, auth, CSRF, routes, APIs, CSV exports
├── config.py               # Loads Flask, currency, and Oracle settings from .env
├── database.py             # python-oracledb connection pool, transactions & error helpers
├── database.sql            # Oracle schema (12 tables, sequences, triggers, indexes, seed data)
├── demo_data.py            # Isolated in-memory Demo Mode auth and sample gym dataset
├── requirements.txt        # Python dependencies
├── .env.example            # Safe template for environment variables (copy to .env)
├── .gitignore              # Excludes venv, __pycache__, .env, local DBs, IDE & OS files
├── README.md               # Project documentation
├── templates/
│   ├── base.html           # Shared sidebar, topbar search, alerts, settings modal
│   ├── login.html          # Neumorphic login page + Try Demo Account autofill
│   ├── dashboard.html      # KPI cards, 4 charts, registrations, attendance & expirations
│   ├── members.html        # Member CRUD table, search/filter & modals
│   ├── trainers.html       # Trainer profile cards, CRUD & assignments
│   ├── memberships.html    # Plan cards, subscriptions, renewals & upcoming alerts
│   ├── workouts.html       # Workout plans, exercises & member routine assignments
│   ├── fitness.html        # Weight/BMI tracking, live preview & trend charts
│   ├── attendance.html     # Check-in/check-out log, duplicate guard & CSV export
│   ├── payments.html       # Billing history, monthly summary & CSV export
│   └── reports.html        # Full analytics dashboard with live member switcher
└── static/
    ├── css/
    │   └── style.css       # Reusable Dark Neumorphism CSS variables & responsive layout
    ├── js/
    │   ├── main.js         # Sidebar drawer, modals, notifications, BMI preview, health pill
    │   └── charts.js       # Chart.js renderers styled for the dark neumorphic theme
    └── images/
        └── logo.svg        # PulseFit vector logo emblem
```

---

## Installation Instructions

### Prerequisites

- **Python 3.10+** — [python.org/downloads](https://www.python.org/downloads/)
- **Git** — [git-scm.com](https://git-scm.com/)
- *(Optional for live DB mode)* **Oracle Database 23ai Free** or **21c XE** (or Docker Desktop to run Oracle Free).

### 1. Clone the Repository

```bash
git clone https://github.com/alok20060/gym_management.git
cd gym_management
```

### 2. Create a Virtual Environment & Install Dependencies

```bash
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

---

## Environment Variable Configuration

Copy `.env.example` to `.env` (never commit `.env` to Git):

```bash
# Windows (PowerShell)
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

Update `.env` with your values:

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `FLASK_SECRET_KEY` | Long random key for persistent Flask sessions | `replace-with-random-string` |
| `FLASK_DEBUG` | Enable Flask debug mode (keep `False` in prod) | `False` |
| `SESSION_COOKIE_SECURE` | Send session cookies over HTTPS only | `False` (local HTTP) |
| `CURRENCY_SYMBOL` | Currency symbol shown across UI & charts | `$` (or `₹`, `€`, `£`) |
| `PORT` | Optional server port (supported in `app.py`) | `5000` |
| `ORACLE_USER` | Dedicated Oracle schema username | `smartgym` |
| `ORACLE_PASSWORD` | Password for your Oracle user | *(set securely in `.env`)* |
| `ORACLE_DSN` | Oracle Easy Connect DSN | `localhost:1521/XEPDB1` or `localhost:1521/FREEPDB1` |
| `ORACLE_POOL_MIN` | Minimum Oracle pool connections | `1` |
| `ORACLE_POOL_MAX` | Maximum Oracle pool connections | `5` |
| `ORACLE_POOL_INCREMENT` | Pool growth increment | `1` |
| `ORACLE_CLIENT_LIB_DIR` | Optional Instant Client path (Thick mode for 11g) | *(leave blank for Thin mode)* |

---

## Database Configuration & Setup (Oracle SQL)

> You can skip this section if you only want to explore **Demo Mode**.

### 1. Start Oracle Database

If using Docker with Oracle Database Free:

```bash
docker run -d --name oracle-free \
  -p 1521:1521 \
  -e ORACLE_PWD=YourStrongPwd123 \
  container-registry.oracle.com/database/free:latest
```

### 2. Create a Dedicated Application User

Connect as `SYS as SYSDBA` in SQL\*Plus or SQL Developer:

```sql
ALTER SESSION SET CONTAINER = XEPDB1;  -- Use FREEPDB1 for Oracle 23ai Free

CREATE USER smartgym IDENTIFIED BY "StrongPasswordHere";
GRANT CONNECT, RESOURCE, CREATE VIEW, CREATE TRIGGER, CREATE SEQUENCE TO smartgym;
ALTER USER smartgym QUOTA UNLIMITED ON USERS;
```

### 3. Run `database.sql`

Creates all **12 normalized tables** (`ADMINS`, `MEMBERS`, `TRAINERS`, `MEMBERSHIP_PLANS`, `MEMBERSHIPS`, `TRAINER_ASSIGNMENTS`, `WORKOUT_PLANS`, `EXERCISES`, `MEMBER_WORKOUT_PLANS`, `FITNESS_PROGRESS`, `ATTENDANCE`, `PAYMENTS`), 12 sequences, 12 `BEFORE INSERT` triggers, 20 indexes, foreign keys, `CHECK`/`UNIQUE` constraints, and 130 sample `INSERT` statements using relative `SYSDATE` dates.

**SQL\*Plus:**

```bash
sqlplus smartgym/StrongPasswordHere@localhost:1521/XEPDB1
@database.sql
```

**Oracle SQL Developer:** Open `database.sql`, connect as `smartgym`, and press **F5** (*Run Script*).

---

## Running the Application

```bash
python app.py
```

By default the app runs at `http://127.0.0.1:5000`. To run on a different port (for example, `5050`):

```powershell
# Windows PowerShell
$env:PORT="5050"
python app.py
```

```bash
# macOS / Linux
PORT=5050 python app.py
```

### Login Credentials

| Mode | Username | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Demo Mode** | `demo` | `Demo@123` | No Oracle required; click **Try Demo Account** to autofill |
| **Oracle Seeded Admin** | `admin` | `Admin@123` | Inserted by `database.sql` — change immediately in production |

To generate a new PBKDF2-SHA256 hash for the Oracle admin password:

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('NewStrongPassword!', method='pbkdf2:sha256'))"
```

---

## Screenshots

> Add real screenshots to `static/images/screenshots/` and replace the placeholders below.

| Page | Preview |
| :--- | :--- |
| **Login Page (Dark Neumorphism + Demo Button)** | `![Login Page](static/images/screenshots/login.png)` *(Placeholder)* |
| **Admin Dashboard & Charts** | `![Dashboard](static/images/screenshots/dashboard.png)` *(Placeholder)* |
| **Trainer Profile Cards** | `![Trainers](static/images/screenshots/trainers.png)` *(Placeholder)* |
| **Fitness Tracking & BMI Charts** | `![Fitness Tracking](static/images/screenshots/fitness.png)` *(Placeholder)* |
| **Reports & Analytics** | `![Reports](static/images/screenshots/reports.png)` *(Placeholder)* |

---

## Future Improvements

- Member self-service portal for viewing assigned workouts, attendance, and BMI progress.
- Automated email/SMS renewal reminders for expiring memberships and pending invoices.
- Admin account management UI (create staff accounts, change passwords in-app).
- PDF invoice/receipt generation and downloadable monthly summary PDFs.
- QR code-based fast check-in at the gym front desk.
- Docker Compose configuration bundling Flask + Oracle Database Free for one-command startup.
- Automated unit/integration test suite with GitHub Actions CI.

---

## Author & Repository

- **Author:** Alok (`alok20060`)
- **GitHub Repository:** https://github.com/alok20060/gym_management
