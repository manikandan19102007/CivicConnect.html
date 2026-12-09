"""Standalone initializer to create CivicConnect database tables and starter records."""

from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from backend.config import get_settings
from database.database import SessionLocal, init_database


def main() -> None:
    settings = get_settings()
    init_database()

    # Run seed routine from backend.main if available
    from backend.main import seed_initial_data

    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    print(f"Database initialized cleanly at: {settings.resolved_database_url}")


if __name__ == "__main__":
    main()
