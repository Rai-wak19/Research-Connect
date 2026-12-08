import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import (
    collaborators,
    documents,
    health,
    notifications,
    papers,
    profiles,
    projects,
    research,
)
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.rate_limit import limiter
from app.database.base import Base
from app.database.session import engine
import app.database.models  # noqa: F401

settings = get_settings()
setup_logging(settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure local dev SQLite tables exist automatically; PostgreSQL uses Alembic/Supabase migrations
    if not settings.is_postgres:
        Base.metadata.create_all(bind=engine)
    logger.info("ResearchConnect AI backend started in %s mode", settings.ENVIRONMENT)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Intelligent Research Discovery & Academic Collaboration Platform API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred."},
    )


prefix = settings.API_V1_PREFIX
app.include_router(health.router, prefix=prefix)
app.include_router(profiles.router, prefix=prefix)
app.include_router(papers.router, prefix=prefix)
app.include_router(documents.router, prefix=prefix)
app.include_router(research.router, prefix=prefix)
app.include_router(collaborators.router, prefix=prefix)
app.include_router(projects.router, prefix=prefix)
app.include_router(notifications.router, prefix=prefix)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "docs": "/docs",
        "health": f"{prefix}/health",
    }

