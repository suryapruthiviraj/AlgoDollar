# Zerodha Kite Connect — Integration Status

> **Status: NOT READY FOR LIVE USE.** This document intentionally does not provide
> an executable account-connection procedure. The repository contains a broker
> adapter, but the end-to-end Kite authentication and live market-data lifecycle
> have not been integrated or verified in a running deployment.

## What exists today

- A Python adapter in `backend/app/broker/zerodha.py` that wraps selected Kite
  REST operations.
- Kite Connect SDK dependency and configuration fields for API key, API secret
  and access token.
- A paper execution layer and mock/replay market-data components.
- Fail-closed execution eligibility and risk checks.

## What is still missing

1. An interactive Kite login endpoint and state-validated callback.
2. Secure server-side storage, expiry handling and rotation for daily access tokens.
3. A verified read-only broker session in application startup.
4. A production KiteTicker connection, subscription lifecycle and reconnect handling.
5. Tick normalization, instrument-token refresh, gap detection and market-session checks.
6. Real-data paper trading with realistic fills and operational recovery evidence.
7. A verified live order path, independent review and broker/regulatory approval.

The browser login implemented at `/api/v1/auth/token` is AlgoDollar's own
operator login. It is **not** a Zerodha login flow.

## Configuration fields

The backend currently recognises:

- `KITE_API_KEY`
- `KITE_API_SECRET`
- `KITE_ACCESS_TOKEN`
- `KITE_REDIRECT_URL`

Their presence does not mean that a broker session is established. Do not place
real credentials in chat, commit them to Git, or enable unattended token
automation. Use a secret manager when the integration is implemented.

## Future integration sequence

When broker integration work resumes, implement and validate these stages in order:

1. Create a Kite Connect application and verify the redirect URI with Zerodha.
2. Implement OAuth state validation and a callback that exchanges the request token.
3. Store the resulting access token in a managed secret store with explicit expiry.
4. Connect read-only first; verify profile, margins, instruments and quote access.
5. Add a KiteTicker client with bounded reconnects, heartbeat monitoring and
   stale-feed shutdown behaviour.
6. Feed observed ticks into a deterministic candle builder and run paper-only
   execution for an extended validation period.
7. Keep order placement disabled until strategy, risk, operations, compliance and
   human release gates have been independently satisfied.

Do not automate Zerodha login using a stored TOTP secret as a shortcut. Review
the broker's current API terms and account security requirements before any
automation is considered.

## Market-data and paper-trading limitations

The current default market-data adapter uses Yahoo-backed daily OHLCV. The
intraday paper loop uses a labelled mock tick feed. Neither is a substitute for
a verified Kite live feed. Synthetic depth and mock ticks must never be
represented as observed exchange liquidity.

## Static IP and regulatory checks

Before any future live integration, confirm current Kite Connect static egress
IP requirements, broker permissions, order limits, exchange rules and applicable
SEBI/NSE requirements directly with Zerodha and the relevant authorities.
These requirements can change; this repository is not legal or compliance advice.

## Release policy

Live trading remains blocked. A successful adapter unit test, a valid API key,
or a successful deployment is not approval to place real orders. See
[PRODUCTION_READINESS_AUDIT.md](PRODUCTION_READINESS_AUDIT.md) for the release gates.
