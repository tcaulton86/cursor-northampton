# Cursor Northampton – Credits Distribution

Web app for managing and distributing Cursor AI referral credits at Cursor Northampton events.

- **Frontend:** React (Vite) + React-Bootstrap
- **Backend:** FastAPI + SQLAlchemy + Pydantic
- **Database:** Neon PostgreSQL on Vercel; SQLite for local-only fallback
- **Deploy:** Two Vercel projects with a same-origin `/api` proxy (no production CORS)

## Repository layout

```
frontend/   Vite React app (static on Vercel)
backend/    FastAPI app (@vercel/python via api/index.py)
sample/     Example Luma attendees CSV + referral codes CSV
```

## Local development

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # optional; defaults seed admin@example.com / changeme
PYTHONPATH=. uvicorn app.main:app --reload --port 8009
```

With no `DATABASE_URL`, the API uses `backend/local.db` (SQLite). Never use SQLite on Vercel.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Vite app calls `http://localhost:8009` in development.

### Smoke test flow

1. Admin login: `admin@example.com` / `changeme` (or your `.env` values)
2. Upload [`sample/attendees.csv`](sample/attendees.csv) and [`sample/referral_codes.csv`](sample/referral_codes.csv)
3. Click **Map Credits** (extra codes remain unused)
4. Attendee login with e.g. `alex.rivera@example.com` (passwordless) → QR + referral URL

## Deploy to Vercel + Neon (mandatory)

Create **two** Vercel projects from this repo (or two linked directories).

### 1. Backend project

- Root directory: `backend`
- Runtime: Python (`@vercel/python` via [`backend/vercel.json`](backend/vercel.json) → [`backend/api/index.py`](backend/api/index.py))
- In Vercel → Storage, attach **Neon** (or set a Postgres URL manually)
- Environment variables:
  - `JWT_SECRET` — long random string
  - `ADMIN_EMAIL` / `ADMIN_PASSWORD` — first-run admin seed
  - `FRONTEND_ORIGIN` — comma-separated frontend URLs, e.g. `https://your-frontend.vercel.app`
  - Neon injects `DATABASE_URL` / `POSTGRES_URL` / etc.; the app picks the first non-empty and normalizes to `postgresql+psycopg2://` with `sslmode=require`
- Deploy and note the backend hostname, e.g. `https://cursor-northampton-api.vercel.app`

### 2. Frontend project

- Root directory: `frontend`
- Edit [`frontend/vercel.json`](frontend/vercel.json): replace `YOUR_BACKEND.vercel.app` with your backend hostname:

```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "https://cursor-northampton-api.vercel.app/:path*"
    },
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

- No `VITE_API_BASE_URL` is required for production: the client uses `/api` (same origin), so the rewrite proxies to the backend without CORS.

### First-deploy checklist

- [ ] Neon attached; backend sees a Postgres URL
- [ ] `JWT_SECRET`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `FRONTEND_ORIGIN` set on backend
- [ ] Frontend rewrite points at the live backend domain
- [ ] Admin can import both CSVs, map credits, export
- [ ] Attendee can log in by email and see only their own QR/URL

## API overview

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/auth/admin/login` | — | Admin JWT |
| POST | `/auth/attendee/login` | — | Attendee JWT (email only) |
| POST | `/auth/logout` | — | Client discards token |
| GET | `/attendee/me` | Attendee | Own referral code/URL |
| GET | `/admin/stats` | Admin | Dashboard counters |
| POST | `/admin/attendees/preview\|import` | Admin | Attendee CSV |
| POST | `/admin/referral-codes/preview\|import` | Admin | Codes CSV |
| POST | `/admin/map-credits` | Admin | Idempotent 1:1 mapping |
| GET | `/admin/attendees` | Admin | Search/filter |
| PATCH/DELETE | `/admin/attendees/{id}` | Admin | Edit / delete (releases code) |
| POST | `/admin/reassign` | Admin | Swap code; free previous |
| GET | `/admin/export` | Admin | Mapping CSV |
| GET | `/health` | — | Health check |

## Environment examples

See [`backend/.env.example`](backend/.env.example) and [`frontend/.env.example`](frontend/.env.example).
