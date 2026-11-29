"""Password hashing, session tokens, and role-based route protection."""

from datetime import datetime, timedelta, timezone
from functools import wraps
import hashlib
import secrets
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    """Hash a plaintext password with Werkzeug's salted hash."""
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against a stored hash."""
    return check_password_hash(password_hash, password)


def hash_token(raw_token: str) -> str:
    """Hash a session token with SHA-256 before storing or querying in SQLite."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def cookie_name_for(kind: str) -> str:
    """Return the configured session cookie name for 'admin' or 'customer'."""
    if kind == "admin":
        return current_app.config["SESSION_COOKIE_NAME"]
    return current_app.config["CUSTOMER_COOKIE_NAME"]


def issue_session(db, kind: str, account_id: int, ttl_hours: int) -> tuple[str, datetime]:
    """Create and persist a new random session token for an admin or customer."""
    raw_token = secrets.token_urlsafe(32)
    expires_dt = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    expires_iso = expires_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    db.create_session(kind, hash_token(raw_token), account_id, expires_iso)
    return raw_token, expires_dt


def extract_token(kind: str) -> str | None:
    """Read session token from Authorization Bearer header or role-specific HttpOnly cookie."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    token = request.cookies.get(cookie_name_for(kind), "").strip()
    return token or None


def require_role(kind: str):
    """Decorator factory protecting routes for 'admin' or 'customer' accounts."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            token = extract_token(kind)
            if not token:
                return jsonify({"ok": False, "error": "Authentication required. Please sign in."}), 401
            account = current_app.db.get_session_account(kind, hash_token(token))
            if not account:
                return jsonify({"ok": False, "error": "Session expired or invalid. Please sign in again."}), 401
            if kind == "admin":
                g.current_admin = account
            else:
                g.current_customer = account
            g.current_token = token
            return fn(*args, **kwargs)

        return wrapper

    return decorator


require_admin = require_role("admin")
require_customer = require_role("customer")
