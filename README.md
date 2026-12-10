# AlgoDollar

## Personal Quantitative Portfolio Management + Automated Trading Platform

> **Important Disclaimer**: This platform is for research and educational purposes only.
> Trading involves substantial risk of loss of capital. No guarantee of profit is expressed or
> implied. Past performance does not guarantee future results. Always consult a qualified
> financial advisor before making investment decisions. Paper trading mode is the default and
> the recommended starting point — live trading is currently blocked and not approved.

---

## Current status: PAPER-FIRST — LIVE TRADING BLOCKED

AlgoDollar has a substantial research, paper-execution, risk and application foundation. It is
**not currently approved for real-money trading**. A working broker adapter, passing unit tests,
or a backtest does not establish production trading readiness.

### Verified project constraints

- The default trading mode is paper; live eligibility is a separate, fail-closed gate.
- The default production pipeline enables the swing strategy only.
- The long-term strategy is not eligible for live use without point-in-time fundamental data.
- The intraday auto-trader currently uses a mock tick feed. It is not a live Zerodha market-data
  integration.
- The regular Yahoo-backed market-data adapter provides daily bars and refuses to relabel them
  as intraday data.
- The Zerodha adapter exists, but the production application startup path does not currently
  establish a verified live broker connection or live tick stream.
- The latest corrected research report records **NOT VALIDATED**. Aggregate statistics do not
  override its failed year-consistency criterion, bear-market weakness, drawdown and remaining
  data limitations.
- The baseline `main` branch CI run reported 17 mypy errors and two failing tests. The hardening branch contains fixes and deterministic tests, but its latest Actions run must pass before those fixes are accepted.
- The current branch has added cookie-based login and operator authorization. Private WebSocket channels remain disabled until their events can be scoped to individual users.
- The frontend lockfile has been refreshed with patched Next.js 16.5.1 and transitive dependencies. The generated audit shows 0 high/critical and 18 moderate findings, primarily in the Jest/glob chain; regular Frontend CI must still verify the committed lockfile.

### Research evidence

Use [docs/RESEARCH_VALIDATION.md](docs/RESEARCH_VALIDATION.md) as the authoritative corrected
research report. Older headline figures in historical documentation are not evidence of a
validated production strategy. Research metrics are historical observations, not forecasts.

### Release policy

Live order submission must remain blocked until all data, research, execution, risk, operational,
regulatory and human-approval gates are independently satisfied. Do not change the default
trading mode, bypass eligibility checks, or treat a successful deployment as permission to trade.

See [docs/PRODUCTION_READINESS_AUDIT.md](docs/PRODUCTION_READINESS_AUDIT.md) for the current
engineering audit and remediation sequence.

---
## What is AlgoDollar?

AlgoDollar is a personal quantitative trading platform for the Indian equity markets (NSE).
It applies evidence-based, systematic investment principles across three complementary
strategy horizons simultaneously:

- **Long-term** (weeks to months): Factor-based investing — momentum, quality, value.
- **Swing** (days to weeks): Technical and fundamental catalyst-driven setups.
- **Intraday** (minutes to hours): Volatility capture with strict risk controls.

Capital is allocated dynamically across these three buckets based on market regime,
recent strategy performance, and risk budget — never as a fixed percentage split.

---

## Architecture

```
Browser  <-->  Next.js 16 (TypeScript + Tailwind)
                      |
               FastAPI (Python 3.11)
              /        |         \
     PostgreSQL     Redis      Celery Workers
          |                         |
      SQLAlchemy              Strategy Runners
          |                    /    |    \
      Alembic           LongTerm  Swing  Intraday
                              \    |    /
                           Risk Engine
                                 |
                        Zerodha Kite Connect
                        (paper mode default)
```

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, TypeScript, Tailwind CSS |
| Backend API | FastAPI 0.141.1, Python 3.11 |
| Database | PostgreSQL 16 (primary), SQLite (tests) |
| Cache / Broker | Redis 7 |
| Task Queue | Celery + Redis |
| Quant Engine | pandas, numpy, scipy, scikit-learn, LightGBM |
| Broker API | Zerodha Kite Connect 5.2.2 (adapter present; live session not verified) |

---

## Key Features

### Dynamic Capital Allocation
Capital allocation is never a fixed 30/30/40 split. The allocator adjusts
bucket weights daily based on:
- **Market regime** (bull, bear, neutral, high-volatility)
- **Recent strategy Sharpe ratios** (poor performance reduces allocation)
- **Risk budget consumption** (approaching max drawdown reduces deployment)
- **Strategy confidence** (model uncertainty gates position sizing)

