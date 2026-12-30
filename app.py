"""
Smart Gym Management and Fitness Tracking System
Main Flask Application — Oracle Database backend via python-oracledb.
"""

from __future__ import annotations

import atexit
import calendar
import csv
import io
import logging
import re
import secrets
from datetime import date, datetime, timedelta
from functools import wraps
from typing import Any

import oracledb
from flask import (
    Flask,
    Response,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash

from config import Config
import database as db
import demo_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

if Config.USING_EPHEMERAL_SECRET:
    logger.warning(
        "FLASK_SECRET_KEY is not set; using an ephemeral key. Set FLASK_SECRET_KEY in .env for persistent sessions."
    )

atexit.register(db.close_pool)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-\s()]{7,20}$")
ALLOWED_GENDERS = {"Male", "Female", "Other"}
ALLOWED_MEMBER_STATUS = {"Active", "Inactive"}
ALLOWED_TRAINER_STATUS = {"Active", "On Leave", "Inactive"}
ALLOWED_DIFFICULTIES = {"Beginner", "Intermediate", "Advanced"}
ALLOWED_PAYMENT_METHODS = {"Cash", "Card", "UPI", "Bank Transfer", "Online"}
ALLOWED_PAYMENT_STATUS = {"Paid", "Pending", "Refunded"}
ALLOWED_PLAN_DURATIONS = {1, 3, 6, 12}


# =====================================================================
# Utility Helpers
# =====================================================================

def add_months(start: date, months: int) -> date:
    """Return a date shifted forward by `months` calendar months."""
    total_months = start.month - 1 + months
    year = start.year + total_months // 12
    month = total_months % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def parse_date(value: str | None, fallback: date | None = None) -> date | None:
    """Parse YYYY-MM-DD strings safely."""
    if not value:
        return fallback
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_int(value: str | None, min_val: int | None = None, max_val: int | None = None) -> int | None:
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    if min_val is not None and num < min_val:
        return None
    if max_val is not None and num > max_val:
        return None
    return num


def parse_float(value: str | None, min_val: float | None = None, max_val: float | None = None) -> float | None:
    try:
        num = float(str(value).strip())
    except (TypeError, ValueError):
        return None
    if min_val is not None and num < min_val:
        return None
    if max_val is not None and num > max_val:
        return None
    return num


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    height_m = height_cm / 100.0
    return round(weight_kg / (height_m * height_m), 2)


def bmi_category(bmi: float | None) -> tuple[str, str]:
    """Return (label, badge_class) for a BMI value."""
    if bmi is None:
        return "N/A", "badge-muted"
    if bmi < 18.5:
        return "Underweight", "badge-info"
    if bmi < 25.0:
        return "Normal", "badge-success"
    if bmi < 30.0:
        return "Overweight", "badge-warning"
    return "Obese", "badge-danger"


def month_keys_last_n(n: int = 6) -> list[tuple[str, str]]:
    """Return [(YYYY-MM, 'Mon YY'), ...] for the last N months including current."""
    today = date.today().replace(day=1)
    result: list[tuple[str, str]] = []
    for offset in range(n - 1, -1, -1):
        d = add_months(today, -offset)
        result.append((d.strftime("%Y-%m"), d.strftime("%b %y")))
    return result


def sync_expired_memberships() -> None:
    """Mark Active memberships past their end_date as Expired."""
    try:
        db.execute(
            """
            UPDATE memberships
            SET status = 'Expired'
            WHERE status = 'Active' AND TRUNC(end_date) < TRUNC(SYSDATE)
            """
        )
    except Exception:
        # Silently skip during read-only view fallback error handling
        pass


# =====================================================================
# Security, CSRF & Template Context
# =====================================================================

def get_csrf_token() -> str:
    token = session.get(Config.CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[Config.CSRF_SESSION_KEY] = token
    return token


@app.before_request
def security_checks():
    """Validate CSRF token on every state-changing POST request."""
    if request.method == "POST":
        sent_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        expected = session.get(Config.CSRF_SESSION_KEY)
        if not expected or not sent_token or not secrets.compare_digest(sent_token, expected):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Invalid or missing CSRF token."}), 403
            flash("Your session expired or the form token was invalid. Please try again.", "error")
            return redirect(request.referrer or url_for("login"))


@app.after_request
def add_security_headers(response: Response) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in to access the admin panel.", "warning")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def is_demo_session() -> bool:
    """Return True if the current logged-in session is in isolated Demo Mode."""
    return bool(session.get("is_demo") is True)


def get_demo_store() -> dict[str, Any]:
    """Return the current demo session's isolated in-memory sample store."""
    if not session.get("demo_store_id"):
        session["demo_store_id"] = demo_data.create_demo_store()
    return demo_data.get_store(session["demo_store_id"])


@app.context_processor
def inject_globals() -> dict[str, Any]:
    return {
        "csrf_token": get_csrf_token,
        "currency_symbol": Config.CURRENCY_SYMBOL,
        "is_demo": is_demo_session(),
        "current_admin": {
            "id": session.get("admin_id"),
            "username": session.get("admin_username"),
            "full_name": session.get("admin_name", "Admin"),
            "role": session.get("admin_role", "admin"),
        },
        "bmi_category": bmi_category,
        "today_iso": date.today().isoformat(),
    }


@app.template_filter("fmt_currency")
def fmt_currency(value: Any) -> str:
    try:
        return f"{Config.CURRENCY_SYMBOL}{float(value or 0):,.2f}"
    except (TypeError, ValueError):
        return f"{Config.CURRENCY_SYMBOL}0.00"


@app.template_filter("fmt_date")
def fmt_date(value: Any) -> str:
    if not value:
        return "—"
    if isinstance(value, (datetime, date)):
        return value.strftime("%Y-%m-%d")
    return str(value)


@app.template_filter("fmt_date_nice")
def fmt_date_nice(value: Any) -> str:
    if not value:
        return "—"
    if isinstance(value, (datetime, date)):
        return value.strftime("%b %d, %Y")
    return str(value)


@app.template_filter("fmt_time")
def fmt_time(value: Any) -> str:
    if not value:
        return "—"
    if isinstance(value, datetime):
        return value.strftime("%I:%M %p")
    return str(value)


# =====================================================================
# Health Check & Auth Routes
# =====================================================================

@app.route("/api/health")
def health_check():
    ok, message = db.test_connection()
    return jsonify({
        "database_connected": ok,
        "oracle_configured": Config.oracle_credentials_configured(),
        "message": message,
    }), (200 if ok else 503)


@app.route("/")
def index():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("dashboard"))

    oracle_configured = Config.oracle_credentials_configured()
    db_ok, db_msg = db.test_connection()

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        if not username or not password:
            flash("Please enter both username and password.", "error")
            return render_template(
                "login.html",
                db_ok=db_ok,
                db_msg=db_msg,
                oracle_configured=oracle_configured,
            ), 400

        # ---- Separate Demo Authentication Flow (never touches Oracle DB) ----
        if username.lower() == demo_data.DEMO_USERNAME:
            if not demo_data.verify_demo_credentials(username, password):
                flash("Invalid demo password. Click 'Try Demo Account' to autofill valid demo credentials.", "error")
                return render_template(
                    "login.html",
                    db_ok=db_ok,
                    db_msg=db_msg,
                    oracle_configured=oracle_configured,
                ), 401

            session.clear()
            session.permanent = True
            session["admin_id"] = 0
            session["admin_username"] = demo_data.DEMO_USERNAME
            session["admin_name"] = "Demo Admin"
            session["admin_role"] = "demo"
            session["is_demo"] = True
            session["demo_store_id"] = demo_data.create_demo_store()
            session[Config.CSRF_SESSION_KEY] = secrets.token_urlsafe(32)

            flash("Signed in to Demo Mode using sample data. Oracle Database is not modified.", "success")
            return redirect(url_for("dashboard"))

        # ---- Standard Oracle Database Admin Authentication ----
        if not oracle_configured:
            flash(
                "Oracle Database is not configured yet. Configure .env to use a real admin account, "
                "or click 'Try Demo Account' below to explore in Demo Mode.",
                "warning",
            )
            return render_template(
                "login.html",
                db_ok=False,
                db_msg=db_msg,
                oracle_configured=False,
            ), 503

        try:
            admin = db.fetch_one(
                """
                SELECT admin_id, username, full_name, email, password_hash, role
                FROM admins
                WHERE LOWER(username) = LOWER(:username) OR LOWER(email) = LOWER(:username)
                """,
                {"username": username},
            )
        except Exception as exc:
            flash(db.friendly_oracle_error(exc), "error")
            return render_template(
                "login.html",
                db_ok=False,
                db_msg=db.friendly_oracle_error(exc),
                oracle_configured=oracle_configured,
            ), 503

        if not admin or not check_password_hash(admin["password_hash"], password):
            flash("Invalid username or password.", "error")
            return render_template(
                "login.html",
                db_ok=db_ok,
                db_msg=db_msg,
                oracle_configured=oracle_configured,
            ), 401

        # Rotate session on login to prevent session fixation
        session.clear()
        session.permanent = True
        session["admin_id"] = int(admin["admin_id"])
        session["admin_username"] = admin["username"]
        session["admin_name"] = admin["full_name"]
        session["admin_role"] = admin["role"]
        session["is_demo"] = False
        session[Config.CSRF_SESSION_KEY] = secrets.token_urlsafe(32)

        flash(f"Welcome back, {admin['full_name']}!", "success")
        next_url = request.args.get("next") or ""
        if next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("dashboard"))

    return render_template(
        "login.html",
        db_ok=db_ok,
        db_msg=db_msg,
        oracle_configured=oracle_configured,
    )


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    if is_demo_session():
        demo_data.destroy_store(session.get("demo_store_id"))
    session.clear()
    flash("You have been logged out securely.", "success")
    return redirect(url_for("login"))


# =====================================================================
# Shared Analytics Query Builder
# =====================================================================

