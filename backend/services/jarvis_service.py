"""JARVIS AI Assistant: multilingual understanding, real tool-calling architecture, RBAC, and confirmation previews."""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.services.complaint_service import update_complaint_status_record
from backend.services.website_control import (
    add_complaint_category,
    add_homepage_button,
    add_website_section,
    update_footer,
    update_hero_image,
    update_homepage_content,
    update_theme,
)
from database.models import AIConversation, AuditLog, Complaint, User


settings = get_settings()

ADMIN_ONLY_TOOLS = {
    "update_homepage_content",
    "update_theme",
    "update_hero_image",
    "add_website_section",
    "add_homepage_button",
    "update_footer",
    "add_complaint_category",
    "update_complaint_status",
}

CONFIRMATION_REQUIRED_TOOLS = set(ADMIN_ONLY_TOOLS)

SAFE_HERO_GALLERY = {
    "clean city": "https://images.unsplash.com/photo-1414694762283-acccc27bca85?auto=format&fit=crop&w=1600&q=80",
    "road": "https://images.unsplash.com/photo-1783753444828-1b26a45a4169?auto=format&fit=crop&w=1600&q=80",
    "construction": "https://images.unsplash.com/photo-1772852331753-fc11e83a7288?auto=format&fit=crop&w=1600&q=80",
    "park": "https://images.unsplash.com/photo-1533818616543-a5dc3945c5ca?auto=format&fit=crop&w=1600&q=80",
    "street": "https://images.unsplash.com/photo-1598181780484-9a58d58496fb?auto=format&fit=crop&w=1600&q=80",
}

JARVIS_TOOL_DECLARATIONS = [
    {
        "name": "update_homepage_content",
        "description": "Update homepage hero heading, highlighted word, or hero description.",
        "parameters": {
            "type": "object",
            "properties": {
                "hero_heading": {"type": "string"},
                "hero_highlight": {"type": "string"},
                "hero_description": {"type": "string"},
            },
        },
    },
    {
        "name": "update_theme",
        "description": "Switch the CivicConnect website theme between light and dark mode.",
        "parameters": {
            "type": "object",
            "properties": {"theme": {"type": "string", "enum": ["light", "dark"]}},
            "required": ["theme"],
        },
    },
    {
        "name": "update_hero_image",
        "description": "Change the homepage hero background image URL.",
        "parameters": {
            "type": "object",
            "properties": {"image_url": {"type": "string"}},
            "required": ["image_url"],
        },
    },
    {
        "name": "add_website_section",
        "description": "Add a new section to the CivicConnect homepage.",
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "cta_label": {"type": "string"},
                "cta_target": {"type": "string", "enum": ["report", "track", "explore", "about"]},
            },
            "required": ["title"],
        },
    },
    {
        "name": "add_homepage_button",
        "description": "Add a new action button to the homepage hero.",
        "parameters": {
            "type": "object",
            "properties": {
                "label": {"type": "string"},
                "action": {"type": "string", "enum": ["report", "track", "explore", "about"]},
                "style": {"type": "string", "enum": ["teal", "outline"]},
            },
            "required": ["label"],
        },
    },
    {
        "name": "update_footer",
        "description": "Update the website footer description or copyright text.",
        "parameters": {
            "type": "object",
            "properties": {
                "footer_text": {"type": "string"},
                "footer_copyright": {"type": "string"},
            },
        },
    },
    {
        "name": "add_complaint_category",
        "description": "Add a new complaint category to the submission form.",
        "parameters": {
            "type": "object",
            "properties": {"category_name": {"type": "string"}},
            "required": ["category_name"],
        },
    },
    {
        "name": "get_complaint_statistics",
        "description": "Retrieve real complaint statistics (total, resolved, pending, monthly) from the database.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "search_complaints",
        "description": "Search complaints in the database by status, category, or keyword.",
        "parameters": {
            "type": "object",
            "properties": {
                "status": {"type": "string"},
                "category": {"type": "string"},
                "query": {"type": "string"},
            },
        },
    },
    {
        "name": "update_complaint_status",
        "description": "Update a complaint's status and remarks in the database (Admin only).",
        "parameters": {
            "type": "object",
            "properties": {
                "complaint_code": {"type": "string"},
                "status": {"type": "string", "enum": ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Rejected"]},
                "admin_remarks": {"type": "string"},
            },
            "required": ["complaint_code", "status"],
        },
    },
]


