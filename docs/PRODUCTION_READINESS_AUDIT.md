# AlgoDollar — Production Readiness Audit

**Audit baseline:** default branch `main`, commit `54bb6856a7a3bd5f16d93b89f827875b73173098` (2026-09-12).
**Disposition:** PAPER-FIRST. Live trading must remain blocked.

This is an engineering assessment, not a certification that the system is safe or profitable.
A code path existing in the repository is not evidence that it has been verified against a real broker account.

## Executive decision

The repository has a meaningful paper-execution and research foundation. It is **not production-ready for real-money trading**. The principal blockers are live broker lifecycle integration, live market-data ingestion, strategy validation, deployment/operations evidence, and a failing main backend CI workflow.

No live trading switch should be enabled as part of this remediation.

## Confirmed findings

| Area | Finding | Severity | Required action |
|---|---|---:|---|
| Broker wiring | `main.py` builds the execution stack without supplying a verified live broker. Runtime rejects live mode without one. | Critical | Implement explicit broker selection and startup verification; keep live mode fail-closed until verified. |
| Authentication | Zerodha adapter has login/token helpers, but registered routes do not provide a complete interactive Kite login/callback workflow. | High | Implement secure state-validated callback and server-side token storage; never log credentials or tokens. |
| Market data | Default provider is Yahoo daily OHLCV. `MarketDataBroker` refuses intraday intervals and marks daily depth synthetic. | Critical | Add a separately typed live Kite quote/tick adapter, freshness checks, timestamp validation and reconnect handling. |
| Intraday loop | Startup constructs `MockTickFeed` and wires it to `IntradayAutoTrader`. This is synthetic paper activity, not real market streaming. | Critical | Keep mock feed isolated; add real-feed paper mode before considering execution. |
| Strategy eligibility | Default pipeline enables `SwingStrategy` only. Long-term and intraday are excluded for documented data deficiencies. | High | Preserve exclusions until their data contracts and research gates pass. |
| Research | Corrected report says NOT VALIDATED: year-consistency criterion fails; bear-regime performance is weak; drawdown is material. | Critical | Improve data coverage and robustness using pre-registered research, not holdout tuning. |
| Data integrity | Delisted history, point-in-time fundamentals and authoritative corporate-action coverage remain incomplete. | High | Acquire/licence authoritative datasets and preserve provenance. |
| CI | Latest inspected Backend CI failed: 17 mypy errors and two pytest failures (1,513 passed). | High | Reproduce and fix type errors and failing tests; require green CI before release. |
| Operational proof | Roadmap says Zerodha adapter has never completed a verified live connection. | Critical | Verify broker connection, partial fills, rejections, disconnects and reconciliation. |
| Documentation | README contained older research figures conflicting with the corrected report. | High | Use the corrected report as authoritative. |

## Non-negotiable safety invariants

1. Default mode remains `paper`.
2. Live submission remains denied unless a fresh trusted eligibility report passes every required gate.
3. No synthetic/mock price, depth, tick, fundamental or fallback value may reach a live order decision.
4. Missing, stale, delayed, out-of-order or malformed market data stops new risk-increasing orders.
5. A broker timeout after submission is ambiguous, not a failed order. Reconcile before retrying.
6. Restart must reconcile broker orders, trades, positions, holdings and funds before new risk.
7. Kill-switch activation and risk breaches block new exposure; safe risk-reducing actions remain possible.
8. Secrets and access tokens must never be committed, logged, sent to frontend code or returned by APIs.
9. A green build, deployment or paper campaign is not evidence of strategy profitability.
10. No automated change may enable live trading or relax eligibility thresholds.

## Remediation sequence

### Phase 0 — Reliable baseline
- Fix current mypy errors and failing backend tests.
- Require lint, type-check, full backend tests, frontend checks, security scans and Docker build.
- Reconcile readiness documentation with actual startup wiring and the corrected research report.
- Assert in CI that default mode is paper and live eligibility remains blocked.

### Phase 1 — Broker integration without order permission
- Implement Kite login initiation and callback with random state, expiry, one-time use and CSRF protection.
- Store access tokens only in a server-side secret store; never expose them to the browser.
- Add read-only broker session verification for profile, funds, positions, holdings, quotes and history.
- Add WebSocket connect, subscribe, heartbeat, reconnect and data-gap handling.
- Validate exchange, instrument token, timestamp, tick size, price bounds and market session.
- Prevent mock-to-live fallback. Keep order placement disabled.

### Phase 2 — Live-data paper trading
- Feed actual Kite ticks into a deterministic timezone-aware candle aggregator.
- Persist data provenance and gap diagnostics.
- Simulate fills from observed bid/ask with conservative slippage; never treat synthetic depth as observed liquidity.
- Run full risk and execution pipeline in paper mode.
- Test restarts, duplicate/out-of-order ticks, disconnects, partial fills and market close.

