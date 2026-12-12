from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from ledgererp_ai.api.router import api_router
from ledgererp_ai.core.config import settings
from ledgererp_ai.db.session import get_db


app = FastAPI(
    title=settings.app_name,
    description="Agentic Finance Operations & Reconciliation System",
    version=settings.app_version,
    debug=settings.debug,
)

app.include_router(api_router)

@app.get("/")
async def root():
    return {
        "message": f"Welcome to {settings.app_name}",
        "status": "Backend is running",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
    }


@app.get("/ready")
async def readiness_check():
    return {
        "status": "ready",
        "service": settings.app_name,
    }


@app.get("/db-check")
def database_check(db: Session = Depends(get_db)):
    result = db.execute(
        text("SELECT current_database(), current_user")
    ).one()

    return {
        "status": "connected",
        "database": result[0],
        "user": result[1],
    }
