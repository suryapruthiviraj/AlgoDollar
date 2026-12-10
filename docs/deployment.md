# AlgoDollar Deployment Guide

> **CRITICAL**: Never auto-enable live trading on deploy. Live trading must
> always require explicit manual intervention. Read the live trading section
> before configuring any production environment.

---

## Table of Contents
1. [Docker Compose (Development)](#1-docker-compose-development)
2. [Production Architecture](#2-production-architecture)
3. [Static IP Requirement](#3-static-ip-requirement)
4. [Environment Security](#4-environment-security)
5. [Database Backup](#5-database-backup)
6. [Monitoring Setup](#6-monitoring-setup)
7. [CI/CD Pipeline](#7-cicd-pipeline)
8. [Live Trading Gates](#8-live-trading-gates)

---

## 1. Docker Compose (Development)

### Prerequisites

- Docker Engine 24+
- Docker Compose v2.24+
- 4 GB RAM minimum (8 GB recommended)
- 10 GB free disk space

### Start All Services

```bash
# Copy example env and configure
cp .env.example .env
# Edit .env — at minimum set SECRET_KEY

# Start all services in the background
make dev-up

# Check all services are healthy
docker compose ps

# Follow backend logs
make logs-backend

# Follow all logs
make logs
```

### Service Ports (Development)

| Service | Port | Purpose |
|---|---|---|
| PostgreSQL | 5432 | Database (internal) |
| Redis | 6379 | Cache + broker (internal) |
| Backend (FastAPI) | 8000 | REST API + WebSocket |
| Frontend (Next.js) | 3000 | Dashboard UI |
| Celery Flower | 5555 | Task monitoring (optional) |

### Common Make Targets

```bash
make dev-up          # Start all services
make dev-down        # Stop all services
make dev-restart     # Restart backend only (after code changes)
make migrate         # Run alembic database migrations
make seed            # Load seed/fixture data
make test            # Run backend tests
make test-cov        # Run tests with coverage report
make lint            # Run ruff + mypy
make logs            # Tail all service logs
make logs-backend    # Tail backend logs only
make shell-db        # Open psql shell to the development database
make shell-redis     # Open redis-cli
```

### Resetting Development State

```bash
# Stop everything and delete volumes (WARNING: destroys all data)
docker compose down -v

# Then start fresh
make dev-up && make migrate
```

---

## 2. Production Architecture

### Minimum Production Stack

```
┌─────────────────────────────────────────────────────────────┐
│                   Reverse Proxy (nginx / Caddy)            │
│           TLS termination, static file serving             │
│                      STATIC IP REQUIRED                    │
└────────────────────────┬────────────────────────────────────┘
                         │
          ┌──────────────▼────────────────┐
          │   FastAPI (uvicorn)           │
          │   2+ workers (--workers 2)    │
          │   gunicorn process manager    │
          └──────────────┬────────────────┘
                         │
       ┌─────────────────┼──────────────────┐
       ▼                 ▼                  ▼
 PostgreSQL 16       Redis 7          Celery Workers
 (separate VM        (separate VM     (2–4 workers)
  or RDS)             or managed)
```

### Recommended VM Specs (Single Server, Personal Use)

| Component | Minimum | Recommended |
|---|---|---|
| CPU | 2 vCPU | 4 vCPU |
| RAM | 4 GB | 8 GB |
| Storage | 50 GB SSD | 100 GB SSD |
| Network | Static IP | Static IP |
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |

### Systemd Service Files

**FastAPI backend** (`/etc/systemd/system/algodollar-api.service`):

```ini
[Unit]
Description=AlgoDollar FastAPI Backend
After=network.target postgresql.service redis.service

[Service]
Type=exec
User=algodollar
WorkingDirectory=/opt/algodollar/backend
EnvironmentFile=/opt/algodollar/.env
ExecStart=/opt/algodollar/venv/bin/gunicorn app.main:app \
    --workers 2 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --access-logfile /var/log/algodollar/access.log \
    --error-logfile /var/log/algodollar/error.log
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

**Celery worker** (`/etc/systemd/system/algodollar-worker.service`):

```ini
[Unit]
Description=AlgoDollar Celery Worker
After=network.target redis.service

[Service]
Type=exec
User=algodollar
WorkingDirectory=/opt/algodollar/backend
EnvironmentFile=/opt/algodollar/.env
ExecStart=/opt/algodollar/venv/bin/celery \
    -A app.celery_app worker \
    --loglevel=info \
    --concurrency=2
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Celery Beat scheduler** (`/etc/systemd/system/algodollar-beat.service`):

```ini
[Unit]
Description=AlgoDollar Celery Beat Scheduler
After=network.target redis.service

[Service]
Type=exec
User=algodollar
WorkingDirectory=/opt/algodollar/backend
EnvironmentFile=/opt/algodollar/.env
ExecStart=/opt/algodollar/venv/bin/celery \
    -A app.celery_app beat \
    --loglevel=info \
    --scheduler django_celery_beat.schedulers.DatabaseScheduler
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

---

## 3. Static IP Requirement

Zerodha Kite Connect requires a static IP for production API usage. Without a
static IP, API requests may be rejected after IP changes.

### AWS Setup

```bash
# 1. Launch EC2 instance (t3.medium or larger recommended)
aws ec2 run-instances \
  --image-id ami-0c7217cdde317cfec \  # Ubuntu 22.04 LTS
  --instance-type t3.medium \
  --key-name your-key-pair

# 2. Allocate Elastic IP
aws ec2 allocate-address --domain vpc

# 3. Associate EIP with instance
aws ec2 associate-address \
  --instance-id i-xxxxxxxxx \
  --allocation-id eipalloc-xxxxxxxxx

# 4. Note the Elastic IP — add this to Kite Connect app settings
```

### Hetzner Cloud Setup (cost-effective alternative)

```bash
# 1. Create a server (CX21 or CX31 recommended)
hcloud server create \
  --name algodollar-prod \
  --type cx21 \
  --image ubuntu-22.04 \
  --location nbg1

# 2. Get the server IP (it is static by default on Hetzner)
hcloud server describe algodollar-prod | grep "Public Net"

# 3. Add this IP to Kite Connect app settings at developers.kite.trade
```

---

## 4. Environment Security

### Operator account bootstrap and login

The application does not expose public registration. Create the operator account
from a trusted deployment shell after applying database migrations:

```bash
# From the repository root:
alembic -c backend/alembic.ini upgrade head

# Load the deployment environment, but temporarily use development mode so
# bootstrap can run before OPERATOR_USER_ID has been assigned.
set -a
source .env
set +a
cd backend
APP_ENV=development TRADING_MODE=paper python -m scripts.create_operator
```

The script prints the new database user ID. Set that value as
`OPERATOR_USER_ID` in the backend environment, then restart the backend.
This ID is required for global audit access, detailed operational health and
kill-switch release. Any authenticated user can activate the kill switch;
only the configured operator can release it.

Sign in through the frontend at `/login`. The server sets an HttpOnly,
SameSite=Strict session cookie; the browser does not store the session token in
localStorage. Use HTTPS in deployed environments so the cookie's Secure flag
is enabled (`APP_ENV=paper|staging|live`). Keep CORS origins explicit.

### Required Security Practices

1. **Never commit secrets**:
   - `.env` is in `.gitignore` — verify before every commit
   - Use `git status` and `git diff --cached` before `git commit`

2. **Minimum SECRET_KEY length**:
   ```bash
   # Generate a strong secret key
   openssl rand -hex 32
   ```

3. **Database access**:
   - PostgreSQL must NOT be publicly accessible
   - Use VPC security groups or firewall rules to restrict to application server IP only
   - Enable SSL: `DATABASE_URL=postgresql+asyncpg://user:pass@host/db?ssl=require`

4. **Redis access**:
   - Redis must NOT be publicly accessible
   - Enable Redis AUTH: `REDIS_URL=redis://:your_redis_password@host:6379/0`

5. **API keys rotation**:
   - Rotate `KITE_API_SECRET` immediately if ever exposed
   - Rotate `SECRET_KEY` requires re-login for all active users
   - Document when each key was last rotated

6. **File permissions**:
   ```bash
   chmod 600 /opt/algodollar/.env
   chown algodollar:algodollar /opt/algodollar/.env
   ```

---

## 5. Database Backup

### Automated PostgreSQL Backup

```bash
# /opt/algodollar/scripts/backup_db.sh
#!/bin/bash
set -euo pipefail

BACKUP_DIR="/opt/algodollar/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="algodollar"
BACKUP_FILE="${BACKUP_DIR}/algodollar_${TIMESTAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"

# Dump and compress
PGPASSWORD="$DB_PASSWORD" pg_dump \
  -h localhost \
  -U algodollar \
  -d "$DB_NAME" \
  --no-owner \
  --no-acl \
  | gzip > "$BACKUP_FILE"

# Keep only last 30 days of backups
find "$BACKUP_DIR" -name "algodollar_*.sql.gz" -mtime +30 -delete

echo "Backup completed: $BACKUP_FILE"
```

Schedule via cron (daily at 02:00 IST):

```bash
# crontab -e
30 20 * * * /opt/algodollar/scripts/backup_db.sh >> /var/log/algodollar/backup.log 2>&1
# Note: 20:30 UTC = 02:00 IST
```

### Restore from Backup

```bash
# Stop all services first
systemctl stop algodollar-api algodollar-worker algodollar-beat

# Restore
gunzip -c /opt/algodollar/backups/algodollar_20240115_020000.sql.gz \
  | PGPASSWORD="$DB_PASSWORD" psql -h localhost -U algodollar algodollar

# Restart services
systemctl start algodollar-api algodollar-worker algodollar-beat
```

---

## 6. Monitoring Setup

### Health Checks

```bash
# API health check
curl -s http://localhost:8000/api/v1/health
# Expected: {"status": "healthy", "db": "ok", "redis": "ok"}

# Set up monitoring ping (e.g., Uptime Robot or Better Uptime)
# Ping: https://yourdomain.com/health every 1 minute
```

### Log Management

```bash
# Application logs (structured JSON via structlog)
tail -f /var/log/algodollar/error.log | jq '.'

# Key log events to monitor:
#   event: "order_placed"       — normal operation
#   event: "order_rejected"     — safety check triggered
#   event: "kill_switch_active" — trading halted
#   event: "max_drawdown_hit"   — risk limit triggered
#   event: "token_expired"      — needs manual login
#   level: "error"              — needs immediate attention
```

### Prometheus Metrics (Optional)

```python
# Add to FastAPI startup
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app, endpoint="/metrics")
```

Key metrics to track:
- `orders_placed_total` — order volume
- `orders_rejected_total{reason}` — safety rejections by type
- `portfolio_value` — portfolio gauge
- `strategy_pnl{strategy}` — per-strategy P&L
- `drawdown_pct` — current drawdown gauge

---

## 7. CI/CD Pipeline

### GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: |
          cd backend
          pip install -e ".[test]"

      - name: Run linter
        run: |
          cd backend
          ruff check .
          mypy app/ --ignore-missing-imports

      - name: Run tests
        run: |
          cd backend
          pytest tests/ -v --cov=app --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v4

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4

      - name: Build Docker image
        run: docker build -t algodollar-backend ./backend

      - name: Verify image starts
        run: |
          docker run --rm -e DATABASE_URL=sqlite:///test.db \
            algodollar-backend python -c "from app.main import app; print('OK')"
```

### Deployment to Production

Deployments are intentionally manual:

```bash
# 1. Pull latest code
cd /opt/algodollar
git pull origin main

# 2. Install any new dependencies
source venv/bin/activate
pip install -e backend/

# 3. Review and apply migrations manually
alembic -c backend/alembic.ini upgrade head

# 4. Restart services
systemctl restart algodollar-api algodollar-worker algodollar-beat

# 5. Verify health
curl http://localhost:8000/health

# 6. Review logs for errors
journalctl -u algodollar-api -n 50 --no-pager
```

---

## 8. Live Trading Gates

> **LIVE TRADING IS BLOCKED.** The repository does not have a verified
> end-to-end live broker session, production market-data pipeline, validated
> strategy or independent operational/compliance approval. Do not configure
> `TRADING_MODE=live`, do not add a made-up `LIVE_TRADING_ENABLED` flag, and
> do not bypass eligibility checks.

The current release target is real-data paper trading. The Kite adapter's
presence is not evidence of a working broker session. The interactive Kite
login callback and live ticker lifecycle are not yet integrated.

### Operator controls

- Set a unique `SECRET_KEY` and `OPERATOR_USER_ID` for deployed paper mode.
- Create the operator account through the trusted-shell bootstrap procedure in
  Section 4.
- The operator can inspect audit and detailed health endpoints.
- Authenticated users can activate the kill switch; only the configured
  operator can release it.
- The kill switch blocks new automated submissions. It does not cancel pending
  broker orders or close existing positions.

### Required evidence before any future live review

- Verified broker-approved session and static egress IP.
- Real-data paper campaign with feed-gap and reconnect evidence.
- Independent strategy validation including costs, slippage, liquidity and
  adverse regimes.
- End-to-end order lifecycle, reconciliation, kill-switch and restart tests.
- Monitoring, incident response, backup/restore and rollback drills.
- Current broker, exchange and regulatory/compliance review.
- Explicit independent human approval.

None of these requirements is waived by a passing build or successful deploy.

### Emergency procedures

To halt new automated order submissions, sign in to the operator dashboard and
activate the kill switch. Confirm the API reports it as active and verify the
system health endpoint reports the store as readable. If the store is
unavailable, treat the execution state as unknown and stop the service safely.

The kill switch does not square off positions. Review open orders and positions
directly in the broker console and take any necessary manual action there.
Releasing the switch requires the configured operator account and typed
confirmation; do so only after the incident is understood and the system has
been independently checked.
