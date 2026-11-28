from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from trading_bot.models import Order, Side, TradeContext


class RiskRejectedError(Exception):
    pass


@dataclass(frozen=True)
class RiskLimits:
    max_position_pct: Decimal = Decimal("10")
    max_daily_loss_pct: Decimal = Decimal("2")
    max_trades_per_day: int = 20
    cooldown_seconds: int = 30


class RiskEngine:
    def __init__(self, limits: RiskLimits):
        if not Decimal("0") < limits.max_position_pct <= Decimal("100"):
            raise ValueError("max_position_pct must be between 0 and 100")
        if not Decimal("0") < limits.max_daily_loss_pct <= Decimal("100"):
            raise ValueError("max_daily_loss_pct must be between 0 and 100")
        if limits.max_trades_per_day < 1 or limits.cooldown_seconds < 0:
            raise ValueError("trade count and cooldown limits are invalid")
        self._limits = limits

    def validate(
        self,
        order: Order,
        *,
        market_price: Decimal,
        context: TradeContext,
    ) -> None:
        if market_price <= 0 or context.equity <= 0:
            raise RiskRejectedError("invalid market price or account equity")
        if context.trades_today >= self._limits.max_trades_per_day:
            raise RiskRejectedError("maximum daily trade count reached")

        daily_loss_limit = context.equity * self._limits.max_daily_loss_pct / 100
        if context.realized_pnl_today <= -daily_loss_limit:
            raise RiskRejectedError("maximum daily loss reached")

        if context.last_trade_at is not None:
            allowed_at = context.last_trade_at + timedelta(
                seconds=self._limits.cooldown_seconds
            )
            if order.created_at < allowed_at:
                raise RiskRejectedError("trade cooldown is active")

        if order.side is Side.BUY:
            proposed_notional = (
                context.current_position_quantity + order.quantity
            ) * market_price
            max_notional = context.equity * self._limits.max_position_pct / 100
            if proposed_notional > max_notional:
                raise RiskRejectedError("maximum position size exceeded")
        elif order.quantity > context.current_position_quantity:
            raise RiskRejectedError("paper broker does not allow short selling")
