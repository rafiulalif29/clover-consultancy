# Clover Consultancy — Full-Stack Website (Python + Flask + SQLite)

A 9-page consulting website with a **Python (Flask + SQLite) backend** and a password-protected **Admin Panel** supporting admin registration, login, session management, contact inquiry tracking, and newsletter subscriber management.

---

## 1. Run the Python Backend

You need **Python 3.10+** (tested on Python 3.13).

### Windows (PowerShell)
```powershell
cd clover-consultancy-fullstack
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### macOS / Linux
```bash
cd clover-consultancy-fullstack
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open:
| URL | What it is |
|---|---|
| http://localhost:3000 | Main website |
| http://localhost:3000/admin.html | Admin Panel (Sign In & Register Admin Account) |
| http://localhost:3000/api/health | Server health check (`backend: "python-flask"`) |

---

## 2. Project Structure

```
clover-consultancy-fullstack/
├── app.py                   Flask application, routes, static serving, error handling
├── requirements.txt         Python dependencies (Flask)
├── backend/
│   ├── config.py            Environment & .env configuration
│   ├── db.py                SQLite schema & data access layer (data/clover.db)
│   ├── auth.py              Password hashing (Werkzeug) & SHA-256 session tokens
│   ├── validate.py          Input validation & sanitization
│   └── rate_limit.py        Per-IP sliding-window rate limiter
├── public/                  Static front end (9 pages + Admin Panel)
│   ├── index.html ... contact.html
│   ├── admin.html           Admin Login, Registration, Dashboard, Messages & Subscribers
│   ├── css/style.css
│   ├── js/main.js
│   └── assets/img/
├── tests/
│   └── test_api.py          Automated Python unit & API tests
└── .env.example             Optional environment variables (PORT, DB_PATH, SECRET_KEY)
```

---

## 3. API Reference

### Public Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Returns `{ ok: true, backend: "python-flask", time }` |
| `POST` | `/api/contact` | Saves a contact inquiry (supports home form & full contact form) |
| `POST` | `/api/newsletter` | Subscribes an email (case-insensitive deduplication) |

### Admin Auth Endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/api/admin/register` | Register a new admin account (`name`, `email`, `password`, `confirmPassword`) |
| `POST` | `/api/admin/login` | Sign in with `email` & `password` (issues HttpOnly cookie + Bearer token) |
| `POST` | `/api/admin/logout` | Invalidates active session & clears cookie |
| `GET` | `/api/admin/me` | Returns the currently authenticated admin profile |

### Protected Admin Endpoints (require valid session)
| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/admin/stats` | Dashboard counts (total messages, new inquiries, subscribers, admins) |
| `GET` | `/api/admin/messages` | List messages (supports `?status=` and `?q=` search) |
| `PATCH` | `/api/admin/messages/:id` | Update message status (`new`, `in_progress`, `resolved`) |
| `DELETE` | `/api/admin/messages/:id` | Delete a contact message |
| `GET` | `/api/admin/subscribers` | List newsletter subscribers (supports `?q=` search) |
| `DELETE` | `/api/admin/subscribers/:id` | Remove a subscriber |
| `GET` | `/api/admin/admins` | List registered admin accounts (safe fields only) |

---

## 4. Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Runs automated tests against the Flask app using an isolated temporary SQLite database.

---

## 5. Deploy Live on Render (Full-Stack)

This repository includes `render.yaml`, `Procfile`, and `gunicorn` in `requirements.txt`.

1. Go to [render.com](https://render.com) and sign in with GitHub.
2. Click **New +** → **Blueprint** (or **Web Service**) and connect `rafiulalif29/clover-consultancy`.
3. Render automatically reads `render.yaml` (`buildCommand: pip install -r requirements.txt`, `startCommand: gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 1 --threads 4`).
4. Click **Apply** / **Deploy** — your full-stack site (static pages, REST API, SQLite database, Client Portal, and Admin Panel) will be live at `https://<your-service>.onrender.com`.
