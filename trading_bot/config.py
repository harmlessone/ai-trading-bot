from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from os import environ


@dataclass(frozen=True)
class Settings:
    environment: str
    api_key: str | None
    database_path: str
    initial_cash: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    max_position_pct: Decimal
    max_daily_loss_pct: Decimal
    max_trades_per_day: int
    cooldown_seconds: int
    max_request_bytes: int
    rate_limit_requests: int
    rate_limit_window_seconds: int
    rate_limit_hash_key: str


def _optional(values: Mapping[str, str], name: str) -> str | None:
    value = values.get(name, "").strip()
    return value or None


def _integer(
    values: Mapping[str, str],
    name: str,
    *,
    default: int,
    minimum: int,
    maximum: int,
) -> int:
    raw = values.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def _decimal(
    values: Mapping[str, str],
    name: str,
    *,
    default: str,
    minimum: str,
    maximum: str,
) -> Decimal:
    raw = values.get(name, default)
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"{name} must be a decimal number") from exc
    if not Decimal(minimum) <= value <= Decimal(maximum):
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return value


def load_settings(values: Mapping[str, str] | None = None) -> Settings:
    source = environ if values is None else values
    environment = source.get("APP_ENV", "development").strip().lower()
    if environment not in {"development", "test", "production"}:
        raise ValueError("APP_ENV must be development, test, or production")

    api_key = _optional(source, "API_KEY")
    if api_key is not None and len(api_key) < 32:
        raise ValueError("API_KEY must contain at least 32 characters")
    hash_key = source.get("RATE_LIMIT_HASH_KEY", "local-development-only")
    if environment == "production" and len(hash_key) < 32:
        raise ValueError(
            "RATE_LIMIT_HASH_KEY must contain at least 32 characters in production"
        )
    if environment == "production" and api_key is None:
        raise ValueError("API_KEY is required in production")

    return Settings(
        environment=environment,
        api_key=api_key,
        database_path=source.get("DATABASE_PATH", "data/trading.db"),
        initial_cash=_decimal(
            source,
            "INITIAL_CASH",
            default="100000",
            minimum="100",
            maximum="1000000000",
        ),
        fee_bps=_decimal(
            source, "FEE_BPS", default="5", minimum="0", maximum="1000"
        ),
        slippage_bps=_decimal(
            source, "SLIPPAGE_BPS", default="2", minimum="0", maximum="1000"
        ),
        max_position_pct=_decimal(
            source,
            "MAX_POSITION_PCT",
            default="10",
            minimum="0.1",
            maximum="100",
        ),
        max_daily_loss_pct=_decimal(
            source,
            "MAX_DAILY_LOSS_PCT",
            default="2",
            minimum="0.1",
            maximum="100",
        ),
        max_trades_per_day=_integer(
            source,
            "MAX_TRADES_PER_DAY",
            default=20,
            minimum=1,
            maximum=10_000,
        ),
        cooldown_seconds=_integer(
            source,
            "COOLDOWN_SECONDS",
            default=30,
            minimum=0,
            maximum=86_400,
        ),
        max_request_bytes=_integer(
            source,
            "MAX_REQUEST_BYTES",
            default=16_384,
            minimum=1_024,
            maximum=1_048_576,
        ),
        rate_limit_requests=_integer(
            source,
            "RATE_LIMIT_REQUESTS",
            default=60,
            minimum=1,
            maximum=10_000,
        ),
        rate_limit_window_seconds=_integer(
            source,
            "RATE_LIMIT_WINDOW_SECONDS",
            default=60,
            minimum=1,
            maximum=3_600,
        ),
        rate_limit_hash_key=hash_key,
    )