def fetch_analytics_payload(member_id: int | None = None) -> dict[str, Any]:
    """Fetch aggregated metrics from Oracle SQL for Chart.js visualizations."""
    months = month_keys_last_n(6)
    labels = [label for _, label in months]
    keys = [key for key, _ in months]

    # Monthly Revenue (last 6 months, Paid)
    rev_rows = db.fetch_all(
        """
        SELECT TO_CHAR(payment_date, 'YYYY-MM') AS ym, NVL(SUM(amount), 0) AS total
        FROM payments
        WHERE payment_status = 'Paid'
          AND payment_date >= ADD_MONTHS(TRUNC(SYSDATE, 'MM'), -5)
        GROUP BY TO_CHAR(payment_date, 'YYYY-MM')
        ORDER BY ym
        """
    )
    rev_map = {row["ym"]: float(row["total"]) for row in rev_rows}
    revenue_series = [round(rev_map.get(k, 0.0), 2) for k in keys]

    # Monthly Attendance (last 6 months)
    att_rows = db.fetch_all(
        """
        SELECT TO_CHAR(attendance_date, 'YYYY-MM') AS ym, COUNT(*) AS visits
        FROM attendance
        WHERE attendance_date >= ADD_MONTHS(TRUNC(SYSDATE, 'MM'), -5)
        GROUP BY TO_CHAR(attendance_date, 'YYYY-MM')
        ORDER BY ym
        """
    )
    att_map = {row["ym"]: int(row["visits"]) for row in att_rows}
    attendance_series = [att_map.get(k, 0) for k in keys]

    # Member Registration Trends (last 6 months)
    reg_rows = db.fetch_all(
        """
        SELECT TO_CHAR(joining_date, 'YYYY-MM') AS ym, COUNT(*) AS joined
        FROM members
        WHERE joining_date >= ADD_MONTHS(TRUNC(SYSDATE, 'MM'), -5)
        GROUP BY TO_CHAR(joining_date, 'YYYY-MM')
        ORDER BY ym
        """
    )
    reg_map = {row["ym"]: int(row["joined"]) for row in reg_rows}
    registration_series = [reg_map.get(k, 0) for k in keys]

    # Active vs Expired vs Cancelled Memberships
    ms_rows = db.fetch_all(
        "SELECT status, COUNT(*) AS cnt FROM memberships GROUP BY status"
    )
    ms_counts = {row["status"]: int(row["cnt"]) for row in ms_rows}

    # Plan Distribution
    plan_rows = db.fetch_all(
        """
        SELECT mp.plan_name, COUNT(ms.membership_id) AS cnt
        FROM membership_plans mp
        LEFT JOIN memberships ms ON mp.plan_id = ms.plan_id AND ms.status = 'Active'
        GROUP BY mp.plan_name, mp.duration_months
        ORDER BY mp.duration_months
        """
    )

    # Optional individual member fitness progress
    fitness_series = {"labels": [], "weights": [], "bmis": [], "member_name": ""}
    if member_id:
        m_row = db.fetch_one(
            "SELECT full_name FROM members WHERE member_id = :mid",
            {"mid": member_id},
        )
        if m_row:
            fp_rows = db.fetch_all(
                """
                SELECT recorded_date, weight_kg, bmi
                FROM fitness_progress
                WHERE member_id = :mid
                ORDER BY recorded_date ASC, progress_id ASC
                """,
                {"mid": member_id},
            )
            fitness_series = {
                "member_name": m_row["full_name"],
                "labels": [r["recorded_date"].strftime("%b %d") for r in fp_rows],
                "weights": [float(r["weight_kg"]) for r in fp_rows],
                "bmis": [float(r["bmi"]) for r in fp_rows],
            }

    return {
        "labels": labels,
        "revenue": revenue_series,
        "attendance": attendance_series,
        "registrations": registration_series,
        "membership_status": {
            "Active": ms_counts.get("Active", 0),
            "Expired": ms_counts.get("Expired", 0),
            "Cancelled": ms_counts.get("Cancelled", 0),
        },
        "plan_distribution": {
            "labels": [r["plan_name"] for r in plan_rows],
            "counts": [int(r["cnt"]) for r in plan_rows],
        },
        "fitness": fitness_series,
        "currency": Config.CURRENCY_SYMBOL,
    }


@app.route("/api/analytics")
@login_required
def api_analytics():
    member_id = parse_int(request.args.get("member_id"), min_val=1)
    if is_demo_session():
        return jsonify(demo_data.get_analytics(get_demo_store(), Config.CURRENCY_SYMBOL, member_id=member_id))
    try:
        return jsonify(fetch_analytics_payload(member_id=member_id))
    except Exception as exc:
        return jsonify({"error": db.friendly_oracle_error(exc)}), 500


@app.route("/api/fitness/<int:member_id>")
@login_required
def api_fitness_member(member_id: int):
    if is_demo_session():
        store = get_demo_store()
        rows = sorted(
            [r for r in store["fitness_progress"] if r["member_id"] == member_id],
            key=lambda x: (x["recorded_date"], x["progress_id"]),
        )
        return jsonify({
            "labels": [r["recorded_date"].strftime("%b %d, %Y") for r in rows],
            "weights": [float(r["weight_kg"]) for r in rows],
            "bmis": [float(r["bmi"]) for r in rows],
            "body_fat": [float(r["body_fat_pct"]) if r["body_fat_pct"] is not None else None for r in rows],
        })
    try:
        rows = db.fetch_all(
            """
            SELECT recorded_date, weight_kg, height_cm, bmi, body_fat_pct
            FROM fitness_progress
            WHERE member_id = :mid
            ORDER BY recorded_date ASC, progress_id ASC
            """,
            {"mid": member_id},
        )
        return jsonify(
            {
                "labels": [r["recorded_date"].strftime("%b %d, %Y") for r in rows],
                "weights": [float(r["weight_kg"]) for r in rows],
                "bmis": [float(r["bmi"]) for r in rows],
                "body_fat": [float(r["body_fat_pct"]) if r["body_fat_pct"] is not None else None for r in rows],
            }
        )
    except Exception as exc:
        return jsonify({"error": db.friendly_oracle_error(exc)}), 500


# =====================================================================
# A. Dashboard
# =====================================================================

@app.route("/dashboard")
@login_required
def dashboard():
    if is_demo_session():
        ctx = demo_data.get_dashboard(get_demo_store(), Config.CURRENCY_SYMBOL)
        return render_template("dashboard.html", db_error=None, **ctx)
    stats = {
        "total_members": 0,
        "active_memberships": 0,
        "expired_memberships": 0,
        "total_trainers": 0,
        "today_attendance": 0,
        "monthly_revenue": 0.0,
        "pending_payments": 0.0,
        "expiring_soon_count": 0,
    }
    recent_members: list[dict[str, Any]] = []
    upcoming_expirations: list[dict[str, Any]] = []
    today_checkins: list[dict[str, Any]] = []
    chart_data: dict[str, Any] = {}
    db_error = None

    try:
        sync_expired_memberships()
        stats["total_members"] = int(db.fetch_scalar("SELECT COUNT(*) FROM members"))
        stats["active_memberships"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM memberships WHERE status = 'Active'")
        )
        stats["expired_memberships"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM memberships WHERE status = 'Expired'")
        )
        stats["total_trainers"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM trainers WHERE status = 'Active'")
        )
        stats["today_attendance"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM attendance WHERE TRUNC(attendance_date) = TRUNC(SYSDATE)")
        )
        stats["monthly_revenue"] = float(
            db.fetch_scalar(
                """
                SELECT NVL(SUM(amount), 0)
                FROM payments
                WHERE payment_status = 'Paid'
                  AND TRUNC(payment_date, 'MM') = TRUNC(SYSDATE, 'MM')
                """
            )
        )
        stats["pending_payments"] = float(
            db.fetch_scalar("SELECT NVL(SUM(amount), 0) FROM payments WHERE payment_status = 'Pending'")
        )
        stats["expiring_soon_count"] = int(
            db.fetch_scalar(
                """
                SELECT COUNT(*)
                FROM memberships
                WHERE status = 'Active'
                  AND TRUNC(end_date) BETWEEN TRUNC(SYSDATE) AND TRUNC(SYSDATE) + 14
                """
            )
        )

        recent_members = db.fetch_all(
            """
            SELECT * FROM (
                SELECT m.member_id, m.full_name, m.email, m.gender, m.joining_date, m.status,
                       (SELECT mp.plan_name
                        FROM memberships ms
                        JOIN membership_plans mp ON ms.plan_id = mp.plan_id
                        WHERE ms.member_id = m.member_id
                        ORDER BY ms.end_date DESC
                        FETCH FIRST 1 ROWS ONLY) AS plan_name
                FROM members m
                ORDER BY m.joining_date DESC, m.member_id DESC
            ) WHERE ROWNUM <= 6
            """
        )

        upcoming_expirations = db.fetch_all(
            """
            SELECT * FROM (
                SELECT ms.membership_id, m.full_name, mp.plan_name, ms.end_date,
                       TRUNC(ms.end_date) - TRUNC(SYSDATE) AS days_left
                FROM memberships ms
                JOIN members m ON ms.member_id = m.member_id
                JOIN membership_plans mp ON ms.plan_id = mp.plan_id
                WHERE ms.status = 'Active'
                  AND TRUNC(ms.end_date) BETWEEN TRUNC(SYSDATE) AND TRUNC(SYSDATE) + 30
                ORDER BY ms.end_date ASC
            ) WHERE ROWNUM <= 5
            """
        )

        today_checkins = db.fetch_all(
            """
            SELECT * FROM (
                SELECT a.attendance_id, m.full_name, a.check_in_time, a.check_out_time, a.notes
                FROM attendance a
                JOIN members m ON a.member_id = m.member_id
                WHERE TRUNC(a.attendance_date) = TRUNC(SYSDATE)
                ORDER BY a.check_in_time DESC
            ) WHERE ROWNUM <= 5
            """
        )

        chart_data = fetch_analytics_payload()
    except Exception as exc:
        # Fallback for Oracle 11g which does not support FETCH FIRST 1 ROWS ONLY
        if "ORA-00933" in str(exc):
            try:
                recent_members = db.fetch_all(
                    """
                    SELECT * FROM (
                        SELECT m.member_id, m.full_name, m.email, m.gender, m.joining_date, m.status,
                               NULL AS plan_name
                        FROM members m
                        ORDER BY m.joining_date DESC, m.member_id DESC
                    ) WHERE ROWNUM <= 6
                    """
                )
                chart_data = fetch_analytics_payload()
            except Exception as exc2:
                db_error = db.friendly_oracle_error(exc2)
        else:
            db_error = db.friendly_oracle_error(exc)
            flash(db_error, "error")

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_members=recent_members,
        upcoming_expirations=upcoming_expirations,
        today_checkins=today_checkins,
        chart_data=chart_data,
        db_error=db_error,
    )


