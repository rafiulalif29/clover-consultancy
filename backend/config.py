"""Application configuration loaded from environment variables."""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env_file(env_path: Path) -> None:
    """Populate os.environ from a .env file if present without overriding existing vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file(BASE_DIR / ".env")


class Config:
    PORT = int(os.environ.get("PORT", "3000"))
    HOST = os.environ.get("HOST", "0.0.0.0")
    DB_PATH = os.environ.get("DB_PATH", str(BASE_DIR / "data" / "clover.db"))
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    RATE_LIMIT_MAX = int(os.environ.get("RATE_LIMIT_MAX", "5"))
    RATE_LIMIT_WINDOW = int(os.environ.get("RATE_LIMIT_WINDOW", "60"))
    SESSION_TTL_HOURS = int(os.environ.get("SESSION_TTL_HOURS", "24"))
    SESSION_COOKIE_NAME = "clover_admin_session"
    CUSTOMER_COOKIE_NAME = "clover_customer_session"
    PUBLIC_DIR = str(BASE_DIR / "public")
