"""Clover Consultancy — Python / Flask Backend.

Serves the static website from /public and exposes a JSON REST API:
  Public endpoints:
    GET    /api/health
    POST   /api/contact
    POST   /api/newsletter
  Customer auth & portal endpoints:
    POST   /api/customer/register
    POST   /api/customer/login
    POST   /api/customer/logout
    GET    /api/customer/me
    PATCH  /api/customer/profile
    POST   /api/customer/password
    GET    /api/customer/dashboard
    GET    /api/customer/consultations
    POST   /api/customer/consultations
    DELETE /api/customer/consultations/<id>
  Admin auth & management endpoints:
    POST   /api/admin/register
    POST   /api/admin/login
    POST   /api/admin/logout
    GET    /api/admin/me
    GET    /api/admin/stats
    GET    /api/admin/messages
    PATCH  /api/admin/messages/<id>
    DELETE /api/admin/messages/<id>
    GET    /api/admin/subscribers
    DELETE /api/admin/subscribers/<id>
    GET    /api/admin/admins
    GET    /api/admin/customers
"""

from datetime import datetime, timezone
from pathlib import Path
import re
from flask import Flask, g, jsonify, make_response, request, send_from_directory
from werkzeug.exceptions import HTTPException

from backend.auth import (
    cookie_name_for,
    extract_token,
    hash_password,
    hash_token,
    issue_session,
    require_admin,
    require_customer,
    verify_password,
)
from backend.config import Config
from backend.db import Database, utc_now_iso
from backend.rate_limit import RateLimiter
from backend.validate import (
    VALID_MESSAGE_STATUSES,
    clean_str,
    parse_amount,
    validate_account_register,
    validate_contact,
    validate_customer_profile,
    validate_email,
    validate_login,
    validate_password_pair,
    validate_payment_account,
    validate_pricing_plan,
)


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    if test_config:
        app.config.update(test_config)

    app.db = Database(app.config["DB_PATH"])
    limiter = RateLimiter(app.config["RATE_LIMIT_MAX"], app.config["RATE_LIMIT_WINDOW"])
    auth_limiter = RateLimiter(max(app.config["RATE_LIMIT_MAX"] * 4, 20), app.config["RATE_LIMIT_WINDOW"])
    public_dir = Path(app.config["PUBLIC_DIR"])

    # ---- CORS & Security Headers -----------------------------------------
    @app.after_request
    def add_headers(response):
        if request.path.startswith("/api/"):
            origin = request.headers.get("Origin")
            response.headers["Access-Control-Allow-Origin"] = origin or "*"
            if origin:
                response.headers["Access-Control-Allow-Credentials"] = "true"
                response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        return response

    @app.route("/api/<path:_any>", methods=["OPTIONS"])
    def api_preflight(_any):
        return ("", 204)

    class InvalidJsonError(Exception):
        """Raised when a request body contains malformed JSON."""

    def _json_body() -> dict:
        data = request.get_json(silent=True)
        if data is None and request.data:
            raise InvalidJsonError("Invalid JSON payload.")
        return data if isinstance(data, dict) else {}

    def _auth_response(kind: str, account: dict, status_code: int):
        token, _ = issue_session(app.db, kind, account["id"], app.config["SESSION_TTL_HOURS"])
        payload_key = "admin" if kind == "admin" else "customer"
        resp = make_response(jsonify({"ok": True, "token": token, payload_key: account}), status_code)
        resp.set_cookie(
            cookie_name_for(kind),
            token,
            max_age=app.config["SESSION_TTL_HOURS"] * 3600,
            httponly=True,
            samesite="Lax",
            path="/",
        )
        return resp

    def _handle_login(kind: str):
        body = _json_body()
        errors, data = validate_login(body)
        if errors:
            first_error = next(iter(errors.values()))
            return jsonify({"ok": False, "error": first_error, "errors": errors}), 400

        row = app.db.get_account_by_email(kind, data["email"])
        if not row or not verify_password(row["password_hash"], data["password"]):
            return jsonify({"ok": False, "error": "Invalid email or password."}), 401

        app.db.touch_login(kind, row["id"])
        account = app.db.get_account_by_id(kind, row["id"])
        # Strip password_hash cleanly via explicit dict copy
        account.pop("password_hash", None)
        safe = {
            "id": account["id"],
            "name": account["name"],
            "email": account["email"],
            "createdAt": account["created_at"],
            "lastLoginAt": account["last_login_at"],
        }
        if kind == "admin":
            safe["role"] = account["role"]
        else:
            safe.update(
                {
                    "phone": account["phone"],
                    "company": account["company"],
                    "companySize": account["company_size"],
                    "location": account["location"],
                }
            )
        return _auth_response(kind, safe, 200)

    def _handle_logout(kind: str):
        token = extract_token(kind)
        if token:
            app.db.delete_session(kind, hash_token(token))
        resp = make_response(jsonify({"ok": True, "message": "Signed out."}), 200)
        resp.delete_cookie(cookie_name_for(kind), path="/")
        return resp

    # ---- Public API -------------------------------------------------------
    @app.get("/api/health")
    def health():
        return jsonify({"ok": True, "backend": "python-flask", "time": utc_now_iso()})

    @app.post("/api/contact")
    @limiter.limit
    def submit_contact():
        body = _json_body()
        errors, data = validate_contact(body, price_resolver=app.db.resolve_plan_amount)
        if errors:
            first_error = next(iter(errors.values()))
            return jsonify({"ok": False, "error": first_error, "errors": errors}), 400
        if body.get("website"):
            return jsonify({"ok": True, "message": "Thanks! Your message has been received."})

        customer_id = None
        cust_token = extract_token("customer")
        if cust_token:
            cust = app.db.get_session_account("customer", hash_token(cust_token))
            if cust:
                customer_id = cust["id"]

        saved = app.db.add_message(data, customer_id=customer_id)
        print(f"[contact] new message #{saved['id']} from {saved['email']}")
        return (
            jsonify(
                {
                    "ok": True,
                    "message": "Thanks! Your message has been received. We'll be in touch within one business day.",
                }
            ),
            201,
        )

    @app.post("/api/newsletter")
    @limiter.limit
    def subscribe_newsletter():
        body = _json_body()
        email = validate_email(body.get("email"))
        if not email:
            return jsonify({"ok": False, "errors": {"email": "Please enter a valid email address."}}), 400
        added, _ = app.db.add_subscriber(email)
        return (
            jsonify(
                {
                    "ok": True,
                    "message": "Thanks for subscribing!" if added else "You're already subscribed. Thanks!",
                }
            ),
            201 if added else 200,
        )

    # ---- Customer Authentication & Portal API -----------------------------
    @app.post("/api/customer/register")
    @auth_limiter.limit
    def customer_register():
        body = _json_body()
        errors, data = validate_account_register(body, with_profile=True)
        if errors:
            first_error = next(iter(errors.values()))
            return jsonify({"ok": False, "error": first_error, "errors": errors}), 400

        try:
            customer = app.db.create_customer(
                name=data["name"],
                email=data["email"],
                password_hash=hash_password(data["password"]),
                phone=data["phone"],
                company=data["company"],
                company_size=data["companySize"],
                location=data["location"],
            )
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc), "errors": {"email": str(exc)}}), 409

        print(f"[customer] registered #{customer['id']} ({customer['email']})")
        return _auth_response("customer", customer, 201)

    @app.post("/api/customer/login")
    @auth_limiter.limit
    def customer_login():
        return _handle_login("customer")

    @app.post("/api/customer/logout")
    def customer_logout():
        return _handle_logout("customer")

    @app.get("/api/customer/me")
    @require_customer
    def customer_me():
        return jsonify({"ok": True, "customer": g.current_customer})

    @app.patch("/api/customer/profile")
    @require_customer
    def customer_update_profile():
        body = _json_body()
        errors, data = validate_customer_profile(body)
        if errors:
            first_error = next(iter(errors.values()))
            return jsonify({"ok": False, "error": first_error, "errors": errors}), 400
        updated = app.db.update_customer_profile(g.current_customer["id"], data)
        if not updated:
            return jsonify({"ok": False, "error": "Customer account not found."}), 404
        return jsonify({"ok": True, "customer": updated, "message": "Profile updated successfully."})

    @app.post("/api/customer/password")
    @require_customer
    def customer_change_password():
        body = _json_body()
        current_pw = body.get("currentPassword") if isinstance(body.get("currentPassword"), str) else ""
        if not current_pw:
            return jsonify({"ok": False, "error": "Please enter your current password."}), 400

        row = app.db.get_account_by_id("customer", g.current_customer["id"])
        if not row or not verify_password(row["password_hash"], current_pw):
            return jsonify({"ok": False, "error": "Current password is incorrect."}), 401

        pw_errors = validate_password_pair(body)
        if pw_errors:
            return jsonify({"ok": False, "error": next(iter(pw_errors.values())), "errors": pw_errors}), 400

        app.db.update_customer_password(g.current_customer["id"], hash_password(body["password"]))
        return jsonify({"ok": True, "message": "Password updated successfully."})

    @app.get("/api/customer/sync")
    @require_customer
    def customer_sync():
        c = g.current_customer
        return jsonify({"ok": True, "version": app.db.get_customer_sync_version(c["id"], c["email"])})

    @app.get("/api/customer/dashboard")
    @require_customer
    def customer_dashboard():
        c = g.current_customer
        status = request.args.get("status", "all").strip().lower()
        if status != "all" and status not in VALID_MESSAGE_STATUSES:
            return jsonify({"ok": False, "error": "Invalid status filter."}), 400
        query = request.args.get("q", "").strip()
        stats = app.db.get_customer_stats(c["id"], c["email"])
        items = app.db.list_messages(status=status, query=query, customer_id=c["id"], customer_email=c["email"])
        return jsonify({"ok": True, "customer": c, "stats": stats, "consultations": items})

    @app.get("/api/customer/consultations")
    @require_customer
    def customer_list_consultations():
        c = g.current_customer
        status = request.args.get("status", "all").strip().lower()
        if status != "all" and status not in VALID_MESSAGE_STATUSES:
            return jsonify({"ok": False, "error": "Invalid status filter."}), 400
        query = request.args.get("q", "").strip()
        items = app.db.list_messages(status=status, query=query, customer_id=c["id"], customer_email=c["email"])
        return jsonify({"ok": True, "items": items})

    @app.post("/api/customer/consultations")
    @require_customer
    @limiter.limit
    def customer_create_consultation():
        c = g.current_customer
        body = dict(_json_body())
        # Fill defaults from customer's authenticated profile
        body.setdefault("name", c["name"])
        body["email"] = c["email"]
        body.setdefault("phone", c["phone"])
        body.setdefault("company", c["company"])
        body.setdefault("companySize", c["companySize"])
        body.setdefault("location", c["location"])

        errors, data = validate_contact(body, require_message=True, require_plan=True, price_resolver=app.db.resolve_plan_amount)
        if errors:
            return jsonify({"ok": False, "error": next(iter(errors.values())), "errors": errors}), 400
        if not data["title"]:
            data["title"] = data["interest"] or "Strategy Consultation Request"

        saved = app.db.add_message(data, customer_id=c["id"])
        print(f"[consultation] customer #{c['id']} submitted request #{saved['id']}")
        return jsonify({"ok": True, "item": saved, "message": "Consultation request submitted!"}), 201

    @app.delete("/api/customer/consultations/<int:msg_id>")
    @require_customer
    def customer_cancel_consultation(msg_id: int):
        c = g.current_customer
        removed = app.db.delete_message(msg_id, customer_id=c["id"], customer_email=c["email"])
        if not removed:
            return jsonify({"ok": False, "error": "Consultation request not found."}), 404
        return jsonify({"ok": True, "message": "Consultation request cancelled."})

    @app.post("/api/customer/consultations/<int:msg_id>/pay")
    @require_customer
    def customer_pay_consultation(msg_id: int):
        c = g.current_customer
        body = _json_body()
        amount = parse_amount(body.get("amount"), -1.0)
        if amount is None or amount <= 0:
            return jsonify({"ok": False, "error": "Please enter a valid payment amount."}), 400
        payment_method = clean_str(body.get("paymentMethod"), 60)
        if not payment_method or payment_method.lower() == "pay later":
            return jsonify({"ok": False, "error": "Please select a payment method (e.g. bKash, Nagad, Rocket, Card, Bank Transfer)."}), 400
        payment_account, acct_err = validate_payment_account(payment_method, body.get("paymentAccount"))
        if acct_err:
            return jsonify({"ok": False, "error": acct_err}), 400
        payment_ref = clean_str(body.get("paymentRef"), 80)

        updated, err = app.db.record_customer_payment(
            msg_id,
            customer_id=c["id"],
            customer_email=c["email"],
            amount=amount,
            payment_method=payment_method,
            payment_account=payment_account,
            payment_ref=payment_ref,
        )
        if err:
            code = 404 if "not found" in err.lower() else 400
            return jsonify({"ok": False, "error": err}), code
        return jsonify({"ok": True, "item": updated, "message": f"Payment of ${amount:,.2f} recorded via {payment_method}."})

    # ---- Admin Authentication API ----------------------------------------
    @app.post("/api/admin/register")
    @auth_limiter.limit
    def admin_register():
        body = _json_body()
        errors, data = validate_account_register(body, with_profile=False)
        if errors:
            first_error = next(iter(errors.values()))
            return jsonify({"ok": False, "error": first_error, "errors": errors}), 400

        try:
            admin = app.db.create_admin(data["name"], data["email"], hash_password(data["password"]))
        except ValueError as exc:
            return jsonify({"ok": False, "error": str(exc), "errors": {"email": str(exc)}}), 409

        print(f"[admin] registered #{admin['id']} ({admin['email']})")
        return _auth_response("admin", admin, 201)

    @app.post("/api/admin/login")
    @auth_limiter.limit
    def admin_login():
        return _handle_login("admin")

    @app.post("/api/admin/logout")
    def admin_logout():
        return _handle_logout("admin")

    @app.get("/api/admin/me")
    @require_admin
    def admin_me():
        return jsonify({"ok": True, "admin": g.current_admin})

    # ---- Admin Management API --------------------------------------------
    @app.get("/api/admin/sync")
    @require_admin
    def admin_sync():
        return jsonify({"ok": True, "version": app.db.get_admin_sync_version()})

    @app.get("/api/admin/stats")
    @require_admin
    def admin_stats():
        return jsonify({"ok": True, "stats": app.db.get_stats()})

    @app.get("/api/admin/messages")
    @require_admin
    def admin_list_messages():
        status = request.args.get("status", "all").strip().lower()
        if status != "all" and status not in VALID_MESSAGE_STATUSES:
            return jsonify({"ok": False, "error": "Invalid status filter."}), 400
        query = request.args.get("q", "").strip()
        return jsonify({"ok": True, "items": app.db.list_messages(status=status, query=query)})

    @app.patch("/api/admin/messages/<int:msg_id>")
    @require_admin
    def admin_update_message(msg_id: int):
        body = _json_body()
        status = None
        if "status" in body and body["status"] is not None:
            status = str(body["status"]).strip().lower()
            if status not in VALID_MESSAGE_STATUSES:
                return (
                    jsonify({"ok": False, "error": "Status must be 'new', 'in_progress', 'scheduled', 'resolved', or 'cancelled'."}),
                    400,
                )

        admin_note = None
        if "adminNote" in body and body["adminNote"] is not None:
            admin_note = clean_str(body["adminNote"], 1000)

        total_amount = None
        if "totalAmount" in body and body["totalAmount"] is not None and body["totalAmount"] != "":
            total_amount = parse_amount(body["totalAmount"], -1.0)
            if total_amount is None:
                return jsonify({"ok": False, "error": "Total amount must be a valid non-negative number."}), 400

        paid_amount = None
        if "paidAmount" in body and body["paidAmount"] is not None and body["paidAmount"] != "":
            paid_amount = parse_amount(body["paidAmount"], -1.0)
            if paid_amount is None:
                return jsonify({"ok": False, "error": "Paid amount must be a valid non-negative number."}), 400

        payment_method = None
        if "paymentMethod" in body and body["paymentMethod"] is not None:
            payment_method = clean_str(body["paymentMethod"], 60)

        payment_account = None
        if "paymentAccount" in body and body["paymentAccount"] is not None:
            raw_acct = clean_str(body["paymentAccount"], 60)
            if raw_acct and payment_method:
                payment_account, acct_err = validate_payment_account(payment_method, raw_acct)
                if acct_err:
                    return jsonify({"ok": False, "error": acct_err}), 400
            else:
                payment_account = raw_acct

        payment_ref = None
        if "paymentRef" in body and body["paymentRef"] is not None:
            payment_ref = clean_str(body["paymentRef"], 80)

        if all(v is None for v in (status, admin_note, total_amount, paid_amount, payment_method, payment_account, payment_ref)):
            return jsonify({"ok": False, "error": "Provide status, adminNote, or payment details to update."}), 400

        updated = app.db.update_message(
            msg_id,
            status=status,
            admin_note=admin_note,
            total_amount=total_amount,
            paid_amount=paid_amount,
            payment_method=payment_method,
            payment_account=payment_account,
            payment_ref=payment_ref,
        )
        if not updated:
            return jsonify({"ok": False, "error": "Message not found."}), 404
        return jsonify({"ok": True, "item": updated})

    @app.delete("/api/admin/messages/<int:msg_id>")
    @require_admin
    def admin_delete_message(msg_id: int):
        removed = app.db.delete_message(msg_id)
        if not removed:
            return jsonify({"ok": False, "error": "Message not found."}), 404
        return jsonify({"ok": True})

    @app.get("/api/admin/subscribers")
    @require_admin
    def admin_list_subscribers():
        query = request.args.get("q", "").strip()
        return jsonify({"ok": True, "items": app.db.list_subscribers(query=query)})

    @app.delete("/api/admin/subscribers/<int:sub_id>")
    @require_admin
    def admin_delete_subscriber(sub_id: int):
        removed = app.db.delete_subscriber(sub_id)
        if not removed:
            return jsonify({"ok": False, "error": "Subscriber not found."}), 404
        return jsonify({"ok": True})

    @app.get("/api/admin/admins")
    @require_admin
    def admin_list_admins():
        return jsonify({"ok": True, "items": app.db.list_accounts("admin")})

    @app.get("/api/admin/customers")
    @require_admin
    def admin_list_customers():
        query = request.args.get("q", "").strip()
        return jsonify({"ok": True, "items": app.db.list_accounts("customer", query=query)})

    @app.post("/api/admin/blog")
    @require_admin
    def admin_create_blog_post():
        body = _json_body()
        title = clean_str(body.get("title"), 140)
        excerpt = clean_str(body.get("excerpt"), 300)
        category = clean_str(body.get("category"), 60) or "Business Strategy"
        body_text = clean_str(body.get("body"), 8000)
        image = clean_str(body.get("image"), 200) or "assets/img/bimg-1.jpg"
        if len(title) < 4 or len(body_text) < 20:
            return jsonify({"ok": False, "error": "Title (4+ chars) and article body (20+ chars) are required."}), 400
        if not excerpt:
            excerpt = body_text[:155].rstrip() + ("..." if len(body_text) > 155 else "")
        slug_base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "article"
        slug = f"{slug_base}-{int(datetime.now(timezone.utc).timestamp())}"
        words = max(1, len(body_text.split()))
        read_time = f"{max(1, round(words / 180))} min read"
        published_at = datetime.now(timezone.utc).strftime("%d %b %Y")
        created = app.db.create_blog_post(
            {
                "slug": slug,
                "title": title,
                "excerpt": excerpt,
                "category": category,
                "author": g.current_admin["name"],
                "readTime": read_time,
                "publishedAt": published_at,
                "image": image,
                "body": body_text,
            }
        )
        return jsonify({"ok": True, "item": created}), 201

    @app.delete("/api/admin/blog/<int:post_id>")
    @require_admin
    def admin_delete_blog_post(post_id: int):
        removed = app.db.delete_blog_post(post_id)
        if not removed:
            return jsonify({"ok": False, "error": "Blog post not found."}), 404
        return jsonify({"ok": True})

    # ---- Admin Pricing Plans CMS -----------------------------------------
    @app.get("/api/admin/plans")
    @require_admin
    def admin_list_plans():
        return jsonify({"ok": True, "items": app.db.list_pricing_plans(active_only=False)})

    @app.post("/api/admin/plans")
    @require_admin
    def admin_create_plan():
        body = _json_body()
        errors, data = validate_pricing_plan(body, partial=False)
        if errors:
            return jsonify({"ok": False, "error": next(iter(errors.values())), "errors": errors}), 400
        slug_base = re.sub(r"[^a-z0-9]+", "-", data["name"].lower()).strip("-") or "plan"
        data["slug"] = f"{slug_base}-{int(datetime.now(timezone.utc).timestamp())}"
        created = app.db.create_pricing_plan(data)
        return jsonify({"ok": True, "item": created}), 201

    @app.patch("/api/admin/plans/<int:plan_id>")
    @require_admin
    def admin_update_plan(plan_id: int):
        body = _json_body()
        errors, data = validate_pricing_plan(body, partial=True)
        if errors:
            return jsonify({"ok": False, "error": next(iter(errors.values())), "errors": errors}), 400
        if not data:
            return jsonify({"ok": False, "error": "Provide plan fields to update."}), 400
        updated = app.db.update_pricing_plan(plan_id, data)
        if not updated:
            return jsonify({"ok": False, "error": "Pricing plan not found."}), 404
        return jsonify({"ok": True, "item": updated})

    @app.delete("/api/admin/plans/<int:plan_id>")
    @require_admin
    def admin_delete_plan(plan_id: int):
        removed = app.db.delete_pricing_plan(plan_id)
        if not removed:
            return jsonify({"ok": False, "error": "Pricing plan not found."}), 404
        return jsonify({"ok": True})

    # ---- Public CMS Content API -------------------------------------------
    @app.get("/api/content/plans")
    def content_plans():
        return jsonify({"ok": True, "items": app.db.list_pricing_plans(active_only=True)})

    @app.get("/api/content/services")
    def content_services():
        return jsonify({"ok": True, "items": app.db.list_services()})

    @app.get("/api/content/services/<slug>")
    def content_service_detail(slug: str):
        item = app.db.get_service(slug)
        if not item:
            return jsonify({"ok": False, "error": "Service not found."}), 404
        return jsonify({"ok": True, "item": item})

    @app.get("/api/content/case-studies")
    def content_case_studies():
        cat = request.args.get("category", "all").strip()
        return jsonify({"ok": True, "items": app.db.list_case_studies(category=cat)})

    @app.get("/api/content/case-studies/<slug>")
    def content_case_study_detail(slug: str):
        item = app.db.get_case_study(slug)
        if not item:
            return jsonify({"ok": False, "error": "Case study not found."}), 404
        return jsonify({"ok": True, "item": item})

    @app.get("/api/content/blog")
    def content_blog():
        cat = request.args.get("category", "all").strip()
        q = request.args.get("q", "").strip()
        return jsonify({"ok": True, "items": app.db.list_blog_posts(category=cat, query=q)})

    @app.get("/api/content/blog/<slug>")
    def content_blog_detail(slug: str):
        item = app.db.get_blog_post(slug)
        if not item:
            return jsonify({"ok": False, "error": "Article not found."}), 404
        related = [p for p in app.db.list_blog_posts() if p["slug"] != slug][:2]
        return jsonify({"ok": True, "item": item, "related": related})

    # ---- Static Website ---------------------------------------------------
    @app.get("/")
    def serve_index():
        return send_from_directory(public_dir, "index.html")

    @app.get("/<path:req_path>")
    def serve_static(req_path: str):
        if req_path.startswith("api/"):
            return jsonify({"ok": False, "error": "Not found."}), 404
        candidate = (public_dir / req_path).resolve()
        if public_dir.resolve() not in candidate.parents and candidate != public_dir.resolve():
            return jsonify({"ok": False, "error": "Not found."}), 404
        if candidate.is_file():
            return send_from_directory(public_dir, req_path)
        html_candidate = (public_dir / f"{req_path}.html").resolve()
        if html_candidate.is_file() and public_dir.resolve() in html_candidate.parents:
            return send_from_directory(public_dir, f"{req_path}.html")
        return send_from_directory(public_dir, "index.html"), 404

    # ---- Error Handlers ---------------------------------------------------
    @app.errorhandler(InvalidJsonError)
    def handle_invalid_json(err):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": str(err)}), 400
        return ("Bad Request", 400)

    @app.errorhandler(413)
    def handle_too_large(_err):
        return jsonify({"ok": False, "error": "Request body too large."}), 413

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": err.description or "Request error."}), err.code
        return err

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Unhandled error: %s", err)
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "Something went wrong on the server."}), 500
        return ("Internal Server Error", 500)

    return app


if __name__ == "__main__":
    application = create_app()
    port = application.config["PORT"]
    print(f"Clover Consultancy (Python/Flask) running at http://localhost:{port}")
    print(f"Customer portal:                           http://localhost:{port}/login.html")
    print(f"Admin panel:                               http://localhost:{port}/admin.html")
    application.run(host=application.config["HOST"], port=port, debug=False)
