from decimal import Decimal

import pytest

from trading_bot.backtest import run_backtest
from trading_bot.broker import PaperBroker
from trading_bot.models import Signal
from trading_bot.risk import RiskEngine, RiskLimits


class BuyOnSecondObservation:
    @property
    def warmup_period(self):
        return 1

    def signal(self, candles):
        return Signal.BUY if len(candles) == 2 else Signal.HOLD


def risk():
    return RiskEngine(
        RiskLimits(
            max_position_pct=Decimal("100"),
            max_daily_loss_pct=Decimal("100"),
            max_trades_per_day=100,
            cooldown_seconds=0,
        )
    )


def test_backtest_executes_signal_at_next_candle_open(candle_factory):
    candles = [
        candle_factory("10", index=0),
        candle_factory("11", index=1),
        candle_factory("12", index=2, open_price="20"),
        candle_factory("13", index=3),
    ]
    broker = PaperBroker(initial_cash=Decimal("1000"))

    result = run_backtest(
        candles=candles,
        strategy=BuyOnSecondObservation(),
        risk_engine=risk(),
        broker=broker,
        position_size_pct=Decimal("10"),
    )

    assert result.fills == 1
    assert broker.fills[0].price == Decimal("20")


@pytest.mark.parametrize(
    "builder",
    [
        lambda factory: [factory("10")],
        lambda factory: [
            factory("10", index=1),
            factory("11", index=0),
        ],
        lambda factory: [
            factory("10", index=0),
            factory("11", index=0),
        ],
        lambda factory: [
            factory("10", index=0, symbol="A-USD"),
            factory("11", index=1, symbol="B-USD"),
        ],
    ],
)
def test_backtest_rejects_invalid_market_data(candle_factory, builder):
    with pytest.raises(ValueError):
        run_backtest(
            candles=builder(candle_factory),
            strategy=BuyOnSecondObservation(),
            risk_engine=risk(),
            broker=PaperBroker(initial_cash=Decimal("1000")),
        )


def test_position_size_must_be_bounded(candle_factory):
    with pytest.raises(ValueError, match="position_size_pct"):
        run_backtest(
            candles=[candle_factory("10", index=0), candle_factory("11", index=1)],
            strategy=BuyOnSecondObservation(),
            risk_engine=risk(),
            broker=PaperBroker(initial_cash=Decimal("1000")),
            position_size_pct=Decimal("0"),
        )
