"""
Authentication & Security Utilities (Argon2 Password Hashing + JWT Access/Refresh Tokens).
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
import jwt

from backend.core.config import Settings, get_settings

_password_hasher = PasswordHasher()


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plaintext password against Argon2 hash safely."""
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def create_access_token(
    *,
    subject: str,
    email: str,
    settings: Optional[Settings] = None,
) -> Dict[str, Any]:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=cfg.ACCESS_TOKEN_EXPIRE_MINUTES)
    jti = uuid4().hex
    payload = {
        "sub": subject,
        "email": email,
        "type": "access",
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, cfg.get_jwt_secret(), algorithm=cfg.JWT_ALGORITHM)
    return {"token": token, "jti": jti, "expires_at": expires_at}


def create_refresh_token(
    *,
    subject: str,
    email: str,
    settings: Optional[Settings] = None,
) -> Dict[str, Any]:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=cfg.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = uuid4().hex
    payload = {
        "sub": subject,
        "email": email,
        "type": "refresh",
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, cfg.get_jwt_secret(), algorithm=cfg.JWT_ALGORITHM)
    return {"token": token, "jti": jti, "expires_at": expires_at}


def decode_token(
    token: str,
    *,
    expected_type: Optional[str] = None,
    settings: Optional[Settings] = None,
) -> Dict[str, Any]:
    """Decode and validate JWT signature, expiration, and token type."""
    cfg = settings or get_settings()
    payload = jwt.decode(
        token,
        cfg.get_jwt_secret(),
        algorithms=[cfg.JWT_ALGORITHM],
    )
    if expected_type and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected {expected_type} token.")
    if not payload.get("sub") or not payload.get("jti"):
        raise jwt.InvalidTokenError("Missing required token claims.")
    return payload
