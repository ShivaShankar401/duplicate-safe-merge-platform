"""FastAPI application factory configured exclusively for PostgreSQL."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
import logging

from .core.config import get_settings
from .core.database import engine, Base

# Import all models so SQLAlchemy metadata is aware of all tables
from .models import record, duplicate_group, lineage, upload  # noqa: F401
from .api.routes import health, dashboard, upload as upload_route, records, duplicates, reports

logger = logging.getLogger("uvicorn.error")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure PostgreSQL tables exist upon application startup."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("PostgreSQL database tables verified/created successfully.")
    except Exception as exc:
        logger.warning(
            f"Could not connect to PostgreSQL during startup ({exc}). "
            "Please ensure PostgreSQL credentials in .env are correct and the server is running."
        )
    yield


# ── App ────────────────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Duplicate-Safe Incremental Merge Diagnostics and Repair Platform — "
        "powered exclusively by PostgreSQL."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ── Middleware ─────────────────────────────────────────────────────────────────
app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────────
API_PREFIX = "/api/v1"

app.include_router(health.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)
app.include_router(upload_route.router, prefix=API_PREFIX)
app.include_router(records.router, prefix=API_PREFIX)
app.include_router(duplicates.router, prefix=API_PREFIX)
app.include_router(reports.router, prefix=API_PREFIX)


@app.get("/", tags=["Root"])
def root():
    return {
        "message": f"Welcome to {settings.APP_NAME} v{settings.APP_VERSION} (PostgreSQL)",
        "docs": "/api/docs",
        "health": "/api/v1/health",
        "database": "PostgreSQL",
    }
