from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.core.security import get_current_operator


@pytest.mark.asyncio
async def test_configured_operator_is_authorized(monkeypatch) -> None:
    monkeypatch.setattr(settings, "operator_user_id", 42)
    user = SimpleNamespace(id=42)
    assert await get_current_operator(current_user=user) is user


@pytest.mark.asyncio
async def test_missing_operator_configuration_fails_closed(monkeypatch) -> None:
    monkeypatch.setattr(settings, "operator_user_id", None)
    with pytest.raises(HTTPException) as exc:
        await get_current_operator(current_user=SimpleNamespace(id=42))
    assert exc.value.status_code == 503


@pytest.mark.asyncio
async def test_non_operator_cannot_access_global_operations(monkeypatch) -> None:
    monkeypatch.setattr(settings, "operator_user_id", 42)
    with pytest.raises(HTTPException) as exc:
        await get_current_operator(current_user=SimpleNamespace(id=7))
    assert exc.value.status_code == 403
