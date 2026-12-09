"""Safely copy records from local SQLite database/civicconnect.db to a production PostgreSQL database."""

import os
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from database.database import Base  # noqa: E402
from database.models import (  # noqa: E402
    AIConversation,
    Administrator,
    AuditLog,
    Complaint,
    ComplaintHistory,
    Department,
    Notification,
    SiteConfig,
    SiteVersion,
    User,
)

MODEL_ORDER = [
    User,
    Administrator,
    Department,
    Complaint,
    ComplaintHistory,
    Notification,
    AIConversation,
    SiteConfig,
    SiteVersion,
    AuditLog,
]


def normalize_postgres_url(url: str) -> str:
    url = url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg2://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


def migrate(source_sqlite: str, target_url: str) -> None:
    target_url = normalize_postgres_url(target_url)
    if not target_url.startswith("postgresql"):
        raise SystemExit("TARGET_DATABASE_URL must be a PostgreSQL connection string.")

    src_engine = create_engine(source_sqlite, connect_args={"check_same_thread": False})
    dst_engine = create_engine(target_url, pool_pre_ping=True)
    Base.metadata.create_all(bind=dst_engine)

    SrcSession = sessionmaker(bind=src_engine)
    DstSession = sessionmaker(bind=dst_engine)

    with SrcSession() as src, DstSession() as dst:
        for model in MODEL_ORDER:
            rows = src.query(model).all()
            copied = 0
            for row in rows:
                if dst.get(model, row.id) is None:
                    data = {c.name: getattr(row, c.name) for c in model.__table__.columns}
                    dst.add(model(**data))
                    copied += 1
            dst.commit()
            print(f"{model.__tablename__}: copied {copied} record(s)")


if __name__ == "__main__":
    sqlite_path = (_PROJECT_ROOT / "database" / "civicconnect.db").as_posix()
    pg_url = os.getenv("TARGET_DATABASE_URL") or (sys.argv[1] if len(sys.argv) > 1 else "")
    if not pg_url:
        raise SystemExit("Usage: TARGET_DATABASE_URL=postgresql://... python database/migrate_to_postgres.py")
    migrate(f"sqlite:///{sqlite_path}", pg_url)
