"""Citizen complaint submission, tracking, public listing, and AI intake assistant routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.auth import enforce_ai_rate_limit, get_current_user, get_optional_user
from backend.schemas import AIAssistRequest, AIAssistResponse, ComplaintPublicOut
from database.database import get_db
from database.models import Complaint, User
from backend.services.ai_service import (
    assist_complaint,
    detect_category_heuristic,
    detect_priority_heuristic,
    summarize_complaint_text,
)
from backend.services.complaint_service import create_complaint_record, validate_and_save_image


router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


@router.post("", response_model=ComplaintPublicOut, status_code=status.HTTP_201_CREATED)
async def submit_complaint(
    citizen_name: str = Form(..., min_length=2, max_length=120),
    citizen_email: str = Form(..., min_length=5, max_length=160),
    citizen_mobile: str = Form(..., min_length=10, max_length=20),
    category: str = Form(..., min_length=2, max_length=100),
    title: str = Form(..., min_length=4, max_length=160),
    description: str = Form(..., min_length=8, max_length=3000),
    city: str = Form(..., min_length=2, max_length=100),
    area: str = Form(..., min_length=2, max_length=120),
    location: str = Form(..., min_length=2, max_length=255),
    priority: str = Form("Medium"),
    latitude: Optional[float] = Form(None),
    longitude: Optional[float] = Form(None),
    photo: Optional[UploadFile] = File(None),
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    if priority not in ("Low", "Medium", "High", "Critical"):
        priority = "Medium"

    image_url = ""
    if photo and photo.filename:
        image_url = await validate_and_save_image(photo)

    combined = f"{title} {description}"
    ai_cat = detect_category_heuristic(combined)
    ai_prio = detect_priority_heuristic(combined)
    ai_sum = summarize_complaint_text(
        category=category, title=title, description=description, area=area, priority=priority
    )

    complaint = create_complaint_record(
        db,
        user=current_user,
        citizen_name=citizen_name,
        citizen_email=citizen_email,
        citizen_mobile=citizen_mobile,
        category=category,
        title=title,
        description=description,
        city=city,
        area=area,
        location=location,
        latitude=latitude,
        longitude=longitude,
        priority=priority,
        image_url=image_url,
        ai_summary=ai_sum,
        ai_suggested_category=ai_cat,
        ai_suggested_priority=ai_prio,
    )
    return complaint


@router.get("/stats/public")
def public_statistics(db: Session = Depends(get_db)):
    total = db.query(func.count(Complaint.id)).scalar() or 0
    resolved = db.query(func.count(Complaint.id)).filter(Complaint.status == "Resolved").scalar() or 0
    active = db.query(func.count(Complaint.id)).filter(Complaint.status.notin_(["Resolved", "Rejected"])).scalar() or 0
    citizens = db.query(func.count(User.id)).filter(User.role == "citizen").scalar() or 0
    return {
        "total_complaints": total,
        "resolved_complaints": resolved,
        "active_complaints": active,
        "registered_citizens": citizens,
    }


@router.get("/mine", response_model=List[ComplaintPublicOut])
def my_complaints(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(Complaint)
        .filter((Complaint.user_id == current_user.id) | (func.lower(Complaint.citizen_email) == current_user.email.lower()))
        .order_by(Complaint.created_at.desc())
        .all()
    )


@router.post("/ai-assist", response_model=AIAssistResponse)
async def complaint_ai_assist(
    payload: AIAssistRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    enforce_ai_rate_limit(request, current_user)
    return await assist_complaint(
        db,
        title=payload.title,
        description=payload.description,
        area=payload.area,
        city=payload.city,
    )


@router.get("", response_model=List[ComplaintPublicOut])
def list_public_complaints(
    search: str = "",
    category: str = "",
    status_filter: str = "",
    location: str = "",
    db: Session = Depends(get_db),
):
    q = db.query(Complaint)
    if category and category != "All":
        q = q.filter(Complaint.category == category)
    if status_filter and status_filter != "All":
        q = q.filter(Complaint.status == status_filter)
    if location and location != "All":
        q = q.filter(Complaint.area == location)
    if search.strip():
        like = f"%{search.strip().lower()}%"
        q = q.filter(
            func.lower(Complaint.complaint_code).like(like)
            | func.lower(Complaint.title).like(like)
            | func.lower(Complaint.area).like(like)
            | func.lower(Complaint.location).like(like)
        )
    return q.order_by(Complaint.created_at.desc()).limit(200).all()


@router.get("/{complaint_code}", response_model=ComplaintPublicOut)
def get_complaint_by_code(complaint_code: str, db: Session = Depends(get_db)):
    item = db.query(Complaint).filter(func.upper(Complaint.complaint_code) == complaint_code.strip().upper()).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint ID not found.")
    return item
