# CivicConnect – Smart Public Complaint Management System

A full-stack, responsive municipal civic complaint platform powered by **Python FastAPI**, **SQLAlchemy**, **JWT Authentication**, and the **JARVIS AI** tool-calling assistant.

## Folder Structure

```text
CivicConnect/
├── frontend/
│   ├── index.html
│   ├── css/
│   │   ├── style.css
│   │   ├── admin.css
│   │   └── responsive.css
│   ├── js/
│   │   ├── api.js
│   │   ├── auth.js
│   │   ├── complaints.js
│   │   ├── admin.js
│   │   ├── jarvis.js
│   │   └── main.js
│   ├── assets/
│   │   ├── icons/civicconnect-logo.svg
│   │   ├── images/
│   │   └── fonts/
│   └── README.md
│
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── auth.py
│   ├── seed_admin.py
│   ├── routes/
│   ├── services/
│   ├── tests/
│   ├── uploads/
│   ├── civicconnect.db
│   ├── requirements.txt
│   ├── .env
│   ├── .env.example
│   └── README.md
│
├── .gitignore
└── README.md
```

---

## Starting the Backend (Windows PowerShell)

```powershell
cd d:\CivicConnect\backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

- **Swagger API Docs:** http://127.0.0.1:8000/docs
- **Integrated Full-Stack App:** http://127.0.0.1:8000/

## Starting the Frontend Separately (Optional Static Server)

If you want to serve `frontend/` independently (e.g. during UI development while the FastAPI backend runs on port `8000`):

```powershell
cd d:\CivicConnect\frontend
python -m http.server 5500
```

Then open **http://127.0.0.1:5500/**.

## Running Automated Tests

```powershell
cd d:\CivicConnect
python -m pytest backend\tests\test_api.py -v
```
