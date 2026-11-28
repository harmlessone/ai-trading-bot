from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


class Signal(StrEnum):
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    def __post_init__(self) -> None:
        if self.timestamp.tzinfo is None:
            raise ValueError("candle timestamp must be timezone-aware")
        if not self.symbol or not self.symbol.replace("-", "").isalnum():
            raise ValueError("symbol must be alphanumeric with optional hyphens")
        if min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("candle prices must be positive")
        if self.low > min(self.open, self.close) or self.high < max(
            self.open, self.close
        ):
            raise ValueError("candle OHLC values are inconsistent")
        if self.volume < 0:
            raise ValueError("candle volume cannot be negative")


@dataclass(frozen=True)
class Order:
    order_id: str
    symbol: str
    side: Side
    quantity: Decimal
    created_at: datetime

    def __post_init__(self) -> None:
        if not self.order_id or len(self.order_id) > 128:
            raise ValueError("order_id must contain 1 to 128 characters")
        if self.quantity <= 0:
            raise ValueError("order quantity must be positive")
        if self.created_at.tzinfo is None:
            raise ValueError("order timestamp must be timezone-aware")


@dataclass(frozen=True)
class Fill:
    order_id: str
    symbol: str
    side: Side
    quantity: Decimal
    price: Decimal
    fee: Decimal
    executed_at: datetime


@dataclass(frozen=True)
class Position:
    symbol: str
    quantity: Decimal
    average_price: Decimal


@dataclass(frozen=True)
class AccountSnapshot:
    cash: Decimal
    equity: Decimal
    realized_pnl: Decimal
    positions: tuple[Position, ...]


@dataclass(frozen=True)
class TradeContext:
    equity: Decimal
    realized_pnl_today: Decimal
    trades_today: int
    last_trade_at: datetime | None
    current_position_quantity: Decimal


def utc_now() -> datetime:
    return datetime.now(UTC)
