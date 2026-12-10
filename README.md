# AlgoDollar

## Personal Quantitative Portfolio Management + Automated Trading Platform

> **Important Disclaimer**: This platform is for research and educational purposes only.
> Trading involves substantial risk of loss of capital. No guarantee of profit is expressed or
> implied. Past performance does not guarantee future results. Always consult a qualified
> financial advisor before making investment decisions. Paper trading mode is the default and
> the recommended starting point — live trading requires explicit manual opt-in.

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
- The frontend dependency audit still has critical/high findings; dependency remediation is not complete.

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

## Zerodha Setup

1. Create a Kite Connect app at [developers.kite.trade](https://developers.kite.trade)
2. Note your **API key** and **API secret**
3. Set the redirect URL to `http://localhost:8000/api/v1/auth/kite/callback`
4. Add to `.env`:
   ```
   ZERODHA_API_KEY=your_api_key
   ZERODHA_API_SECRET=your_api_secret
   ```
5. Daily token refresh: GET `/api/v1/auth/kite/login` -> follow Kite login -> token stored automatically

See [docs/zerodha_setup.md](docs/zerodha_setup.md) for full instructions.

---

## Running paper trading

Paper is the default and is the only mode that runs without an explicit opt-in.

```bash
# 1. Configuration — no credentials are needed for paper.
cp .env.example .env            # set POSTGRES_PASSWORD and REDIS_PASSWORD
                                # TRADING_MODE defaults to "paper"; leave it.

# 2. Bring up Postgres, Redis, backend and frontend.
docker compose up -d
docker compose ps               # every service should report healthy

# 3. Confirm the system came up able to trade.
curl -s localhost:8000/api/v1/health | jq
```

Startup runs reconciliation **before** trading is permitted. If it does not reach
`RECONCILIATION_OK`, the service still starts and every order is refused with an audited
reason — a stack that exists but declines to trade is far more diagnosable than a missing
one.

```bash
# 4. Run one signal cycle. Dry run first: this produces the target and every
#    reason without submitting anything.
curl -s -X POST localhost:8000/api/v1/allocation/rebalance \
  -H 'Content-Type: application/json' \
  -d '{"total_capital": 1000000, "dry_run": true}' | jq

# 5. Ask why nothing traded. This is the endpoint that matters.
curl -s 'localhost:8000/api/v1/audit?rejected_only=true' | jq '.entries[].headline'
```

Which answers with the specific gate, never with an absence:

```
"RELIANCE BUY x10 rejected — daily risk limit"
"RELIANCE SELL x40 rejected by broker — short selling is not supported"
"RELIANCE BUY x5 blocked — kill switch engaged"
```

The dashboard at `localhost:3000` shows the same feed above the charts, because when
nothing is trading the first question is *why*, and an empty P&L chart cannot answer it.

### Expect NO TRADE

With no validated alpha model the swing sleeve scores on its 12-1 momentum prior, whose
expected 5-day return tops out near 20bps against a 40bps threshold set to clear the ~34bps
round-trip cost. **It correctly proposes nothing.** That is the strategy declining a
negative expected net return, not a malfunction — see
[docs/RESEARCH_VALIDATION.md](docs/RESEARCH_VALIDATION.md).

### Data for research

```bash
cd backend
python scripts/acquire_data.py --symbols 120 --start 2012-01-01   # ~17MB, not committed
python scripts/audit_data.py          # integrity report + machine-readable manifest
python scripts/probe_survivorship.py  # measures the survivorship gap
python scripts/run_research.py        # walk-forward study -> VALIDATED / NOT VALIDATED
```

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/yourhandle/algodollar.git
cd algodollar

# 2. Configure environment
cp .env.example .env
# Edit .env — at minimum set SECRET_KEY to a random string

# 3. Start all services (Docker Compose)
make dev-up

# 4. Run database migrations
make migrate

# 5. Access the dashboard
open http://localhost:3000

# 6. Access the API docs
open http://localhost:8000/docs
```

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
| `DATABASE_URL` | (required) | PostgreSQL connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection string |
| `SECRET_KEY` | (required) | JWT signing secret — generate with `openssl rand -hex 32` |
| `TRADING_MODE` | `paper` | `paper` or `live` |
| `LIVE_TRADING_ENABLED` | `false` | Secondary live trading gate |
| `ZERODHA_API_KEY` | `` | Kite Connect API key |
| `ZERODHA_API_SECRET` | `` | Kite Connect API secret |
| `ZERODHA_REDIRECT_URL` | `http://localhost:8000/api/v1/auth/kite/callback` | OAuth callback |
| `MAX_PORTFOLIO_LOSS_PCT` | `0.15` | Kill at 15% portfolio drawdown |
| `MAX_SINGLE_POSITION_PCT` | `0.10` | Max 10% in one stock |
| `KILL_SWITCH` | `false` | Master trading halt |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `ENVIRONMENT` | `development` | `development`, `staging`, `production` |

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
