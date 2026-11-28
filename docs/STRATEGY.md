# Strategy and Backtest Design

## Reference strategy

The included strategy compares a fast simple moving average with a slower simple moving average. It emits a buy only when the fast average crosses above the slow average and a sell only when it crosses below. During warmup or without a new crossover it holds.

This common reference strategy was selected because its behavior is easy to inspect and test. Its presence is not a recommendation or profitability claim.

## Lookahead prevention

At candle index `i`, the strategy receives only candles through `i`. If a signal occurs, the backtester executes at candle `i+1` open. A regression test asserts that the fill uses the next open rather than the signal candle's close.

## Simulation assumptions

- Market orders only
- Long-only positions
- Configurable percentage fees and adverse slippage
- No partial fills, spread model, borrow cost, latency model or market impact
- One symbol per backtest
- Unique, timezone-aware, ascending candles

These assumptions make the engine deterministic and reviewable. They also limit how closely it represents a real venue.

## Data policy

The committed CSV is synthetic. Users must confirm the ownership, licence, timestamp semantics, corporate-action treatment and quality of any external market data before using it.
