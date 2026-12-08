from typing import Dict, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.rate_limit import limiter
from app.database.models.user import Profile
from app.database.session import get_db
from app.schemas.collaboration import CollaborationRequestCreate, CollaborationRequestOut
from app.schemas.profile import PublicProfileOut
from app.services.collaborators.service import (
    discover_researchers,
    list_collaboration_requests,
    list_connected_researchers,
    respond_collaboration_request,
    send_collaboration_request,
)

router = APIRouter(prefix="/collaborators", tags=["collaboration"])


@router.get("/discover", response_model=List[PublicProfileOut])
def discover(
    q: Optional[str] = Query(default=None, max_length=200),
    institution: Optional[str] = Query(default=None, max_length=200),
    role: Optional[str] = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=50),
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return discover_researchers(
        db=db,
        current_user=current_user,
        query=q,
        institution=institution,
        role=role,
        limit=limit,
    )


@router.get("/connections", response_model=List[PublicProfileOut])
def get_connections(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_connected_researchers(db, current_user.id)


@router.get("/requests", response_model=Dict[str, List[CollaborationRequestOut]])
def get_requests(
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_collaboration_requests(db, current_user.id)


@router.post("/requests", response_model=CollaborationRequestOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def create_request(
    request: Request,
    payload: CollaborationRequestCreate,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return send_collaboration_request(db, current_user, payload.receiver_id, payload.message)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/requests/{request_id}/{action}", response_model=CollaborationRequestOut)
def handle_request(
    request_id: UUID,
    action: str,
    current_user: Profile = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if action not in {"accept", "reject", "withdraw"}:
        raise HTTPException(status_code=400, detail="Invalid collaboration request action")
    try:
        return respond_collaboration_request(db, current_user, request_id, action)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
