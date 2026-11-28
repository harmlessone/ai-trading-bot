# AI Paper Trading Bot

A risk-controlled paper-trading and backtesting platform built as a portfolio-quality engineering project. It demonstrates deterministic strategy evaluation, order-risk controls, simulated execution, durable audit recovery, a protected API, Docker deployment and continuous verification.

This repository does not connect to a brokerage, place real-money orders or claim profitability.

## What is included

- Long-only `PaperBroker` with cash, positions and realized/unrealized P&L
- Idempotent order IDs so duplicate requests cannot execute twice
- Configurable fees and adverse slippage
- Durable SQLite fill audit trail with restart recovery
- Moving-average crossover reference strategy
- No-lookahead backtester: signals execute at the next candle's open
- Position-size, daily-loss, trade-count and cooldown risk limits
- FastAPI endpoints for paper orders, account state and health
- Optional API-key authentication and HMAC-protected rate-limit identities
- Strict response security headers and production configuration validation
- Synthetic CSV fixture and command-line backtest runner
- Non-root, read-only Docker/Compose runtime with a persistent data volume
- CI for linting, 85% minimum coverage, compilation, dependency audit, CLI smoke test and image build

## Architecture

```mermaid
flowchart TD
    D["Synthetic or supplied candle data"] --> S["Strategy"]
    S --> R["Risk engine"]
    R --> B["Paper broker"]
    B --> A[("SQLite audit trail")]
    API["Protected FastAPI transport"] --> R
    B --> API
```

The domain objects are independent of FastAPI, so additional strategies, data sources and simulation adapters can be added without moving risk logic into the transport layer.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs` outside production.

## Run the synthetic backtest

```bash
python -m trading_bot sample_data/synthetic_prices.csv \
  --fast-window 2 \
  --slow-window 3
```

The output is a deterministic calculation over synthetic prices. It is test evidence, not a forecast, recommendation or performance claim.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

The reference deployment intentionally uses one worker because the paper broker owns in-process state and restores it from its SQLite audit trail after restart.

## API

- `GET /health/live` – process liveness and explicit `paper` mode
- `GET /health/ready` – paper-engine readiness
- `GET /paper/account` – cash, marked equity, realized P&L and positions
- `POST /paper/orders` – validated simulated market order

When `API_KEY` is configured, protected endpoints accept `X-API-Key` or `Authorization: Bearer`.

## Risk settings

| Variable | Default | Boundary |
|---|---:|---:|
| `INITIAL_CASH` | 100000 | 100–1,000,000,000 |
| `MAX_POSITION_PCT` | 10 | 0.1–100 |
| `MAX_DAILY_LOSS_PCT` | 2 | 0.1–100 |
| `MAX_TRADES_PER_DAY` | 20 | 1–10,000 |
| `COOLDOWN_SECONDS` | 30 | 0–86,400 |
| `FEE_BPS` | 5 | 0–1,000 |
| `SLIPPAGE_BPS` | 2 | 0–1,000 |

`APP_ENV=production` requires both a 32-character API key and a 32-character rate-limit HMAC key.

## Verification

```bash
ruff check .
python -m pytest -q --cov=trading_bot --cov-report=term-missing --cov-fail-under=85
python -m compileall -q trading_bot main.py tests
pip-audit -r requirements.txt -s osv
```

Current offline suite: 47 tests and 92.39% measured coverage. Tests make no market-data, brokerage or financial-account calls.

## Honest project boundary

- No live broker adapter is included.
- No exchange or brokerage credentials are accepted.
- The supplied dataset is synthetic and labelled as such.
- A moving-average crossover is a reference implementation, not investment advice.
- Backtest results are not evidence of future results.
- Public or real-money operation would require regulated-provider review, market-data licensing, reconciliation, monitoring and jurisdiction-specific legal/compliance assessment.

See [strategy design](docs/STRATEGY.md), [validation](docs/VALIDATION.md), [threat model](docs/THREAT_MODEL.md), [operations](docs/OPERATIONS.md) and [security](SECURITY.md).

## Ownership

Original project maintained by David Adewuyi / Optimus Solution. Third-party packages and market data retain their respective rights and licences.
