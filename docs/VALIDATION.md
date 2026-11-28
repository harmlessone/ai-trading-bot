# Validation Evidence

## Automated checks

- 47 offline tests
- 92.39% measured branch-aware coverage
- Strict Ruff lint and security rules
- Python bytecode compilation
- OSV dependency audit
- CLI smoke test against synthetic data
- Docker image build in GitHub Actions

## Tested behavior

- Configuration bounds and production secret requirements
- Candle and order validation
- Crossover warmup, buy and sell signals
- Position, daily loss, trade count, cooldown and short-sale rejection
- Cash, fees, slippage, P&L and idempotent execution
- SQLite durability and broker restart recovery
- Invalid, unordered, duplicate-time and multi-symbol backtest rejection
- Next-candle execution to prevent lookahead
- API authentication, risk failures, rate limiting and security headers

## Explicitly not validated

- Future profitability
- Live venue connectivity or fills
- Real-time market-data quality
- High-frequency latency
- Regulatory suitability
- Multi-process paper-broker operation

No invented return figure, client result or live trading claim is used as evidence.
