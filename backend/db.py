"""SQLite persistence layer for Clover Consultancy."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from backend.seed_content import BLOG_POSTS_SEED, CASE_STUDIES_SEED, PRICING_PLANS_SEED, SERVICES_SEED
from backend.validate import compute_payment_status, resolve_plan_price


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format with Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row_to_message(row: sqlite3.Row) -> dict:
    keys = set(row.keys())
    total_amount = round(float(row["total_amount"] or 0.0), 2) if "total_amount" in keys else 0.0
    paid_amount = round(float(row["paid_amount"] or 0.0), 2) if "paid_amount" in keys else 0.0
    due_amount = round(max(0.0, total_amount - paid_amount), 2)
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "title": row["title"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "company": row["company"],
        "companySize": row["company_size"],
        "location": row["location"],
        "interest": row["interest"],
        "plan": row["plan"] if "plan" in keys else "",
        "totalAmount": total_amount,
        "paidAmount": paid_amount,
        "dueAmount": due_amount,
        "paymentStatus": row["payment_status"] if "payment_status" in keys else compute_payment_status(total_amount, paid_amount),
        "paymentMethod": row["payment_method"] if "payment_method" in keys else "",
        "paymentAccount": row["payment_account"] if "payment_account" in keys else "",
        "paymentRef": row["payment_ref"] if "payment_ref" in keys else "",
        "paidAt": row["paid_at"] if "paid_at" in keys else None,
        "preferredDate": row["preferred_date"],
        "message": row["message"],
        "status": row["status"],
        "adminNote": row["admin_note"],
        "updatedAt": row["updated_at"],
        "createdAt": row["created_at"],
    }


def _row_to_subscriber(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "createdAt": row["created_at"],
    }


def _row_to_admin_safe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "createdAt": row["created_at"],
        "lastLoginAt": row["last_login_at"],
    }


def _row_to_customer_safe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "company": row["company"],
        "companySize": row["company_size"],
        "location": row["location"],
        "createdAt": row["created_at"],
        "lastLoginAt": row["last_login_at"],
    }


_ACCOUNT_CONFIG = {
    "admin": {
        "table": "admins",
        "session_table": "admin_sessions",
        "fk_col": "admin_id",
        "row_mapper": _row_to_admin_safe,
    },
    "customer": {
        "table": "customers",
        "session_table": "customer_sessions",
        "fk_col": "customer_id",
        "row_mapper": _row_to_customer_safe,
    },
}


class Database:
    """SQLite wrapper for inquiries, subscribers, admins, customers, and sessions."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _ensure_column(self, conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
        cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'admin',
                    created_at TEXT NOT NULL,
                    last_login_at TEXT
                );

                CREATE TABLE IF NOT EXISTS admin_sessions (
                    token_hash TEXT PRIMARY KEY,
                    admin_id INTEGER NOT NULL REFERENCES admins(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    phone TEXT NOT NULL DEFAULT '',
                    company TEXT NOT NULL DEFAULT '',
                    company_size TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    last_login_at TEXT
                );

                CREATE TABLE IF NOT EXISTS customer_sessions (
                    token_hash TEXT PRIMARY KEY,
                    customer_id INTEGER NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER REFERENCES customers(id) ON DELETE SET NULL,
                    title TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL DEFAULT '',
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL DEFAULT '',
                    company TEXT NOT NULL DEFAULT '',
                    company_size TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL DEFAULT '',
                    interest TEXT NOT NULL DEFAULT '',
                    plan TEXT NOT NULL DEFAULT '',
                    total_amount REAL NOT NULL DEFAULT 0,
                    paid_amount REAL NOT NULL DEFAULT 0,
                    payment_status TEXT NOT NULL DEFAULT 'unpaid',
                    payment_method TEXT NOT NULL DEFAULT '',
                    payment_account TEXT NOT NULL DEFAULT '',
                    payment_ref TEXT NOT NULL DEFAULT '',
                    paid_at TEXT,
                    preferred_date TEXT NOT NULL DEFAULT '',
                    message TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'new',
                    admin_note TEXT NOT NULL DEFAULT '',
                    updated_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS subscribers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS services (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    short_desc TEXT NOT NULL,
                    image TEXT NOT NULL,
                    hero_image TEXT NOT NULL,
                    highlights_json TEXT NOT NULL,
                    sections_json TEXT NOT NULL,
                    quote TEXT NOT NULL,
                    quote_author TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS case_studies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    client TEXT NOT NULL,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    category TEXT NOT NULL,
                    year TEXT NOT NULL,
                    location TEXT NOT NULL,
                    services TEXT NOT NULL,
                    duration TEXT NOT NULL,
                    image TEXT NOT NULL,
                    hero_image TEXT NOT NULL,
                    challenge TEXT NOT NULL,
                    approach TEXT NOT NULL,
                    stats_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS blog_posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    excerpt TEXT NOT NULL,
                    category TEXT NOT NULL,
                    author TEXT NOT NULL,
                    read_time TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    image TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pricing_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slug TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    badge TEXT NOT NULL DEFAULT '',
                    description TEXT NOT NULL DEFAULT '',
                    monthly_price REAL NOT NULL DEFAULT 0,
                    quarterly_price REAL NOT NULL DEFAULT 0,
                    price_suffix TEXT NOT NULL DEFAULT '',
                    features_json TEXT NOT NULL DEFAULT '[]',
                    is_featured INTEGER NOT NULL DEFAULT 0,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )
            # Migrate existing databases created before customer portal support
            self._ensure_column(conn, "messages", "customer_id", "INTEGER REFERENCES customers(id) ON DELETE SET NULL")
            self._ensure_column(conn, "messages", "title", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "plan", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "total_amount", "REAL NOT NULL DEFAULT 0")
            self._ensure_column(conn, "messages", "paid_amount", "REAL NOT NULL DEFAULT 0")
            self._ensure_column(conn, "messages", "payment_status", "TEXT NOT NULL DEFAULT 'unpaid'")
            self._ensure_column(conn, "messages", "payment_method", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "payment_account", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "payment_ref", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "paid_at", "TEXT")
            self._ensure_column(conn, "messages", "preferred_date", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "admin_note", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "messages", "updated_at", "TEXT")
            self._seed_content(conn)

    def _seed_content(self, conn: sqlite3.Connection) -> None:
        if conn.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
            for s in SERVICES_SEED:
                conn.execute(
                    """
                    INSERT INTO services (
                        slug, title, short_desc, image, hero_image,
                        highlights_json, sections_json, quote, quote_author
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        s["slug"],
                        s["title"],
                        s["short_desc"],
                        s["image"],
                        s["hero_image"],
                        json.dumps(s["highlights"]),
                        json.dumps(s["sections"]),
                        s["quote"],
                        s["quote_author"],
                    ),
                )

        if conn.execute("SELECT COUNT(*) FROM case_studies").fetchone()[0] == 0:
            for c in CASE_STUDIES_SEED:
                conn.execute(
                    """
                    INSERT INTO case_studies (
                        slug, client, title, summary, category, year, location,
                        services, duration, image, hero_image, challenge, approach, stats_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c["slug"],
                        c["client"],
                        c["title"],
                        c["summary"],
                        c["category"],
                        c["year"],
                        c["location"],
                        c["services"],
                        c["duration"],
                        c["image"],
                        c["hero_image"],
                        c["challenge"],
                        c["approach"],
                        json.dumps(c["stats"]),
                    ),
                )

        if conn.execute("SELECT COUNT(*) FROM blog_posts").fetchone()[0] == 0:
            created = utc_now_iso()
            for b in BLOG_POSTS_SEED:
                conn.execute(
                    """
                    INSERT INTO blog_posts (
                        slug, title, excerpt, category, author,
                        read_time, published_at, image, body, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        b["slug"],
                        b["title"],
                        b["excerpt"],
                        b["category"],
                        b["author"],
                        b["read_time"],
                        b["published_at"],
                        b["image"],
                        b["body"],
                        created,
                    ),
                )

        if conn.execute("SELECT COUNT(*) FROM pricing_plans").fetchone()[0] == 0:
            now = utc_now_iso()
            for p in PRICING_PLANS_SEED:
                conn.execute(
                    """
                    INSERT INTO pricing_plans (
                        slug, name, badge, description, monthly_price, quarterly_price,
                        price_suffix, features_json, is_featured, is_active, sort_order,
                        updated_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p["slug"],
                        p["name"],
                        p["badge"],
                        p["description"],
                        p["monthly_price"],
                        p["quarterly_price"],
                        p["price_suffix"],
                        json.dumps(p["features"]),
                        1 if p["is_featured"] else 0,
                        1 if p["is_active"] else 0,
                        p["sort_order"],
                        now,
                        now,
                    ),
                )

    # ---- Messages / Consultations -----------------------------------------
    def add_message(self, data: dict, customer_id: int | None = None) -> dict:
        created_at = utc_now_iso()
        total_amount = round(float(data.get("totalAmount") or 0.0), 2)
        paid_amount = round(float(data.get("paidAmount") or 0.0), 2)
        payment_status = data.get("paymentStatus") or compute_payment_status(total_amount, paid_amount)
        paid_at = created_at if paid_amount > 0 else None
        with self._connect() as conn:
            resolved_cid = customer_id
            if resolved_cid is None and data.get("email"):
                cust = conn.execute("SELECT id FROM customers WHERE email = ?", (data["email"],)).fetchone()
                if cust:
                    resolved_cid = cust["id"]
            cur = conn.execute(
                """
                INSERT INTO messages (
                    customer_id, title, name, email, phone, company, company_size,
                    location, interest, plan, total_amount, paid_amount, payment_status,
                    payment_method, payment_account, payment_ref, paid_at, preferred_date, message,
                    status, admin_note, updated_at, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', '', ?, ?)
                """,
                (
                    resolved_cid,
                    data.get("title", ""),
                    data.get("name", ""),
                    data.get("email", ""),
                    data.get("phone", ""),
                    data.get("company", ""),
                    data.get("companySize", ""),
                    data.get("location", ""),
                    data.get("interest", ""),
                    data.get("plan", ""),
                    total_amount,
                    paid_amount,
                    payment_status,
                    data.get("paymentMethod", ""),
                    data.get("paymentAccount", ""),
                    data.get("paymentRef", ""),
                    paid_at,
                    data.get("preferredDate", ""),
                    data.get("message", ""),
                    created_at,
                    created_at,
                ),
            )
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (cur.lastrowid,)).fetchone()
            return _row_to_message(row)

    def list_messages(
        self,
        status: str | None = None,
        query: str | None = None,
        customer_id: int | None = None,
        customer_email: str | None = None,
    ) -> list[dict]:
        clauses = []
        params: list = []
        if customer_id is not None and customer_email:
            clauses.append("(customer_id = ? OR email = ?)")
            params.extend([customer_id, customer_email])
        elif customer_id is not None:
            clauses.append("customer_id = ?")
            params.append(customer_id)

        if status and status != "all":
            clauses.append("status = ?")
            params.append(status)
        if query:
            like = f"%{query.strip()}%"
            clauses.append(
                "(title LIKE ? OR name LIKE ? OR email LIKE ? OR company LIKE ? OR message LIKE ? OR interest LIKE ? OR plan LIKE ?)"
            )
            params.extend([like, like, like, like, like, like, like])

        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        sql = f"SELECT * FROM messages {where} ORDER BY id DESC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_message(r) for r in rows]

    def update_message(
        self,
        msg_id: int,
        status: str | None = None,
        admin_note: str | None = None,
        total_amount: float | None = None,
        paid_amount: float | None = None,
        payment_method: str | None = None,
        payment_account: str | None = None,
        payment_ref: str | None = None,
    ) -> dict | None:
        with self._connect() as conn:
            current = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,)).fetchone()
            if not current:
                return None

            updates = []
            params: list = []
            if status is not None:
                updates.append("status = ?")
                params.append(status)
            if admin_note is not None:
                updates.append("admin_note = ?")
                params.append(admin_note)
            if payment_method is not None:
                updates.append("payment_method = ?")
                params.append(payment_method)
            if payment_account is not None:
                updates.append("payment_account = ?")
                params.append(payment_account)
            if payment_ref is not None:
                updates.append("payment_ref = ?")
                params.append(payment_ref)

            if total_amount is not None or paid_amount is not None:
                new_total = round(total_amount if total_amount is not None else float(current["total_amount"] or 0.0), 2)
                new_paid = round(paid_amount if paid_amount is not None else float(current["paid_amount"] or 0.0), 2)
                if new_total > 0 and new_paid > new_total:
                    new_paid = new_total
                new_status = compute_payment_status(new_total, new_paid)
                updates.extend(["total_amount = ?", "paid_amount = ?", "payment_status = ?"])
                params.extend([new_total, new_paid, new_status])
                if new_paid > 0:
                    updates.append("paid_at = ?")
                    params.append(utc_now_iso())

            if not updates:
                return None
            updates.append("updated_at = ?")
            params.append(utc_now_iso())
            params.append(msg_id)
            conn.execute(f"UPDATE messages SET {', '.join(updates)} WHERE id = ?", params)
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,)).fetchone()
            return _row_to_message(row)

    def record_customer_payment(
        self,
        msg_id: int,
        customer_id: int,
        customer_email: str,
        amount: float,
        payment_method: str,
        payment_account: str = "",
        payment_ref: str = "",
    ) -> tuple[dict | None, str | None]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM messages WHERE id = ? AND (customer_id = ? OR email = ?)",
                (msg_id, customer_id, customer_email),
            ).fetchone()
            if not row:
                return None, "Consultation request not found."

            total_amount = round(float(row["total_amount"] or 0.0), 2)
            paid_amount = round(float(row["paid_amount"] or 0.0), 2)
            due_amount = round(max(0.0, total_amount - paid_amount), 2)
            if total_amount <= 0:
                return None, "No invoice amount set yet for this consultation."
            if due_amount <= 0:
                return None, "This consultation is already fully paid."
            if amount <= 0:
                return None, "Payment amount must be greater than zero."
            if amount > due_amount:
                return None, f"Payment amount exceeds remaining due (${due_amount:,.2f})."

            new_paid = round(paid_amount + amount, 2)
            new_status = compute_payment_status(total_amount, new_paid)
            now = utc_now_iso()
            conn.execute(
                """
                UPDATE messages
                SET paid_amount = ?, payment_status = ?, payment_method = ?,
                    payment_account = ?, payment_ref = ?, paid_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_paid, new_status, payment_method, payment_account, payment_ref, now, now, msg_id),
            )
            updated = conn.execute("SELECT * FROM messages WHERE id = ?", (msg_id,)).fetchone()
            return _row_to_message(updated), None

    def delete_message(self, msg_id: int, customer_id: int | None = None, customer_email: str | None = None) -> bool:
        with self._connect() as conn:
            if customer_id is not None:
                cur = conn.execute(
                    "DELETE FROM messages WHERE id = ? AND (customer_id = ? OR email = ?)",
                    (msg_id, customer_id, customer_email or ""),
                )
            else:
                cur = conn.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
            return cur.rowcount > 0

    # ---- Subscribers ------------------------------------------------------
    def add_subscriber(self, email: str) -> tuple[bool, dict]:
        with self._connect() as conn:
            existing = conn.execute("SELECT * FROM subscribers WHERE email = ?", (email,)).fetchone()
            if existing:
                return False, _row_to_subscriber(existing)
            created_at = utc_now_iso()
            cur = conn.execute(
                "INSERT INTO subscribers (email, created_at) VALUES (?, ?)",
                (email, created_at),
            )
            row = conn.execute("SELECT * FROM subscribers WHERE id = ?", (cur.lastrowid,)).fetchone()
            return True, _row_to_subscriber(row)

    def list_subscribers(self, query: str | None = None) -> list[dict]:
        params: list[str] = []
        where = ""
        if query:
            where = "WHERE email LIKE ?"
            params.append(f"%{query.strip()}%")
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM subscribers {where} ORDER BY id DESC", params).fetchall()
            return [_row_to_subscriber(r) for r in rows]

    def delete_subscriber(self, sub_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM subscribers WHERE id = ?", (sub_id,))
            return cur.rowcount > 0

    # ---- Admins & Customers (shared account/session helpers) --------------
    def create_admin(self, name: str, email: str, password_hash: str) -> dict:
        created_at = utc_now_iso()
        with self._connect() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO admins (name, email, password_hash, role, created_at, last_login_at)
                    VALUES (?, ?, ?, 'admin', ?, ?)
                    """,
                    (name, email, password_hash, created_at, created_at),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("An admin account with this email already exists.") from exc
            row = conn.execute("SELECT * FROM admins WHERE id = ?", (cur.lastrowid,)).fetchone()
            return _row_to_admin_safe(row)

    def create_customer(
        self,
        name: str,
        email: str,
        password_hash: str,
        phone: str = "",
        company: str = "",
        company_size: str = "",
        location: str = "",
    ) -> dict:
        created_at = utc_now_iso()
        with self._connect() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO customers (
                        name, email, password_hash, phone, company,
                        company_size, location, created_at, last_login_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (name, email, password_hash, phone, company, company_size, location, created_at, created_at),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("A customer account with this email already exists.") from exc
            customer_id = cur.lastrowid
            # Link any prior contact inquiries submitted with this email to the new account
            conn.execute(
                "UPDATE messages SET customer_id = ? WHERE email = ? AND customer_id IS NULL",
                (customer_id, email),
            )
            row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
            return _row_to_customer_safe(row)

    def get_account_by_email(self, kind: str, email: str) -> dict | None:
        cfg = _ACCOUNT_CONFIG[kind]
        with self._connect() as conn:
            row = conn.execute(f"SELECT * FROM {cfg['table']} WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None

    def get_account_by_id(self, kind: str, account_id: int) -> dict | None:
        cfg = _ACCOUNT_CONFIG[kind]
        with self._connect() as conn:
            row = conn.execute(f"SELECT * FROM {cfg['table']} WHERE id = ?", (account_id,)).fetchone()
            return dict(row) if row else None

    def list_accounts(self, kind: str, query: str | None = None) -> list[dict]:
        cfg = _ACCOUNT_CONFIG[kind]
        params: list[str] = []
        where = ""
        if query:
            like = f"%{query.strip()}%"
            if kind == "customer":
                where = "WHERE name LIKE ? OR email LIKE ? OR company LIKE ?"
                params.extend([like, like, like])
            else:
                where = "WHERE name LIKE ? OR email LIKE ?"
                params.extend([like, like])
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM {cfg['table']} {where} ORDER BY id DESC", params).fetchall()
            return [cfg["row_mapper"](r) for r in rows]

    def touch_login(self, kind: str, account_id: int) -> None:
        cfg = _ACCOUNT_CONFIG[kind]
        with self._connect() as conn:
            conn.execute(f"UPDATE {cfg['table']} SET last_login_at = ? WHERE id = ?", (utc_now_iso(), account_id))

    def update_customer_profile(self, customer_id: int, data: dict) -> dict | None:
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE customers
                SET name = ?, phone = ?, company = ?, company_size = ?, location = ?
                WHERE id = ?
                """,
                (
                    data["name"],
                    data["phone"],
                    data["company"],
                    data["companySize"],
                    data["location"],
                    customer_id,
                ),
            )
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
            return _row_to_customer_safe(row)

    def update_customer_password(self, customer_id: int, password_hash: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE customers SET password_hash = ? WHERE id = ?", (password_hash, customer_id))

    def create_session(self, kind: str, token_hash: str, account_id: int, expires_at: str) -> None:
        cfg = _ACCOUNT_CONFIG[kind]
        with self._connect() as conn:
            conn.execute(
                f"""
                INSERT INTO {cfg['session_table']} (token_hash, {cfg['fk_col']}, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (token_hash, account_id, utc_now_iso(), expires_at),
            )

    def get_session_account(self, kind: str, token_hash: str) -> dict | None:
        cfg = _ACCOUNT_CONFIG[kind]
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(f"DELETE FROM {cfg['session_table']} WHERE expires_at <= ?", (now,))
            row = conn.execute(
                f"""
                SELECT u.*
                FROM {cfg['session_table']} s
                JOIN {cfg['table']} u ON u.id = s.{cfg['fk_col']}
                WHERE s.token_hash = ? AND s.expires_at > ?
                """,
                (token_hash, now),
            ).fetchone()
            return cfg["row_mapper"](row) if row else None

    def delete_session(self, kind: str, token_hash: str) -> None:
        cfg = _ACCOUNT_CONFIG[kind]
        with self._connect() as conn:
            conn.execute(f"DELETE FROM {cfg['session_table']} WHERE token_hash = ?", (token_hash,))

    # ---- Stats ------------------------------------------------------------
    def get_stats(self) -> dict:
        with self._connect() as conn:
            msg_total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            msg_new = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'new'").fetchone()[0]
            msg_prog = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'in_progress'").fetchone()[0]
            msg_sched = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'scheduled'").fetchone()[0]
            msg_res = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'resolved'").fetchone()[0]
            msg_canc = conn.execute("SELECT COUNT(*) FROM messages WHERE status = 'cancelled'").fetchone()[0]
            sub_total = conn.execute("SELECT COUNT(*) FROM subscribers").fetchone()[0]
            adm_total = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
            cust_total = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
            billing_row = conn.execute(
                "SELECT COALESCE(SUM(total_amount), 0) AS t, COALESCE(SUM(paid_amount), 0) AS p FROM messages WHERE status != 'cancelled'"
            ).fetchone()
        billing_total = round(float(billing_row["t"] or 0.0), 2)
        billing_paid = round(float(billing_row["p"] or 0.0), 2)
        billing_due = round(max(0.0, billing_total - billing_paid), 2)
        return {
            "messagesTotal": msg_total,
            "messagesNew": msg_new,
            "messagesInProgress": msg_prog,
            "messagesScheduled": msg_sched,
            "messagesResolved": msg_res,
            "messagesCancelled": msg_canc,
            "subscribersTotal": sub_total,
            "adminsTotal": adm_total,
            "customersTotal": cust_total,
            "billingTotal": billing_total,
            "billingPaid": billing_paid,
            "billingDue": billing_due,
        }

    def get_customer_stats(self, customer_id: int, customer_email: str) -> dict:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt FROM messages WHERE customer_id = ? OR email = ? GROUP BY status",
                (customer_id, customer_email),
            ).fetchall()
            billing_row = conn.execute(
                """
                SELECT COALESCE(SUM(total_amount), 0) AS t, COALESCE(SUM(paid_amount), 0) AS p
                FROM messages WHERE (customer_id = ? OR email = ?) AND status != 'cancelled'
                """,
                (customer_id, customer_email),
            ).fetchone()
        counts = {r["status"]: r["cnt"] for r in rows}
        total = sum(counts.values())
        billing_total = round(float(billing_row["t"] or 0.0), 2)
        billing_paid = round(float(billing_row["p"] or 0.0), 2)
        billing_due = round(max(0.0, billing_total - billing_paid), 2)
        return {
            "total": total,
            "new": counts.get("new", 0),
            "inProgress": counts.get("in_progress", 0),
            "scheduled": counts.get("scheduled", 0),
            "resolved": counts.get("resolved", 0),
            "cancelled": counts.get("cancelled", 0),
            "active": counts.get("new", 0) + counts.get("in_progress", 0) + counts.get("scheduled", 0),
            "billingTotal": billing_total,
            "billingPaid": billing_paid,
            "billingDue": billing_due,
        }

    def get_admin_sync_version(self) -> str:
        """Return a lightweight fingerprint representing current admin-visible DB state."""
        with self._connect() as conn:
            m = conn.execute(
                """
                SELECT COUNT(*), COALESCE(MAX(id), 0), COALESCE(MAX(updated_at), ''),
                       COALESCE(SUM(total_amount), 0), COALESCE(SUM(paid_amount), 0),
                       COALESCE(GROUP_CONCAT(status), '')
                FROM messages
                """
            ).fetchone()
            s = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM subscribers").fetchone()
            c = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM customers").fetchone()
            a = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM admins").fetchone()
            b = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM blog_posts").fetchone()
            p = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0), COALESCE(MAX(updated_at), '') FROM pricing_plans").fetchone()
        return f"m:{m[0]}:{m[1]}:{m[2]}:{m[3]}:{m[4]}:{m[5]}|s:{s[0]}:{s[1]}|c:{c[0]}:{c[1]}|a:{a[0]}:{a[1]}|b:{b[0]}:{b[1]}|p:{p[0]}:{p[1]}:{p[2]}"

    def get_customer_sync_version(self, customer_id: int, customer_email: str) -> str:
        """Return a lightweight fingerprint representing a customer's consultations and profile."""
        with self._connect() as conn:
            m = conn.execute(
                """
                SELECT COUNT(*), COALESCE(MAX(id), 0), COALESCE(MAX(updated_at), ''),
                       COALESCE(SUM(total_amount), 0), COALESCE(SUM(paid_amount), 0),
                       COALESCE(GROUP_CONCAT(status), '')
                FROM messages WHERE customer_id = ? OR email = ?
                """,
                (customer_id, customer_email),
            ).fetchone()
            u = conn.execute(
                "SELECT name, phone, company, company_size, location FROM customers WHERE id = ?",
                (customer_id,),
            ).fetchone()
            p = conn.execute("SELECT COUNT(*), COALESCE(MAX(id), 0), COALESCE(MAX(updated_at), '') FROM pricing_plans").fetchone()
        prof = "|".join(u) if u else ""
        return f"m:{m[0]}:{m[1]}:{m[2]}:{m[3]}:{m[4]}:{m[5]}|u:{prof}|p:{p[0]}:{p[1]}:{p[2]}"

    # ---- Public CMS Content (Services, Case Studies, Blog) ----------------
    @staticmethod
    def _row_to_service(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "slug": row["slug"],
            "title": row["title"],
            "shortDesc": row["short_desc"],
            "image": row["image"],
            "heroImage": row["hero_image"],
            "highlights": json.loads(row["highlights_json"]),
            "sections": json.loads(row["sections_json"]),
            "quote": row["quote"],
            "quoteAuthor": row["quote_author"],
        }

    @staticmethod
    def _row_to_case_study(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "slug": row["slug"],
            "client": row["client"],
            "title": row["title"],
            "summary": row["summary"],
            "category": row["category"],
            "year": row["year"],
            "location": row["location"],
            "services": row["services"],
            "duration": row["duration"],
            "image": row["image"],
            "heroImage": row["hero_image"],
            "challenge": row["challenge"],
            "approach": row["approach"],
            "stats": json.loads(row["stats_json"]),
        }

    @staticmethod
    def _row_to_blog_post(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "slug": row["slug"],
            "title": row["title"],
            "excerpt": row["excerpt"],
            "category": row["category"],
            "author": row["author"],
            "readTime": row["read_time"],
            "publishedAt": row["published_at"],
            "image": row["image"],
            "body": row["body"],
            "createdAt": row["created_at"],
        }

    def list_services(self) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM services ORDER BY id ASC").fetchall()
            return [self._row_to_service(r) for r in rows]

    def get_service(self, slug: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM services WHERE slug = ?", (slug,)).fetchone()
            return self._row_to_service(row) if row else None

    def list_case_studies(self, category: str | None = None) -> list[dict]:
        params: list[str] = []
        where = ""
        if category and category != "all":
            where = "WHERE category = ?"
            params.append(category)
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM case_studies {where} ORDER BY id ASC", params).fetchall()
            return [self._row_to_case_study(r) for r in rows]

    def get_case_study(self, slug: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM case_studies WHERE slug = ?", (slug,)).fetchone()
            return self._row_to_case_study(row) if row else None

    def list_blog_posts(self, category: str | None = None, query: str | None = None) -> list[dict]:
        clauses = []
        params: list[str] = []
        if category and category != "all":
            clauses.append("category = ?")
            params.append(category)
        if query:
            like = f"%{query.strip()}%"
            clauses.append("(title LIKE ? OR excerpt LIKE ? OR body LIKE ? OR author LIKE ?)")
            params.extend([like, like, like, like])
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM blog_posts {where} ORDER BY id DESC", params).fetchall()
            return [self._row_to_blog_post(r) for r in rows]

    def get_blog_post(self, slug: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM blog_posts WHERE slug = ?", (slug,)).fetchone()
            return self._row_to_blog_post(row) if row else None

    def create_blog_post(self, data: dict) -> dict:
        created = utc_now_iso()
        with self._connect() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO blog_posts (
                        slug, title, excerpt, category, author,
                        read_time, published_at, image, body, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["slug"],
                        data["title"],
                        data["excerpt"],
                        data["category"],
                        data["author"],
                        data["readTime"],
                        data["publishedAt"],
                        data["image"],
                        data["body"],
                        created,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("A blog post with this slug already exists.") from exc
            row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (cur.lastrowid,)).fetchone()
            return self._row_to_blog_post(row)

    def delete_blog_post(self, post_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM blog_posts WHERE id = ?", (post_id,))
            return cur.rowcount > 0

    # ---- Pricing Plans CMS ------------------------------------------------
    @staticmethod
    def _row_to_pricing_plan(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "slug": row["slug"],
            "name": row["name"],
            "badge": row["badge"],
            "description": row["description"],
            "monthlyPrice": round(float(row["monthly_price"] or 0.0), 2),
            "quarterlyPrice": round(float(row["quarterly_price"] or 0.0), 2),
            "priceSuffix": row["price_suffix"],
            "features": json.loads(row["features_json"] or "[]"),
            "isFeatured": bool(row["is_featured"]),
            "isActive": bool(row["is_active"]),
            "sortOrder": row["sort_order"],
            "updatedAt": row["updated_at"],
            "createdAt": row["created_at"],
        }

    def list_pricing_plans(self, active_only: bool = True) -> list[dict]:
        where = "WHERE is_active = 1" if active_only else ""
        with self._connect() as conn:
            rows = conn.execute(f"SELECT * FROM pricing_plans {where} ORDER BY sort_order ASC, id ASC").fetchall()
            return [self._row_to_pricing_plan(r) for r in rows]

    def resolve_plan_amount(self, plan_name: str) -> float:
        key = (plan_name or "").strip().lower()
        if not key:
            return 0.0
        is_quarterly = "(quarterly)" in key
        with self._connect() as conn:
            rows = conn.execute("SELECT name, monthly_price, quarterly_price FROM pricing_plans ORDER BY sort_order ASC, id ASC").fetchall()
        for r in rows:
            pname = (r["name"] or "").strip().lower()
            if key == pname or key.startswith(pname + " ("):
                if is_quarterly and float(r["quarterly_price"] or 0.0) > 0:
                    return round(float(r["quarterly_price"]), 2)
                return round(float(r["monthly_price"] or 0.0), 2)
        return resolve_plan_price(plan_name)

    def create_pricing_plan(self, data: dict) -> dict:
        now = utc_now_iso()
        with self._connect() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO pricing_plans (
                        slug, name, badge, description, monthly_price, quarterly_price,
                        price_suffix, features_json, is_featured, is_active, sort_order,
                        updated_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["slug"],
                        data["name"],
                        data.get("badge", ""),
                        data.get("description", ""),
                        data.get("monthlyPrice", 0.0),
                        data.get("quarterlyPrice", 0.0),
                        data.get("priceSuffix", ""),
                        json.dumps(data.get("features", [])),
                        1 if data.get("isFeatured") else 0,
                        1 if data.get("isActive", True) else 0,
                        data.get("sortOrder", 10),
                        now,
                        now,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise ValueError("A pricing plan with this slug already exists.") from exc
            row = conn.execute("SELECT * FROM pricing_plans WHERE id = ?", (cur.lastrowid,)).fetchone()
            return self._row_to_pricing_plan(row)

    def update_pricing_plan(self, plan_id: int, data: dict) -> dict | None:
        col_map = {
            "name": "name",
            "badge": "badge",
            "description": "description",
            "monthlyPrice": "monthly_price",
            "quarterlyPrice": "quarterly_price",
            "priceSuffix": "price_suffix",
            "sortOrder": "sort_order",
        }
        updates = []
        params: list = []
        for key, col in col_map.items():
            if key in data:
                updates.append(f"{col} = ?")
                params.append(data[key])
        if "features" in data:
            updates.append("features_json = ?")
            params.append(json.dumps(data["features"]))
        if "isFeatured" in data:
            updates.append("is_featured = ?")
            params.append(1 if data["isFeatured"] else 0)
        if "isActive" in data:
            updates.append("is_active = ?")
            params.append(1 if data["isActive"] else 0)
        if not updates:
            return None
        updates.append("updated_at = ?")
        params.append(utc_now_iso())
        params.append(plan_id)
        with self._connect() as conn:
            cur = conn.execute(f"UPDATE pricing_plans SET {', '.join(updates)} WHERE id = ?", params)
            if cur.rowcount == 0:
                return None
            row = conn.execute("SELECT * FROM pricing_plans WHERE id = ?", (plan_id,)).fetchone()
            return self._row_to_pricing_plan(row)

    def delete_pricing_plan(self, plan_id: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM pricing_plans WHERE id = ?", (plan_id,))
            return cur.rowcount > 0