# =====================================================================
# B. Member Management (Full CRUD)
# =====================================================================

@app.route("/members")
@login_required
def members():
    search = (request.args.get("q") or "").strip()
    gender = (request.args.get("gender") or "").strip()
    status = (request.args.get("status") or "").strip()

    if is_demo_session():
        return render_template(
            "members.html",
            members=demo_data.list_members(get_demo_store(), search, gender, status),
            search=search,
            gender_filter=gender,
            status_filter=status,
        )

    where_clauses = ["1=1"]
    params: dict[str, Any] = {}

    if search:
        where_clauses.append(
            "(LOWER(m.full_name) LIKE :q OR LOWER(m.email) LIKE :q OR m.phone LIKE :q)"
        )
        params["q"] = f"%{search.lower()}%"
    if gender in ALLOWED_GENDERS:
        where_clauses.append("m.gender = :gender")
        params["gender"] = gender
    if status in ALLOWED_MEMBER_STATUS:
        where_clauses.append("m.status = :status")
        params["status"] = status

    members_list: list[dict[str, Any]] = []
    try:
        sql = f"""
            SELECT m.member_id, m.full_name, m.age, m.gender, m.email, m.phone,
                   m.address, m.emergency_contact, m.joining_date, m.status,
                   (SELECT mp.plan_name || ' (' || ms.status || ')'
                    FROM memberships ms
                    JOIN membership_plans mp ON ms.plan_id = mp.plan_id
                    WHERE ms.member_id = m.member_id
                      AND ms.end_date = (SELECT MAX(ms2.end_date) FROM memberships ms2 WHERE ms2.member_id = m.member_id)
                      AND ROWNUM = 1) AS latest_plan,
                   (SELECT t.full_name
                    FROM trainer_assignments ta
                    JOIN trainers t ON ta.trainer_id = t.trainer_id
                    WHERE ta.member_id = m.member_id AND ta.status = 'Active'
                      AND ROWNUM = 1) AS trainer_name
            FROM members m
            WHERE {' AND '.join(where_clauses)}
            ORDER BY m.member_id DESC
        """
        members_list = db.fetch_all(sql, params)
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "members.html",
        members=members_list,
        search=search,
        gender_filter=gender,
        status_filter=status,
    )


def _validate_member_form(form) -> tuple[dict[str, Any] | None, str | None]:
    full_name = (form.get("full_name") or "").strip()
    age = parse_int(form.get("age"), 12, 100)
    gender = (form.get("gender") or "").strip()
    email = (form.get("email") or "").strip().lower()
    phone = (form.get("phone") or "").strip()
    address = (form.get("address") or "").strip() or None
    emergency_contact = (form.get("emergency_contact") or "").strip() or None
    joining_date = parse_date(form.get("joining_date"), fallback=date.today())
    status = (form.get("status") or "Active").strip()

    if len(full_name) < 2:
        return None, "Member name must be at least 2 characters."
    if age is None:
        return None, "Age must be a valid number between 12 and 100."
    if gender not in ALLOWED_GENDERS:
        return None, "Please select a valid gender."
    if not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    if not PHONE_RE.match(phone):
        return None, "Please enter a valid phone number."
    if joining_date is None:
        return None, "Please provide a valid joining date."
    if status not in ALLOWED_MEMBER_STATUS:
        return None, "Invalid member status."

    return {
        "full_name": full_name,
        "age": age,
        "gender": gender,
        "email": email,
        "phone": phone,
        "address": address,
        "emergency_contact": emergency_contact,
        "joining_date": joining_date,
        "status": status,
    }, None


@app.route("/members/add", methods=["POST"])
@login_required
def add_member():
    data, error = _validate_member_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("members"))

    if is_demo_session():
        err = demo_data.add_member(get_demo_store(), data)
        flash(err or f"Member '{data['full_name']}' added (Demo Mode).", "error" if err else "success")
        return redirect(url_for("members"))

    try:
        db.execute(
            """
            INSERT INTO members (
                member_id, full_name, age, gender, email, phone,
                address, emergency_contact, joining_date, status
            ) VALUES (
                seq_members.NEXTVAL, :full_name, :age, :gender, :email, :phone,
                :address, :emergency_contact, :joining_date, :status
            )
            """,
            data,
        )
        flash(f"Member '{data['full_name']}' added successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("members"))


@app.route("/members/<int:member_id>/edit", methods=["POST"])
@login_required
def edit_member(member_id: int):
    data, error = _validate_member_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("members"))
    if is_demo_session():
        err = demo_data.edit_member(get_demo_store(), member_id, data)
        flash(err or f"Member '{data['full_name']}' updated (Demo Mode).", "error" if err else "success")
        return redirect(url_for("members"))
    data["member_id"] = member_id

    try:
        updated = db.execute(
            """
            UPDATE members
            SET full_name = :full_name,
                age = :age,
                gender = :gender,
                email = :email,
                phone = :phone,
                address = :address,
                emergency_contact = :emergency_contact,
                joining_date = :joining_date,
                status = :status
            WHERE member_id = :member_id
            """,
            data,
        )
        if updated:
            flash(f"Member '{data['full_name']}' updated successfully.", "success")
        else:
            flash("Member not found.", "warning")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("members"))


@app.route("/members/<int:member_id>/delete", methods=["POST"])
@login_required
def delete_member(member_id: int):
    if is_demo_session():
        demo_data.delete_member(get_demo_store(), member_id)
        flash("Member deleted (Demo Mode).", "success")
        return redirect(url_for("members"))
    try:
        deleted = db.execute("DELETE FROM members WHERE member_id = :mid", {"mid": member_id})
        if deleted:
            flash("Member and related records deleted successfully.", "success")
        else:
            flash("Member not found.", "warning")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("members"))


# =====================================================================
# C. Trainer Management & Assignments
# =====================================================================

@app.route("/trainers")
@login_required
def trainers():
    if is_demo_session():
        ctx = demo_data.get_trainers(get_demo_store())
        return render_template("trainers.html", **ctx)
    trainers_list: list[dict[str, Any]] = []
    assignments: list[dict[str, Any]] = []
    members_dropdown: list[dict[str, Any]] = []

    try:
        trainers_list = db.fetch_all(
            """
            SELECT t.trainer_id, t.full_name, t.specialization, t.experience_years,
                   t.phone, t.email, t.certification, t.hire_date, t.status,
                   (SELECT COUNT(*) FROM trainer_assignments ta
                    WHERE ta.trainer_id = t.trainer_id AND ta.status = 'Active') AS active_clients
            FROM trainers t
            ORDER BY t.trainer_id DESC
            """
        )
        assignments = db.fetch_all(
            """
            SELECT ta.assignment_id, ta.member_id, m.full_name AS member_name,
                   ta.trainer_id, t.full_name AS trainer_name, t.specialization,
                   ta.assigned_date, ta.status, ta.notes
            FROM trainer_assignments ta
            JOIN members m ON ta.member_id = m.member_id
            JOIN trainers t ON ta.trainer_id = t.trainer_id
            ORDER BY ta.status ASC, ta.assigned_date DESC, ta.assignment_id DESC
            """
        )
        members_dropdown = db.fetch_all(
            "SELECT member_id, full_name FROM members WHERE status = 'Active' ORDER BY full_name"
        )
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "trainers.html",
        trainers=trainers_list,
        assignments=assignments,
        members=members_dropdown,
    )


def _validate_trainer_form(form) -> tuple[dict[str, Any] | None, str | None]:
    full_name = (form.get("full_name") or "").strip()
    specialization = (form.get("specialization") or "").strip()
    experience_years = parse_int(form.get("experience_years"), 0, 60)
    phone = (form.get("phone") or "").strip()
    email = (form.get("email") or "").strip().lower()
    certification = (form.get("certification") or "").strip() or None
    hire_date = parse_date(form.get("hire_date"), fallback=date.today())
    status = (form.get("status") or "Active").strip()

    if len(full_name) < 2:
        return None, "Trainer name must be at least 2 characters."
    if len(specialization) < 2:
        return None, "Please enter a specialization."
    if experience_years is None:
        return None, "Experience must be a whole number between 0 and 60 years."
    if not PHONE_RE.match(phone):
        return None, "Please enter a valid phone number."
    if not EMAIL_RE.match(email):
        return None, "Please enter a valid email address."
    if hire_date is None:
        return None, "Please provide a valid hire date."
    if status not in ALLOWED_TRAINER_STATUS:
        return None, "Invalid trainer status."

    return {
        "full_name": full_name,
        "specialization": specialization,
        "experience_years": experience_years,
        "phone": phone,
        "email": email,
        "certification": certification,
        "hire_date": hire_date,
        "status": status,
    }, None


