from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ledgererp_ai.core.config import settings

# database Enginer
engine = create_engine(
    settings.database_url,
    pool_pre_ping = True,
    echo=settings.debug
)

# Database Session Factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)

# Fastapi database dependency
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()