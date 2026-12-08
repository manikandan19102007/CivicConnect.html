# CivicConnect Frontend

Modular, responsive frontend for CivicConnect built with semantic HTML5, CSS3 (Flexbox, Grid, media queries), and vanilla JavaScript.

## Folder Structure

- `index.html` — Main semantic application shell (Citizen Portal + Admin Console + JARVIS AI widget)
- `css/style.css` — Core design system, light/dark themes, views, modals, and JARVIS widget
- `css/admin.css` — Dedicated Admin Console styles (sidebar, KPI cards, charts, tables)
- `css/responsive.css` — Breakpoints for Mobile (`320px–767px`), Tablet (`768px–1023px`), Laptop (`1024px–1439px`), and Desktop (`1440px+`)
- `js/api.js` — Fetch wrapper, JWT token handling, and shared UI helpers
- `js/auth.js` — Registration, Login, Admin Login, Profile & Notifications
- `js/complaints.js` — Complaint submission, GPS, AI Assist, 6-stage tracking, Public explorer
- `js/admin.js` — Admin dashboard, Canvas charts, complaint status/department updates, users, versions, audit logs
- `js/jarvis.js` — JARVIS AI assistant chat, history, and confirmation previews
- `js/main.js` — Site configuration application, navigation, and multilingual switching
- `assets/` — Local SVG icons, images, and fonts

## Running the Frontend

- **Integrated with FastAPI (Recommended):** Start the backend (`uvicorn main:app --reload` inside `backend/`) and open http://127.0.0.1:8000/.
- **Standalone Static Server:** From inside `frontend/`, run:
  ```powershell
  python -m http.server 5500
  ```
  Then open http://127.0.0.1:5500/ (ensure the FastAPI backend is running on port `8000` for API calls).
