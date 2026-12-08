"""Automated pytest suite for CivicConnect FastAPI backend, RBAC, uploads, and JARVIS tool calling."""

from io import BytesIO
import os
from pathlib import Path
import sys

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from fastapi.testclient import TestClient
from PIL import Image

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_civicconnect.db")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-pytest-only")
os.environ.setdefault("ADMIN_BOOTSTRAP_EMAIL", "admin@test.local")
os.environ.setdefault("ADMIN_BOOTSTRAP_PASSWORD", "StrongTestAdmin99!")

from backend.main import app  # noqa: E402


def make_test_png_bytes() -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", (64, 64), color=(20, 43, 69))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_site_config():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

        cfg = client.get("/api/site-config")
        assert cfg.status_code == 200
        assert cfg.json()["theme"] in ("light", "dark")

        # Verify modular frontend assets are served cleanly
        for path in ("/", "/css/style.css", "/css/responsive.css", "/css/admin.css", "/js/main.js", "/js/jarvis.js", "/assets/icons/civicconnect-logo.svg"):
            asset_resp = client.get(path)
            assert asset_resp.status_code == 200, f"Failed serving {path}"


def test_citizen_register_login_and_complaint_flow():
    with TestClient(app) as client:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Test Citizen",
                "email": "citizen1@test.local",
                "mobile": "9876543211",
                "password": "Password123",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Submit complaint with multipart photo
        resp = client.post(
            "/api/complaints",
            headers=headers,
            data={
                "citizen_name": "Test Citizen",
                "citizen_email": "citizen1@test.local",
                "citizen_mobile": "9876543211",
                "category": "Road Damage",
                "priority": "High",
                "title": "Large pothole near Main Bus Stop",
                "description": "Deep asphalt crater causing traffic slowdown and safety hazard.",
                "city": "Metro City",
                "area": "Central Zone",
                "location": "Main Road Junction",
            },
            files={"photo": ("test.png", make_test_png_bytes(), "image/png")},
        )
        assert resp.status_code == 201
        code = resp.json()["complaint_code"]
        assert code.startswith("CC-2026-")
        assert resp.json()["image_url"].startswith("/uploads/")

        # Track complaint publicly (ensure private contact info is excluded)
        track = client.get(f"/api/complaints/{code}")
        assert track.status_code == 200
        body = track.json()
        assert "citizen_email" not in body
        assert "citizen_mobile" not in body

        # Citizen cannot access admin endpoints
        forbidden = client.get("/api/admin/complaints", headers=headers)
        assert forbidden.status_code == 403

        # Citizen cannot run JARVIS admin website mutations
        jarvis_denied = client.post(
            "/api/jarvis/chat",
            headers=headers,
            json={"message": "Change the website theme to dark mode.", "session_id": "test1"},
        )
        assert jarvis_denied.status_code == 200
        assert jarvis_denied.json()["action_preview"] is None


def test_admin_rbac_and_jarvis_website_control():
    with TestClient(app) as client:
        login = client.post(
            "/api/auth/login",
            json={"identifier": "admin@test.local", "password": "StrongTestAdmin99!"},
        )
        assert login.status_code == 200
        admin_token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {admin_token}"}

        # Ask JARVIS to switch to dark mode -> returns preview first
        preview_resp = client.post(
            "/api/jarvis/chat",
            headers=headers,
            json={"message": "Change the website theme to dark mode.", "session_id": "admin1"},
        )
        assert preview_resp.status_code == 200
        preview = preview_resp.json()["action_preview"]
        assert preview is not None
        assert preview["requires_confirmation"] is True
        assert preview["tool_name"] == "update_theme"

        # Confirm and apply
        confirm_resp = client.post(
            "/api/jarvis/confirm-action",
            headers=headers,
            json={
                "session_id": "admin1",
                "tool_name": preview["tool_name"],
                "arguments": preview["arguments"],
                "approved": True,
            },
        )
        assert confirm_resp.status_code == 200
        assert confirm_resp.json()["site_config"]["theme"] == "dark"

        # Restore back to light mode
        restore = client.post(
            "/api/jarvis/confirm-action",
            headers=headers,
            json={
                "session_id": "admin1",
                "tool_name": "update_theme",
                "arguments": {"theme": "light"},
                "approved": True,
            },
        )
        assert restore.status_code == 200
        assert restore.json()["site_config"]["theme"] == "light"