def detect_language(text: str) -> str:
    if any("\u0B80" <= ch <= "\u0BFF" for ch in text):
        return "ta"
    if any("\u0900" <= ch <= "\u097F" for ch in text):
        return "hi"
    lower = text.lower()
    if any(w in lower for w in ("vanakkam", "eppadi", "epdi", "pannu", "panna", "pugar", "nandri", "enna")):
        return "ta"
    if any(w in lower for w in ("namaste", "shikayat", "kaise", "madad", "dhanyawad", "kijiye")):
        return "hi"
    return "en"


def get_complaint_statistics(db: Session) -> Dict[str, Any]:
    total = db.query(func.count(Complaint.id)).scalar() or 0
    resolved = db.query(func.count(Complaint.id)).filter(Complaint.status == "Resolved").scalar() or 0
    in_progress = db.query(func.count(Complaint.id)).filter(Complaint.status == "In Progress").scalar() or 0
    pending = (
        db.query(func.count(Complaint.id))
        .filter(Complaint.status.in_(["Submitted", "Under Review", "Assigned"]))
        .scalar()
        or 0
    )
    rejected = db.query(func.count(Complaint.id)).filter(Complaint.status == "Rejected").scalar() or 0
    return {
        "total_complaints": total,
        "resolved_complaints": resolved,
        "in_progress_complaints": in_progress,
        "pending_complaints": pending,
        "rejected_complaints": rejected,
    }


def search_complaints(
    db: Session, *, status_filter: str = "", category: str = "", query: str = "", limit: int = 8
) -> List[Dict[str, Any]]:
    q = db.query(Complaint)
    if status_filter:
        if status_filter.lower() == "pending":
            q = q.filter(Complaint.status.in_(["Submitted", "Under Review", "Assigned"]))
        else:
            q = q.filter(func.lower(Complaint.status) == status_filter.lower())
    if category:
        q = q.filter(func.lower(Complaint.category).contains(category.lower()))
    if query:
        like = f"%{query.lower()}%"
        q = q.filter(
            func.lower(Complaint.complaint_code).like(like)
            | func.lower(Complaint.title).like(like)
            | func.lower(Complaint.area).like(like)
            | func.lower(Complaint.city).like(like)
        )
    rows = q.order_by(Complaint.created_at.desc()).limit(limit).all()
    return [
        {
            "complaint_code": c.complaint_code,
            "title": c.title,
            "category": c.category,
            "area": c.area,
            "status": c.status,
            "priority": c.priority,
            "assigned_department": c.assigned_department,
        }
        for c in rows
    ]


def _extract_quoted_or_after(text: str, markers: Tuple[str, ...]) -> Optional[str]:
    quoted = re.findall(r'"([^"]+)"|\'([^\']+)\'', text)
    if quoted:
        return (quoted[0][0] or quoted[0][1]).strip()
    lower = text.lower()
    for m in markers:
        idx = lower.find(m)
        if idx != -1:
            val = text[idx + len(m) :].strip().strip(".:")
            if val:
                return val
    return None


