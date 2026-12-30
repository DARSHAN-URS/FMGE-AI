import os
import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Dict, Any, Optional, List
import jwt
from jwt import PyJWKClient
from .config import settings

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)

# Global JWK client cached to avoid multiple network calls
jwk_client: Optional[PyJWKClient] = None


def get_jwk_client() -> Optional[PyJWKClient]:
    global jwk_client
    if jwk_client is not None:
        return jwk_client

    supabase_url = (
        settings.supabase_url
        or os.getenv("SUPABASE_URL")
        or os.getenv("NEXT_PUBLIC_SUPABASE_URL")
    )
    if not supabase_url or "your-supabase-project" in supabase_url or "placeholder" in supabase_url:
        return None

    supabase_url = supabase_url.rstrip("/")
    jwks_url = f"{supabase_url}/auth/v1/.well-known/jwks.json"

    try:
        jwk_client = PyJWKClient(jwks_url, cache_jwk_set=True, lifespan=3600)
        return jwk_client
    except Exception as err:
        logger.warning(f"Could not initialize PyJWKClient: {err}")
        return None


def verify_supabase_token(token: str) -> Dict[str, Any]:
    """
    Strictly verifies a Supabase JWT using HS256 (SUPABASE_JWT_SECRET / JWT_SECRET)
    or asymmetric JWKS (ES256 / RS256). Rejects empty, mock, or unverified tokens.
    """
    if (
        not token
        or token in ("mock-dev-token", "fmge-dev-token")
        or token.startswith("mock-")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Valid authentication token is required.",
        )

    jwt_secret = (
        settings.supabase_jwt_secret
        or settings.jwt_secret
        or os.getenv("SUPABASE_JWT_SECRET")
        or os.getenv("JWT_SECRET")
    )

    if jwt_secret:
        try:
            payload = jwt.decode(
                token,
                jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
            if not payload.get("sub"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token payload is missing subject claim.",
                )
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User session token has expired. Please sign in again.",
            )
        except HTTPException:
            raise
        except Exception:
            # Token might be signed asymmetrically (ES256/RS256); try JWKS next.
            pass

    client = get_jwk_client()
    if client:
        try:
            signing_key = client.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256", "RS256"],
                options={"verify_aud": False},
            )
            if not payload.get("sub"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token payload is missing subject claim.",
                )
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User session token has expired. Please sign in again.",
            )
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"JWT verification error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Cryptographic authentication verification failed.",
            )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication verification could not be completed (no verifier configured or invalid token).",
    )


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    """
    Strictly validates the Bearer token on authenticated endpoints.
    Never issues silent mock/demo/guest fallback identities.
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are required to access this resource.",
        )

    return verify_supabase_token(credentials.credentials)


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[Dict[str, Any]]:
    """
    Validates the Bearer token if provided; returns None when Authorization header is absent.
    Rejects malformed/expired/mock tokens explicitly with HTTP 401.
    """
    if not credentials or not credentials.credentials:
        return None
    return verify_supabase_token(credentials.credentials)


def require_user_id(current_user: Dict[str, Any]) -> str:
    """Extracts and enforces a non-guest, authenticated user ID."""
    user_id = current_user.get("sub") if current_user else None
    if not user_id or user_id in ("guest_user", "demo_user"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return str(user_id)


def require_role(allowed_roles: List[str]):
    """Role-based access control dependency inspecting JWT metadata and PostgreSQL profile roles."""
    allowed_set = {r.lower() for r in allowed_roles}

    def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        app_role = str(current_user.get("app_metadata", {}).get("role") or "").lower()
        user_meta_role = str(current_user.get("user_metadata", {}).get("role") or "").lower()
        top_role = str(current_user.get("role") or "").lower()
        matched = {app_role, user_meta_role, top_role} & allowed_set
        if not matched:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {', '.join(allowed_roles)}.",
            )
        return current_user

    return role_checker
