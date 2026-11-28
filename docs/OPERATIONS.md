# Operations Guide

## Start and verify

1. Copy `.env.example` to `.env` and generate unique production keys.
2. Create a persistent volume for `/app/data`.
3. Start one application worker.
4. Confirm `/health/live` and `/health/ready` report `paper` mode.
5. Submit one small synthetic paper order and verify the account response.
6. Restart the service and verify the position is restored from SQLite.

## Monitoring

Monitor HTTP error rates, rate-limit responses, disk space, SQLite errors, restart frequency and risk rejections. Treat an unexpected rise in orders or rejections as an operational incident even though no real money is involved.

## Backup and recovery

Back up the `data` volume while accounting for SQLite WAL files. Test restoration into an isolated paper deployment. A restored broker must reproduce cash, positions, fills and realized P&L from the audit trail.

## Incident response

1. Stop inbound access.
2. Preserve the database and application version.
3. Rotate the API and HMAC keys if unauthorized access is suspected.
4. Reproduce the issue with synthetic data.
5. Fix and run the complete CI suite.
6. Restore access only after state reconciliation.

## Live-broker boundary

A live adapter is not an ordinary configuration change. It requires a separate reviewed project covering provider authentication, reconciliation, kill switches, order status, partial fills, venue limits, monitoring and legal/compliance requirements.
