from datetime import UTC, datetime
from decimal import Decimal

from trading_bot.broker import PaperBroker
from trading_bot.models import Order, Side
from trading_bot.risk import RiskEngine, RiskLimits
from trading_bot.service import PaperTradingService


def test_service_applies_risk_and_tracks_marked_account():
    broker = PaperBroker(initial_cash=Decimal("1000"))
    service = PaperTradingService(
        broker=broker,
        risk_engine=RiskEngine(
            RiskLimits(
                max_position_pct=Decimal("20"),
                max_daily_loss_pct=Decimal("10"),
                max_trades_per_day=10,
                cooldown_seconds=0,
            )
        ),
    )

    service.place_order(
        Order(
            order_id="buy-1",
            symbol="DEMO-USD",
            side=Side.BUY,
            quantity=Decimal("1"),
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
        reference_price=Decimal("100"),
    )

    snapshot = service.account()
    assert snapshot.cash == Decimal("900")
    assert snapshot.equity == Decimal("1000")
