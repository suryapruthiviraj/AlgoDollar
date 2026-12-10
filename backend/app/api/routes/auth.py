from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.security import create_access_token, verify_password
from app.database.models import User
from app.database.session import get_async_session

router = APIRouter()


class SessionResponse(BaseModel):
    authenticated: bool
    expires_in: int


@router.post("/token", response_model=SessionResponse)
@limiter.limit("5/minute")
async def create_session(
    request: Request,
    response: Response,
    credentials: OAuth2PasswordRequestForm = Depends(),
    session: AsyncSession = Depends(get_async_session),
) -> SessionResponse:
    """Authenticate an existing operator account and issue an HttpOnly cookie."""
    email = credentials.username.strip().lower()
    result = await session.execute(
        select(User).where(func.lower(User.email) == email)
    )
    user = result.scalar_one_or_none()

    # Keep the response identical for unknown users and incorrect passwords.
    if user is None or not user.is_active or not verify_password(
        credentials.password, user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        subject=user.id,
    )
    response.set_cookie(
        key="algodollar_session",
        value=token,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=settings.app_env in {"paper", "staging", "live"},
        samesite="strict",
        path="/",
    )
    return SessionResponse(
        authenticated=True,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/logout", response_model=SessionResponse)
async def clear_session(response: Response) -> SessionResponse:
    response.delete_cookie(
        key="algodollar_session",
        httponly=True,
        secure=settings.app_env in {"paper", "staging", "live"},
        samesite="strict",
        path="/",
    )
    return SessionResponse(authenticated=False, expires_in=0)
