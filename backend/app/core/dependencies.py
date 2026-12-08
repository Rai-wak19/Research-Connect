from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import AuthenticatedUser, get_jwt_verifier
from app.database.models.user import Profile
from app.database.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def _ensure_profile(db: Session, auth_user: AuthenticatedUser) -> Profile:
    profile = db.get(Profile, auth_user.user_id)
    if profile is None:
        default_name = auth_user.full_name or (
            auth_user.email.split("@")[0] if auth_user.email else "Researcher"
        )
        profile = Profile(
            id=auth_user.user_id,
            email=auth_user.email,
            full_name=default_name,
        )
        db.add(profile)
        db.commit()
        db.refresh(profile)
    elif auth_user.email and not profile.email:
        profile.email = auth_user.email
        db.commit()
        db.refresh(profile)
    return profile


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Profile:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    verifier = get_jwt_verifier()
    auth_user = verifier.verify_token(credentials.credentials)
    return _ensure_profile(db, auth_user)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[Profile]:
    if credentials is None or not credentials.credentials:
        return None
    try:
        verifier = get_jwt_verifier()
        auth_user = verifier.verify_token(credentials.credentials)
        return _ensure_profile(db, auth_user)
    except HTTPException:
        return None

