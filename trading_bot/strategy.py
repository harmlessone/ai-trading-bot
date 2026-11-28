from collections.abc import Sequence
from decimal import Decimal
from typing import Protocol

from trading_bot.models import Candle, Signal


class Strategy(Protocol):
    @property
    def warmup_period(self) -> int: ...

    def signal(self, candles: Sequence[Candle]) -> Signal: ...


class MovingAverageCrossover:
    def __init__(self, *, fast_window: int = 5, slow_window: int = 20):
        if fast_window < 1:
            raise ValueError("fast_window must be positive")
        if slow_window <= fast_window:
            raise ValueError("slow_window must be greater than fast_window")
        self._fast_window = fast_window
        self._slow_window = slow_window

    @property
    def warmup_period(self) -> int:
        return self._slow_window + 1

    @staticmethod
    def _mean(values: Sequence[Decimal]) -> Decimal:
        return sum(values, start=Decimal("0")) / Decimal(len(values))

    def signal(self, candles: Sequence[Candle]) -> Signal:
        if len(candles) < self.warmup_period:
            return Signal.HOLD

        closes = [candle.close for candle in candles]
        previous_fast = self._mean(closes[-self._fast_window - 1 : -1])
        previous_slow = self._mean(closes[-self._slow_window - 1 : -1])
        current_fast = self._mean(closes[-self._fast_window :])
        current_slow = self._mean(closes[-self._slow_window :])

        if previous_fast <= previous_slow and current_fast > current_slow:
            return Signal.BUY
        if previous_fast >= previous_slow and current_fast < current_slow:
            return Signal.SELL
        return Signal.HOLD
