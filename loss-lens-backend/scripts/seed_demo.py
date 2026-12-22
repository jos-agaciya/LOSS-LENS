import os
import sys
import uuid
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.database.connection import SessionLocal
from app.database.init_db import init_db
from app.models import User
from app.core.security import hash_password
from app.core.enums import Role, Team


def seed():
    from app.config import settings
    if not settings.demo_mode:
        raise RuntimeError("Set DEMO_MODE=true in development to seed")
    _ = settings.secret_key
    init_db()
    db = SessionLocal()
    users = [
        ("admin", "Admin@123", Role.ADMIN, None),
        ("analyst", "Analyst@123", Role.ANALYST, None),
        ("desk", "Desk@123", Role.DESK_OFFICER, Team.DESK),
        ("engineering", "Engineering@123", Role.ENGINEERING_OFFICER, Team.ENGINEERING),
        ("registry", "Registry@123", Role.REGISTRY_OFFICER, Team.REGISTRY),
        ("vigilance", "Vigilance@123", Role.VIGILANCE_OFFICER, Team.VIGILANCE),
        ("auditor", "Auditor@123", Role.AUDITOR, None),
        ("viewer", "Viewer@123", Role.VIEWER, None),
    ]
    for username, password, role, team in users:
        if not db.query(User).filter(User.username == username).first():
            db.add(User(id=str(uuid.uuid4()), username=username, password_hash=hash_password(password), role=role, team=team, is_active=True))
    db.commit()
    db.close()
    print("Seeded local demo users")


if __name__ == "__main__":
    seed()