### Three Independent Strategies
Each strategy operates in its own capital bucket with independent risk limits:

| Strategy | Horizon | Instruments | Typical Positions |
|---|---|---|---|
| Long-term | 1 week – 6 months | NSE-listed equities | 10–25 |
| Swing | 3 days – 4 weeks | NSE equities + F&O | 5–15 |
| Intraday | Same day | NSE equities (MIS) | 1–8 |

### Risk-Adjusted Position Sizing
Position sizes are calculated using a Kelly-fraction approximation with a
conservative multiplier (0.25x full Kelly by default). The `RiskEngine` enforces:
- Maximum 10% of portfolio in any single stock
- Maximum 30% in any single sector
- Portfolio-level variance cap
- Dynamic risk scaling as drawdown grows

### Event-Driven Backtester
- Real Zerodha cost model (brokerage cap, STT, exchange charges, GST, stamp duty)
- Slippage modelling
- Walk-forward validation: training window slides forward, OOS is never contaminated
- Mandatory look-ahead bias checks

### Paper Execution — Data Limitations Apply
The `PaperBroker` simulates fills, but the current default runtime is not a
verified live-price paper-trading system. The regular market-data adapter is
Yahoo-backed daily OHLCV, and the intraday loop uses a clearly labelled mock
tick feed. A live KiteTicker session and real-data paper campaign have not
been validated.

### Emergency Kill Switch
The execution safety layer checks a shared kill-switch store and fails closed
when that store cannot be read. Activating the switch blocks new automated
order submissions. It does **not** cancel existing pending broker orders or
close open positions. Releasing it requires the configured operator account
and typed confirmation in the UI.

### 16-Page Professional Dashboard
- Portfolio overview with real-time P&L
- Strategy-level allocation and performance
- Trade journal with execution metrics
- Risk dashboard (drawdown waterfall, VaR, regime indicator)
- Backtest results and walk-forward chart

---

## Philosophy: Capital is Not Risk

A common mistake is treating "how much capital I deploy" and "how much risk I take"
as the same decision. They are separate:

> Deploying ₹1,00,000 into a diversified 10-stock basket of large-caps is lower
> risk than deploying ₹50,000 into a concentrated 2-stock position with high
> leverage.

AlgoDollar separates these decisions:
- **Capital allocation**: how much goes into each strategy bucket
- **Position sizing**: how much of that bucket goes into each trade (risk-adjusted)
- **Leverage**: explicitly zero for most strategies (no margin on long-term)

---

## Cash is a Valid Decision

The capital allocator can and does choose to keep a portion — or all — of new
contributions as cash. This happens when:
- Market regime is BEAR or HIGH_VOL
- All strategies are below their confidence threshold
- Portfolio drawdown is above the warning threshold
- The kill switch has been activated

Cash in the reserve earns Zerodha's liquid fund returns (optional integration).

---

## Live Trading: BLOCKED

Live order submission is not approved and must remain disabled. The repository
does not currently provide a verified end-to-end live broker session, live
market-data pipeline, validated strategy, complete operational controls or
independent release evidence. Do not attempt to enable live mode by changing
environment variables or bypassing eligibility checks.

The only acceptable next milestone is reliable, real-data paper trading followed
by independent strategy, risk, broker/compliance and operational review.
---

## Zerodha Integration Status

The Zerodha adapter is present, but the interactive Kite login callback, verified
account session, live ticker lifecycle and production market-data pipeline are
not yet integrated into application startup. The repository is not ready to
connect a real account or place live orders. Do not follow historical setup
instructions that refer to an unimplemented Kite OAuth route.

See [docs/PRODUCTION_READINESS_AUDIT.md](docs/PRODUCTION_READINESS_AUDIT.md)
for the remaining broker integration work.

---

## Running the application in paper mode

The default is paper mode, but a running API is not evidence that a strategy is
profitable or that the data feed is live. Keep automatic intraday trading
disabled while setting up the application.

```bash
# 1. Configure local services and generate a unique development secret.
cp .env.example .env
# Replace SECRET_KEY with: openssl rand -hex 32
# Keep APP_ENV=development and TRADING_MODE=paper.

# 2. Start the services and apply the reviewed database migrations.
docker compose up -d
make migrate

# 3. Create the operator account from a trusted terminal.
docker compose exec -it backend python -m scripts.create_operator
# The script prints a user ID. Add OPERATOR_USER_ID=<printed-id> to .env,
# then restart the backend so operator-only controls are enabled.
docker compose restart backend

# 4. Sign in through the frontend.
open http://localhost:3000/login
```

