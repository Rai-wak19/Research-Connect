from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.integrations.embedding_provider import get_embedding_provider
from app.integrations.llm_provider import get_llm_provider
from app.schemas.common import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    llm = get_llm_provider()
    emb = get_embedding_provider()

    return HealthResponse(
        status="ok" if db_status == "ok" else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.ENVIRONMENT,
        database=db_status,
        ai_capabilities={
            "llm_configured": llm.is_available(),
            "llm_provider": llm.provider_name if llm.is_available() else "none",
            "embedding_configured": emb.is_available(),
            "embedding_provider": emb.provider_name if emb.is_available() else "none",
        },
    )

