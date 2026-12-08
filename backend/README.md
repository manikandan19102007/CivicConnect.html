# CivicConnect – Full-Stack Python Backend & JARVIS AI

## Architecture Overview

- **Frontend:** `index.html` (preserved CivicConnect UI/UX extended with JWT Auth, Profile/Notifications, AI Intake Assistant, Admin Analytics Charts, and the JARVIS AI Assistant widget).
- **Backend:** FastAPI (`backend/main.py`) + SQLAlchemy 2.0 (`backend/models.py`) + SQLite (local) / PostgreSQL (production).
- **Security:** PBKDF2-HMAC-SHA256 salted password hashing, HS256 JWT tokens, Role-Based Access Control (`citizen` vs `admin`), Pillow image validation/EXIF stripping, AI endpoint rate limiting, and Admin Audit Logs.
- **JARVIS AI Control:** Real tool-calling architecture (`backend/services/jarvis_service.py` + `website_control.py`) with preview/confirmation, automatic `SiteVersion` backups, and rollback support.

---

## Windows Installation & Startup

1. **Install Python 3.11+** from [python.org](https://www.python.org/downloads/) (check **"Add Python to PATH"**).
2. Open PowerShell in `d:\CivicConnect`:

```powershell
cd d:\CivicConnect
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```

3. **Configure Environment Variables:**

```powershell
Copy-Item backend\.env.example backend\.env
```

Edit `backend\.env` to set:
- `SECRET_KEY` (strong random string)
- `ADMIN_BOOTSTRAP_PASSWORD` (your initial admin password, e.g. a strong secret; never hardcode in source)
- `LLM_API_KEY` (optional Gemini or OpenAI API key for live LLM tool-calling; works offline with built-in tool router if omitted)

4. **Create / Reset an Admin Account Anytime (Interactive CLI):**

```powershell
python -m backend.seed_admin
```

5. **Run the Full-Stack Server:**

```powershell
uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

6. Open your browser:
- **Website:** http://127.0.0.1:8000/
- **Swagger API Docs:** http://127.0.0.1:8000/docs

---

## Testing Instructions

Run the automated FastAPI `TestClient` suite:

```powershell
pytest backend\tests\test_api.py -v
```
