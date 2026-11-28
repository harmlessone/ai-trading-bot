from datetime import UTC, datetime
from decimal import Decimal

import pytest

from trading_bot.broker import BrokerRejectedError, PaperBroker
from trading_bot.models import Order, Side

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_order(order_id, side, quantity):
    return Order(
        order_id=order_id,
        symbol="DEMO-USD",
        side=side,
        quantity=Decimal(quantity),
        created_at=NOW,
    )


def test_buy_updates_cash_position_and_fee():
    broker = PaperBroker(
        initial_cash=Decimal("1000"),
        fee_bps=Decimal("10"),
        slippage_bps=Decimal("10"),
    )

    fill = broker.execute(
        make_order("buy-1", Side.BUY, "2"), reference_price=Decimal("100")
    )
    snapshot = broker.snapshot({"DEMO-USD": Decimal("100")})

    assert fill.price == Decimal("100.1")
    assert fill.fee == Decimal("0.2002")
    assert broker.position("DEMO-USD").quantity == Decimal("2")
    assert snapshot.cash == Decimal("799.5998")


def test_sell_realizes_profit_and_closes_position():
    broker = PaperBroker(initial_cash=Decimal("1000"))
    broker.execute(make_order("buy-1", Side.BUY, "2"), reference_price=Decimal("100"))

    broker.execute(make_order("sell-1", Side.SELL, "2"), reference_price=Decimal("110"))
    snapshot = broker.snapshot({})

    assert broker.position("DEMO-USD").quantity == 0
    assert snapshot.cash == Decimal("1020")
    assert snapshot.realized_pnl == Decimal("20")


def test_duplicate_order_is_idempotent():
    broker = PaperBroker(initial_cash=Decimal("1000"))
    order = make_order("same-id", Side.BUY, "1")

    first = broker.execute(order, reference_price=Decimal("100"))
    second = broker.execute(order, reference_price=Decimal("200"))

    assert second == first
    assert broker.position("DEMO-USD").quantity == Decimal("1")
    assert len(broker.fills) == 1


def test_insufficient_cash_and_short_sale_are_rejected():
    broker = PaperBroker(initial_cash=Decimal("100"))

    with pytest.raises(BrokerRejectedError, match="cash"):
        broker.execute(
            make_order("buy-1", Side.BUY, "2"), reference_price=Decimal("100")
        )
    with pytest.raises(BrokerRejectedError, match="short"):
        broker.execute(
            make_order("sell-1", Side.SELL, "1"), reference_price=Decimal("100")
        )


def test_snapshot_requires_marks_for_open_positions():
    broker = PaperBroker(initial_cash=Decimal("1000"))
    broker.execute(make_order("buy-1", Side.BUY, "1"), reference_price=Decimal("100"))

    with pytest.raises(ValueError, match="mark price"):
        broker.snapshot({})
