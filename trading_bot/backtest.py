from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from trading_bot.broker import BrokerRejectedError, PaperBroker
from trading_bot.models import Candle, Order, Side, Signal
from trading_bot.risk import RiskEngine, RiskRejectedError
from trading_bot.strategy import Strategy


@dataclass(frozen=True)
class BacktestResult:
    symbol: str
    initial_equity: Decimal
    final_equity: Decimal
    return_pct: Decimal
    max_drawdown_pct: Decimal
    fills: int
    rejected_orders: int


def _validate_candles(candles: Sequence[Candle]) -> None:
    if len(candles) < 2:
        raise ValueError("at least two candles are required")
    symbols = {candle.symbol for candle in candles}
    if len(symbols) != 1:
        raise ValueError("a backtest may contain only one symbol")
    timestamps = [candle.timestamp for candle in candles]
    if timestamps != sorted(timestamps) or len(timestamps) != len(set(timestamps)):
        raise ValueError("candles must have unique ascending timestamps")


def run_backtest(
    *,
    candles: Sequence[Candle],
    strategy: Strategy,
    risk_engine: RiskEngine,
    broker: PaperBroker,
    position_size_pct: Decimal = Decimal("5"),
) -> BacktestResult:
    _validate_candles(candles)
    if not Decimal("0") < position_size_pct <= Decimal("100"):
        raise ValueError("position_size_pct must be between 0 and 100")
    symbol = candles[0].symbol
    initial_equity = broker.snapshot({symbol: candles[0].close}).equity
    equity_curve = [initial_equity]
    rejected = 0

    for index in range(len(candles) - 1):
        signal = strategy.signal(candles[: index + 1])
        execution_candle = candles[index + 1]
        position = broker.position(symbol)

        if signal is Signal.BUY and position.quantity == 0:
            context = broker.trade_context(
                symbol=symbol,
                mark_price=execution_candle.open,
                trading_date=execution_candle.timestamp.date(),
            )
            max_notional = context.equity * position_size_pct / 100
            quantity = max_notional / execution_candle.open
            order = Order(
                order_id=f"backtest-{index + 1}-buy",
                symbol=symbol,
                side=Side.BUY,
                quantity=quantity,
                created_at=execution_candle.timestamp,
            )
        elif signal is Signal.SELL and position.quantity > 0:
            order = Order(
                order_id=f"backtest-{index + 1}-sell",
                symbol=symbol,
                side=Side.SELL,
                quantity=position.quantity,
                created_at=execution_candle.timestamp,
            )
            context = broker.trade_context(
                symbol=symbol,
                mark_price=execution_candle.open,
                trading_date=execution_candle.timestamp.date(),
            )
        else:
            equity_curve.append(
                broker.snapshot({symbol: execution_candle.close}).equity
            )
            continue

        try:
            risk_engine.validate(
                order,
                market_price=execution_candle.open,
                context=context,
            )
            broker.execute(order, reference_price=execution_candle.open)
        except (RiskRejectedError, BrokerRejectedError):
            rejected += 1
        equity_curve.append(broker.snapshot({symbol: execution_candle.close}).equity)

    final_equity = equity_curve[-1]
    peak = equity_curve[0]
    max_drawdown = Decimal("0")
    for equity in equity_curve:
        peak = max(peak, equity)
        drawdown = (peak - equity) / peak * 100 if peak else Decimal("0")
        max_drawdown = max(max_drawdown, drawdown)

    return BacktestResult(
        symbol=symbol,
        initial_equity=initial_equity,
        final_equity=final_equity,
        return_pct=(final_equity - initial_equity) / initial_equity * 100,
        max_drawdown_pct=max_drawdown,
        fills=len(broker.fills),
        rejected_orders=rejected,
    )
