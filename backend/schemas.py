"""Pydantic v2 request and response schemas with strict validation."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


COMPLAINT_STATUSES = ("Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected")
COMPLAINT_PRIORITIES = ("Low", "Medium", "High", "Critical")


# ---------------------------------------------------------------------------
# Auth & User Schemas
# ---------------------------------------------------------------------------
class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=160)
    mobile: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if "@" not in val or "." not in val.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return val

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) < 10:
            raise ValueError("Mobile number must contain at least 10 digits.")
        return digits[-10:] if len(digits) == 10 else digits


class UserLogin(BaseModel):
    identifier: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=4, max_length=128)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    mobile: Optional[str] = Field(default=None, min_length=10, max_length=20)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=4, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class UserPublicOut(BaseModel):
    id: int
    full_name: str
    email: str
    mobile: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublicOut


# ---------------------------------------------------------------------------
# Complaint Schemas
# ---------------------------------------------------------------------------
class ComplaintHistoryOut(BaseModel):
    id: int
    status: str
    remarks: str
    changed_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ComplaintPublicOut(BaseModel):
    """Public-safe complaint view: never exposes citizen email or mobile."""
    id: int
    complaint_code: str
    category: str
    title: str
    description: str
    city: str
    area: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    priority: str
    status: str
    assigned_department: str
    image_url: str
    admin_remarks: str
    ai_summary: str
    created_at: datetime
    updated_at: datetime
    history: List[ComplaintHistoryOut] = []

    model_config = {"from_attributes": True}


class ComplaintAdminOut(ComplaintPublicOut):
    """Admin-only view including citizen contact details & AI diagnostics."""
    citizen_name: str
    citizen_email: str
    citizen_mobile: str
    ai_suggested_category: str
    ai_suggested_priority: str


class ComplaintStatusUpdate(BaseModel):
    status: Literal["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected"]
    assigned_department: Optional[str] = Field(default=None, max_length=120)
    priority: Optional[Literal["Low", "Medium", "High", "Critical"]] = None
    admin_remarks: Optional[str] = Field(default=None, max_length=2000)


class AIAssistRequest(BaseModel):
    title: str = ""
    description: str = Field(min_length=5, max_length=2000)
    area: str = ""
    city: str = ""


class AIAssistResponse(BaseModel):
    suggested_category: str
    suggested_priority: str
    suggested_department: str
    improved_description: str
    potential_duplicates: List[Dict[str, Any]]
    ai_disclaimer: str = "AI-generated recommendation (verify before submission)."


# ---------------------------------------------------------------------------
# Notifications, JARVIS & Site Config
# ---------------------------------------------------------------------------
class NotificationOut(BaseModel):
    id: int
    complaint_code: str
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class JarvisChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str = Field(default="default", min_length=1, max_length=80)


class JarvisConfirmRequest(BaseModel):
    session_id: str = Field(default="default", min_length=1, max_length=80)
    tool_name: str = Field(min_length=1, max_length=80)
    arguments: Dict[str, Any] = {}
    approved: bool = True


class AuditLogOut(BaseModel):
    id: int
    actor_email: str
    action: str
    target: str
    details: str
    ip_address: str
    created_at: datetime

    model_config = {"from_attributes": True}
