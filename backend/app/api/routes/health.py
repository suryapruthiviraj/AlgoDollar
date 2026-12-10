from __future__ import annotations

from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_current_operator
from app.database.session import get_async_session

router = APIRouter()
logger = structlog.get_logger(__name__)


class HealthResponse(BaseModel):
    status: str
    trading_mode: str
    db: str
    redis: str
    broker: str
    kill_switch: bool
    timestamp: str


class DetailedHealthResponse(BaseModel):
    status: str
    trading_mode: str
    is_live_trading_enabled: bool
    components: dict
    config: dict
    timestamp: str


async def _check_db(session: AsyncSession) -> str:
    try:
        await session.execute(text("SELECT 1"))
        return "connected"
    except Exception:
        return "disconnected"


async def _check_redis() -> str:
    try:
        # `redis.asyncio`, not `aioredis` — see the note in app/main.py. The
        # old import could never succeed on Python 3.11+, so this health check
        # reported "disconnected" even against a perfectly healthy Redis.
        import redis.asyncio as redis_asyncio

        redis = redis_asyncio.from_url(settings.redis_url, socket_connect_timeout=2)
        try:
            await redis.ping()
            return "connected"
        finally:
            await redis.aclose()
    except Exception:
        return "disconnected"


async def _check_broker() -> str:
    if settings.zerodha_mock_mode:
        # Explicit, opt-in mock of the Zerodha credential surface for local
        # development. Deliberately a distinct string: "mock" is neither
        # "connected" (we are not) nor "not_configured" (we deliberately use a
        # stand-in).
        return "mock"
    if not settings.kite_credentials_configured:
        return "not_configured"
    try:
        from kiteconnect import KiteConnect

        kite = KiteConnect(api_key=settings.kite_api_key)
        kite.set_access_token(settings.kite_access_token)
        profile = kite.profile()  # type: ignore[attr-defined]
        if profile:
            return "connected"
        return "disconnected"
    except Exception:
        return "disconnected"


async def _kill_switch_status(request: Request) -> tuple[bool, str]:
    """Return (active, store_status); unknown state is always treated as active."""
    stack = getattr(request.app.state, "execution_stack", None)
    store = getattr(stack, "kill_switch_store", None)
    if store is None:
        return True, "unavailable"
    try:
        value = store.get("kill_switch")
        if isinstance(value, bytes):
            value = value.decode("utf-8", errors="replace")
        active = str(value).strip().lower() not in {"", "0", "false", "no", "off", "none"}
        return active, "connected"
    except Exception:
        logger.exception("health_kill_switch_read_failed")
        return True, "unavailable"


@router.get("", response_model=HealthResponse)
async def health(
    request: Request,
    session: AsyncSession = Depends(get_async_session),
) -> HealthResponse:
    db_status = await _check_db(session)
    redis_status = await _check_redis()
    broker_status = await _check_broker()
    kill_switch, kill_switch_store_status = await _kill_switch_status(request)

    # A missing or unreadable safety store is a degraded service state. An
    # intentionally active kill switch is reported separately, not as failure.
    healthy = (
        db_status == "connected"
        and redis_status == "connected"
        and kill_switch_store_status == "connected"
    )

    return HealthResponse(
        status="ok" if healthy else "degraded",
        trading_mode=settings.trading_mode,
        db=db_status,
        redis=redis_status,
        broker=broker_status,
        kill_switch=kill_switch,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/detailed", response_model=DetailedHealthResponse)
async def health_detailed(
    request: Request,
    current_user=Depends(get_current_operator),
    session: AsyncSession = Depends(get_async_session),
) -> DetailedHealthResponse:
    db_status = await _check_db(session)
    redis_status = await _check_redis()
    broker_status = await _check_broker()
    kill_switch, kill_switch_store_status = await _kill_switch_status(request)

    all_ok = (
        db_status == "connected"
        and redis_status == "connected"
        and kill_switch_store_status == "connected"
    )

    return DetailedHealthResponse(
        status="ok" if all_ok else "degraded",
        trading_mode=settings.trading_mode,
        is_live_trading_enabled=settings.is_live_trading_enabled,
        components={
            "database": {"status": db_status},
            "redis": {"status": redis_status},
            "kill_switch": {
                "status": kill_switch_store_status,
                "active": kill_switch,
            },
            "broker": {
                "status": broker_status,
                "api_key_set": bool(settings.kite_api_key),
                "zerodha_mock_mode": bool(getattr(settings, "zerodha_mock_mode", False)),
            },
        },
        config={
            "app_env": settings.app_env,
            "log_level": settings.log_level,
            "max_daily_loss_pct": settings.max_daily_loss_pct,
            "max_portfolio_drawdown_pct": settings.max_portfolio_drawdown_pct,
            "max_positions": settings.max_positions,
        },
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
