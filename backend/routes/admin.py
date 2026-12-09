"""Administrator-only routes for complaint management, users, analytics, audit logs, and site rollbacks."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.auth import require_admin, write_audit_log
from backend.schemas import AuditLogOut, ComplaintAdminOut, ComplaintStatusUpdate, UserPublicOut
from backend.services.complaint_service import update_complaint_status_record
from backend.services.website_control import rollback_site_version
from database.database import get_db
from database.models import AuditLog, Complaint, Department, SiteVersion, User


router = APIRouter(prefix="/api/admin", tags=["Administration"])


@router.get("/complaints", response_model=List[ComplaintAdminOut])
def admin_list_complaints(
    search: str = "",
    category: str = "",
    status_filter: str = "",
    location: str = "",
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint)
    if category and category != "All":
        q = q.filter(Complaint.category == category)
    if status_filter and status_filter != "All":
        if status_filter == "Pending":
            q = q.filter(Complaint.status.in_(["Submitted", "Under Review", "Assigned"]))
        else:
            q = q.filter(Complaint.status == status_filter)
    if location and location != "All":
        q = q.filter(Complaint.area == location)
    if search.strip():
        like = f"%{search.strip().lower()}%"
        q = q.filter(
            func.lower(Complaint.complaint_code).like(like)
            | func.lower(Complaint.citizen_name).like(like)
            | func.lower(Complaint.title).like(like)
            | func.lower(Complaint.area).like(like)
        )
    return q.order_by(Complaint.created_at.desc()).all()


@router.patch("/complaints/{complaint_code}", response_model=ComplaintAdminOut)
def admin_update_complaint(
    complaint_code: str,
    payload: ComplaintStatusUpdate,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(func.upper(Complaint.complaint_code) == complaint_code.upper()).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")

    updated = update_complaint_status_record(
        db,
        complaint,
        status_value=payload.status,
        assigned_department=payload.assigned_department,
        priority=payload.priority,
        admin_remarks=payload.admin_remarks,
        actor_name=admin.full_name,
    )
    write_audit_log(
        db,
        action="admin_update_complaint",
        target=complaint.complaint_code,
        details=f"status={updated.status}, dept={updated.assigned_department}",
        actor=admin,
        request=request,
    )
    return updated


@router.delete("/complaints/{complaint_code}")
def admin_delete_complaint(
    complaint_code: str,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(func.upper(Complaint.complaint_code) == complaint_code.upper()).first()
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found.")

    db.delete(complaint)
    db.commit()
    write_audit_log(
        db,
        action="admin_delete_complaint",
        target=complaint_code,
        details="Deleted inappropriate/demo complaint",
        actor=admin,
        request=request,
    )
    return {"message": f"Complaint {complaint_code} deleted."}


@router.get("/users", response_model=List[UserPublicOut])
def admin_list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.get("/analytics")
def admin_analytics(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    all_rows = db.query(Complaint).all()
    total = len(all_rows)
    resolved = sum(1 for c in all_rows if c.status == "Resolved")
    in_progress = sum(1 for c in all_rows if c.status == "In Progress")
    pending = sum(1 for c in all_rows if c.status in ("Submitted", "Under Review", "Assigned"))
    rejected = sum(1 for c in all_rows if c.status == "Rejected")

    by_category = {}
    by_month = {}
    by_department = {}
    for c in all_rows:
        by_category[c.category] = by_category.get(c.category, 0) + 1
        by_department[c.assigned_department] = by_department.get(c.assigned_department, 0) + 1
        ym = c.created_at.strftime("%Y-%m") if c.created_at else "2026-12"
        by_month[ym] = by_month.get(ym, 0) + 1

    departments = db.query(Department).order_by(Department.name).all()
    return {
        "summary": {
            "total": total,
            "resolved": resolved,
            "in_progress": in_progress,
            "pending": pending,
            "rejected": rejected,
            "registered_users": db.query(func.count(User.id)).scalar() or 0,
        },
        "by_category": by_category,
        "by_month": dict(sorted(by_month.items())),
        "by_department": by_department,
        "departments": [{"id": d.id, "name": d.name, "sla_hours": d.sla_hours, "description": d.description} for d in departments],
    }


@router.get("/audit-logs", response_model=List[AuditLogOut])
def admin_audit_logs(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()


@router.get("/site-versions")
def admin_site_versions(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    versions = db.query(SiteVersion).order_by(SiteVersion.version_number.desc()).limit(25).all()
    return [
        {
            "version_number": v.version_number,
            "change_summary": v.change_summary,
            "changed_by": v.changed_by,
            "created_at": v.created_at,
        }
        for v in versions
    ]


@router.post("/site-versions/{version_number}/rollback")
def admin_rollback_site(
    version_number: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    try:
        cfg = rollback_site_version(db, version_number=version_number, actor=admin.email)
        write_audit_log(
            db,
            action="site_rollback",
            target=f"v{version_number}",
            actor=admin,
            request=request,
        )
        return {"message": f"Website restored to version {version_number}.", "site_config": cfg}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
