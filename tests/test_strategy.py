import pytest

from trading_bot.models import Signal
from trading_bot.strategy import MovingAverageCrossover


def candles(factory, closes):
    return [factory(str(close), index=index) for index, close in enumerate(closes)]


def test_strategy_waits_for_full_warmup(candle_factory):
    strategy = MovingAverageCrossover(fast_window=2, slow_window=3)
    assert strategy.signal(candles(candle_factory, [2, 3, 4])) is Signal.HOLD


def test_strategy_detects_upward_crossover(candle_factory):
    strategy = MovingAverageCrossover(fast_window=2, slow_window=3)
    assert strategy.signal(candles(candle_factory, [4, 3, 2, 5])) is Signal.BUY


def test_strategy_detects_downward_crossover(candle_factory):
    strategy = MovingAverageCrossover(fast_window=2, slow_window=3)
    assert strategy.signal(candles(candle_factory, [2, 3, 4, 1])) is Signal.SELL


@pytest.mark.parametrize(
    "fast,slow",
    [(0, 3), (3, 3), (4, 3)],
)
def test_invalid_windows_are_rejected(fast, slow):
    with pytest.raises(ValueError):
        MovingAverageCrossover(fast_window=fast, slow_window=slow)
