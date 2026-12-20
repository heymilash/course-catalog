"""Create the initial administrator from local environment values when configured."""
import os
from sqlalchemy import select
from db import SessionLocal
from models import User
from security import password_hash


def main():
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    production = os.environ.get("ENV", "development") == "production"
    if not email or not password:
        if production:
            raise SystemExit("ADMIN_EMAIL and ADMIN_PASSWORD are required in production")
        return
    minimum_length = 15 if production else 8
    if not minimum_length <= len(password) <= 128:
        raise SystemExit(f"ADMIN_PASSWORD must contain {minimum_length} to 128 characters")
    with SessionLocal() as db:
        if production and db.scalar(select(User.id).where(User.email.in_([f"student{i}@example.test" for i in range(1, 4)]))) is not None:
            raise SystemExit("Production database contains development demo accounts; use a clean production database")
        existing = db.scalar(select(User).where(User.email == email))
        if existing is None:
            db.add(User(email=email, password_hash=password_hash.hash(password), role="admin"))
            db.commit()
        elif existing.role != "admin":
            raise SystemExit("ADMIN_EMAIL belongs to a non-admin account")


if __name__ == "__main__":
    main()
