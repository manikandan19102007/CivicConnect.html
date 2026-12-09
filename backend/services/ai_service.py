"""AI intelligence services: LLM integration, classification, priority detection, description polish, summaries, and duplicate detection."""

from difflib import SequenceMatcher
import json
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.services.complaint_service import CATEGORY_TO_DEPARTMENT
from database.models import Complaint


settings = get_settings()

CATEGORY_KEYWORDS = {
    "Road Damage": ["pothole", "road", "asphalt", "crack", "highway", "crater", "speed breaker", "street damage"],
    "Drainage Problems": ["drain", "drainage", "sewer", "gutter", "clog", "manhole", "stagnant", "stormwater", "flood"],
    "Garbage Overflow": ["garbage", "trash", "waste", "dump", "bin", "rubbish", "litter", "sanitation", "smell"],
    "Streetlight Failure": ["streetlight", "street light", "lamp", "dark", "bulb", "pole", "electrical", "wire", "flicker"],
    "Water Leakage": ["water leak", "pipe burst", "leaking", "valve", "drinking water", "water supply", "tap"],
    "Public Infrastructure Damage": ["footpath", "sidewalk", "bench", "park", "bridge", "railing", "bus stop", "traffic light", "signal"],
}

CRITICAL_KEYWORDS = ["accident", "electrocution", "live wire", "exposed wire", "sinkhole", "collapse", "flooding", "highway", "school", "hospital", "emergency", "burst"]
HIGH_KEYWORDS = ["blocked", "overflow", "dark", "leak", "broken", "traffic", "danger", "deep"]
LOW_KEYWORDS = ["minor", "paint", "faded", "small", "trim", "bench"]


def detect_category_heuristic(text: str) -> str:
    lower = text.lower()
    best_cat = "Other Civic Issues"
    best_hits = 0
    for cat, keywords in CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_cat = cat
    return best_cat


def detect_priority_heuristic(text: str) -> str:
    lower = text.lower()
    if any(kw in lower for kw in CRITICAL_KEYWORDS):
        return "Critical"
    if any(kw in lower for kw in HIGH_KEYWORDS):
        return "High"
    if any(kw in lower for kw in LOW_KEYWORDS):
        return "Low"
    return "Medium"


def find_potential_duplicates(db: Session, *, description: str, area: str, city: str) -> List[Dict[str, Any]]:
    """Find similar active complaints in the database using location and description similarity."""
    candidates = (
        db.query(Complaint)
        .filter(Complaint.status != "Rejected")
        .order_by(Complaint.created_at.desc())
        .limit(60)
        .all()
    )
    matches: List[Dict[str, Any]] = []
    desc_lower = description.lower()
    area_lower = area.strip().lower()
    city_lower = city.strip().lower()

    for c in candidates:
        text_a = f"{c.title} {c.description}".lower()
        sim = SequenceMatcher(None, desc_lower, text_a).ratio()
        area_match = bool(area_lower and area_lower in c.area.lower())
        city_match = bool(city_lower and city_lower in c.city.lower())

        score = sim + (0.22 if area_match else 0.0) + (0.05 if city_match else 0.0)
        if score >= 0.45:
            matches.append(
                {
                    "complaint_code": c.complaint_code,
                    "title": c.title,
                    "area": c.area,
                    "status": c.status,
                    "similarity_percent": min(99, int(round(score * 100))),
                }
            )

    matches.sort(key=lambda x: x["similarity_percent"], reverse=True)
    return matches[:3]


async def _call_llm_json(prompt: str) -> Optional[Dict[str, Any]]:
    if not settings.llm_api_key:
        return None
    try:
        async with httpx.AsyncClient(timeout=18.0) as client:
            if settings.llm_provider.lower() == "openai":
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                    json={
                        "model": settings.llm_model or "gpt-4o-mini",
                        "response_format": {"type": "json_object"},
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.2,
                    },
                )
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
            else:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.llm_model}:generateContent?key={settings.llm_api_key}"
                resp = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                    },
                )
                resp.raise_for_status()
                text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text)
    except Exception:
        return None


async def assist_complaint(db: Session, *, title: str, description: str, area: str, city: str) -> Dict[str, Any]:
    combined = f"{title} {description}".strip()
    fallback_cat = detect_category_heuristic(combined)
    fallback_prio = detect_priority_heuristic(combined)
    fallback_dept = CATEGORY_TO_DEPARTMENT.get(fallback_cat, "Public Works")
    improved = description.strip()
    if len(improved) > 0 and not improved.endswith("."):
        improved += "."
    if area:
        improved = f"Reported near {area}: {improved} Requesting prompt municipal inspection and repair."

    llm_prompt = (
        "You are a municipal complaint intake AI. Classify the citizen report into JSON with keys: "
        "suggested_category (one of: Road Damage, Drainage Problems, Garbage Overflow, Streetlight Failure, "
        "Water Leakage, Public Infrastructure Damage, Other Civic Issues), suggested_priority (Low, Medium, High, Critical), "
        "improved_description (concise, factual 1-2 sentences).\n"
        f"Title: {title}\nDescription: {description}\nArea: {area}, {city}"
    )
    ai_json = await _call_llm_json(llm_prompt)
    if ai_json:
        cat = ai_json.get("suggested_category") or fallback_cat
        prio = ai_json.get("suggested_priority") or fallback_prio
        if prio not in ("Low", "Medium", "High", "Critical"):
            prio = fallback_prio
        desc_out = ai_json.get("improved_description") or improved
    else:
        cat, prio, desc_out = fallback_cat, fallback_prio, improved

    dept = CATEGORY_TO_DEPARTMENT.get(cat, fallback_dept)
    duplicates = find_potential_duplicates(db, description=combined, area=area, city=city)
    return {
        "suggested_category": cat,
        "suggested_priority": prio,
        "suggested_department": dept,
        "improved_description": desc_out,
        "potential_duplicates": duplicates,
        "ai_disclaimer": "AI-generated recommendation (verify before submission).",
    }


def summarize_complaint_text(*, category: str, title: str, description: str, area: str, priority: str) -> str:
    snippet = description.strip()
    if len(snippet) > 130:
        snippet = snippet[:127].rstrip() + "..."
    return f"[AI Summary] {priority}-priority {category} reported in {area}: {title}. Details: {snippet}"
