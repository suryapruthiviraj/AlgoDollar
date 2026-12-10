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