@app.route("/trainers/add", methods=["POST"])
@login_required
def add_trainer():
    data, error = _validate_trainer_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("trainers"))
    if is_demo_session():
        err = demo_data.add_trainer(get_demo_store(), data)
        flash(err or f"Trainer '{data['full_name']}' added (Demo Mode).", "error" if err else "success")
        return redirect(url_for("trainers"))
    try:
        db.execute(
            """
            INSERT INTO trainers (
                trainer_id, full_name, specialization, experience_years,
                phone, email, certification, hire_date, status
            ) VALUES (
                seq_trainers.NEXTVAL, :full_name, :specialization, :experience_years,
                :phone, :email, :certification, :hire_date, :status
            )
            """,
            data,
        )
        flash(f"Trainer '{data['full_name']}' added successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


@app.route("/trainers/<int:trainer_id>/edit", methods=["POST"])
@login_required
def edit_trainer(trainer_id: int):
    data, error = _validate_trainer_form(request.form)
    if error:
        flash(error, "error")
        return redirect(url_for("trainers"))
    if is_demo_session():
        err = demo_data.edit_trainer(get_demo_store(), trainer_id, data)
        flash(err or f"Trainer '{data['full_name']}' updated (Demo Mode).", "error" if err else "success")
        return redirect(url_for("trainers"))
    data["trainer_id"] = trainer_id
    try:
        updated = db.execute(
            """
            UPDATE trainers
            SET full_name = :full_name,
                specialization = :specialization,
                experience_years = :experience_years,
                phone = :phone,
                email = :email,
                certification = :certification,
                hire_date = :hire_date,
                status = :status
            WHERE trainer_id = :trainer_id
            """,
            data,
        )
        if updated:
            flash(f"Trainer '{data['full_name']}' updated successfully.", "success")
        else:
            flash("Trainer not found.", "warning")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


@app.route("/trainers/<int:trainer_id>/delete", methods=["POST"])
@login_required
def delete_trainer(trainer_id: int):
    if is_demo_session():
        demo_data.delete_trainer(get_demo_store(), trainer_id)
        flash("Trainer deleted (Demo Mode).", "success")
        return redirect(url_for("trainers"))
    try:
        deleted = db.execute("DELETE FROM trainers WHERE trainer_id = :tid", {"tid": trainer_id})
        if deleted:
            flash("Trainer deleted successfully.", "success")
        else:
            flash("Trainer not found.", "warning")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


@app.route("/trainers/assign", methods=["POST"])
@login_required
def assign_trainer():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    trainer_id = parse_int(request.form.get("trainer_id"), min_val=1)
    assigned_date = parse_date(request.form.get("assigned_date"), fallback=date.today())
    notes = (request.form.get("notes") or "").strip() or None

    if not member_id or not trainer_id or not assigned_date:
        flash("Please select a valid member, trainer, and assignment date.", "error")
        return redirect(url_for("trainers"))

    if is_demo_session():
        store = get_demo_store()
        store["trainer_assignments"].append({
            "assignment_id": demo_data._next_id(store, "trainer_assignments"),
            "member_id": member_id, "trainer_id": trainer_id,
            "assigned_date": assigned_date, "status": "Active", "notes": notes,
        })
        flash("Trainer assigned to member (Demo Mode).", "success")
        return redirect(url_for("trainers"))

    try:
        db.execute(
            """
            INSERT INTO trainer_assignments (
                assignment_id, member_id, trainer_id, assigned_date, status, notes
            ) VALUES (
                seq_trainer_assignments.NEXTVAL, :mid, :tid, :adate, 'Active', :notes
            )
            """,
            {"mid": member_id, "tid": trainer_id, "adate": assigned_date, "notes": notes},
        )
        flash("Trainer assigned to member successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


@app.route("/trainers/assignments/<int:assignment_id>/complete", methods=["POST"])
@login_required
def complete_trainer_assignment(assignment_id: int):
    if is_demo_session():
        for a in get_demo_store()["trainer_assignments"]:
            if a["assignment_id"] == assignment_id:
                a["status"] = "Completed"
        flash("Trainer assignment marked as completed (Demo Mode).", "success")
        return redirect(url_for("trainers"))
    try:
        db.execute(
            "UPDATE trainer_assignments SET status = 'Completed' WHERE assignment_id = :aid",
            {"aid": assignment_id},
        )
        flash("Trainer assignment marked as completed.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


@app.route("/trainers/assignments/<int:assignment_id>/delete", methods=["POST"])
@login_required
def delete_trainer_assignment(assignment_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["trainer_assignments"] = [a for a in store["trainer_assignments"] if a["assignment_id"] != assignment_id]
        flash("Trainer assignment removed (Demo Mode).", "success")
        return redirect(url_for("trainers"))
    try:
        db.execute(
            "DELETE FROM trainer_assignments WHERE assignment_id = :aid",
            {"aid": assignment_id},
        )
        flash("Trainer assignment removed.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("trainers"))


# =====================================================================
# D. Membership Management
# =====================================================================

@app.route("/memberships")
@login_required
def memberships():
    status_filter = (request.args.get("status") or "").strip()
    if is_demo_session():
        ctx = demo_data.get_memberships(get_demo_store(), status_filter)
        return render_template("memberships.html", status_filter=status_filter, **ctx)
    plans: list[dict[str, Any]] = []
    memberships_list: list[dict[str, Any]] = []
    upcoming: list[dict[str, Any]] = []
    members_dropdown: list[dict[str, Any]] = []

    try:
        sync_expired_memberships()
        plans = db.fetch_all(
            """
            SELECT mp.plan_id, mp.plan_name, mp.duration_months, mp.price,
                   mp.description, mp.features, mp.is_active,
                   (SELECT COUNT(*) FROM memberships ms WHERE ms.plan_id = mp.plan_id AND ms.status = 'Active') AS active_count
            FROM membership_plans mp
            ORDER BY mp.duration_months ASC
            """
        )

        where_clause = "1=1"
        params: dict[str, Any] = {}
        if status_filter in {"Active", "Expired", "Cancelled"}:
            where_clause = "ms.status = :status"
            params["status"] = status_filter
        elif status_filter == "Expiring Soon":
            where_clause = "ms.status = 'Active' AND TRUNC(ms.end_date) BETWEEN TRUNC(SYSDATE) AND TRUNC(SYSDATE) + 30"

        memberships_list = db.fetch_all(
            f"""
            SELECT ms.membership_id, ms.member_id, m.full_name AS member_name, m.email,
                   ms.plan_id, mp.plan_name, mp.duration_months, mp.price,
                   ms.start_date, ms.end_date, ms.status, ms.notes,
                   TRUNC(ms.end_date) - TRUNC(SYSDATE) AS days_left
            FROM memberships ms
            JOIN members m ON ms.member_id = m.member_id
            JOIN membership_plans mp ON ms.plan_id = mp.plan_id
            WHERE {where_clause}
            ORDER BY ms.end_date ASC, ms.membership_id DESC
            """,
            params,
        )

        upcoming = db.fetch_all(
            """
            SELECT ms.membership_id, m.full_name AS member_name, mp.plan_name,
                   ms.end_date, TRUNC(ms.end_date) - TRUNC(SYSDATE) AS days_left
            FROM memberships ms
            JOIN members m ON ms.member_id = m.member_id
            JOIN membership_plans mp ON ms.plan_id = mp.plan_id
            WHERE ms.status = 'Active'
              AND TRUNC(ms.end_date) BETWEEN TRUNC(SYSDATE) AND TRUNC(SYSDATE) + 30
            ORDER BY ms.end_date ASC
            """
        )

        members_dropdown = db.fetch_all(
            "SELECT member_id, full_name FROM members ORDER BY full_name"
        )
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "memberships.html",
        plans=plans,
        memberships=memberships_list,
        upcoming=upcoming,
        members=members_dropdown,
        status_filter=status_filter,
    )


@app.route("/memberships/plans/<int:plan_id>/edit", methods=["POST"])
@login_required
def edit_membership_plan(plan_id: int):
    price = parse_float(request.form.get("price"), 1, 100000)
    description = (request.form.get("description") or "").strip() or None
    features = (request.form.get("features") or "").strip() or None
    if price is None:
        flash("Please enter a valid positive price.", "error")
        return redirect(url_for("memberships"))

    if is_demo_session():
        for p in get_demo_store()["plans"]:
            if p["plan_id"] == plan_id:
                p.update({"price": price, "description": description, "features": features})
        flash("Membership plan updated (Demo Mode).", "success")
        return redirect(url_for("memberships"))

    try:
        db.execute(
            """
            UPDATE membership_plans
            SET price = :price, description = :description, features = :features
            WHERE plan_id = :pid
            """,
            {"price": price, "description": description, "features": features, "pid": plan_id},
        )
        flash("Membership plan updated successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("memberships"))


@app.route("/memberships/assign", methods=["POST"])
@login_required
def assign_membership():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    plan_id = parse_int(request.form.get("plan_id"), min_val=1)
    start_date = parse_date(request.form.get("start_date"), fallback=date.today())
    record_payment = request.form.get("record_payment") == "on"
    payment_method = (request.form.get("payment_method") or "Card").strip()
    notes = (request.form.get("notes") or "").strip() or None

    if not member_id or not plan_id or not start_date:
        flash("Please select a valid member, plan, and start date.", "error")
        return redirect(url_for("memberships"))
    if record_payment and payment_method not in ALLOWED_PAYMENT_METHODS:
        flash("Please select a valid payment method.", "error")
        return redirect(url_for("memberships"))

    if is_demo_session():
        end_date, err = demo_data.assign_membership(
            get_demo_store(), member_id, plan_id, start_date, record_payment, payment_method, notes
        )
        if err:
            flash(err, "error")
        else:
            flash(f"Membership assigned until {end_date.strftime('%b %d, %Y')} (Demo Mode).", "success")
        return redirect(url_for("memberships"))

    try:
        plan = db.fetch_one(
            "SELECT plan_id, plan_name, duration_months, price FROM membership_plans WHERE plan_id = :pid",
            {"pid": plan_id},
        )
        if not plan:
            flash("Selected membership plan was not found.", "error")
            return redirect(url_for("memberships"))

        end_date = add_months(start_date, int(plan["duration_months"]))
        status = "Expired" if end_date < date.today() else "Active"

        with db.transaction() as conn:
            with conn.cursor() as cursor:
                id_var = cursor.var(oracledb.NUMBER)
                cursor.execute(
                    """
                    INSERT INTO memberships (
                        membership_id, member_id, plan_id, start_date, end_date, status, notes
                    ) VALUES (
                        seq_memberships.NEXTVAL, :mid, :pid, :sdate, :edate, :status, :notes
                    ) RETURNING membership_id INTO :out_id
                    """,
                    {
                        "mid": member_id,
                        "pid": plan_id,
                        "sdate": start_date,
                        "edate": end_date,
                        "status": status,
                        "notes": notes,
                        "out_id": id_var,
                    },
                )
                val = id_var.getvalue()
                new_ms_id = int(val[0] if isinstance(val, list) else val)

                if record_payment:
                    cursor.execute(
                        """
                        INSERT INTO payments (
                            payment_id, member_id, membership_id, amount, payment_date,
                            payment_method, payment_status, reference_no, notes
                        ) VALUES (
                            seq_payments.NEXTVAL, :mid, :msid, :amount, :pdate,
                            :method, 'Paid', :ref, :notes
                        )
                        """,
                        {
                            "mid": member_id,
                            "msid": new_ms_id,
                            "amount": float(plan["price"]),
                            "pdate": start_date,
                            "method": payment_method,
                            "ref": f"MS-{new_ms_id}",
                            "notes": f"{plan['plan_name']} membership signup",
                        },
                    )
        flash(
            f"Assigned {plan['plan_name']} plan (valid until {end_date.strftime('%b %d, %Y')}).",
            "success",
        )
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("memberships"))


@app.route("/memberships/<int:membership_id>/renew", methods=["POST"])
@login_required
def renew_membership(membership_id: int):
    payment_method = (request.form.get("payment_method") or "Card").strip()
    record_payment = request.form.get("record_payment", "on") == "on"
    if payment_method not in ALLOWED_PAYMENT_METHODS:
        payment_method = "Card"

    if is_demo_session():
        new_end, err = demo_data.renew_membership(get_demo_store(), membership_id, payment_method, record_payment)
        if err:
            flash(err, "warning")
        else:
            flash(f"Membership renewed until {new_end.strftime('%b %d, %Y')} (Demo Mode).", "success")
        return redirect(url_for("memberships"))

    try:
        ms = db.fetch_one(
            """
            SELECT ms.membership_id, ms.member_id, ms.plan_id, ms.end_date,
                   mp.plan_name, mp.duration_months, mp.price
            FROM memberships ms
            JOIN membership_plans mp ON ms.plan_id = mp.plan_id
            WHERE ms.membership_id = :msid
            """,
            {"msid": membership_id},
        )
        if not ms:
            flash("Membership not found.", "warning")
            return redirect(url_for("memberships"))

        current_end = ms["end_date"].date() if isinstance(ms["end_date"], datetime) else ms["end_date"]
        base_date = current_end if current_end >= date.today() else date.today()
        new_end = add_months(base_date, int(ms["duration_months"]))

        with db.transaction() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE memberships
                    SET end_date = :new_end, status = 'Active', notes = 'Renewed on ' || TO_CHAR(SYSDATE, 'YYYY-MM-DD')
                    WHERE membership_id = :msid
                    """,
                    {"new_end": new_end, "msid": membership_id},
                )
                if record_payment:
                    cursor.execute(
                        """
                        INSERT INTO payments (
                            payment_id, member_id, membership_id, amount, payment_date,
                            payment_method, payment_status, reference_no, notes
                        ) VALUES (
                            seq_payments.NEXTVAL, :mid, :msid, :amount, TRUNC(SYSDATE),
                            :method, 'Paid', :ref, :notes
                        )
                        """,
                        {
                            "mid": int(ms["member_id"]),
                            "msid": membership_id,
                            "amount": float(ms["price"]),
                            "method": payment_method,
                            "ref": f"RNW-{membership_id}-{date.today().strftime('%m%d')}",
                            "notes": f"{ms['plan_name']} membership renewal",
                        },
                    )
        flash(f"Membership renewed until {new_end.strftime('%b %d, %Y')}!", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("memberships"))


@app.route("/memberships/<int:membership_id>/cancel", methods=["POST"])
@login_required
def cancel_membership(membership_id: int):
    if is_demo_session():
        for ms in get_demo_store()["memberships"]:
            if ms["membership_id"] == membership_id:
                ms["status"] = "Cancelled"
        flash("Membership cancelled (Demo Mode).", "success")
        return redirect(url_for("memberships"))
    try:
        db.execute(
            "UPDATE memberships SET status = 'Cancelled' WHERE membership_id = :msid",
            {"msid": membership_id},
        )
        flash("Membership cancelled.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("memberships"))


@app.route("/memberships/<int:membership_id>/delete", methods=["POST"])
@login_required
def delete_membership(membership_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["memberships"] = [ms for ms in store["memberships"] if ms["membership_id"] != membership_id]
        flash("Membership record deleted (Demo Mode).", "success")
        return redirect(url_for("memberships"))
    try:
        db.execute("DELETE FROM memberships WHERE membership_id = :msid", {"msid": membership_id})
        flash("Membership record deleted.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("memberships"))


# =====================================================================
# E. Workout Management
# =====================================================================

@app.route("/workouts")
@login_required
def workouts():
    if is_demo_session():
        return render_template("workouts.html", **demo_data.get_workouts(get_demo_store()))
    plans: list[dict[str, Any]] = []
    trainers_dropdown: list[dict[str, Any]] = []
    members_dropdown: list[dict[str, Any]] = []
    member_assignments: list[dict[str, Any]] = []

    try:
        plans = db.fetch_all(
            """
            SELECT wp.workout_plan_id, wp.plan_title, wp.goal, wp.difficulty_level,
                   wp.duration_weeks, wp.description, wp.trainer_id,
                   t.full_name AS trainer_name
            FROM workout_plans wp
            LEFT JOIN trainers t ON wp.trainer_id = t.trainer_id
            ORDER BY wp.workout_plan_id DESC
            """
        )

        exercises_rows = db.fetch_all(
            """
            SELECT exercise_id, workout_plan_id, exercise_name, target_muscle,
                   sets_count, reps, duration_minutes, rest_seconds, notes
            FROM exercises
            ORDER BY exercise_id ASC
            """
        )
        ex_by_plan: dict[int, list[dict[str, Any]]] = {}
        for ex in exercises_rows:
            ex_by_plan.setdefault(int(ex["workout_plan_id"]), []).append(ex)

        for p in plans:
            pid = int(p["workout_plan_id"])
            p["exercises"] = ex_by_plan.get(pid, [])
            p["exercise_count"] = len(p["exercises"])
            p["total_minutes"] = round(
                sum(float(e["duration_minutes"] or 0) for e in p["exercises"]), 1
            )

        member_assignments = db.fetch_all(
            """
            SELECT mwp.assignment_id, mwp.member_id, m.full_name AS member_name,
                   mwp.workout_plan_id, wp.plan_title, wp.difficulty_level,
                   mwp.assigned_date, mwp.status
            FROM member_workout_plans mwp
            JOIN members m ON mwp.member_id = m.member_id
            JOIN workout_plans wp ON mwp.workout_plan_id = wp.workout_plan_id
            ORDER BY mwp.assigned_date DESC, mwp.assignment_id DESC
            """
        )

        trainers_dropdown = db.fetch_all("SELECT trainer_id, full_name FROM trainers ORDER BY full_name")
        members_dropdown = db.fetch_all("SELECT member_id, full_name FROM members WHERE status = 'Active' ORDER BY full_name")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "workouts.html",
        plans=plans,
        trainers=trainers_dropdown,
        members=members_dropdown,
        assignments=member_assignments,
    )


@app.route("/workouts/add", methods=["POST"])
@login_required
def add_workout_plan():
    title = (request.form.get("plan_title") or "").strip()
    goal = (request.form.get("goal") or "").strip()
    difficulty = (request.form.get("difficulty_level") or "Intermediate").strip()
    duration_weeks = parse_int(request.form.get("duration_weeks"), 1, 52)
    trainer_id = parse_int(request.form.get("trainer_id"), min_val=1)
    description = (request.form.get("description") or "").strip() or None

    if len(title) < 2 or len(goal) < 2 or difficulty not in ALLOWED_DIFFICULTIES or not duration_weeks:
        flash("Please complete all required workout plan fields with valid values.", "error")
        return redirect(url_for("workouts"))

    if is_demo_session():
        store = get_demo_store()
        if any(w["plan_title"].lower() == title.lower() for w in store["workout_plans"]):
            flash("A plan with that name already exists.", "error")
        else:
            store["workout_plans"].append({
                "workout_plan_id": demo_data._next_id(store, "workout_plans"),
                "plan_title": title, "goal": goal, "difficulty_level": difficulty,
                "duration_weeks": duration_weeks, "description": description, "trainer_id": trainer_id,
            })
            flash(f"Workout plan '{title}' created (Demo Mode).", "success")
        return redirect(url_for("workouts"))

    try:
        db.execute(
            """
            INSERT INTO workout_plans (
                workout_plan_id, plan_title, goal, difficulty_level,
                duration_weeks, description, trainer_id
            ) VALUES (
                seq_workout_plans.NEXTVAL, :title, :goal, :difficulty,
                :weeks, :description, :tid
            )
            """,
            {
                "title": title,
                "goal": goal,
                "difficulty": difficulty,
                "weeks": duration_weeks,
                "description": description,
                "tid": trainer_id,
            },
        )
        flash(f"Workout plan '{title}' created successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/<int:plan_id>/edit", methods=["POST"])
@login_required
def edit_workout_plan(plan_id: int):
    title = (request.form.get("plan_title") or "").strip()
    goal = (request.form.get("goal") or "").strip()
    difficulty = (request.form.get("difficulty_level") or "Intermediate").strip()
    duration_weeks = parse_int(request.form.get("duration_weeks"), 1, 52)
    trainer_id = parse_int(request.form.get("trainer_id"), min_val=1)
    description = (request.form.get("description") or "").strip() or None

    if len(title) < 2 or len(goal) < 2 or difficulty not in ALLOWED_DIFFICULTIES or not duration_weeks:
        flash("Please provide valid workout plan details.", "error")
        return redirect(url_for("workouts"))

    if is_demo_session():
        for w in get_demo_store()["workout_plans"]:
            if w["workout_plan_id"] == plan_id:
                w.update({"plan_title": title, "goal": goal, "difficulty_level": difficulty, "duration_weeks": duration_weeks, "description": description, "trainer_id": trainer_id})
        flash(f"Workout plan '{title}' updated (Demo Mode).", "success")
        return redirect(url_for("workouts"))

    try:
        db.execute(
            """
            UPDATE workout_plans
            SET plan_title = :title, goal = :goal, difficulty_level = :difficulty,
                duration_weeks = :weeks, description = :description, trainer_id = :tid
            WHERE workout_plan_id = :pid
            """,
            {
                "title": title,
                "goal": goal,
                "difficulty": difficulty,
                "weeks": duration_weeks,
                "description": description,
                "tid": trainer_id,
                "pid": plan_id,
            },
        )
        flash(f"Workout plan '{title}' updated.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/<int:plan_id>/delete", methods=["POST"])
@login_required
def delete_workout_plan(plan_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["workout_plans"] = [w for w in store["workout_plans"] if w["workout_plan_id"] != plan_id]
        store["exercises"] = [e for e in store["exercises"] if e["workout_plan_id"] != plan_id]
        store["member_workout_plans"] = [a for a in store["member_workout_plans"] if a["workout_plan_id"] != plan_id]
        flash("Workout plan deleted (Demo Mode).", "success")
        return redirect(url_for("workouts"))
    try:
        db.execute("DELETE FROM workout_plans WHERE workout_plan_id = :pid", {"pid": plan_id})
        flash("Workout plan and its exercises deleted.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/<int:plan_id>/exercises/add", methods=["POST"])
@login_required
def add_exercise(plan_id: int):
    name = (request.form.get("exercise_name") or "").strip()
    target_muscle = (request.form.get("target_muscle") or "").strip() or None
    sets_count = parse_int(request.form.get("sets_count"), 1, 20)
    reps = (request.form.get("reps") or "").strip()
    duration_minutes = parse_float(request.form.get("duration_minutes"), 0.5, 300) if request.form.get("duration_minutes") else None
    rest_seconds = parse_int(request.form.get("rest_seconds") or "60", 0, 600)
    notes = (request.form.get("notes") or "").strip() or None

    if len(name) < 2 or not sets_count or not reps or rest_seconds is None:
        flash("Please enter a valid exercise name, sets (1-20), reps, and rest time.", "error")
        return redirect(url_for("workouts"))

    if is_demo_session():
        store = get_demo_store()
        store["exercises"].append({
            "exercise_id": demo_data._next_id(store, "exercises"),
            "workout_plan_id": plan_id, "exercise_name": name, "target_muscle": target_muscle,
            "sets_count": sets_count, "reps": reps, "duration_minutes": duration_minutes,
            "rest_seconds": rest_seconds, "notes": notes,
        })
        flash(f"Added exercise '{name}' (Demo Mode).", "success")
        return redirect(url_for("workouts"))

    try:
        db.execute(
            """
            INSERT INTO exercises (
                exercise_id, workout_plan_id, exercise_name, target_muscle,
                sets_count, reps, duration_minutes, rest_seconds, notes
            ) VALUES (
                seq_exercises.NEXTVAL, :pid, :name, :muscle,
                :sets, :reps, :duration, :rest, :notes
            )
            """,
            {
                "pid": plan_id,
                "name": name,
                "muscle": target_muscle,
                "sets": sets_count,
                "reps": reps,
                "duration": duration_minutes,
                "rest": rest_seconds,
                "notes": notes,
            },
        )
        flash(f"Added exercise '{name}'.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/exercises/<int:exercise_id>/delete", methods=["POST"])
@login_required
def delete_exercise(exercise_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["exercises"] = [e for e in store["exercises"] if e["exercise_id"] != exercise_id]
        flash("Exercise removed (Demo Mode).", "success")
        return redirect(url_for("workouts"))
    try:
        db.execute("DELETE FROM exercises WHERE exercise_id = :eid", {"eid": exercise_id})
        flash("Exercise removed from plan.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/assign", methods=["POST"])
@login_required
def assign_workout_plan():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    workout_plan_id = parse_int(request.form.get("workout_plan_id"), min_val=1)
    assigned_date = parse_date(request.form.get("assigned_date"), fallback=date.today())

    if not member_id or not workout_plan_id or not assigned_date:
        flash("Please select a valid member, workout plan, and date.", "error")
        return redirect(url_for("workouts"))

    if is_demo_session():
        store = get_demo_store()
        if any(a["member_id"] == member_id and a["workout_plan_id"] == workout_plan_id for a in store["member_workout_plans"]):
            flash("This workout plan is already assigned to the selected member.", "error")
        else:
            store["member_workout_plans"].append({
                "assignment_id": demo_data._next_id(store, "member_workout_plans"),
                "member_id": member_id, "workout_plan_id": workout_plan_id,
                "assigned_date": assigned_date, "status": "Active",
            })
            flash("Workout plan assigned (Demo Mode).", "success")
        return redirect(url_for("workouts"))

    try:
        db.execute(
            """
            INSERT INTO member_workout_plans (
                assignment_id, member_id, workout_plan_id, assigned_date, status
            ) VALUES (
                seq_member_workouts.NEXTVAL, :mid, :pid, :adate, 'Active'
            )
            """,
            {"mid": member_id, "pid": workout_plan_id, "adate": assigned_date},
        )
        flash("Workout plan assigned to member successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


@app.route("/workouts/assignments/<int:assignment_id>/delete", methods=["POST"])
@login_required
def delete_workout_assignment(assignment_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["member_workout_plans"] = [a for a in store["member_workout_plans"] if a["assignment_id"] != assignment_id]
        flash("Workout assignment removed (Demo Mode).", "success")
        return redirect(url_for("workouts"))
    try:
        db.execute(
            "DELETE FROM member_workout_plans WHERE assignment_id = :aid",
            {"aid": assignment_id},
        )
        flash("Workout assignment removed.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("workouts"))


# =====================================================================
# F. Fitness Tracking & BMI
# =====================================================================

@app.route("/fitness")
@login_required
def fitness():
    selected_member_id = parse_int(request.args.get("member_id"), min_val=1)
    if is_demo_session():
        return render_template("fitness.html", **demo_data.get_fitness(get_demo_store(), selected_member_id))
    members_list: list[dict[str, Any]] = []
    history: list[dict[str, Any]] = []
    summary = {"previous": None, "current": None, "weight_delta": None, "bmi_delta": None}
    chart_payload = {"labels": [], "weights": [], "bmis": []}
    selected_member = None

    try:
        members_list = db.fetch_all(
            "SELECT member_id, full_name FROM members ORDER BY full_name"
        )
        if not selected_member_id and members_list:
            # Prefer a member with fitness logs if available
            first_with_data = db.fetch_one(
                """
                SELECT member_id FROM (
                    SELECT member_id, COUNT(*) AS cnt
                    FROM fitness_progress
                    GROUP BY member_id
                    ORDER BY cnt DESC, member_id ASC
                ) WHERE ROWNUM = 1
                """
            )
            selected_member_id = (
                int(first_with_data["member_id"])
                if first_with_data
                else int(members_list[0]["member_id"])
            )

        if selected_member_id:
            selected_member = next(
                (m for m in members_list if int(m["member_id"]) == selected_member_id), None
            )
            history = db.fetch_all(
                """
                SELECT progress_id, member_id, recorded_date, weight_kg, height_cm,
                       bmi, body_fat_pct, notes
                FROM fitness_progress
                WHERE member_id = :mid
                ORDER BY recorded_date DESC, progress_id DESC
                """,
                {"mid": selected_member_id},
            )
            if history:
                summary["current"] = history[0]
                if len(history) >= 2:
                    summary["previous"] = history[1]
                    summary["weight_delta"] = round(
                        float(history[0]["weight_kg"]) - float(history[1]["weight_kg"]), 2
                    )
                    summary["bmi_delta"] = round(
                        float(history[0]["bmi"]) - float(history[1]["bmi"]), 2
                    )
                asc_rows = list(reversed(history))
                chart_payload = {
                    "labels": [r["recorded_date"].strftime("%b %d") for r in asc_rows],
                    "weights": [float(r["weight_kg"]) for r in asc_rows],
                    "bmis": [float(r["bmi"]) for r in asc_rows],
                }
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "fitness.html",
        members=members_list,
        selected_member=selected_member,
        selected_member_id=selected_member_id,
        history=history,
        summary=summary,
        chart_payload=chart_payload,
    )


@app.route("/fitness/add", methods=["POST"])
@login_required
def add_fitness_record():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    recorded_date = parse_date(request.form.get("recorded_date"), fallback=date.today())
    weight_kg = parse_float(request.form.get("weight_kg"), 20, 350)
    height_cm = parse_float(request.form.get("height_cm"), 100, 250)
    bf_raw = (request.form.get("body_fat_pct") or "").strip()
    body_fat_pct = parse_float(bf_raw, 2, 70) if bf_raw else None
    notes = (request.form.get("notes") or "").strip() or None

    if not member_id or not recorded_date or weight_kg is None or height_cm is None:
        flash("Please provide a valid member, date, weight (20-350 kg), and height (100-250 cm).", "error")
        return redirect(url_for("fitness", member_id=member_id or ""))
    if bf_raw and body_fat_pct is None:
        flash("Body fat percentage must be between 2% and 70%.", "error")
        return redirect(url_for("fitness", member_id=member_id))

    bmi = calculate_bmi(weight_kg, height_cm)

    if is_demo_session():
        store = get_demo_store()
        store["fitness_progress"].append({
            "progress_id": demo_data._next_id(store, "fitness_progress"),
            "member_id": member_id, "recorded_date": recorded_date,
            "weight_kg": weight_kg, "height_cm": height_cm,
            "bmi": bmi, "body_fat_pct": body_fat_pct, "notes": notes,
        })
        cat, _ = bmi_category(bmi)
        flash(f"Progress logged (Demo Mode)! Calculated BMI: {bmi:.2f} ({cat}).", "success")
        return redirect(url_for("fitness", member_id=member_id))

    try:
        db.execute(
            """
            INSERT INTO fitness_progress (
                progress_id, member_id, recorded_date, weight_kg, height_cm,
                bmi, body_fat_pct, notes
            ) VALUES (
                seq_fitness_progress.NEXTVAL, :mid, :rdate, :weight, :height,
                :bmi, :bf, :notes
            )
            """,
            {
                "mid": member_id,
                "rdate": recorded_date,
                "weight": weight_kg,
                "height": height_cm,
                "bmi": bmi,
                "bf": body_fat_pct,
                "notes": notes,
            },
        )
        cat, _ = bmi_category(bmi)
        flash(f"Progress logged! Calculated BMI: {bmi:.2f} ({cat}).", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("fitness", member_id=member_id))


@app.route("/fitness/<int:progress_id>/delete", methods=["POST"])
@login_required
def delete_fitness_record(progress_id: int):
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    if is_demo_session():
        store = get_demo_store()
        store["fitness_progress"] = [r for r in store["fitness_progress"] if r["progress_id"] != progress_id]
        flash("Fitness measurement deleted (Demo Mode).", "success")
        return redirect(url_for("fitness", member_id=member_id or ""))
    try:
        db.execute("DELETE FROM fitness_progress WHERE progress_id = :pid", {"pid": progress_id})
        flash("Fitness measurement deleted.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("fitness", member_id=member_id or ""))


# =====================================================================
# G. Attendance Management
# =====================================================================

@app.route("/attendance")
@login_required
def attendance():
    selected_date_str = (request.args.get("date") or "").strip()
    search = (request.args.get("q") or "").strip()
    selected_date = parse_date(selected_date_str) if selected_date_str else None
    show_all = request.args.get("view") == "all"

    if is_demo_session():
        ctx = demo_data.get_attendance(get_demo_store(), selected_date, search, show_all)
        return render_template("attendance.html", search=search, show_all=show_all, **ctx)

    records: list[dict[str, Any]] = []
    members_dropdown: list[dict[str, Any]] = []
    stats = {"today_total": 0, "currently_in": 0, "month_total": 0}

    try:
        where_clauses = ["1=1"]
        params: dict[str, Any] = {}

        if not show_all:
            target = selected_date or date.today()
            selected_date_str = target.isoformat()
            where_clauses.append("TRUNC(a.attendance_date) = :target_date")
            params["target_date"] = target

        if search:
            where_clauses.append("(LOWER(m.full_name) LIKE :q OR m.phone LIKE :q)")
            params["q"] = f"%{search.lower()}%"

        records = db.fetch_all(
            f"""
            SELECT a.attendance_id, a.member_id, m.full_name AS member_name, m.phone,
                   a.attendance_date, a.check_in_time, a.check_out_time, a.notes
            FROM attendance a
            JOIN members m ON a.member_id = m.member_id
            WHERE {' AND '.join(where_clauses)}
            ORDER BY a.attendance_date DESC, a.check_in_time DESC
            """,
            params,
        )

        stats["today_total"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM attendance WHERE TRUNC(attendance_date) = TRUNC(SYSDATE)")
        )
        stats["currently_in"] = int(
            db.fetch_scalar(
                "SELECT COUNT(*) FROM attendance WHERE TRUNC(attendance_date) = TRUNC(SYSDATE) AND check_out_time IS NULL"
            )
        )
        stats["month_total"] = int(
            db.fetch_scalar(
                "SELECT COUNT(*) FROM attendance WHERE TRUNC(attendance_date, 'MM') = TRUNC(SYSDATE, 'MM')"
            )
        )
        members_dropdown = db.fetch_all(
            "SELECT member_id, full_name FROM members WHERE status = 'Active' ORDER BY full_name"
        )
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "attendance.html",
        records=records,
        members=members_dropdown,
        stats=stats,
        selected_date=selected_date_str,
        search=search,
        show_all=show_all,
    )


@app.route("/attendance/checkin", methods=["POST"])
@login_required
def checkin_member():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    att_date = parse_date(request.form.get("attendance_date"), fallback=date.today())
    notes = (request.form.get("notes") or "").strip() or None

    if not member_id or not att_date:
        flash("Please select a valid member and date.", "error")
        return redirect(url_for("attendance"))

    if is_demo_session():
        store = get_demo_store()
        if any(a["member_id"] == member_id and a["attendance_date"] == att_date for a in store["attendance"]):
            flash("Duplicate check-in blocked: this member is already checked in on that date.", "warning")
        else:
            now_ts = datetime.combine(att_date, datetime.now().time().replace(microsecond=0))
            store["attendance"].append({
                "attendance_id": demo_data._next_id(store, "attendance"),
                "member_id": member_id, "attendance_date": att_date,
                "check_in_time": now_ts, "check_out_time": None, "notes": notes,
            })
            flash("Member checked in (Demo Mode)!", "success")
        return redirect(url_for("attendance", date=att_date.isoformat()))

    try:
        # Application-level duplicate check (backed by Oracle UNIQUE constraint)
        existing = db.fetch_one(
            """
            SELECT attendance_id FROM attendance
            WHERE member_id = :mid AND TRUNC(attendance_date) = :adate
            """,
            {"mid": member_id, "adate": att_date},
        )
        if existing:
            flash("Duplicate check-in blocked: this member is already checked in on that date.", "warning")
            return redirect(url_for("attendance", date=att_date.isoformat()))

        now_ts = datetime.combine(att_date, datetime.now().time().replace(microsecond=0))
        db.execute(
            """
            INSERT INTO attendance (
                attendance_id, member_id, attendance_date, check_in_time, notes
            ) VALUES (
                seq_attendance.NEXTVAL, :mid, :adate, :checkin, :notes
            )
            """,
            {"mid": member_id, "adate": att_date, "checkin": now_ts, "notes": notes},
        )
        flash("Member checked in successfully!", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("attendance", date=att_date.isoformat()))


@app.route("/attendance/<int:attendance_id>/checkout", methods=["POST"])
@login_required
def checkout_member(attendance_id: int):
    if is_demo_session():
        rec = next((a for a in get_demo_store()["attendance"] if a["attendance_id"] == attendance_id), None)
        if rec:
            now_ts = datetime.now().replace(microsecond=0)
            rec["check_out_time"] = max(now_ts, rec["check_in_time"] + timedelta(minutes=1))
            flash("Member checked out (Demo Mode).", "success")
        return redirect(request.referrer or url_for("attendance"))
    try:
        row = db.fetch_one(
            "SELECT attendance_date, check_in_time FROM attendance WHERE attendance_id = :aid",
            {"aid": attendance_id},
        )
        if not row:
            flash("Attendance record not found.", "warning")
            return redirect(url_for("attendance"))

        now_ts = datetime.now().replace(microsecond=0)
        checkin_ts = row["check_in_time"]
        if checkin_ts and now_ts < checkin_ts:
            now_ts = checkin_ts + timedelta(minutes=1)

        db.execute(
            "UPDATE attendance SET check_out_time = :checkout WHERE attendance_id = :aid",
            {"checkout": now_ts, "aid": attendance_id},
        )
        flash("Member checked out successfully.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(request.referrer or url_for("attendance"))


@app.route("/attendance/<int:attendance_id>/delete", methods=["POST"])
@login_required
def delete_attendance(attendance_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["attendance"] = [a for a in store["attendance"] if a["attendance_id"] != attendance_id]
        flash("Attendance record deleted (Demo Mode).", "success")
        return redirect(request.referrer or url_for("attendance"))
    try:
        db.execute("DELETE FROM attendance WHERE attendance_id = :aid", {"aid": attendance_id})
        flash("Attendance record deleted.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(request.referrer or url_for("attendance"))


@app.route("/attendance/export")
@login_required
def export_attendance():
    if is_demo_session():
        store = get_demo_store()
        mmap = {m["member_id"]: m for m in store["members"]}
        rows = [
            {
                **a,
                "full_name": mmap.get(a["member_id"], {}).get("full_name", "Unknown"),
                "phone": mmap.get(a["member_id"], {}).get("phone", ""),
            }
            for a in sorted(store["attendance"], key=lambda x: (x["attendance_date"], x["check_in_time"]), reverse=True)
        ]
    else:
        try:
            rows = db.fetch_all(
                """
                SELECT a.attendance_id, m.full_name, m.phone, a.attendance_date,
                       a.check_in_time, a.check_out_time, a.notes
                FROM attendance a
                JOIN members m ON a.member_id = m.member_id
                ORDER BY a.attendance_date DESC, a.check_in_time DESC
                """
            )
        except Exception as exc:
            flash(db.friendly_oracle_error(exc), "error")
            return redirect(url_for("attendance"))

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Member", "Phone", "Date", "Check-In", "Check-Out", "Notes"])
    for r in rows:
        writer.writerow([
            r["attendance_id"],
            r["full_name"],
            r["phone"],
            fmt_date(r["attendance_date"]),
            fmt_time(r["check_in_time"]),
            fmt_time(r["check_out_time"]),
            r["notes"] or "",
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=gym_attendance_report.csv"},
    )


# =====================================================================
# H. Payment Management
# =====================================================================

@app.route("/payments")
@login_required
def payments():
    status_filter = (request.args.get("status") or "").strip()
    method_filter = (request.args.get("method") or "").strip()
    search = (request.args.get("q") or "").strip()

    if is_demo_session():
        ctx = demo_data.get_payments(get_demo_store(), status_filter, method_filter, search)
        return render_template(
            "payments.html",
            status_filter=status_filter,
            method_filter=method_filter,
            search=search,
            **ctx,
        )

    payments_list: list[dict[str, Any]] = []
    members_dropdown: list[dict[str, Any]] = []
    memberships_dropdown: list[dict[str, Any]] = []
    monthly_summary: list[dict[str, Any]] = []
    totals = {"total_revenue": 0.0, "monthly_revenue": 0.0, "pending_total": 0.0, "pending_count": 0}

    try:
        where_clauses = ["1=1"]
        params: dict[str, Any] = {}
        if status_filter in ALLOWED_PAYMENT_STATUS:
            where_clauses.append("p.payment_status = :status")
            params["status"] = status_filter
        if method_filter in ALLOWED_PAYMENT_METHODS:
            where_clauses.append("p.payment_method = :method")
            params["method"] = method_filter
        if search:
            where_clauses.append("(LOWER(m.full_name) LIKE :q OR LOWER(NVL(p.reference_no, '')) LIKE :q)")
            params["q"] = f"%{search.lower()}%"

        payments_list = db.fetch_all(
            f"""
            SELECT p.payment_id, p.member_id, m.full_name AS member_name,
                   p.membership_id, mp.plan_name, p.amount, p.payment_date,
                   p.payment_method, p.payment_status, p.reference_no, p.notes
            FROM payments p
            JOIN members m ON p.member_id = m.member_id
            LEFT JOIN memberships ms ON p.membership_id = ms.membership_id
            LEFT JOIN membership_plans mp ON ms.plan_id = mp.plan_id
            WHERE {' AND '.join(where_clauses)}
            ORDER BY p.payment_date DESC, p.payment_id DESC
            """,
            params,
        )

        totals["total_revenue"] = float(
            db.fetch_scalar("SELECT NVL(SUM(amount), 0) FROM payments WHERE payment_status = 'Paid'")
        )
        totals["monthly_revenue"] = float(
            db.fetch_scalar(
                """
                SELECT NVL(SUM(amount), 0) FROM payments
                WHERE payment_status = 'Paid'
                  AND TRUNC(payment_date, 'MM') = TRUNC(SYSDATE, 'MM')
                """
            )
        )
        totals["pending_total"] = float(
            db.fetch_scalar("SELECT NVL(SUM(amount), 0) FROM payments WHERE payment_status = 'Pending'")
        )
        totals["pending_count"] = int(
            db.fetch_scalar("SELECT COUNT(*) FROM payments WHERE payment_status = 'Pending'")
        )

        monthly_summary = db.fetch_all(
            """
            SELECT TO_CHAR(payment_date, 'YYYY-MM') AS ym,
                   TO_CHAR(MAX(payment_date), 'Mon YYYY') AS month_label,
                   COUNT(*) AS tx_count,
                   NVL(SUM(CASE WHEN payment_status = 'Paid' THEN amount ELSE 0 END), 0) AS paid_total,
                   NVL(SUM(CASE WHEN payment_status = 'Pending' THEN amount ELSE 0 END), 0) AS pending_total
            FROM payments
            GROUP BY TO_CHAR(payment_date, 'YYYY-MM')
            ORDER BY ym DESC
            """
        )

        members_dropdown = db.fetch_all("SELECT member_id, full_name FROM members ORDER BY full_name")
        memberships_dropdown = db.fetch_all(
            """
            SELECT ms.membership_id, m.full_name, mp.plan_name, mp.price
            FROM memberships ms
            JOIN members m ON ms.member_id = m.member_id
            JOIN membership_plans mp ON ms.plan_id = mp.plan_id
            ORDER BY ms.membership_id DESC
            """
        )
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "payments.html",
        payments=payments_list,
        totals=totals,
        monthly_summary=monthly_summary,
        members=members_dropdown,
        memberships=memberships_dropdown,
        status_filter=status_filter,
        method_filter=method_filter,
        search=search,
    )


@app.route("/payments/add", methods=["POST"])
@login_required
def add_payment():
    member_id = parse_int(request.form.get("member_id"), min_val=1)
    membership_id = parse_int(request.form.get("membership_id"), min_val=1)
    amount = parse_float(request.form.get("amount"), 0.01, 1000000)
    payment_date = parse_date(request.form.get("payment_date"), fallback=date.today())
    payment_method = (request.form.get("payment_method") or "Card").strip()
    payment_status = (request.form.get("payment_status") or "Paid").strip()
    reference_no = (request.form.get("reference_no") or "").strip() or None
    notes = (request.form.get("notes") or "").strip() or None

    if not member_id or amount is None or not payment_date:
        flash("Please enter a valid member, positive amount, and payment date.", "error")
        return redirect(url_for("payments"))
    if payment_method not in ALLOWED_PAYMENT_METHODS or payment_status not in ALLOWED_PAYMENT_STATUS:
        flash("Invalid payment method or status.", "error")
        return redirect(url_for("payments"))

    if is_demo_session():
        store = get_demo_store()
        store["payments"].append({
            "payment_id": demo_data._next_id(store, "payments"),
            "member_id": member_id, "membership_id": membership_id, "amount": amount,
            "payment_date": payment_date, "payment_method": payment_method,
            "payment_status": payment_status, "reference_no": reference_no, "notes": notes,
        })
        flash(f"Payment of {fmt_currency(amount)} recorded ({payment_status}) (Demo Mode).", "success")
        return redirect(url_for("payments"))

    try:
        db.execute(
            """
            INSERT INTO payments (
                payment_id, member_id, membership_id, amount, payment_date,
                payment_method, payment_status, reference_no, notes
            ) VALUES (
                seq_payments.NEXTVAL, :mid, :msid, :amount, :pdate,
                :method, :status, :ref, :notes
            )
            """,
            {
                "mid": member_id,
                "msid": membership_id,
                "amount": amount,
                "pdate": payment_date,
                "method": payment_method,
                "status": payment_status,
                "ref": reference_no,
                "notes": notes,
            },
        )
        flash(f"Payment of {fmt_currency(amount)} recorded ({payment_status}).", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("payments"))


@app.route("/payments/<int:payment_id>/mark-paid", methods=["POST"])
@login_required
def mark_payment_paid(payment_id: int):
    if is_demo_session():
        for p in get_demo_store()["payments"]:
            if p["payment_id"] == payment_id:
                p["payment_status"] = "Paid"
                p["payment_date"] = date.today()
        flash("Payment marked as Paid (Demo Mode).", "success")
        return redirect(url_for("payments"))
    try:
        db.execute(
            "UPDATE payments SET payment_status = 'Paid', payment_date = TRUNC(SYSDATE) WHERE payment_id = :pid",
            {"pid": payment_id},
        )
        flash("Payment marked as Paid.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("payments"))


@app.route("/payments/<int:payment_id>/delete", methods=["POST"])
@login_required
def delete_payment(payment_id: int):
    if is_demo_session():
        store = get_demo_store()
        store["payments"] = [p for p in store["payments"] if p["payment_id"] != payment_id]
        flash("Payment record deleted (Demo Mode).", "success")
        return redirect(url_for("payments"))
    try:
        db.execute("DELETE FROM payments WHERE payment_id = :pid", {"pid": payment_id})
        flash("Payment record deleted.", "success")
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")
    return redirect(url_for("payments"))


@app.route("/payments/export")
@login_required
def export_payments():
    if is_demo_session():
        store = get_demo_store()
        mmap = {m["member_id"]: m for m in store["members"]}
        pmap = {p["plan_id"]: p for p in store["plans"]}
        msmap = {ms["membership_id"]: ms for ms in store["memberships"]}
        rows = [
            {
                **p,
                "full_name": mmap.get(p["member_id"], {}).get("full_name", "Unknown"),
                "plan_name": pmap.get(msmap[p["membership_id"]]["plan_id"], {}).get("plan_name", "")
                if p.get("membership_id") in msmap else "",
            }
            for p in sorted(store["payments"], key=lambda x: (x["payment_date"], x["payment_id"]), reverse=True)
        ]
    else:
        try:
            rows = db.fetch_all(
                """
                SELECT p.payment_id, m.full_name, mp.plan_name, p.amount, p.payment_date,
                       p.payment_method, p.payment_status, p.reference_no, p.notes
                FROM payments p
                JOIN members m ON p.member_id = m.member_id
                LEFT JOIN memberships ms ON p.membership_id = ms.membership_id
                LEFT JOIN membership_plans mp ON ms.plan_id = mp.plan_id
                ORDER BY p.payment_date DESC, p.payment_id DESC
                """
            )
        except Exception as exc:
            flash(db.friendly_oracle_error(exc), "error")
            return redirect(url_for("payments"))

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Member", "Plan", "Amount", "Date", "Method", "Status", "Reference", "Notes"])
    for r in rows:
        writer.writerow([
            r["payment_id"],
            r["full_name"],
            r["plan_name"] or "",
            f"{float(r['amount']):.2f}",
            fmt_date(r["payment_date"]),
            r["payment_method"],
            r["payment_status"],
            r["reference_no"] or "",
            r["notes"] or "",
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=gym_payments_report.csv"},
    )


# =====================================================================
# I. Reports & Analytics
# =====================================================================

@app.route("/reports")
@login_required
def reports():
    members_dropdown: list[dict[str, Any]] = []
    selected_member_id = parse_int(request.args.get("member_id"), min_val=1)
    if is_demo_session():
        ctx = demo_data.get_reports(get_demo_store(), Config.CURRENCY_SYMBOL, selected_member_id)
        return render_template("reports.html", **ctx)
    chart_data: dict[str, Any] = {}
    highlights = {
        "total_revenue": 0.0,
        "avg_payment": 0.0,
        "total_checkins": 0,
        "active_rate": 0.0,
    }

    try:
        sync_expired_memberships()
        members_dropdown = db.fetch_all("SELECT member_id, full_name FROM members ORDER BY full_name")
        if not selected_member_id and members_dropdown:
            row = db.fetch_one(
                """
                SELECT member_id FROM (
                    SELECT member_id, COUNT(*) AS cnt
                    FROM fitness_progress
                    GROUP BY member_id
                    ORDER BY cnt DESC, member_id ASC
                ) WHERE ROWNUM = 1
                """
            )
            selected_member_id = int(row["member_id"]) if row else int(members_dropdown[0]["member_id"])

        chart_data = fetch_analytics_payload(member_id=selected_member_id)
        highlights["total_revenue"] = float(
            db.fetch_scalar("SELECT NVL(SUM(amount), 0) FROM payments WHERE payment_status = 'Paid'")
        )
        highlights["avg_payment"] = float(
            db.fetch_scalar("SELECT NVL(AVG(amount), 0) FROM payments WHERE payment_status = 'Paid'")
        )
        highlights["total_checkins"] = int(db.fetch_scalar("SELECT COUNT(*) FROM attendance"))
        total_ms = int(db.fetch_scalar("SELECT COUNT(*) FROM memberships"))
        active_ms = int(db.fetch_scalar("SELECT COUNT(*) FROM memberships WHERE status = 'Active'"))
        highlights["active_rate"] = round((active_ms / total_ms) * 100, 1) if total_ms else 0.0
    except Exception as exc:
        flash(db.friendly_oracle_error(exc), "error")

    return render_template(
        "reports.html",
        members=members_dropdown,
        selected_member_id=selected_member_id,
        chart_data=chart_data,
        highlights=highlights,
    )


# =====================================================================
# Error Handlers
# =====================================================================

@app.errorhandler(404)
def not_found(_err):
    flash("The requested page was not found.", "warning")
    return redirect(url_for("dashboard") if "admin_id" in session else url_for("login"))


@app.errorhandler(500)
def server_error(err):
    logger.exception("Unhandled server error: %s", err)
    flash("An unexpected error occurred. Please check server logs and Oracle connectivity.", "error")
    return redirect(url_for("dashboard") if "admin_id" in session else url_for("login"))


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=Config.DEBUG)
