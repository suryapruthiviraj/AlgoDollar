from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.api.routes.health import _kill_switch_status


class Store:
    def __init__(self, value=None, error: Exception | None = None) -> None:
        self.value = value
        self.error = error

    def get(self, key: str):
        if self.error:
            raise self.error
        assert key == "kill_switch"
        return self.value


def request_with_store(store):
    stack = SimpleNamespace(kill_switch_store=store) if store is not None else None
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(execution_stack=stack)))


@pytest.mark.asyncio
async def test_missing_execution_store_is_reported_as_active_and_unavailable() -> None:
    active, status = await _kill_switch_status(request_with_store(None))
    assert active is True
    assert status == "unavailable"


@pytest.mark.asyncio
@pytest.mark.parametrize("value", [None, "0", "false", "False", "off", b"0"])
async def test_falsey_store_values_report_inactive(value) -> None:
    active, status = await _kill_switch_status(request_with_store(Store(value)))
    assert active is False
    assert status == "connected"


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["1", "true", "TRUE", b"1"])
async def test_truthy_store_values_report_active(value) -> None:
    active, status = await _kill_switch_status(request_with_store(Store(value)))
    assert active is True
    assert status == "connected"


@pytest.mark.asyncio
async def test_unreadable_store_fails_closed() -> None:
    active, status = await _kill_switch_status(
        request_with_store(Store(error=ConnectionError("redis unavailable")))
    )
    assert active is True
    assert status == "unavailable"
