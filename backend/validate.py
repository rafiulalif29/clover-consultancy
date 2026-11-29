"""Input validation and sanitization helpers."""

import re

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
VALID_MESSAGE_STATUSES = {"new", "in_progress", "scheduled", "resolved"}


def clean_str(value, max_len: int) -> str:
    """Trim a string value and cap its length; return empty string for non-strings."""
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_len]


def validate_email(value) -> str | None:
    """Validate and normalize an email address, or return None if invalid."""
    email = clean_str(value, 254).lower()
    return email if EMAIL_RE.match(email) else None


def validate_password_pair(body: dict) -> dict[str, str]:
    """Validate password and optional confirmPassword fields."""
    errors: dict[str, str] = {}
    password = body.get("password") if isinstance(body.get("password"), str) else ""
    if len(password) < 8:
        errors["password"] = "Password must be at least 8 characters."
    elif len(password) > 128:
        errors["password"] = "Password must be 128 characters or fewer."

    confirm = body.get("confirmPassword")
    if isinstance(confirm, str) and confirm != password:
        errors["confirmPassword"] = "Passwords do not match."
    return errors


def validate_contact(body, require_message: bool = False) -> tuple[dict[str, str], dict[str, str]]:
    """Validate contact form or customer consultation booking payload."""
    b = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}

    email = validate_email(b.get("email"))
    if not email:
        errors["email"] = "Please enter a valid email address."

    full_name = clean_str(b.get("name"), 120)
    if not full_name:
        parts = [clean_str(b.get("firstName"), 60), clean_str(b.get("lastName"), 60)]
        full_name = clean_str(" ".join(p for p in parts if p), 120)

    message = clean_str(b.get("message"), 2000)
    if require_message and len(message) < 5:
        errors["message"] = "Please provide at least a brief summary (5+ characters)."

    data = {
        "title": clean_str(b.get("title"), 120),
        "name": full_name,
        "email": email or "",
        "phone": clean_str(b.get("phone"), 40),
        "company": clean_str(b.get("company"), 120),
        "companySize": clean_str(b.get("companySize"), 40),
        "location": clean_str(b.get("location"), 120),
        "interest": clean_str(b.get("interest"), 120),
        "plan": clean_str(b.get("plan"), 80),
        "preferredDate": clean_str(b.get("preferredDate"), 40),
        "message": message,
    }
    return errors, data


def validate_account_register(body, with_profile: bool = False) -> tuple[dict[str, str], dict[str, str]]:
    """Validate admin or customer registration payload."""
    b = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}

    name = clean_str(b.get("name"), 80)
    if len(name) < 2:
        errors["name"] = "Name must be at least 2 characters."

    email = validate_email(b.get("email"))
    if not email:
        errors["email"] = "Please enter a valid email address."

    errors.update(validate_password_pair(b))
    password = b.get("password") if isinstance(b.get("password"), str) else ""

    data = {"name": name, "email": email or "", "password": password}
    if with_profile:
        data.update(
            {
                "phone": clean_str(b.get("phone"), 40),
                "company": clean_str(b.get("company"), 120),
                "companySize": clean_str(b.get("companySize"), 40),
                "location": clean_str(b.get("location"), 120),
            }
        )
    return errors, data


def validate_login(body) -> tuple[dict[str, str], dict[str, str]]:
    """Validate login payload for admins and customers."""
    b = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}

    email = validate_email(b.get("email"))
    if not email:
        errors["email"] = "Please enter a valid email address."

    password = b.get("password") if isinstance(b.get("password"), str) else ""
    if not password:
        errors["password"] = "Please enter your password."

    return errors, {"email": email or "", "password": password}


def validate_customer_profile(body) -> tuple[dict[str, str], dict[str, str]]:
    """Validate customer profile update payload."""
    b = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}

    name = clean_str(b.get("name"), 80)
    if len(name) < 2:
        errors["name"] = "Full name must be at least 2 characters."

    return errors, {
        "name": name,
        "phone": clean_str(b.get("phone"), 40),
        "company": clean_str(b.get("company"), 120),
        "companySize": clean_str(b.get("companySize"), 40),
        "location": clean_str(b.get("location"), 120),
    }
