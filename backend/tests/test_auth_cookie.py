from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.security import create_access_token, get_current_user


class FakeSession:
    def __init__(self, user) -> None:
        self.user = user

    async def execute(self, statement):
        return SimpleNamespace(scalar_one_or_none=lambda: self.user)


@pytest.mark.asyncio
async def test_current_user_accepts_httponly_session_cookie() -> None:
    user = SimpleNamespace(id=42, is_active=True)
    token = create_access_token(subject=42)
    request = SimpleNamespace(cookies={"algodollar_session": token})

    resolved = await get_current_user(request, credentials=None, session=FakeSession(user))
    assert resolved is user


@pytest.mark.asyncio
async def test_current_user_rejects_missing_session() -> None:
    request = SimpleNamespace(cookies={})
    with pytest.raises(HTTPException) as exc:
        await get_current_user(request, credentials=None, session=FakeSession(None))
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_current_user_rejects_invalid_cookie_token() -> None:
    request = SimpleNamespace(cookies={"algodollar_session": "not-a-jwt"})
    with pytest.raises(HTTPException) as exc:
        await get_current_user(request, token=None, session=FakeSession(None))
    assert exc.value.status_code == 401
