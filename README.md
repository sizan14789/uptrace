# Uptrace — API

Backend for a personal uptime monitoring service. Periodically checks registered URLs, records every result, and exposes a REST API for managing monitors and viewing history. Built with FastAPI, asyncpg, and PostgreSQL (Neon).

---

## Features

- **Monitor management** — create, delete, pause/resume monitors via REST
- **Automatic checks** — background scheduler checks each monitor on its own interval
- **Persistent history** — every check stored in PostgreSQL with status, status code, and error
- **Email alerts** — sends a mail when a monitor transitions from UP to DOWN
- **Session auth** — single-password login with a 7-day session cookie
- **Health endpoint** — verifies database connectivity for deployment health checks

---

## Tech Stack

| Component | Technology |
|---|---|
| Runtime | Python 3.12+ |
| Framework | FastAPI |
| Database | PostgreSQL (Neon) |
| DB driver | asyncpg |
| HTTP client | httpx |
| Scheduler | asyncio background task |
| Validation | Pydantic v2 |
| Email | smtplib (Gmail SMTP) |
| Server | uvicorn |

---

## Project Structure

```text
app/
├── main.py          # app setup, lifespan, middleware, router includes
├── config.py        # pydantic-settings — reads .env
├── db.py            # asyncpg connection pool
├── auth.py          # verify_session dependency
├── checker.py       # check_site, record_site, last_check state
├── scheduler.py     # engine loop (tick every 60s)
├── mailer.py        # send_mail via Gmail SMTP
├── models.py        # Pydantic request models
└── routes/
    ├── auth.py      # /auth/login
    ├── monitor.py   # /monitors/*
    ├── dev.py       # /health, /check, /record, /demo-mail
    └── ...
```

---

## Local Setup

### 1. Clone and enter

```bash
git clone <repo-url>
cd uptrace-api
```

### 2. Virtual environment

```bash
python -m venv env
# Windows
env\Scripts\activate
# macOS/Linux
source env/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment variables

Copy `.env.example` to `.env` and fill in:

```env
# Database
DATABASE_URL=postgresql://user:pass@host/db?sslmode=require

# Environment
ENV=dev

# Auth
AUTH_PASSWORD=your_password_here

# Frontend (for CORS)
FRONTEND_URL=http://localhost:3000

# Email (Gmail)
SENDER_MAIL=you@gmail.com
SENDER_MAIL_PASS=your_16_char_app_password
RECEIVER_MAIL=you@gmail.com
```

**Gmail app password:** regular passwords don't work. Enable 2-Step Verification on your Google account, then generate an app password at `myaccount.google.com/apppasswords`. Paste the 16-character code without spaces.

### 5. Database setup

Run the SQL in `schema.sql` (or paste into Neon's SQL editor):

```sql
CREATE TABLE IF NOT EXISTS monitors (
  id         SERIAL PRIMARY KEY,
  name       TEXT NOT NULL,
  url        TEXT NOT NULL,
  interval   INTEGER NOT NULL DEFAULT 60,
  timeout    INTEGER NOT NULL DEFAULT 10000,
  status     TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'PAUSED')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS monitoring_results (
  id            BIGSERIAL PRIMARY KEY,
  monitor_id    INTEGER NOT NULL REFERENCES monitors(id) ON DELETE CASCADE,
  status        TEXT NOT NULL CHECK (status IN ('UP', 'DOWN')),
  status_code   INTEGER,
  error         TEXT,
  checked_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sessions (
  id          TEXT PRIMARY KEY,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at  TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_results_monitor_checked
  ON monitoring_results (monitor_id, checked_at DESC);
```

### 6. Run

```bash
uvicorn app.main:app --reload
```

API at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

**Note:** the scheduler (`engine()`) only starts when `ENV=prod`. In dev, use `GET /record` to trigger checks manually.

---

## API Reference

All routes except `/auth/login` and `/health` require a valid session cookie.

### Auth

| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/login` | Body: `{"password": "..."}`. Sets session cookie. |
| POST | `/auth/logout` | Clears session (if implemented). |
| GET | `/auth/me` | Returns auth status (if implemented). |

### Monitors

| Method | Path | Purpose |
|---|---|---|
| GET | `/monitors` | List all with latest check status |
| POST | `/monitors` | Create a monitor |
| GET | `/monitors/{id}` | Single monitor + latest check |
| DELETE | `/monitors/{id}` | Delete a monitor (cascades results) |
| PATCH | `/monitors/{id}` | Update `status` (ACTIVE/PAUSED) |
| GET | `/monitors/history/{id}` | Check history (with `limit`/`offset`) |

### Dev / utility

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | DB connectivity check (public) |
| GET | `/check` | Check all active, no DB write |
| GET | `/record` | Check all active, write to DB, may send mail |
| GET | `/demo-mail` | Send a test mail |

### Create body

```json
{
  "name": "Google",
  "url": "https://google.com",
  "interval": 60,
  "timeout": 10000
}
```

`interval` in seconds, `timeout` in milliseconds.

---

## Scheduler Behavior

- Runs every 60 seconds when `ENV=prod`
- Each monitor has its own `interval` — checked only when due
- Paused monitors (`status='PAUSED'`) are skipped
- Alert email fires on **UP → DOWN transition only** — no repeat alerts for consecutive DOWNs
- No recovery email (intentional)
- On startup, `last_check` is seeded from the DB so a restart doesn't trigger false alerts

---

## Authentication

Single-password auth. No signup, no usernames.

1. Client POSTs `{"password": "..."}` to `/auth/login`
2. Backend compares against `AUTH_PASSWORD`
3. On match: creates a row in `sessions`, sets an `HttpOnly`, `Secure`, `SameSite=Lax` cookie valid for 7 days
4. Every protected route runs the `verify_session` dependency — checks the cookie against `sessions`, validates `expires_at`

Cookies are `HttpOnly` — JS cannot read them. The frontend must send requests with credentials included.

---

## Deployment (Render)

1. **Push to GitHub**
2. **Create Web Service** on Render:
   - Runtime: Python 3
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/health`
3. **Set environment variables** in Render dashboard — all of the `.env` vars, plus `ENV=prod`
4. **Set `FRONTEND_URL`** to the deployed frontend origin for CORS

**Notes:**
- Render free tier sleeps after 15 min of inactivity — scheduler stops while asleep. Use a paid tier for always-on monitoring.
- `--host 0.0.0.0` is required; uvicorn defaults to `127.0.0.1` which Render can't reach.
- `Secure=True` cookie requires HTTPS — Render provides it automatically.

---

## Environment Variables Reference

| Name | Required | Purpose |
|---|---|---|
| `DATABASE_URL` | Yes | PostgreSQL connection string (Neon) |
| `ENV` | Yes | `DEV` or `PROD` — controls scheduler and cookie security |
| `AUTH_PASSWORD` | Yes | Login password |
| `FRONTEND_URL` | Yes | Allowed CORS origin |
| `SENDER_MAIL` | Yes | Gmail sender address |
| `SENDER_MAIL_PASS` | Yes | Gmail app password (16 chars, no spaces) |
| `RECEIVER_MAIL` | Yes | Alert recipient |

---

## License

Personal project.