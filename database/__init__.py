"""CivicConnect Database Package (SQLAlchemy engine, ORM models, and initializer)."""

from pathlib import Path
import sys

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from database.database import Base, SessionLocal, engine, get_db, init_database

__all__ = ["Base", "SessionLocal", "engine", "get_db", "init_database"]
