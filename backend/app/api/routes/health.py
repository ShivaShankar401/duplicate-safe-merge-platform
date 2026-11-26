"""Health-check endpoint verifying PostgreSQL connectivity."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from ...core.config import get_settings
from ...core.database import get_db
from ...schemas.schemas import HealthResponse

router = APIRouter()
settings = get_settings()


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)):
    """Returns application health status and verified PostgreSQL connectivity."""
    db_name = None
    server_version = None
    try:
        row = db.execute(text("SELECT version(), current_database();")).fetchone()
        server_version = row[0] if row else "Unknown"
        db_name = row[1] if row else "Unknown"
        db_status = "connected"
    except Exception as exc:
        db_status = f"error: {exc}"

    return HealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        version=settings.APP_VERSION,
        app_name=settings.APP_NAME,
        database=db_status,
        database_type="PostgreSQL",
        database_name=db_name,
        server_version=server_version,
        timestamp=datetime.now(timezone.utc),
    )
