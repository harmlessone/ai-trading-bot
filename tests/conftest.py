from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from trading_bot.models import Candle


@pytest.fixture
def candle_factory():
    def build(
        close: str,
        *,
        index: int = 0,
        open_price: str | None = None,
        symbol: str = "DEMO-USD",
    ) -> Candle:
        opening = Decimal(open_price or close)
        closing = Decimal(close)
        return Candle(
            timestamp=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=index),
            symbol=symbol,
            open=opening,
            high=max(opening, closing) + Decimal("0.5"),
            low=min(opening, closing) - Decimal("0.5"),
            close=closing,
            volume=Decimal("1000"),
        )

    return build
