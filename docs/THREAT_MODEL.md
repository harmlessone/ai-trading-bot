# Threat Model

| Threat | Repository control | Deployment responsibility |
|---|---|---|
| Accidental live trading | No live broker adapter or credential fields | Keep deployment paper-only |
| Duplicate order request | Idempotent order ID and unique audit key | Use unique caller-generated IDs |
| Excessive position | Percentage position cap | Set limits appropriate to simulation |
| Runaway daily activity | Loss, trade-count and cooldown limits | Monitor and stop unhealthy services |
| Unauthorized API use | Production API key and rate limit | TLS, network restriction and key rotation |
| State loss | SQLite WAL audit and restart restoration | Persistent volume and tested backups |
| Backtest lookahead | Next-candle execution and regression test | Review new strategies for leakage |
| Data poisoning | Strict candle validation | Licence and quality-check external data |
| Dependency compromise | Minimal dependencies and audit CI | Patch and rebuild regularly |
| Misleading claims | Synthetic labels and explicit limitations | Do not market simulations as live returns |

## Remaining limits

The paper broker is a single-process reference adapter. It does not implement exchange reconciliation, partial fills, cancel/replace, trading calendars, corporate actions, spread, market impact or venue outages. These are required design areas before considering a real provider.
