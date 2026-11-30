"""Input validation and sanitization helpers."""

import re

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
VALID_MESSAGE_STATUSES = {"new", "in_progress", "scheduled", "resolved", "cancelled"}
VALID_PAYMENT_STATUSES = {"unpaid", "partial", "paid"}
VALID_PAYMENT_METHODS = [
    "bKash",
    "Nagad",
    "Rocket",
    "Card (Visa/Mastercard)",
    "Bank Transfer",
    "Cash",
    "Pay Later",
]
MOBILE_WALLET_METHODS = {"bkash", "nagad", "rocket"}


def validate_payment_account(payment_method: str, raw_account) -> tuple[str, str | None]:
    """Validate mobile number for MFS wallets or card number (masked) for cards."""
    method = (payment_method or "").strip()
    m_low = method.lower()
    val = clean_str(raw_account, 60)

    if m_low in MOBILE_WALLET_METHODS:
        compact = re.sub(r"[\s\-()]", "", val)
        if not re.fullmatch(r"\+?\d{10,15}", compact):
            return "", f"Please enter a valid mobile number for {method}."
        return compact, None

    if m_low.startswith("card"):
        digits = re.sub(r"[\s\-]", "", val)
        # Allow already-masked values when admin updates other fields
        if val.startswith("Card •••• ") and len(val) >= 14:
            return val, None
        if not re.fullmatch(r"\d{13,19}", digits):
            return "", "Please enter a valid 13–19 digit card number."
        return f"Card •••• {digits[-4:]}", None

    return val, None

PLAN_PRICE_MAP = {
    "growth sprint": 1950.0,
    "growth sprint (monthly)": 1950.0,
    "growth sprint ($1,950/mo)": 1950.0,
    "growth sprint (quarterly)": 1650.0,
    "scale partner": 4800.0,
    "scale partner (monthly)": 4800.0,
    "scale partner ($4,800/mo)": 4800.0,
    "scale partner (quarterly)": 4080.0,
    "enterprise advisory": 9500.0,
    "enterprise advisory (monthly)": 9500.0,
    "enterprise advisory ($9,500+/mo)": 9500.0,
    "enterprise advisory (quarterly)": 8075.0,
    "custom project sprint": 0.0,
}


def resolve_plan_price(plan_name: str) -> float:
    """Return the default USD price for a selected plan name, or 0.0 if custom/unset."""
    key = (plan_name or "").strip().lower()
    if key in PLAN_PRICE_MAP:
        return PLAN_PRICE_MAP[key]
    for prefix, price in (
        ("growth sprint (quarterly)", 1650.0),
        ("growth sprint", 1950.0),
        ("scale partner (quarterly)", 4080.0),
        ("scale partner", 4800.0),
        ("enterprise advisory (quarterly)", 8075.0),
        ("enterprise advisory", 9500.0),
    ):
        if key.startswith(prefix):
            return price
    return 0.0


def parse_amount(value, default: float = 0.0) -> float | None:
    """Parse a non-negative monetary amount, or return None if invalid."""
    if value is None or value == "":
        return default
    try:
        num = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if num < 0 or num > 1_000_000:
        return None
    return num


def compute_payment_status(total_amount: float, paid_amount: float) -> str:
    """Derive payment status ('unpaid', 'partial', or 'paid') from amounts."""
    if total_amount > 0 and paid_amount >= total_amount:
        return "paid"
    if paid_amount > 0:
        return "partial"
    return "unpaid"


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


