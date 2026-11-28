# Security Policy

## Reporting

Report vulnerabilities privately to the repository owner. Do not place credentials, financial-account information, personal data or exploit details in a public issue. Rotate exposed secrets immediately; removing a secret from the latest file does not remove it from Git history.

## Implemented controls

- Paper-only broker with no live-order network path
- Environment-based secrets excluded from Git
- Production API-key requirement with constant-time comparison
- HMAC-protected rate-limit identities
- Bounded configuration and validated request models
- Position caps, daily loss stop, trade-count cap and cooldown
- Idempotent order IDs and unique durable audit entries
- SQLite WAL and restart recovery
- Browser/API security headers
- Non-root, read-only container
- CI linting, tests, coverage and dependency audit

## Deployment responsibilities

Terminate TLS, restrict the API network, store keys in a secret manager, back up the SQLite volume, monitor failures and capacity, and keep the service in paper mode. Do not add a live brokerage adapter without independent review, reconciliation, kill switches, provider-specific authentication and applicable legal/compliance approval.