def _heuristic_tool_router(message: str) -> Tuple[Optional[str], Dict[str, Any], Optional[str]]:
    """Deterministic fallback intent & tool router when LLM API key is not configured."""
    lower = message.lower().strip()

    # 1. Theme control
    if "dark mode" in lower or "dark theme" in lower:
        return "update_theme", {"theme": "dark"}, None
    if "light mode" in lower or "light theme" in lower:
        return "update_theme", {"theme": "light"}, None

    # 2. Homepage heading / content
    if "heading" in lower or "title" in lower and ("homepage" in lower or "hero" in lower):
        val = _extract_quoted_or_after(message, ("heading to ", "title to ", "heading as ", "to "))
        if val:
            words = val.split()
            highlight = words[-1] if len(words) > 1 else ""
            return "update_homepage_content", {"hero_heading": val, "hero_highlight": highlight}, None

    # 3. Hero background image
    if "hero" in lower and ("image" in lower or "background" in lower or "photo" in lower):
        url_match = re.search(r"https?://\S+", message)
        if url_match:
            return "update_hero_image", {"image_url": url_match.group(0)}, None
        for key, url in SAFE_HERO_GALLERY.items():
            if key in lower:
                return "update_hero_image", {"image_url": url}, None
        return "update_hero_image", {"image_url": SAFE_HERO_GALLERY["clean city"]}, None

    # 4. Add website section
    if "add" in lower and "section" in lower:
        val = _extract_quoted_or_after(message, ("called ", "named ", "section "))
        if val:
            return "add_website_section", {"title": val, "cta_label": f"Open {val[:20]}", "cta_target": "report"}, None

    # 5. Add homepage button
    if ("create" in lower or "add" in lower) and "button" in lower:
        val = _extract_quoted_or_after(message, ("called ", "named ", "labeled ", "button "))
        label = val if (val and "button" not in val.lower()) else "Emergency Helplines"
        return "add_homepage_button", {"label": label, "action": "about", "style": "outline"}, None

    # 6. Update footer
    if "footer" in lower and ("change" in lower or "update" in lower or "set" in lower):
        val = _extract_quoted_or_after(message, ("footer to ", "content to ", "text to ", "footer "))
        return "update_footer", {"footer_text": val or "CivicConnect Municipal Services — Open, Fast, and Accountable."}, None

    # 7. Add complaint category
    if ("add" in lower or "create" in lower) and "category" in lower:
        val = _extract_quoted_or_after(message, ("called ", "named ", "category "))
        if val:
            return "add_complaint_category", {"category_name": val}, None

    # 8. Update complaint status
    code_match = re.search(r"CC-\d{4}-\d{4,6}", message, re.IGNORECASE)
    if code_match and any(w in lower for w in ("mark", "update", "set", "resolve", "assign", "reject", "progress")):
        code = code_match.group(0).upper()
        for st in ("Resolved", "In Progress", "Assigned", "Under Review", "Rejected", "Submitted"):
            if st.lower() in lower or ("resolve" in lower and st == "Resolved"):
                return "update_complaint_status", {"complaint_code": code, "status": st}, None

    # 9. Query pending / resolved / search complaints
    if "pending" in lower and ("complaint" in lower or "issue" in lower or "show" in lower):
        return "search_complaints", {"status": "pending"}, None
    if code_match:
        return "search_complaints", {"query": code_match.group(0).upper()}, None
    if any(w in lower for w in ("how many", "statistics", "stats", "resolved this month", "total complaints", "count")):
        return "get_complaint_statistics", {}, None
    if "show" in lower and "complaint" in lower:
        return "search_complaints", {}, None

    return None, {}, None


async def _llm_choose_tool(message: str, lang: str) -> Optional[Tuple[Optional[str], Dict[str, Any], Optional[str]]]:
    if not settings.llm_api_key:
        return None
    system_prompt = (
        "You are JARVIS, the intelligent municipal AI assistant for CivicConnect. "
        f"Respond in language code '{lang}' (en=English, ta=Tamil, hi=Hindi). "
        "When the user asks to perform an operation on the website or complaints, call the exact matching tool. "
        "Never invent complaint numbers or statistics; always use get_complaint_statistics or search_complaints."
    )
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            if settings.llm_provider.lower() == "openai":
                tools = [{"type": "function", "function": t} for t in JARVIS_TOOL_DECLARATIONS]
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                    json={
                        "model": settings.llm_model or "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": message},
                        ],
                        "tools": tools,
                        "tool_choice": "auto",
                    },
                )
                resp.raise_for_status()
                msg = resp.json()["choices"][0]["message"]
                if msg.get("tool_calls"):
                    tc = msg["tool_calls"][0]["function"]
                    return tc["name"], json.loads(tc.get("arguments") or "{}"), None
                return None, {}, msg.get("content", "")
            else:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.llm_model}:generateContent?key={settings.llm_api_key}"
                resp = await client.post(
                    url,
                    json={
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": message}]}],
                        "tools": [{"functionDeclarations": JARVIS_TOOL_DECLARATIONS}],
                    },
                )
                resp.raise_for_status()
                parts = resp.json()["candidates"][0]["content"]["parts"]
                for p in parts:
                    if "functionCall" in p:
                        fc = p["functionCall"]
                        return fc["name"], fc.get("args", {}), None
                text_parts = [p.get("text", "") for p in parts if "text" in p]
                return None, {}, "\n".join(text_parts)
    except Exception:
        return None


def _localized_refusal(lang: str) -> str:
    if lang == "ta":
        return "மன்னிக்கவும், இணையதள அமைப்புகள் அல்லது புகார் நிலையை மாற்ற நிர்வாகி (Admin) அனுமதி தேவை. சாதாரண பயனர்கள் புகார் நிலை, புள்ளிவிவரம் மற்றும் உதவியை மட்டுமே பெற முடியும்."
    if lang == "hi":
        return "क्षमा करें, वेबसाइट सेटिंग्स या शिकायत की स्थिति बदलने के लिए एडमिन (Admin) अनुमति आवश्यक है। सामान्य उपयोगकर्ता केवल शिकायत ट्रैक कर सकते हैं और जानकारी प्राप्त कर सकते हैं।"
    return "Administrator authorization is required to modify website configuration, categories, or complaint statuses. Please sign in as an Admin to execute this operation."


