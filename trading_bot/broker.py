from collections.abc import Mapping
from datetime import date
from decimal import Decimal

from trading_bot.audit import AuditStore, NullAuditStore
from trading_bot.models import (
    AccountSnapshot,
    Fill,
    Order,
    Position,
    Side,
    TradeContext,
)


class BrokerRejectedError(Exception):
    pass


class PaperBroker:
    """Long-only in-memory broker that cannot submit a real market order."""

    def __init__(
        self,
        *,
        initial_cash: Decimal,
        fee_bps: Decimal = Decimal("0"),
        slippage_bps: Decimal = Decimal("0"),
        audit_store: AuditStore | None = None,
    ):
        if initial_cash <= 0:
            raise ValueError("initial_cash must be positive")
        if fee_bps < 0 or slippage_bps < 0:
            raise ValueError("fees and slippage cannot be negative")
        self._initial_cash = initial_cash
        self._cash = initial_cash
        self._fee_bps = fee_bps
        self._slippage_bps = slippage_bps
        self._positions: dict[str, Position] = {}
        self._fills: dict[str, Fill] = {}
        self._realized_by_order: dict[str, Decimal] = {}
        self._audit = audit_store or NullAuditStore()

    def initialize(self) -> None:
        self._audit.initialize()
        for fill, realized in self._audit.load_fill_events():
            if fill.order_id in self._fills:
                continue
            current = self.position(fill.symbol)
            notional = fill.price * fill.quantity
            if fill.side is Side.BUY:
                new_quantity = current.quantity + fill.quantity
                new_average = (
                    current.quantity * current.average_price + notional
                ) / new_quantity
                self._cash -= notional + fill.fee
            else:
                new_quantity = current.quantity - fill.quantity
                if new_quantity < 0:
                    raise RuntimeError("audit trail contains a short position")
                new_average = current.average_price if new_quantity else Decimal("0")
                self._cash += notional - fill.fee
            self._positions[fill.symbol] = Position(
                symbol=fill.symbol,
                quantity=new_quantity,
                average_price=new_average,
            )
            self._fills[fill.order_id] = fill
            self._realized_by_order[fill.order_id] = realized

    @property
    def initial_cash(self) -> Decimal:
        return self._initial_cash

    @property
    def fills(self) -> tuple[Fill, ...]:
        return tuple(self._fills.values())

    @property
    def positions(self) -> tuple[Position, ...]:
        return tuple(self._positions.values())

    def position(self, symbol: str) -> Position:
        return self._positions.get(
            symbol,
            Position(
                symbol=symbol,
                quantity=Decimal("0"),
                average_price=Decimal("0"),
            ),
        )

    def snapshot(self, mark_prices: Mapping[str, Decimal]) -> AccountSnapshot:
        market_value = Decimal("0")
        for symbol, position in self._positions.items():
            if position.quantity == 0:
                continue
            price = mark_prices.get(symbol)
            if price is None or price <= 0:
                raise ValueError(f"missing valid mark price for {symbol}")
            market_value += position.quantity * price

        return AccountSnapshot(
            cash=self._cash,
            equity=self._cash + market_value,
            realized_pnl=sum(self._realized_by_order.values(), start=Decimal("0")),
            positions=tuple(
                position
                for position in sorted(
                    self._positions.values(), key=lambda value: value.symbol
                )
                if position.quantity > 0
            ),
        )

    def trade_context(
        self,
        *,
        symbol: str,
        mark_price: Decimal,
        trading_date: date,
    ) -> TradeContext:
        snapshot = self.snapshot({symbol: mark_price})
        daily_orders = [
            order_id
            for order_id, fill in self._fills.items()
            if fill.executed_at.date() == trading_date
        ]
        realized_today = sum(
            (self._realized_by_order[order_id] for order_id in daily_orders),
            start=Decimal("0"),
        )
        last_trade_at = max(
            (self._fills[order_id].executed_at for order_id in daily_orders),
            default=None,
        )
        return TradeContext(
            equity=snapshot.equity,
            realized_pnl_today=realized_today,
            trades_today=len(daily_orders),
            last_trade_at=last_trade_at,
            current_position_quantity=self.position(symbol).quantity,
        )

    def execute(self, order: Order, *, reference_price: Decimal) -> Fill:
        existing = self._fills.get(order.order_id)
        if existing is not None:
            return existing
        if reference_price <= 0:
            raise BrokerRejectedError("reference price must be positive")

        direction = Decimal("1") if order.side is Side.BUY else Decimal("-1")
        execution_price = reference_price * (
            Decimal("1") + direction * self._slippage_bps / Decimal("10000")
        )
        notional = execution_price * order.quantity
        fee = notional * self._fee_bps / Decimal("10000")
        current = self.position(order.symbol)

        if order.side is Side.BUY:
            total_cost = notional + fee
            if total_cost > self._cash:
                raise BrokerRejectedError("insufficient paper cash")
            new_quantity = current.quantity + order.quantity
            new_average = (
                current.quantity * current.average_price + notional
            ) / new_quantity
            new_cash = self._cash - total_cost
            realized = Decimal("0")
        else:
            if order.quantity > current.quantity:
                raise BrokerRejectedError("paper broker does not allow short selling")
            new_quantity = current.quantity - order.quantity
            new_average = current.average_price if new_quantity > 0 else Decimal("0")
            new_cash = self._cash + notional - fee
            realized = (execution_price - current.average_price) * order.quantity - fee

        fill = Fill(
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=execution_price,
            fee=fee,
            executed_at=order.created_at,
        )
        self._audit.append_fill(fill, realized_pnl=realized)
        self._cash = new_cash
        self._positions[order.symbol] = Position(
            symbol=order.symbol,
            quantity=new_quantity,
            average_price=new_average,
        )
        self._fills[order.order_id] = fill
        self._realized_by_order[order.order_id] = realized
        return fill
