"""User Authentication, Token Refresh, Logout & Profile Preferences Routes."""

from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.deps import get_current_user
from backend.api.schemas.auth_schema import (
    AuthTokenResponse,
    LogoutRequest,
    TokenRefreshRequest,
    UserLoginRequest,
    UserPreferencesUpdate,
    UserProfileResponse,
    UserRegisterRequest,
)
from backend.core.config import Settings, get_settings
from backend.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from backend.db.models import RevokedToken, User
from backend.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])
_bearer = HTTPBearer(auto_error=False)


def _to_profile(user: User) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        is_active=user.is_active,
        preferences=user.preferences_json or {},
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _issue_token_pair(user: User, settings: Settings) -> AuthTokenResponse:
    access = create_access_token(subject=user.id, email=user.email, settings=settings)
    refresh = create_refresh_token(subject=user.id, email=user.email, settings=settings)
    return AuthTokenResponse(
        access_token=access["token"],
        refresh_token=refresh["token"],
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_profile(user),
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    existing = await db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "email_exists", "message": "An account with this email already exists."},
        )

    user = User(
        name=payload.name,
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        preferences_json={},
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    logger.info("Registered new user account id=%s", user.id)
    return _issue_token_pair(user, settings)


@router.post("/login", response_model=AuthTokenResponse)
async def login_user(
    payload: UserLoginRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    normalized_email = payload.email.strip().lower()
    user = await db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "invalid_credentials", "message": "Invalid email or password."},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "account_disabled", "message": "User account is disabled."},
        )
    logger.info("Authenticated login for user id=%s", user.id)
    return _issue_token_pair(user, settings)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_tokens(
    payload: TokenRefreshRequest,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthTokenResponse:
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh", settings=settings)
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "refresh_expired", "message": "Refresh token has expired. Please sign in again."},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "invalid_refresh_token", "message": "Invalid refresh token."},
        ) from exc

    revoked = await db.scalar(select(RevokedToken).where(RevokedToken.jti == decoded["jti"]))
    if revoked is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "token_revoked", "message": "Refresh token has already been revoked."},
        )

    user = await db.scalar(select(User).where(User.id == decoded["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "user_inactive", "message": "User account not found or inactive."},
        )

    # Rotate refresh token: revoke old JTI and issue fresh pair
    db.add(
        RevokedToken(
            jti=decoded["jti"],
            token_type="refresh",
            expires_at=datetime.fromtimestamp(decoded["exp"], tz=timezone.utc),
        )
    )
    await db.commit()
    return _issue_token_pair(user, settings)


@router.post("/logout")
async def logout_user(
    payload: LogoutRequest = LogoutRequest(),
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if credentials and credentials.credentials:
        try:
            access_dec = decode_token(credentials.credentials, expected_type="access", settings=settings)
            if not await db.scalar(select(RevokedToken).where(RevokedToken.jti == access_dec["jti"])):
                db.add(
                    RevokedToken(
                        jti=access_dec["jti"],
                        token_type="access",
                        expires_at=datetime.fromtimestamp(access_dec["exp"], tz=timezone.utc),
                    )
                )
        except jwt.InvalidTokenError:
            pass

    if payload and payload.refresh_token:
        try:
            ref_dec = decode_token(payload.refresh_token, expected_type="refresh", settings=settings)
            if not await db.scalar(select(RevokedToken).where(RevokedToken.jti == ref_dec["jti"])):
                db.add(
                    RevokedToken(
                        jti=ref_dec["jti"],
                        token_type="refresh",
                        expires_at=datetime.fromtimestamp(ref_dec["exp"], tz=timezone.utc),
                    )
                )
        except jwt.InvalidTokenError:
            pass

    await db.commit()
    logger.info("User logged out id=%s", current_user.id)
    return {"success": True, "message": "Logged out successfully."}


@router.get("/me", response_model=UserProfileResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return _to_profile(current_user)


@router.put("/preferences", response_model=UserProfileResponse)
async def update_preferences(
    payload: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    merged = dict(current_user.preferences_json or {})
    merged.update(payload.preferences)
    current_user.preferences_json = merged
    await db.commit()
    await db.refresh(current_user)
    return _to_profile(current_user)
