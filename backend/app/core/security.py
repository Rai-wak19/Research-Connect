import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
import jwt
from jwt import PyJWKClient
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


@dataclass
class AuthenticatedUser:
    user_id: uuid.UUID
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: str = "authenticated"


class SupabaseJWTVerifier:
    """
    Verifies Supabase Auth JWTs using whichever signing mechanism the project uses:
    1. Asymmetric JWKS (ES256 / RS256) at {SUPABASE_URL}/auth/v1/.well-known/jwks.json
    2. Symmetric HS256 using SUPABASE_JWT_SECRET (if configured)
    3. Fallback remote verification via Supabase Auth /auth/v1/user (if SUPABASE_URL + ANON_KEY set)
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self._jwk_client: Optional[PyJWKClient] = None
        self._jwk_client_created_at: float = 0.0

    def _get_jwk_client(self) -> Optional[PyJWKClient]:
        if not self.settings.SUPABASE_URL:
            return None
        now = time.time()
        if self._jwk_client is None or (now - self._jwk_client_created_at) > 3600:
            jwks_url = f"{self.settings.SUPABASE_URL.rstrip('/')}/auth/v1/.well-known/jwks.json"
            self._jwk_client = PyJWKClient(jwks_url, cache_keys=True, timeout=8)
            self._jwk_client_created_at = now
        return self._jwk_client

    def verify_token(self, token: str) -> AuthenticatedUser:
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication token",
            )

        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token header",
            )

        alg = header.get("alg", "")
        payload: Optional[Dict[str, Any]] = None

        # Strategy 1: Symmetric HS256 if SUPABASE_JWT_SECRET is configured
        if alg.startswith("HS") and self.settings.SUPABASE_JWT_SECRET:
            try:
                payload = jwt.decode(
                    token,
                    self.settings.SUPABASE_JWT_SECRET,
                    algorithms=[alg],
                    audience="authenticated",
                    options={"verify_aud": True},
                )
            except jwt.ExpiredSignatureError:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication token has expired",
                )
            except jwt.PyJWTError as exc:
                logger.warning("HS256 JWT verification failed: %s", type(exc).__name__)
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication token",
                )

        # Strategy 2: Asymmetric JWKS (ES256 / RS256)
        elif alg in {"ES256", "ES384", "RS256", "RS384"} and self.settings.is_supabase_configured:
            jwk_client = self._get_jwk_client()
            if jwk_client is not None:
                try:
                    signing_key = jwk_client.get_signing_key_from_jwt(token)
                    payload = jwt.decode(
                        token,
                        signing_key.key,
                        algorithms=[alg],
                        audience="authenticated",
                        options={"verify_aud": True},
                    )
                except jwt.ExpiredSignatureError:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Authentication token has expired",
                    )
                except jwt.PyJWTError as exc:
                    logger.warning("JWKS verification failed (%s); trying auth API fallback", type(exc).__name__)
                    payload = None

        # Strategy 3: Fallback to Supabase Auth /user endpoint if local verification unavailable
        if payload is None and self.settings.is_supabase_configured:
            payload = self._verify_via_supabase_api(token)

        if payload is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication service not configured or token invalid",
            )

        sub = payload.get("sub") or payload.get("id")
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token missing subject identifier",
            )

        try:
            user_uuid = uuid.UUID(str(sub))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user identifier in token",
            )

        user_meta = payload.get("user_metadata") or {}
        return AuthenticatedUser(
            user_id=user_uuid,
            email=payload.get("email"),
            full_name=user_meta.get("full_name"),
            role=payload.get("role", "authenticated"),
        )

    def _verify_via_supabase_api(self, token: str) -> Optional[Dict[str, Any]]:
        url = f"{self.settings.SUPABASE_URL.rstrip('/')}/auth/v1/user"
        headers = {
            "Authorization": f"Bearer {token}",
            "apikey": self.settings.SUPABASE_ANON_KEY,
        }
        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(url, headers=headers)
            if resp.status_code == 200:
                return resp.json()
        except httpx.HTTPError:
            logger.warning("Supabase /auth/v1/user verification request failed")
        return None


_verifier: Optional[SupabaseJWTVerifier] = None


def get_jwt_verifier() -> SupabaseJWTVerifier:
    global _verifier
    if _verifier is None:
        _verifier = SupabaseJWTVerifier(get_settings())
    return _verifier

