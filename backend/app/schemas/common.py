from typing import Any, Dict, Optional
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database: str
    ai_capabilities: Dict[str, Any]


class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None

