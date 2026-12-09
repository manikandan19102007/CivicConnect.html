"""Complaint management, Pillow image validation, status history, and notifications."""

from io import BytesIO
import os
from pathlib import Path
import random
from typing import Optional
import uuid

from fastapi import HTTPException, UploadFile, status
import httpx
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from backend.config import get_settings
from database.models import Complaint, ComplaintHistory, Department, Notification, User


settings = get_settings()

ALLOWED_IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}

CATEGORY_TO_DEPARTMENT = {
    "Road Damage": "Roads & Infrastructure",
    "Drainage Problems": "Drainage",
    "Drainage Blockage": "Drainage",
    "Garbage Overflow": "Sanitation",
    "Garbage Problem": "Sanitation",
    "Sanitation": "Sanitation",
    "Streetlight Failure": "Electrical Maintenance",
    "Water Leakage": "Water Supply",
    "Water Supply": "Water Supply",
    "Public Infrastructure Damage": "Public Works",
    "Damaged Footpath": "Public Works",
    "Other Civic Issues": "Public Works",
}

DEFAULT_CATEGORY_PHOTOS = {
    "Road Damage": "https://images.unsplash.com/photo-1592494850005-0c7e7e8345a0?auto=format&fit=crop&w=1000&q=80",
    "Drainage Problems": "https://images.unsplash.com/photo-1745265796934-c34e78554872?auto=format&fit=crop&w=1000&q=80",
    "Garbage Overflow": "https://images.unsplash.com/photo-1652894039512-d3ace4a203b0?auto=format&fit=crop&w=1000&q=80",
    "Streetlight Failure": "https://images.unsplash.com/photo-1598181780484-9a58d58496fb?auto=format&fit=crop&w=1000&q=80",
    "Water Leakage": "https://images.unsplash.com/photo-1745265796934-c34e78554872?auto=format&fit=crop&w=1000&q=80",
    "Public Infrastructure Damage": "https://images.unsplash.com/photo-1645273092888-2597a5e0a639?auto=format&fit=crop&w=1000&q=80",
    "Other Civic Issues": "https://images.unsplash.com/photo-1414694762283-acccc27bca85?auto=format&fit=crop&w=1000&q=80",
}


async def validate_and_save_image(upload: UploadFile) -> str:
    """Validate uploaded image size/format via Pillow, strip EXIF, and save safely."""
    max_bytes = settings.max_upload_mb * 1024 * 1024
    raw = await upload.read()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds {settings.max_upload_mb} MB limit.",
        )

    try:
        with Image.open(BytesIO(raw)) as img:
            fmt = (img.format or "").upper()
            if fmt not in ALLOWED_IMAGE_FORMATS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only JPEG, PNG, and WEBP images are supported.",
                )
            img.verify()

        # Re-open to resize safely and strip EXIF metadata
        with Image.open(BytesIO(raw)) as img:
            if fmt == "JPEG" and img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            img.thumbnail((1600, 1600))
            ext = ALLOWED_IMAGE_FORMATS[fmt]
            filename = f"{uuid.uuid4().hex}.{ext}"
            out_buf = BytesIO()
            img.save(out_buf, format=fmt, quality=85, optimize=True)
            clean_bytes = out_buf.getvalue()

        blob_token = (os.getenv("BLOB_READ_WRITE_TOKEN") or "").strip()
        if blob_token:
            mime_map = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.put(
                    f"https://blob.vercel-storage.com/complaints/{filename}",
                    content=clean_bytes,
                    headers={
                        "Authorization": f"Bearer {blob_token}",
                        "x-api-version": "7",
                        "Content-Type": mime_map.get(ext, "application/octet-stream"),
                    },
                )
            if resp.status_code in (200, 201):
                url = resp.json().get("url")
                if url:
                    return url

        dest = Path(settings.upload_dir) / filename
        dest.write_bytes(clean_bytes)
        return f"/uploads/{filename}"
    except HTTPException:
        raise
    except (UnidentifiedImageError, Exception):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or corrupted image file.")