def _preview_description(tool_name: str, args: Dict[str, Any]) -> str:
    descriptions = {
        "update_homepage_content": f"Update homepage heading to '{args.get('hero_heading', '')}'",
        "update_theme": f"Switch CivicConnect theme to '{args.get('theme', 'dark')}' mode",
        "update_hero_image": f"Change hero background image to {args.get('image_url', '')}",
        "add_website_section": f"Add new homepage section titled '{args.get('title', '')}'",
        "add_homepage_button": f"Add new homepage button '{args.get('label', '')}' ({args.get('action', 'report')})",
        "update_footer": f"Update footer content to '{args.get('footer_text', '')}'",
        "add_complaint_category": f"Add complaint category '{args.get('category_name', '')}' to intake form",
        "update_complaint_status": f"Update complaint {args.get('complaint_code', '')} to '{args.get('status', '')}'",
    }
    return descriptions.get(tool_name, f"Execute {tool_name}")


def execute_confirmed_tool(
    db: Session,
    *,
    tool_name: str,
    arguments: Dict[str, Any],
    admin_user: User,
) -> Dict[str, Any]:
    """Execute an authorized modification tool on the backend after explicit confirmation."""
    actor = admin_user.email
    if tool_name == "update_homepage_content":
        cfg = update_homepage_content(
            db,
            hero_heading=arguments.get("hero_heading"),
            hero_highlight=arguments.get("hero_highlight"),
            hero_description=arguments.get("hero_description"),
            actor=actor,
        )
        return {"message": f"Homepage content updated to: \"{cfg['hero_heading']}\"", "site_config": cfg}

    if tool_name == "update_theme":
        cfg = update_theme(db, theme=arguments.get("theme", "dark"), actor=actor)
        return {"message": f"Website theme switched to {cfg['theme']} mode and saved.", "site_config": cfg}

    if tool_name == "update_hero_image":
        cfg = update_hero_image(db, image_url=arguments.get("image_url", ""), actor=actor)
        return {"message": "Homepage hero background image updated.", "site_config": cfg}

    if tool_name == "add_website_section":
        cfg = add_website_section(
            db,
            title=arguments.get("title", "Government Services"),
            description=arguments.get("description", ""),
            cta_label=arguments.get("cta_label", "Explore Services"),
            cta_target=arguments.get("cta_target", "report"),
            actor=actor,
        )
        return {"message": f"Added new section '{arguments.get('title')}' to the homepage.", "site_config": cfg}

    if tool_name == "add_homepage_button":
        cfg = add_homepage_button(
            db,
            label=arguments.get("label", "Quick Service"),
            action=arguments.get("action", "report"),
            style=arguments.get("style", "teal"),
            actor=actor,
        )
        return {"message": f"Added button '{arguments.get('label')}' to the homepage hero.", "site_config": cfg}

    if tool_name == "update_footer":
        cfg = update_footer(
            db,
            footer_text=arguments.get("footer_text"),
            footer_copyright=arguments.get("footer_copyright"),
            actor=actor,
        )
        return {"message": "Footer content updated and persisted.", "site_config": cfg}

    if tool_name == "add_complaint_category":
        cfg = add_complaint_category(db, category_name=arguments.get("category_name", ""), actor=actor)
        return {"message": f"Category '{arguments.get('category_name')}' added to the complaint submission form.", "site_config": cfg}

    if tool_name == "update_complaint_status":
        code = str(arguments.get("complaint_code", "")).upper()
        complaint = db.query(Complaint).filter(Complaint.complaint_code == code).first()
        if not complaint:
            raise ValueError(f"Complaint {code} not found.")
        updated = update_complaint_status_record(
            db,
            complaint,
            status_value=arguments.get("status", "Under Review"),
            admin_remarks=arguments.get("admin_remarks") or f"Updated via JARVIS by {actor}.",
            actor_name=admin_user.full_name,
        )
        db.add(
            AuditLog(
                actor_user_id=admin_user.id,
                actor_email=actor,
                action="jarvis_update_complaint_status",
                target=code,
                details=f"Status -> {updated.status}",
            )
        )
        db.commit()
        return {"message": f"Complaint {code} status updated to '{updated.status}'.", "site_config": None}

    raise ValueError(f"Unsupported tool: {tool_name}")


