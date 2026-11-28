from decimal import Decimal

from trading_bot.broker import PaperBroker
from trading_bot.models import AccountSnapshot, Fill, Order
from trading_bot.risk import RiskEngine


class PaperTradingService:
    def __init__(self, *, broker: PaperBroker, risk_engine: RiskEngine):
        self._broker = broker
        self._risk = risk_engine
        self._marks: dict[str, Decimal] = {}

    def place_order(self, order: Order, *, reference_price: Decimal) -> Fill:
        self._marks[order.symbol] = reference_price
        context = self._broker.trade_context(
            symbol=order.symbol,
            mark_price=reference_price,
            trading_date=order.created_at.date(),
        )
        self._risk.validate(order, market_price=reference_price, context=context)
        return self._broker.execute(order, reference_price=reference_price)

    def account(self) -> AccountSnapshot:
        marks = dict(self._marks)
        for position in self._broker.positions:
            if position.quantity > 0:
                marks.setdefault(position.symbol, position.average_price)
        return self._broker.snapshot(marks)
