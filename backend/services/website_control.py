"""Controlled website configuration, safe updates, and version history backups."""

import copy
import json
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy.orm import Session

from database.models import AuditLog, SiteConfig, SiteVersion


DEFAULT_SITE_CONFIG: Dict[str, Any] = {
    "theme": "light",
    "hero_heading": "Make Your Neighbourhood Better.",
    "hero_highlight": "Better.",
    "hero_description": "Report civic problems in your community, track their progress, and help build cleaner, safer cities.",
    "hero_image": "https://images.unsplash.com/photo-1783753444828-1b26a45a4169?auto=format&fit=crop&w=1600&q=80",
    "hero_buttons": [
        {"id": "btn-report", "label": "Report an Issue", "action": "report", "style": "teal"},
        {"id": "btn-track", "label": "Track Complaint", "action": "track", "style": "outline"},
    ],
    "complaint_categories": [
        "Road Damage",
        "Drainage Problems",
        "Garbage Overflow",
        "Streetlight Failure",
        "Water Leakage",
        "Public Infrastructure Damage",
        "Other Civic Issues",
    ],
    "extra_sections": [],
    "footer_text": "Better Cities. Faster Solutions. Empowering citizens and municipal authorities to collaborate on cleaner, safer neighbourhoods.",
    "footer_copyright": "© 2026 CivicConnect. All Rights Reserved.",
}

ALLOWED_THEMES = {"light", "dark"}
ALLOWED_BUTTON_ACTIONS = {"report", "track", "explore", "about"}
ALLOWED_HERO_IMAGE_PREFIXES = ("https://images.unsplash.com/", "https://upload.wikimedia.org/", "/uploads/")


def get_or_init_site_config(db: Session) -> Dict[str, Any]:
    row = db.query(SiteConfig).filter(SiteConfig.id == 1).first()
    if not row:
        cfg = copy.deepcopy(DEFAULT_SITE_CONFIG)
        row = SiteConfig(id=1, config_json=json.dumps(cfg), updated_by="System")
        db.add(row)
        db.add(
            SiteVersion(
                version_number=1,
                config_json=json.dumps(cfg),
                change_summary="Initial CivicConnect default configuration",
                changed_by="System",
            )
        )
        db.commit()
        return cfg

    try:
        parsed = json.loads(row.config_json)
        merged = copy.deepcopy(DEFAULT_SITE_CONFIG)
        merged.update(parsed)
        return merged
    except Exception:
        return copy.deepcopy(DEFAULT_SITE_CONFIG)


def _save_site_config(db: Session, new_cfg: Dict[str, Any], summary: str, actor: str) -> Dict[str, Any]:
    row = db.query(SiteConfig).filter(SiteConfig.id == 1).first()
    serialized = json.dumps(new_cfg)
    if row:
        row.config_json = serialized
        row.updated_by = actor
    else:
        db.add(SiteConfig(id=1, config_json=serialized, updated_by=actor))

    latest_ver = db.query(SiteVersion).order_by(SiteVersion.version_number.desc()).first()
    next_ver = (latest_ver.version_number + 1) if latest_ver else 1

    db.add(
        SiteVersion(
            version_number=next_ver,
            config_json=serialized,
            change_summary=summary[:250],
            changed_by=actor,
        )
    )
    db.add(
        AuditLog(
            actor_email=actor,
            action="website_config_update",
            target=f"site_version:{next_ver}",
            details=summary,
        )
    )
    db.commit()
    return new_cfg


def update_homepage_content(
    db: Session,
    *,
    hero_heading: Optional[str] = None,
    hero_highlight: Optional[str] = None,
    hero_description: Optional[str] = None,
    actor: str = "Admin",
) -> Dict[str, Any]:
    cfg = get_or_init_site_config(db)
    if hero_heading:
        cfg["hero_heading"] = hero_heading.strip()[:140]
    if hero_highlight is not None:
        cfg["hero_highlight"] = hero_highlight.strip()[:40]
    if hero_description:
        cfg["hero_description"] = hero_description.strip()[:300]
    return _save_site_config(db, cfg, f"Updated homepage content: {cfg['hero_heading']}", actor)