async def process_jarvis_message(
    db: Session,
    *,
    message: str,
    session_id: str,
    current_user: Optional[User],
) -> Dict[str, Any]:
    lang = detect_language(message)
    is_admin = bool(current_user and current_user.role == "admin")

    # Save incoming user message
    db.add(
        AIConversation(
            session_id=session_id,
            user_id=current_user.id if current_user else None,
            role="user",
            content=message,
            language=lang,
        )
    )
    db.commit()

    llm_result = await _llm_choose_tool(message, lang)
    if llm_result is not None:
        tool_name, args, direct_text = llm_result
    else:
        tool_name, args, direct_text = _heuristic_tool_router(message)

    reply = ""
    action_preview = None
    data_payload = None

    if tool_name in ADMIN_ONLY_TOOLS:
        if not is_admin:
            reply = _localized_refusal(lang)
            tool_name = "rbac_denied"
        else:
            preview_summary = _preview_description(tool_name, args)
            action_preview = {
                "requires_confirmation": True,
                "tool_name": tool_name,
                "arguments": args,
                "preview_summary": preview_summary,
                "backup_note": "A SiteVersion backup snapshot will be created before applying.",
            }
            reply = f"Preview ready: {preview_summary}. Please review and click Confirm & Apply to execute."
    elif tool_name == "get_complaint_statistics":
        stats = get_complaint_statistics(db)
        data_payload = stats
        if lang == "ta":
            reply = (
                f"தரவுத்தள புள்ளிவிவரம்: மொத்த புகார்கள் {stats['total_complaints']}, "
                f"தீர்க்கப்பட்டவை {stats['resolved_complaints']}, "
                f"நிலுவையில் உள்ளவை {stats['pending_complaints']}, "
                f"செயலில் உள்ளவை {stats['in_progress_complaints']}."
            )
        elif lang == "hi":
            reply = (
                f"डेटाबेस आंकड़े: कुल शिकायतें {stats['total_complaints']}, "
                f"हल की गईं {stats['resolved_complaints']}, "
                f"लंबित {stats['pending_complaints']}, "
                f"प्रगति पर {stats['in_progress_complaints']}."
            )
        else:
            reply = (
                f"Live database statistics: {stats['total_complaints']} total complaints, "
                f"{stats['resolved_complaints']} resolved, {stats['in_progress_complaints']} in progress, "
                f"and {stats['pending_complaints']} pending."
            )
    elif tool_name == "search_complaints":
        rows = search_complaints(
            db,
            status_filter=args.get("status", ""),
            category=args.get("category", ""),
            query=args.get("query", ""),
        )
        data_payload = {"complaints": rows}
        if not rows:
            reply = "No matching complaints were found in the database."
        else:
            lines = [f"- {r['complaint_code']}: {r['title']} ({r['status']}, {r['area']})" for r in rows]
            reply = f"Found {len(rows)} matching complaint(s) from the database:\n" + "\n".join(lines)
    else:
        if direct_text:
            reply = direct_text
        elif lang == "ta":
            reply = (
                "வணக்கம்! நான் JARVIS — CivicConnect உதவியாளர். நீங்கள் 'Report an Issue' மூலம் புகார் அளிக்கலாம், "
                "'Track Complaint' மூலம் புகார் நிலையை பார்க்கலாம், அல்லது நிலுவை புகார்கள்/புள்ளிவிவரங்களை என்னிடம் கேட்கலாம்."
            )
        elif lang == "hi":
            reply = (
                "नमस्ते! मैं JARVIS हूँ — CivicConnect AI सहायक। आप 'Report an Issue' से नई शिकायत दर्ज कर सकते हैं, "
                "'Track Complaint' से स्थिति देख सकते हैं, या मुझसे लंबित शिकायतों और आंकड़ों के बारे में पूछ सकते हैं।"
            )
        else:
            reply = (
                "Hello, I am JARVIS, the CivicConnect AI assistant. You can ask me to look up live complaint statistics, "
                "find pending issues, track a Complaint ID, or—if signed in as an Admin—update the website theme, heading, sections, categories, or complaint statuses."
            )

    db.add(
        AIConversation(
            session_id=session_id,
            user_id=current_user.id if current_user else None,
            role="assistant",
            content=reply,
            language=lang,
            tool_used=tool_name or "",
            action_preview_json=json.dumps(action_preview) if action_preview else "",
        )
    )
    db.commit()

    return {
        "reply": reply,
        "language": lang,
        "tool_used": tool_name or "",
        "action_preview": action_preview,
        "data": data_payload,
        "is_admin": is_admin,
    }
