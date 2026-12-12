from collections.abc import Generator

from ledgererp_ai.db.session import SessionLocal


def get_db() -> Generator:
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()