def generate_complaint_code(db: Session) -> str:
    for _ in range(25):
        code = f"CC-2026-{random.randint(1000, 9999)}"
        if not db.query(Complaint).filter(Complaint.complaint_code == code).first():
            return code
    return f"CC-2026-{uuid.uuid4().hex[:6].upper()}"


def resolve_department(db: Session, category: str) -> Department | None:
    dept_name = CATEGORY_TO_DEPARTMENT.get(category, "Public Works")
    return db.query(Department).filter(Department.name == dept_name).first()


def create_complaint_record(
    db: Session,
    *,
    user: Optional[User],
    citizen_name: str,
    citizen_email: str,
    citizen_mobile: str,
    category: str,
    title: str,
    description: str,
    city: str,
    area: str,
    location: str,
    latitude: Optional[float],
    longitude: Optional[float],
    priority: str,
    image_url: str,
    ai_summary: str = "",
    ai_suggested_category: str = "",
    ai_suggested_priority: str = "",
) -> Complaint:
    code = generate_complaint_code(db)
    dept = resolve_department(db, category)
    dept_name = dept.name if dept else CATEGORY_TO_DEPARTMENT.get(category, "Public Works")
    final_photo = image_url or DEFAULT_CATEGORY_PHOTOS.get(category, DEFAULT_CATEGORY_PHOTOS["Other Civic Issues"])

    complaint = Complaint(
        complaint_code=code,
        user_id=user.id if user else None,
        citizen_name=citizen_name.strip(),
        citizen_email=citizen_email.strip().lower(),
        citizen_mobile=citizen_mobile.strip(),
        category=category.strip(),
        title=title.strip(),
        description=description.strip(),
        city=city.strip(),
        area=area.strip(),
        location=location.strip(),
        latitude=latitude,
        longitude=longitude,
        priority=priority,
        status="Submitted",
        department_id=dept.id if dept else None,
        assigned_department=dept_name,
        image_url=final_photo,
        admin_remarks=f"Logged and queued for {dept_name}.",
        ai_summary=ai_summary,
        ai_suggested_category=ai_suggested_category,
        ai_suggested_priority=ai_suggested_priority,
    )
    db.add(complaint)
    db.flush()

    db.add(
        ComplaintHistory(
            complaint_id=complaint.id,
            status="Submitted",
            remarks=f"Complaint registered and routed to {dept_name}.",
            changed_by=citizen_name.strip(),
        )
    )

    if user:
        db.add(
            Notification(
                user_id=user.id,
                complaint_code=code,
                title="Complaint Registered",
                message=f"Your complaint {code} ({title}) has been submitted to {dept_name}.",
            )
        )

    db.commit()
    db.refresh(complaint)
    return complaint


def update_complaint_status_record(
    db: Session,
    complaint: Complaint,
    *,
    status_value: str,
    assigned_department: Optional[str] = None,
    priority: Optional[str] = None,
    admin_remarks: Optional[str] = None,
    actor_name: str = "Municipal Administrator",
) -> Complaint:
    complaint.status = status_value
    if assigned_department:
        complaint.assigned_department = assigned_department
        dept = db.query(Department).filter(Department.name == assigned_department).first()
        if dept:
            complaint.department_id = dept.id
    if priority:
        complaint.priority = priority
    if admin_remarks is not None:
        complaint.admin_remarks = admin_remarks.strip()

    history_note = admin_remarks.strip() if admin_remarks else f"Status updated to {status_value}."
    db.add(
        ComplaintHistory(
            complaint_id=complaint.id,
            status=status_value,
            remarks=history_note,
            changed_by=actor_name,
        )
    )

    if complaint.user_id:
        db.add(
            Notification(
                user_id=complaint.user_id,
                complaint_code=complaint.complaint_code,
                title=f"Status Update: {status_value}",
                message=f"Complaint {complaint.complaint_code} is now '{status_value}'. {history_note}",
            )
        )

    db.commit()
    db.refresh(complaint)
    return complaint
