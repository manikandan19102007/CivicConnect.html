"""FastAPI application entry point for CivicConnect."""

from contextlib import asynccontextmanager
from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.auth import hash_password
from backend.config import get_settings
from backend.routes import admin, complaints, jarvis, notifications, users
from backend.services.complaint_service import DEFAULT_CATEGORY_PHOTOS
from backend.services.website_control import get_or_init_site_config
from database.database import SessionLocal, init_database
from database.models import Administrator, Complaint, ComplaintHistory, Department, User


settings = get_settings()
PROJECT_ROOT = _PROJECT_ROOT
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def seed_initial_data(db: Session) -> None:
    """Populate initial municipal departments, default site config, optional env admin, and starter complaints."""
    departments_seed = [
        ("Roads & Infrastructure", "Asphalt repairs, potholes, lane markings, and road resurfacing.", 48),
        ("Water Supply", "Drinking water distribution, main valves, and pipeline leaks.", 12),
        ("Sanitation", "Solid waste pickup, overflowing public bins, and street sweeping.", 24),
        ("Electrical Maintenance", "Streetlights, LED fixtures, feeder pillars, and electrical hazards.", 24),
        ("Drainage", "Stormwater drains, catch basins, culverts, and flood mitigation.", 12),
        ("Public Works", "Footpaths, parks, public benches, civic halls, and general works.", 72),
    ]
    dept_map = {}
    for name, desc, sla in departments_seed:
        dept = db.query(Department).filter(Department.name == name).first()
        if not dept:
            dept = Department(name=name, description=desc, sla_hours=sla)
            db.add(dept)
            db.flush()
        dept_map[name] = dept

    get_or_init_site_config(db)

    # Seed admin only if explicitly configured via environment variable (never hardcoded)
    if settings.admin_bootstrap_password:
        existing_admin = db.query(User).filter(User.email == settings.admin_bootstrap_email.lower()).first()
        if not existing_admin:
            admin_user = User(
                full_name=settings.admin_bootstrap_name,
                email=settings.admin_bootstrap_email.lower(),
                mobile=settings.admin_bootstrap_mobile,
                password_hash=hash_password(settings.admin_bootstrap_password),
                role="admin",
            )
            db.add(admin_user)
            db.flush()
            db.add(Administrator(user_id=admin_user.id, title="Chief Municipal Admin", department_scope="All Departments"))

    # Seed starter complaints if database is empty so public tracker & analytics work immediately
    if db.query(Complaint).count() == 0:
        starter = [
            {
                "code": "CC-2026-1001",
                "citizen_name": "Arjun Menon",
                "citizen_email": "arjun@example.com",
                "citizen_mobile": "9876543210",
                "category": "Road Damage",
                "title": "Asphalt surface crater near Central Bus Stand",
                "description": "Deep pothole in the left lane causing traffic congestion and unsafe swerving for two-wheelers.",
                "city": "Metro City",
                "area": "City Center",
                "location": "MG Road & Central Bus Junction",
                "priority": "Critical",
                "status": "In Progress",
                "dept": "Roads & Infrastructure",
                "remarks": "Road milling and asphalt patching unit dispatched for night repair.",
            },
            {
                "code": "CC-2026-1002",
                "citizen_name": "Priya Sundaram",
                "citizen_email": "priya@example.com",
                "citizen_mobile": "9840011223",
                "category": "Garbage Overflow",
                "title": "Overflowing community waste bin on Market Street",
                "description": "Public compactor bin has not been cleared since morning and waste is spilling onto the footpath.",
                "city": "Metro City",
                "area": "East Market",
                "location": "East Market Main Cross",
                "priority": "Medium",
                "status": "Assigned",
                "dept": "Sanitation",
                "remarks": "Assigned to Zone-2 evening sanitation clearance vehicle.",
            },
            {
                "code": "CC-2026-1003",
                "citizen_name": "Vikram Rao",
                "citizen_email": "vikram@example.com",
                "citizen_mobile": "9820033445",
                "category": "Drainage Problems",
                "title": "Stormwater drain cleared after silt buildup",
                "description": "Curb catch basin was blocked with leaves causing rainwater stagnation near pedestrian crosswalk.",
                "city": "Metro City",
                "area": "Harbor Ward",
                "location": "Harbor Boulevard Gate 3",
                "priority": "High",
                "status": "Resolved",
                "dept": "Drainage",
                "remarks": "Hydro-jetting team cleared blockage and confirmed smooth water flow.",
            },
            {
                "code": "CC-2026-1004",
                "citizen_name": "Meera Krishnan",
                "citizen_email": "meera@example.com",
                "citizen_mobile": "9811122334",
                "category": "Streetlight Failure",
                "title": "Three dark LED streetlights along School Avenue",
                "description": "Streetlights remain off after 6:30 PM along the pedestrian walkway opposite Government High School.",
                "city": "Metro City",
                "area": "North Park",
                "location": "School Avenue North Block",
                "priority": "High",
                "status": "Under Review",
                "dept": "Electrical Maintenance",
                "remarks": "Electrical inspection supervisor logged relay fault for repair crew.",
            },
            {
                "code": "CC-2026-1005",
                "citizen_name": "Karthik Raj",
                "citizen_email": "karthik@example.com",
                "citizen_mobile": "9899044556",
                "category": "Water Leakage",
                "title": "Main water supply valve leak at Junction 4",
                "description": "Steady clean water seepage from underground street valve chamber onto roadway.",
                "city": "Metro City",
                "area": "Westgate",
                "location": "Westgate 4th Cross Junction",
                "priority": "High",
                "status": "Submitted",
                "dept": "Water Supply",
                "remarks": "Awaiting Water Supply division acknowledgment.",
            },
        ]
        for item in starter:
            dept = dept_map[item["dept"]]
            c = Complaint(
                complaint_code=item["code"],
                citizen_name=item["citizen_name"],
                citizen_email=item["citizen_email"],
                citizen_mobile=item["citizen_mobile"],
                category=item["category"],
                title=item["title"],
                description=item["description"],
                city=item["city"],
                area=item["area"],
                location=item["location"],
                priority=item["priority"],
                status=item["status"],
                department_id=dept.id,
                assigned_department=dept.name,
                image_url=DEFAULT_CATEGORY_PHOTOS.get(item["category"], DEFAULT_CATEGORY_PHOTOS["Other Civic Issues"]),
                admin_remarks=item["remarks"],
                ai_summary=f"[AI Summary] {item['priority']}-priority {item['category']} in {item['area']}: {item['title']}.",
                ai_suggested_category=item["category"],
                ai_suggested_priority=item["priority"],
            )
            db.add(c)
            db.flush()
            db.add(
                ComplaintHistory(
                    complaint_id=c.id,
                    status=item["status"],
                    remarks=item["remarks"],
                    changed_by="Municipal Dispatch",
                )
            )

    db.commit()


