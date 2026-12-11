from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.v1.router import api_router
from app.config import settings
from app.core.errors import register_exception_handlers
from app.database import engine

app = FastAPI(
    title="OmniScope AI",
    description="Scope 3 Carbon Emissions Management Platform",
    version="0.3.0",
    docs_url="/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Welcome to OmniScope AI", "status": "running", "version": app.version}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@app.get("/db-health")
def database_health() -> JSONResponse:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as error:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "error", "message": str(error)},
        )
    return JSONResponse(content={"status": "connected", "database": "PostgreSQL"})