def update_theme(db: Session, *, theme: str, actor: str = "Admin") -> Dict[str, Any]:
    normalized = theme.strip().lower()
    if normalized not in ALLOWED_THEMES:
        raise ValueError("Theme must be 'light' or 'dark'.")
    cfg = get_or_init_site_config(db)
    cfg["theme"] = normalized
    return _save_site_config(db, cfg, f"Switched website theme to {normalized} mode", actor)


def update_hero_image(db: Session, *, image_url: str, actor: str = "Admin") -> Dict[str, Any]:
    url = image_url.strip()
    if not url.startswith(ALLOWED_HERO_IMAGE_PREFIXES):
        raise ValueError("Hero image URL must be an approved HTTPS Unsplash/Wikimedia or local /uploads image.")
    cfg = get_or_init_site_config(db)
    cfg["hero_image"] = url
    return _save_site_config(db, cfg, "Updated hero section background image", actor)


def add_website_section(
    db: Session,
    *,
    title: str,
    description: str = "",
    cta_label: str = "Explore Services",
    cta_target: str = "report",
    actor: str = "Admin",
) -> Dict[str, Any]:
    cfg = get_or_init_site_config(db)
    sections: List[Dict[str, Any]] = list(cfg.get("extra_sections", []))
    target = cta_target if cta_target in ALLOWED_BUTTON_ACTIONS else "report"
    clean_title = title.strip()[:80]
    if any(s["title"].lower() == clean_title.lower() for s in sections):
        return cfg

    sections.append(
        {
            "id": f"sec-{uuid.uuid4().hex[:6]}",
            "title": clean_title,
            "description": (description or f"Dedicated municipal portal resources and citizen services for {clean_title}.").strip()[:260],
            "cta_label": cta_label.strip()[:40],
            "cta_target": target,
        }
    )
    cfg["extra_sections"] = sections
    return _save_site_config(db, cfg, f"Added homepage section '{clean_title}'", actor)


def add_homepage_button(
    db: Session,
    *,
    label: str,
    action: str = "report",
    style: str = "teal",
    actor: str = "Admin",
) -> Dict[str, Any]:
    cfg = get_or_init_site_config(db)
    buttons: List[Dict[str, Any]] = list(cfg.get("hero_buttons", []))
    safe_action = action if action in ALLOWED_BUTTON_ACTIONS else "report"
    safe_style = style if style in {"teal", "outline"} else "teal"
    clean_label = label.strip()[:40]
    buttons.append(
        {
            "id": f"btn-{uuid.uuid4().hex[:6]}",
            "label": clean_label,
            "action": safe_action,
            "style": safe_style,
        }
    )
    cfg["hero_buttons"] = buttons
    return _save_site_config(db, cfg, f"Added homepage button '{clean_label}'", actor)


def update_footer(
    db: Session,
    *,
    footer_text: Optional[str] = None,
    footer_copyright: Optional[str] = None,
    actor: str = "Admin",
) -> Dict[str, Any]:
    cfg = get_or_init_site_config(db)
    if footer_text:
        cfg["footer_text"] = footer_text.strip()[:300]
    if footer_copyright:
        cfg["footer_copyright"] = footer_copyright.strip()[:120]
    return _save_site_config(db, cfg, "Updated website footer content", actor)


def add_complaint_category(
    db: Session,
    *,
    category_name: str,
    actor: str = "Admin",
) -> Dict[str, Any]:
    cfg = get_or_init_site_config(db)
    cats: List[str] = list(cfg.get("complaint_categories", []))
    clean = category_name.strip()[:60]
    if clean and not any(c.lower() == clean.lower() for c in cats):
        cats.append(clean)
        cfg["complaint_categories"] = cats
        return _save_site_config(db, cfg, f"Added complaint category '{clean}'", actor)
    return cfg


def rollback_site_version(db: Session, *, version_number: int, actor: str = "Admin") -> Dict[str, Any]:
    ver = db.query(SiteVersion).filter(SiteVersion.version_number == version_number).first()
    if not ver:
        raise ValueError(f"Version {version_number} not found.")
    restored = json.loads(ver.config_json)
    return _save_site_config(db, restored, f"Rolled back website configuration to v{version_number}", actor)
