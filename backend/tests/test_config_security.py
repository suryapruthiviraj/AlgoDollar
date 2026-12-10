from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_development_allows_example_secret_for_local_tests() -> None:
    settings = Settings(_env_file=None, app_env="development")
    assert settings.secret_key == "change-me-in-production-at-least-32-chars-long"


@pytest.mark.parametrize("app_env", ["paper", "staging", "live"])
def test_deployed_environment_rejects_example_secret(app_env: str) -> None:
    with pytest.raises(ValidationError, match="non-placeholder secret"):
        Settings(
            _env_file=None,
            app_env=app_env,
            trading_mode="paper",
            secret_key="change-me-in-production-at-least-32-chars-long",
        )


def test_live_trading_rejects_example_secret_even_in_development() -> None:
    with pytest.raises(ValidationError, match="unique secret"):
        Settings(
            _env_file=None,
            app_env="development",
            trading_mode="live",
            secret_key="change-me-in-production-at-least-32-chars-long",
        )


def test_deployed_environment_accepts_unique_secret() -> None:
    settings = Settings(
        _env_file=None,
        app_env="paper",
        trading_mode="paper",
        secret_key="a-unique-deployment-secret-with-more-than-32-bytes",
        operator_user_id=42,
    )
    assert settings.app_env == "paper"

def test_deployed_environment_rejects_example_env_secret() -> None:
    with pytest.raises(ValidationError, match="non-placeholder"):
        Settings(
            _env_file=None,
            app_env="paper",
            trading_mode="paper",
            secret_key="change_this_to_a_secure_random_string_at_least_32_chars",
            operator_user_id=42,
        )


def test_deployed_environment_requires_operator_id() -> None:
    with pytest.raises(ValidationError, match="OPERATOR_USER_ID"):
        Settings(
            _env_file=None,
            app_env="paper",
            trading_mode="paper",
            secret_key="a-unique-deployment-secret-with-more-than-32-bytes",
        )
