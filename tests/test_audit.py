from datetime import UTC, datetime
from decimal import Decimal

from trading_bot.audit import SqliteAuditStore
from trading_bot.broker import PaperBroker
from trading_bot.models import Order, Side


def test_sqlite_audit_is_durable_and_restores_broker(tmp_path):
    database = tmp_path / "audit.db"
    audit = SqliteAuditStore(str(database))
    first = PaperBroker(initial_cash=Decimal("1000"), audit_store=audit)
    first.initialize()
    first.execute(
        Order(
            order_id="buy-1",
            symbol="DEMO-USD",
            side=Side.BUY,
            quantity=Decimal("2"),
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
        reference_price=Decimal("100"),
    )

    restored = PaperBroker(
        initial_cash=Decimal("1000"),
        audit_store=SqliteAuditStore(str(database)),
    )
    restored.initialize()

    assert audit.count_fills() == 1
    assert restored.position("DEMO-USD").quantity == Decimal("2")
    assert restored.snapshot({"DEMO-USD": Decimal("100")}).cash == Decimal("800")


def test_duplicate_audit_order_is_not_written_twice(tmp_path):
    audit = SqliteAuditStore(str(tmp_path / "audit.db"))
    broker = PaperBroker(initial_cash=Decimal("1000"), audit_store=audit)
    broker.initialize()
    order = Order(
        order_id="buy-1",
        symbol="DEMO-USD",
        side=Side.BUY,
        quantity=Decimal("1"),
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    broker.execute(order, reference_price=Decimal("100"))
    broker.execute(order, reference_price=Decimal("100"))

    assert audit.count_fills() == 1
