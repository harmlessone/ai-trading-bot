from datetime import UTC, datetime
from decimal import Decimal

import pytest

from trading_bot.models import Candle, Order, Side


def test_candle_requires_timezone_and_consistent_ohlc():
    with pytest.raises(ValueError, match="timezone"):
        Candle(
            timestamp=datetime(2026, 1, 1),
            symbol="DEMO-USD",
            open=Decimal("10"),
            high=Decimal("11"),
            low=Decimal("9"),
            close=Decimal("10"),
            volume=Decimal("1"),
        )

    with pytest.raises(ValueError, match="inconsistent"):
        Candle(
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
            symbol="DEMO-USD",
            open=Decimal("10"),
            high=Decimal("9"),
            low=Decimal("8"),
            close=Decimal("10"),
            volume=Decimal("1"),
        )


def test_order_rejects_nonpositive_quantity():
    with pytest.raises(ValueError, match="positive"):
        Order(
            order_id="order-1",
            symbol="DEMO-USD",
            side=Side.BUY,
            quantity=Decimal("0"),
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        )
