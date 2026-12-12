from ledgererp_ai.db.base import Base
from ledgererp_ai.db.session import engine
from ledgererp_ai import models  # noqa: F401


def create_tables():
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully.")


if __name__ == "__main__":
    create_tables()