The operator account is provisioned locally; there is no public registration
endpoint. The login session uses an HttpOnly cookie. Audit and detailed health
views require the configured operator identity. The WebSocket exposes only
market-wide ticks/bars and lifecycle events; account-specific streams remain
disabled until per-user scoping is complete.

Paper execution remains subject to data limitations: daily Yahoo-backed data
and a mock intraday feed are not equivalent to a verified live Kite feed. See
the research validation report before interpreting backtest or paper results.

---

## Quick Start

```bash
git clone https://github.com/suryapruthiviraj/AlgoDollar.git
cd AlgoDollar
cp .env.example .env
# Replace SECRET_KEY with: openssl rand -hex 32

make dev-up
make migrate

# Create the local operator account (the script prompts for credentials).
docker compose exec -it backend python -m scripts.create_operator
# Add the printed ID as OPERATOR_USER_ID in .env, then restart:
docker compose restart backend

open http://localhost:3000/login
open http://localhost:8000/docs
```

The dashboard requires the provisioned operator account. Public registration is
not available. For deployed paper environments, also set `APP_ENV=paper`,
a unique `SECRET_KEY`, and the printed `OPERATOR_USER_ID` before restarting.

### Running Tests

```bash
cd backend
pip install -e ".[test]"
pytest tests/ -v --cov=app --cov-report=term-missing
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | `development`, `test`, `staging`, `paper` or `live` |
| `DATABASE_URL` | local PostgreSQL URL | Async PostgreSQL connection |
| `REDIS_URL` | `redis://localhost:6379/0` | Shared order and kill-switch store |
| `SECRET_KEY` | development placeholder | JWT signing secret; deployed environments require a unique secret of at least 32 bytes |
| `OPERATOR_USER_ID` | unset | Required for paper/staging/live; ID printed by the operator bootstrap script |
| `TRADING_MODE` | `paper` | Keep `paper`; live mode is not approved |
| `AUTO_TRADE_ENABLED` | `false` | Explicit paper auto-trader opt-in; keep disabled during setup |
| `INTRADAY_ENABLED` | `false` | Intraday sleeve opt-in; keep disabled during setup |
| `KITE_API_KEY` | empty | Reserved for the incomplete Zerodha integration |
| `KITE_API_SECRET` | empty | Reserved for the incomplete Zerodha integration |
| `KITE_ACCESS_TOKEN` | empty | Daily token; live session lifecycle is not yet integrated |
| `KITE_REDIRECT_URL` | localhost callback | Reserved for the incomplete Kite login flow |
| `CORS_ORIGINS` | localhost frontend | Explicit allowed browser origins |
| `MAX_DAILY_LOSS_PCT` | `0.02` | Daily loss threshold |
| `MAX_PORTFOLIO_DRAWDOWN_PCT` | `0.15` | Portfolio drawdown threshold |
| `LOG_LEVEL` | `INFO` | Application logging level |

Do not add unsupported variables such as `LIVE_TRADING_ENABLED` and assume they
control the runtime. Configuration is defined in `backend/app/core/config.py`;
the live-trading eligibility gate remains independent and blocked.

---

## Regulatory Considerations

> **Important**: Algorithmic trading in India is regulated. The following notes
> are informational only and may not reflect the current regulatory state.
> **Always verify current SEBI and NSE requirements before going live.**

- SEBI has issued guidelines on algorithmic trading (circular CIR/MRD/DP/09/2012 and subsequent updates).
- Retail investors using algos via API (e.g., Kite Connect) may be subject to
  broker-specific risk management rules.
- A static IP address is required by Zerodha for production API usage.
- Audit trails and order logs must be maintained.
- Zerodha reserves the right to disable API access for accounts that violate
  their API usage policy.

---

## Limitations and Known Caveats

- **Point-in-time fundamental data**: Requires an external data provider (e.g., Screener.in, Equitymaster, or a paid fundamental data feed). Historical fundamental data is NOT included.
- **Survivorship bias**: The historical stock universe includes only currently listed companies by default. Delisted stocks are excluded, which can overstate historical strategy returns.
- **Backtests may not reflect future performance**: Model parameters are estimated from historical data that may not repeat.
- **Model degradation**: Machine learning models can degrade as market structure changes. Scheduled retraining is built in but not a guarantee of continued performance.
- **Liquidity assumptions**: Backtests assume fills at the simulated price. Real fills in illiquid stocks can be significantly worse.
- **Single broker dependency**: Currently only Zerodha Kite Connect is supported. Broker API outages will halt all automated activity.

---

## Contributing

This is a personal project. Issues and PRs are welcome but may not be reviewed promptly.

---

## License

Proprietary — personal use only. Not licensed for redistribution or commercial use.
