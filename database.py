"""
Oracle Database connection pool and query helpers using python-oracledb.

This module uses parameterized SQL exclusively (bind variables like :name)
to prevent SQL injection and manages transactions cleanly with automatic
commit/rollback inside context managers.
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Any, Iterator

import oracledb
from config import Config

logger = logging.getLogger(__name__)

_pool: oracledb.ConnectionPool | None = None
_thick_mode_initialized = False


class DatabaseConfigError(RuntimeError):
    """Raised when required Oracle environment variables are missing."""


def _maybe_init_thick_mode() -> None:
    """Enable Oracle Thick mode only if ORACLE_CLIENT_LIB_DIR is configured."""
    global _thick_mode_initialized
    if _thick_mode_initialized or not Config.ORACLE_CLIENT_LIB_DIR:
        return
    try:
        oracledb.init_oracle_client(lib_dir=Config.ORACLE_CLIENT_LIB_DIR)
        _thick_mode_initialized = True
        logger.info("Initialized Oracle Instant Client (Thick mode).")
    except oracledb.Error as exc:
        logger.error("Failed to initialize Oracle Thick mode: %s", exc)
        raise


def get_pool() -> oracledb.ConnectionPool:
    """Create (lazily) and return the global Oracle connection pool."""
    global _pool
    if _pool is not None:
        return _pool

    if not Config.oracle_credentials_configured():
        raise DatabaseConfigError(
            "Oracle credentials are not configured. Copy .env.example to .env and "
            "set ORACLE_USER, ORACLE_PASSWORD, and ORACLE_DSN."
        )

    _maybe_init_thick_mode()

    _pool = oracledb.create_pool(
        user=Config.ORACLE_USER,
        password=Config.ORACLE_PASSWORD,
        dsn=Config.ORACLE_DSN,
        min=Config.ORACLE_POOL_MIN,
        max=Config.ORACLE_POOL_MAX,
        increment=Config.ORACLE_POOL_INCREMENT,
        getmode=oracledb.POOL_GETMODE_WAIT,
    )
    logger.info("Oracle connection pool created for DSN: %s", Config.ORACLE_DSN)
    return _pool


def close_pool() -> None:
    """Close the global Oracle connection pool on shutdown."""
    global _pool
    if _pool is not None:
        try:
            _pool.close(force=True)
        except oracledb.Error:
            pass
        _pool = None


@contextmanager
def get_connection() -> Iterator[oracledb.Connection]:
    """Borrow a pooled Oracle connection and return it automatically."""
    pool = get_pool()
    conn = pool.acquire()
    try:
        yield conn
    finally:
        pool.release(conn)


@contextmanager
def transaction() -> Iterator[oracledb.Connection]:
    """Execute multiple write statements inside a single atomic Oracle transaction."""
    with get_connection() as conn:
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise


def _rows_to_dicts(cursor: oracledb.Cursor, rows: list[tuple[Any, ...]]) -> list[dict[str, Any]]:
    """Convert cursor rows into lowercase-keyed Python dictionaries."""
    if not cursor.description:
        return []
    columns = [col[0].lower() for col in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def fetch_all(sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Run a parameterized SELECT query and return all rows as dicts."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or {})
            return _rows_to_dicts(cursor, cursor.fetchall())


def fetch_one(sql: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Run a parameterized SELECT query and return the first row as a dict (or None)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or {})
            row = cursor.fetchone()
            if row is None:
                return None
            return _rows_to_dicts(cursor, [row])[0]


def fetch_scalar(sql: str, params: dict[str, Any] | None = None, default: Any = 0) -> Any:
    """Run a parameterized SELECT query and return the single first-column value."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or {})
            row = cursor.fetchone()
            if row is None or row[0] is None:
                return default
            return row[0]


def execute(sql: str, params: dict[str, Any] | None = None) -> int:
    """Run a parameterized INSERT/UPDATE/DELETE statement and commit it."""
    with transaction() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params or {})
            return cursor.rowcount


def execute_returning_id(
    sql: str,
    params: dict[str, Any],
    out_param: str = "out_id",
) -> int:
    """
    Execute an INSERT statement with an Oracle RETURNING clause.
    Example:
        INSERT INTO members (member_id, full_name) VALUES (seq_members.NEXTVAL, :full_name)
        RETURNING member_id INTO :out_id
    """
    with transaction() as conn:
        with conn.cursor() as cursor:
            id_var = cursor.var(oracledb.NUMBER)
            bind_params = dict(params)
            bind_params[out_param] = id_var
            cursor.execute(sql, bind_params)
            val = id_var.getvalue()
            if isinstance(val, list):
                return int(val[0])
            return int(val)


def test_connection() -> tuple[bool, str]:
    """Check whether the application can reach Oracle Database."""
    if not Config.oracle_credentials_configured():
        return False, (
            "Oracle credentials are missing. Copy .env.example to .env and configure "
            "ORACLE_USER, ORACLE_PASSWORD, and ORACLE_DSN."
        )
    try:
        version = fetch_scalar("SELECT banner FROM v$version WHERE ROWNUM = 1", default="Oracle Database")
        return True, f"Connected to {version}"
    except Exception as exc:
        logger.warning("Oracle health check failed: %s", exc)
        return False, str(exc)


def friendly_oracle_error(exc: Exception) -> str:
    """Translate common Oracle error codes (ORA-xxxxx) into clear user messages."""
    msg = str(exc)
    if "ORA-00001" in msg:
        if "EMAIL" in msg.upper():
            return "A record with that email address already exists."
        if "PHONE" in msg.upper():
            return "A record with that phone number already exists."
        if "UQ_MEMBER_ATTENDANCE_DAY" in msg.upper():
            return "This member has already checked in for the selected date."
        if "UQ_MEMBER_WORKOUT" in msg.upper():
            return "This workout plan is already assigned to the selected member."
        if "PLAN_NAME" in msg.upper() or "PLAN_TITLE" in msg.upper():
            return "A plan with that name already exists."
        if "USERNAME" in msg.upper():
            return "That username is already taken."
        return "A duplicate record already exists. Please check unique fields."
    if "ORA-02292" in msg:
        return "Cannot delete this record because other records depend on it."
    if "ORA-02291" in msg:
        return "Referenced record was not found. Please refresh and try again."
    if "ORA-02290" in msg:
        return "One or more entered values are outside the allowed range."
    if "ORA-00942" in msg:
        return "Database tables are missing. Please run database.sql in Oracle first."
    if "ORA-01017" in msg:
        return "Invalid Oracle username or password. Check your .env file."
    if "DPY-6005" in msg or "ORA-12541" in msg or "ORA-12514" in msg or "DPY-4011" in msg:
        return "Cannot connect to Oracle Database. Ensure Oracle is running and ORACLE_DSN is correct."
    if isinstance(exc, DatabaseConfigError):
        return msg
    return "A database error occurred while processing your request."
