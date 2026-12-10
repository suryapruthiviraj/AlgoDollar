from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.api.routes.settings import KillSwitchRequest, _effective_kill_switch_state


def test_kill_switch_request_uses_activate_contract() -> None:
    request = KillSwitchRequest.model_validate({"activate": True})
    assert request.activate is True


def test_old_frontend_active_payload_is_rejected() -> None:
    with pytest.raises(ValidationError):
        KillSwitchRequest.model_validate({"active": True})


@pytest.mark.parametrize(
    ("requested_active", "store_synced", "expected"),
    [
        (True, True, True),
        (True, False, True),
        (False, True, False),
        # Releasing the switch is risk-increasing. If the store cannot confirm
        # the release, the API must continue to report it as active.
        (False, False, True),
    ],
)
def test_kill_switch_effective_state_fails_closed(
    requested_active: bool, store_synced: bool, expected: bool
) -> None:
    assert _effective_kill_switch_state(requested_active, store_synced) is expected
