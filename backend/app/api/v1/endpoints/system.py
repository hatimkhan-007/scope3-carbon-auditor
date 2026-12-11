from fastapi import APIRouter
from sqlalchemy import text

from app.config import settings
from app.dependencies import DbSession

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/status")
def system_status(db: DbSession) -> dict[str, object]:
    """Report API and database status. Always answers HTTP 200 so a client can show
    a degraded state instead of a generic network failure."""
    try:
        db.execute(text("SELECT 1"))
        database_connected = True
    except Exception:
        database_connected = False
    return {
        "status": "ok" if database_connected else "degraded",
        "version": "0.3.0",
        "environment": settings.app_env,
        "database": {"connected": database_connected, "engine": "PostgreSQL"},
    }