def validate_contact(
    body,
    require_message: bool = False,
    require_plan: bool = False,
    price_resolver=None,
) -> tuple[dict[str, str], dict[str, str]]:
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

    plan = clean_str(b.get("plan"), 80)
    if require_plan and not plan:
        errors["plan"] = "Please select a consultation package."
    total_amount = price_resolver(plan) if price_resolver else resolve_plan_price(plan)
    paid_amount = parse_amount(b.get("paidAmount"), 0.0)
    if paid_amount is None:
        errors["paidAmount"] = "Paid amount must be a valid non-negative number."
        paid_amount = 0.0
    if total_amount > 0 and paid_amount > total_amount:
        paid_amount = total_amount

    payment_method = clean_str(b.get("paymentMethod"), 60)
    payment_ref = clean_str(b.get("paymentRef"), 80)
    payment_account = ""
    if paid_amount > 0 and not payment_method:
        errors["paymentMethod"] = "Please select a payment method."
    elif paid_amount > 0 and payment_method.lower() != "pay later":
        payment_account, acct_err = validate_payment_account(payment_method, b.get("paymentAccount"))
        if acct_err:
            errors["paymentAccount"] = acct_err
    else:
        payment_account = clean_str(b.get("paymentAccount"), 60)

    data = {
        "title": clean_str(b.get("title"), 120),
        "name": full_name,
        "email": email or "",
        "phone": clean_str(b.get("phone"), 40),
        "company": clean_str(b.get("company"), 120),
        "companySize": clean_str(b.get("companySize"), 40),
        "location": clean_str(b.get("location"), 120),
        "interest": clean_str(b.get("interest"), 120),
        "plan": plan,
        "totalAmount": total_amount,
        "paidAmount": paid_amount,
        "paymentStatus": compute_payment_status(total_amount, paid_amount),
        "paymentMethod": payment_method,
        "paymentAccount": payment_account,
        "paymentRef": payment_ref,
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


def validate_pricing_plan(body, partial: bool = False) -> tuple[dict[str, str], dict]:
    """Validate create or update payload for a consulting pricing plan."""
    b = body if isinstance(body, dict) else {}
    errors: dict[str, str] = {}
    data: dict = {}

    if not partial or "name" in b:
        name = clean_str(b.get("name"), 80)
        if len(name) < 2:
            errors["name"] = "Plan name must be at least 2 characters."
        else:
            data["name"] = name

    if not partial or "badge" in b:
        data["badge"] = clean_str(b.get("badge"), 40)

    if not partial or "description" in b:
        desc = clean_str(b.get("description"), 400)
        if not partial and len(desc) < 5:
            errors["description"] = "Please provide a brief plan description."
        else:
            data["description"] = desc

    if not partial or "monthlyPrice" in b:
        mp = parse_amount(b.get("monthlyPrice"), 0.0)
        if mp is None:
            errors["monthlyPrice"] = "Monthly price must be a valid non-negative number."
        else:
            data["monthlyPrice"] = mp

    if not partial or "quarterlyPrice" in b:
        qp = parse_amount(b.get("quarterlyPrice"), None)
        if qp is None and ("quarterlyPrice" in b and b.get("quarterlyPrice") not in (None, "")):
            errors["quarterlyPrice"] = "Quarterly price must be a valid non-negative number."
        elif qp is not None:
            data["quarterlyPrice"] = qp
        elif not partial:
            mp_val = data.get("monthlyPrice", 0.0)
            data["quarterlyPrice"] = round(mp_val * 0.85, 2) if mp_val > 0 else 0.0

    if not partial or "priceSuffix" in b:
        data["priceSuffix"] = clean_str(b.get("priceSuffix"), 12)

    if not partial or "features" in b:
        raw_feats = b.get("features")
        if isinstance(raw_feats, str):
            feats = [clean_str(line, 160) for line in raw_feats.splitlines() if clean_str(line, 160)]
        elif isinstance(raw_feats, list):
            feats = [clean_str(item, 160) for item in raw_feats if clean_str(item, 160)]
        else:
            feats = []
        if not partial and not feats:
            errors["features"] = "Please add at least one feature bullet."
        else:
            data["features"] = feats

    if not partial or "isFeatured" in b:
        data["isFeatured"] = bool(b.get("isFeatured"))
    if not partial or "isActive" in b:
        data["isActive"] = True if ("isActive" not in b and not partial) else bool(b.get("isActive"))
    if "sortOrder" in b:
        try:
            data["sortOrder"] = int(b["sortOrder"])
        except (TypeError, ValueError):
            data["sortOrder"] = 0
    elif not partial:
        data["sortOrder"] = 10

    return errors, data
