from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from trading_bot.models import Order, Side, TradeContext
from trading_bot.risk import RiskEngine, RiskLimits, RiskRejectedError

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def order(side=Side.BUY, quantity="1", created_at=NOW):
    return Order(
        order_id="order-1",
        symbol="DEMO-USD",
        side=side,
        quantity=Decimal(quantity),
        created_at=created_at,
    )


def context(**overrides):
    values = {
        "equity": Decimal("1000"),
        "realized_pnl_today": Decimal("0"),
        "trades_today": 0,
        "last_trade_at": None,
        "current_position_quantity": Decimal("0"),
    }
    values.update(overrides)
    return TradeContext(**values)


def engine():
    return RiskEngine(
        RiskLimits(
            max_position_pct=Decimal("10"),
            max_daily_loss_pct=Decimal("2"),
            max_trades_per_day=2,
            cooldown_seconds=60,
        )
    )


def test_valid_order_is_accepted():
    engine().validate(order(), market_price=Decimal("100"), context=context())


def test_position_limit_is_enforced():
    with pytest.raises(RiskRejectedError, match="position"):
        engine().validate(
            order(quantity="2"),
            market_price=Decimal("100"),
            context=context(),
        )


def test_daily_loss_and_trade_count_are_enforced():
    with pytest.raises(RiskRejectedError, match="trade count"):
        engine().validate(
            order(), market_price=Decimal("100"), context=context(trades_today=2)
        )
    with pytest.raises(RiskRejectedError, match="daily loss"):
        engine().validate(
            order(),
            market_price=Decimal("100"),
            context=context(realized_pnl_today=Decimal("-20")),
        )


def test_cooldown_is_enforced():
    with pytest.raises(RiskRejectedError, match="cooldown"):
        engine().validate(
            order(created_at=NOW + timedelta(seconds=30)),
            market_price=Decimal("100"),
            context=context(last_trade_at=NOW),
        )


def test_short_selling_is_rejected():
    with pytest.raises(RiskRejectedError, match="short"):
        engine().validate(
            order(side=Side.SELL, quantity="2"),
            market_price=Decimal("100"),
            context=context(current_position_quantity=Decimal("1")),
        )
