"""Persist video backups in bounded chunks and restore missing files on startup.

The video remains a file on disk and is served by the authenticated range route.
"""
from pathlib import Path
from uuid import uuid4
import logging

from sqlalchemy import delete, insert, select

from models import Lesson, VideoChunk

CHUNK_BYTES = 1024 * 1024
logger = logging.getLogger(__name__)


def replace_backup(db, lesson_id: int, path: Path) -> None:
    """Replace backup in the caller's transaction, without reading the whole file."""
    db.execute(delete(VideoChunk).where(VideoChunk.lesson_id == lesson_id))
    with path.open("rb") as source:
        position = 0
        while chunk := source.read(CHUNK_BYTES):
            db.execute(insert(VideoChunk).values(lesson_id=lesson_id, position=position, data=chunk))
            position += 1


def restore_missing(db, directory: Path) -> tuple[int, int]:
    """Restore missing files atomically; do not overwrite with incomplete backups."""
    directory.mkdir(parents=True, exist_ok=True)
    restored = missing = 0
    lessons = db.scalars(select(Lesson).where(Lesson.video_key.is_not(None))).all()
    for lesson in lessons:
        destination = directory / Path(lesson.video_key).name
        if destination.is_file() and destination.stat().st_size == lesson.video_size:
            continue
        temporary = directory / (uuid4().hex + ".tmp")
        size = count = 0
        valid = True
        try:
            rows = db.execute(select(VideoChunk.position, VideoChunk.data).where(
                VideoChunk.lesson_id == lesson.id).order_by(VideoChunk.position)
                .execution_options(stream_results=True, yield_per=1))
            with temporary.open("xb") as output:
                for position, chunk in rows:
                    if position != count or not chunk or len(chunk) > CHUNK_BYTES:
                        valid = False
                        break
                    size += len(chunk)
                    if size > lesson.video_size:
                        valid = False
                        break
                    output.write(chunk)
                    count += 1
            if valid and count and size == lesson.video_size:
                temporary.replace(destination)
                restored += 1
            else:
                missing += 1
                logger.warning("No complete video backup for lesson %s", lesson.id)
        finally:
            temporary.unlink(missing_ok=True)
    return restored, missing


def main():
    from config import settings
    from db import SessionLocal

    if settings.video_persist_postgres:
        with SessionLocal() as db:
            restored, missing = restore_missing(db, Path(settings.video_dir))
        logger.info("Video recovery completed: %d restored, %d unavailable", restored, missing)


if __name__ == "__main__":
    main()
