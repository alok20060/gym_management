"""
Application and Oracle Database configuration.
All secrets and database credentials are loaded from environment variables
(or a local .env file during development). Nothing sensitive is hardcoded.
"""

import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Central Flask & Oracle configuration."""

    # Flask settings
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32).hex()
    DEBUG = _to_bool(os.environ.get("FLASK_DEBUG"), default=False)
    CURRENCY_SYMBOL = os.environ.get("CURRENCY_SYMBOL", "$")

    # Secure session cookie defaults
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _to_bool(os.environ.get("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)

    # CSRF protection header/form field key
    CSRF_SESSION_KEY = "_csrf_token"

    # Oracle Database settings (never hardcode passwords)
    ORACLE_USER = os.environ.get("ORACLE_USER", "")
    ORACLE_PASSWORD = os.environ.get("ORACLE_PASSWORD", "")
    ORACLE_DSN = os.environ.get("ORACLE_DSN", "localhost:1521/XEPDB1")
    ORACLE_POOL_MIN = int(os.environ.get("ORACLE_POOL_MIN", "1"))
    ORACLE_POOL_MAX = int(os.environ.get("ORACLE_POOL_MAX", "5"))
    ORACLE_POOL_INCREMENT = int(os.environ.get("ORACLE_POOL_INCREMENT", "1"))
    ORACLE_CLIENT_LIB_DIR = os.environ.get("ORACLE_CLIENT_LIB_DIR", "").strip()

    # Optional: warn in logs if ephemeral secret key is used across restarts
    USING_EPHEMERAL_SECRET = not bool(os.environ.get("FLASK_SECRET_KEY"))

    @classmethod
    def oracle_credentials_configured(cls) -> bool:
        """Return True if all required Oracle connection variables are present."""
        return bool(cls.ORACLE_USER and cls.ORACLE_PASSWORD and cls.ORACLE_DSN)
