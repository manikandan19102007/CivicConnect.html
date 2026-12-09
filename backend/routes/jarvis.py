"""JARVIS AI Assistant and Website Configuration API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.auth import enforce_ai_rate_limit, get_optional_user, require_admin, write_audit_log
from backend.schemas import JarvisChatRequest, JarvisConfirmRequest
from backend.services.jarvis_service import execute_confirmed_tool, process_jarvis_message
from backend.services.website_control import get_or_init_site_config
from database.database import get_db
from database.models import AIConversation, User


router = APIRouter(tags=["JARVIS & Site Configuration"])


@router.get("/api/site-config")
def get_site_config(db: Session = Depends(get_db)):
    return get_or_init_site_config(db)


@router.post("/api/jarvis/chat")
async def jarvis_chat(
    payload: JarvisChatRequest,
    request: Request,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    enforce_ai_rate_limit(request, current_user)
    return await process_jarvis_message(
        db,
        message=payload.message,
        session_id=payload.session_id,
        current_user=current_user,
    )


@router.post("/api/jarvis/confirm-action")
def jarvis_confirm_action(
    payload: JarvisConfirmRequest,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if not payload.approved:
        db.add(
            AIConversation(
                session_id=payload.session_id,
                user_id=admin.id,
                role="assistant",
                content=f"Cancelled action '{payload.tool_name}'. No changes were applied.",
                tool_used="cancelled",
            )
        )
        db.commit()
        return {"message": "Action cancelled. No changes were applied.", "site_config": get_or_init_site_config(db)}

    try:
        result = execute_confirmed_tool(
            db,
            tool_name=payload.tool_name,
            arguments=payload.arguments,
            admin_user=admin,
        )
        db.add(
            AIConversation(
                session_id=payload.session_id,
                user_id=admin.id,
                role="assistant",
                content=result["message"],
                tool_used=payload.tool_name,
            )
        )
        db.commit()
        write_audit_log(
            db,
            action=f"jarvis_confirmed:{payload.tool_name}",
            target=str(payload.arguments)[:140],
            actor=admin,
            request=request,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/jarvis/history")
def jarvis_history(
    session_id: str = "default",
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(AIConversation).filter(AIConversation.session_id == session_id)
    if current_user:
        q = q.filter((AIConversation.user_id == current_user.id) | (AIConversation.user_id == None))
    else:
        q = q.filter(AIConversation.user_id == None)
    rows = q.order_by(AIConversation.created_at.asc()).limit(60).all()
    return [
        {
            "id": r.id,
            "role": r.role,
            "content": r.content,
            "language": r.language,
            "tool_used": r.tool_used,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.delete("/api/jarvis/history")
def clear_jarvis_history(
    session_id: str = "default",
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(AIConversation).filter(AIConversation.session_id == session_id)
    if current_user:
        q = q.filter((AIConversation.user_id == current_user.id) | (AIConversation.user_id == None))
    else:
        q = q.filter(AIConversation.user_id == None)
    q.delete(synchronize_session=False)
    db.commit()
    return {"message": "Conversation cleared."}
