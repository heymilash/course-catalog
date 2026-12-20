"""Update missing and stale embeddings after migrations."""
from sqlalchemy import select
from db import SessionLocal
from models import Course
from ai_service import update_embedding

if __name__ == "__main__":
    with SessionLocal() as db:
        for course in db.scalars(select(Course)).all():
            update_embedding(db, course)
