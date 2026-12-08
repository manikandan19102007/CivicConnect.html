"""CLI utility to securely create or update an administrator account without hardcoding passwords."""

import getpass
import os
from pathlib import Path
import sys

_PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.auth import hash_password
from backend.database import Base, SessionLocal, engine
from backend.models import Administrator, User


def main() -> None:
    Base.metadata.create_all(bind=engine)
    email = (os.getenv("ADMIN_BOOTSTRAP_EMAIL") or input("Admin Email [admin@civicconnect.gov.local]: ").strip() or "admin@civicconnect.gov.local").lower()
    full_name = input("Admin Full Name [Municipal Administrator]: ").strip() or "Municipal Administrator"
    mobile = input("Admin Mobile [9000000000]: ").strip() or "9000000000"
    password = os.getenv("ADMIN_BOOTSTRAP_PASSWORD") or getpass.getpass("Admin Password (min 6 chars): ")
    if len(password) < 6:
        raise SystemExit("Error: Password must be at least 6 characters.")

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.full_name = full_name
            user.password_hash = hash_password(password)
            user.role = "admin"
            if not user.admin_profile:
                db.add(Administrator(user_id=user.id))
            print(f"Updated administrator account: {email}")
        else:
            user = User(
                full_name=full_name,
                email=email,
                mobile=mobile,
                password_hash=hash_password(password),
                role="admin",
            )
            db.add(user)
            db.flush()
            db.add(Administrator(user_id=user.id))
            print(f"Created administrator account: {email}")
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    main()