_db_initialized = False


def ensure_db_ready() -> None:
    global _db_initialized
    if _db_initialized:
        return
    init_database()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    _db_initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_ready()
    yield


app = FastAPI(
    title="CivicConnect API",
    description="Smart Public Complaint Management System & JARVIS AI Website Control Backend",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def _lazy_init_middleware(request, call_next):
    if not _db_initialized and request.url.path.startswith("/api"):
        ensure_db_ready()
    return await call_next(request)


settings.upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")

if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="frontend_css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="frontend_js")
if (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="frontend_assets")

app.include_router(users.router)
app.include_router(complaints.router)
app.include_router(admin.router)
app.include_router(notifications.router)
app.include_router(jarvis.router)


@app.get("/api/health", tags=["System"])
def health_check():
    from sqlalchemy import text

    ensure_db_ready()
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "error"
    finally:
        db.close()
    return {
        "status": "ok",
        "service": "CivicConnect FastAPI Backend",
        "database": db_status,
        "database_mode": settings.database_mode,
    }


@app.get("/CivicConnect.html", include_in_schema=False)
def serve_standalone_frontend():
    standalone = FRONTEND_DIR / "CivicConnect.html"
    if standalone.exists():
        return FileResponse(str(standalone))
    return serve_frontend()


@app.get("/", include_in_schema=False)
def serve_frontend():
    index_file = FRONTEND_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"message": "CivicConnect API is running. Visit /docs for Swagger UI."}