### Phase 3 — Strategy evidence
- Obtain sufficiently long intraday history and point-in-time universe, fundamentals and corporate actions.
- Pre-register hypotheses, universe, costs, slippage, risk and acceptance criteria.
- Use purged/embargoed walk-forward evaluation, regime analysis, bootstrap confidence intervals and multiple-testing corrections.
- Report drawdown, tail loss, turnover, concentration and year/regime consistency.
- Keep strategies that fail criteria disabled.

### Phase 4 — Operational hardening
- Verify database backup/restore, migration recovery, Redis failure behaviour and durable state recovery.
- Add broker/data health, order discrepancy, stale-feed and kill-switch alerts.
- Define incident response, operator runbooks, access control, audit retention and disaster recovery.
- Review single-worker/in-process assumptions before horizontally scaling.
- Verify TLS, static egress IP requirements, secrets management and deployment configuration.

### Phase 5 — Independent go-live review
- Obtain broker-specific and regulatory/compliance confirmation for intended use.
- Run broker-approved verification and an extended real-data paper campaign.
- Review evidence independently and require explicit human approval.
- Consider only a narrowly capped, monitored pilot after every gate passes. This audit grants no such approval.

## Evidence required to close a blocker

Each gate must reference reproducible evidence: a test run, redacted broker session record, market-data quality report, research experiment manifest, operational drill, compliance approval or signed human release decision. Editing a status field is not evidence.

## Scope and limitations

This audit uses repository source and recorded GitHub Actions evidence. It does not include access to the user's Zerodha account, paid data subscriptions, deployment environment, static IP, secret manager, broker approval or regulatory/legal advice. Those external dependencies cannot be completed by editing repository files alone.

## Implementation update — Phase 1

The following changes have been implemented on `production-hardening-phase-1` after the baseline audit:

- Frontend kill-switch requests now use the backend's `activate` field and consume the backend's `kill_switch_active` response.
- The settings screen reads the persisted kill-switch state and refuses to present editable settings when the settings request fails.
- The settings UI no longer offers a user-level LIVE toggle. Runtime trading mode remains deployment-controlled.
- The frontend settings API now explicitly maps the persisted flat backend settings schema to the nested UI model and only sends fields the backend actually persists.
- The kill switch requires typed confirmation before release. A release that cannot be confirmed by the execution store is represented as still active in the database/API response.
- The kill-switch UI no longer claims that pending orders are cancelled or that open positions are closed by this control.
- Health reporting now treats an unavailable/unreadable kill-switch store as active and marks the service degraded when the database, Redis or kill-switch store is unavailable. Detailed health no longer returns the database host.
- Staging, paper-deployment and live configurations reject example/placeholder JWT secrets and require an explicit `OPERATOR_USER_ID`.
- Added rate-limited login/logout endpoints using HttpOnly, SameSite=Strict cookies; the frontend no longer stores session JWTs in localStorage.
- Added a trusted-shell operator account bootstrap command; public registration is not exposed.
- WebSocket connections now require a valid session cookie. Only market-wide `ticks`, `bars` and `system` channels are exposed until private publishers can be safely scoped per user.
- Audit endpoints and detailed operational health require the configured operator identity. Only that operator can release the global kill switch; authenticated users may activate it.
- Frontend WebSocket message/subscription shapes now match the backend contract. Portfolio values continue through authenticated REST polling; private portfolio events are not sent over the shared socket.
- Regression tests were added for cookie authentication, operator authorization, WebSocket channel restrictions, kill-switch request/release behavior, production secret validation and fail-closed health reporting.
- Fixed the known backend mypy issues and made the two previously failing tests deterministic/accurate; the current CI run is the acceptance evidence, not this source edit alone.
- Upgraded PyJWT, AnyIO and the Zerodha SDK. The remaining Autobahn advisory is documented as a narrow exception for the SDK's outbound client-only use. Frontend dependency vulnerabilities remain open.

### Not yet completed

This implementation is still not a security sign-off and does not make the platform production-ready. Remaining blockers:

1. Private WebSocket channels need true per-user event scoping before portfolio/order/risk/audit streaming can be re-enabled.
2. Kill-switch behaviour still needs end-to-end tests against real Redis failures, concurrent activation/release and process restart.
3. The frontend npm audit still reports critical/high vulnerabilities; a patched lockfile has not yet been generated and verified.
4. The current GitHub Actions run must finish successfully for backend, frontend, safety and Docker checks; the Python dependency exception must remain narrow and documented.
5. Zerodha live session verification, real market-data ingestion, real-data paper trading, strategy evidence and production operations remain unimplemented.

The branch has not been merged. Live order submission remains blocked.
