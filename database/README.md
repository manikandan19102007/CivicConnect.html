# CivicConnect Database Layer

All persistent database logic, SQLAlchemy ORM models, and SQLite storage live in `database/`.

## Contents

- `database.py` — SQLAlchemy `engine`, `SessionLocal`, `Base`, `get_db()`, and `init_database()`
- `models.py` — 10 ORM models (`User`, `Administrator`, `Department`, `Complaint`, `ComplaintHistory`, `Notification`, `AIConversation`, `SiteConfig`, `SiteVersion`, `AuditLog`)
- `init_db.py` — Standalone script to create tables and seed starter departments, complaints, and site config
- `schema.sql` — Relational DDL reference compatible with SQLite and PostgreSQL
- `civicconnect.db` — Local SQLite database file (created automatically; gitignored)

## Initialize Database Manually

```powershell
cd d:\CivicConnect
python database\init_db.py
```

For production PostgreSQL, set `DATABASE_URL=postgresql+psycopg2://user:password@host:5432/civicconnect` in `backend/.env`.
