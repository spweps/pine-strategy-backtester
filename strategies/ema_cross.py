"""
strategies/ema_cross.py — A Pine Script strategy ported to Python.

This is the worked example that demonstrates the porting pattern.

-------------------------------------------------------------------------
ORIGINAL PINE SCRIPT (v5):

    //@version=5
    strategy("EMA Cross", overlay=true)
    fast = ta.ema(close, 12)
    slow = ta.ema(close, 26)
    longCondition  = ta.crossover(fast, slow)
    closeCondition = ta.crossunder(fast, slow)
    if longCondition
        strategy.entry("long", strategy.long)
    if closeCondition
        strategy.close("long")
-------------------------------------------------------------------------

PORTING NOTES:
- Pine's `ta.ema` is stateful and incremental. We replicate it with the
  standard EMA recurrence rather than recomputing over a window each bar.
- Pine's `ta.crossover(a, b)` is true when a was <= b last bar and a > b
  this bar. We track the previous relationship explicitly.
- Pine evaluates on bar close; the engine then defers execution to the
  next bar's open. So this file only produces SIGNALS, never fills.
"""

from backtester.strategy import Strategy, Signal


def _ema_next(prev_ema: float | None, price: float, period: int) -> float:
    """One incremental EMA step. Seeds with the first price."""
    if prev_ema is None:
        return price
    k = 2 / (period + 1)
    return price * k + prev_ema * (1 - k)


class EmaCrossStrategy(Strategy):
    name = "EMA Cross (12/26)"

    def __init__(self, fast_period: int = 12, slow_period: int = 26):
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.reset()

    def reset(self):
        self._fast = None
        self._slow = None
        self._prev_fast_above = None   # was fast > slow on the previous bar?

    def on_bar(self, bar: dict, history: list[dict]) -> Signal:
        close = bar["close"]
        self._fast = _ema_next(self._fast, close, self.fast_period)
        self._slow = _ema_next(self._slow, close, self.slow_period)

        fast_above = self._fast > self._slow

        # First bar: no previous relationship to compare against.
        if self._prev_fast_above is None:
            self._prev_fast_above = fast_above
            return Signal.HOLD

        signal = Signal.HOLD
        # crossover: was below/equal, now above  -> enter long
        if fast_above and not self._prev_fast_above:
            signal = Signal.LONG
        # crossunder: was above, now below/equal -> close
        elif not fast_above and self._prev_fast_above:
            signal = Signal.CLOSE

        self._prev_fast_above = fast_above
        return signal
