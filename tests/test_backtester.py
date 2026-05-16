"""
tests/test_backtester.py — Engine, broker, and no-lookahead tests.

The most important test here is test_no_lookahead: it proves the strategy
can never see future bars. That property is what separates an honest
backtester from one that prints fantasy numbers.
"""

import pytest

from backtester import BacktestEngine, Broker, Signal, Strategy
from backtester.data import generate_synthetic
from backtester.metrics import compute_metrics, _max_drawdown
from strategies.ema_cross import EmaCrossStrategy


# --- A spy strategy that records exactly what it was shown each bar -------

class SpyStrategy(Strategy):
    name = "spy"

    def __init__(self):
        self.seen = []          # (current_close, history_len)
        self.reset()

    def reset(self):
        self.seen = []

    def on_bar(self, bar, history):
        self.seen.append((bar["close"], len(history)))
        return Signal.HOLD


def test_no_lookahead():
    """History length on bar i must equal i, and never include the current bar."""
    bars = generate_synthetic(n=100)
    spy = SpyStrategy()
    BacktestEngine(spy, Broker()).run(bars)

    assert len(spy.seen) == 100
    for i, (current_close, history_len) in enumerate(spy.seen):
        # On bar i, the strategy has seen exactly i prior bars.
        assert history_len == i, f"bar {i} saw {history_len} history bars"
        # The current bar's close must match the real bar i close.
        assert current_close == bars[i]["close"]


def test_signal_executes_on_next_bar_open():
    """A signal on bar i must fill at bar i+1's open, not bar i's close."""

    class EnterOnceStrategy(Strategy):
        name = "enter_once"
        def __init__(self):
            self.fired = False
        def reset(self):
            self.fired = False
        def on_bar(self, bar, history):
            if not self.fired and len(history) == 5:
                self.fired = True
                return Signal.LONG
            return Signal.HOLD

    bars = generate_synthetic(n=50)
    broker = Broker(fee_pct=0, slippage_pct=0)
    engine = BacktestEngine(EnterOnceStrategy(), broker)
    engine.run(bars)

    trade = broker.closed_trades[0]
    # history len == 5 occurs on bar index 5 (bars 0..4 precede it).
    # Execution is deferred to the next bar -> entry at bar index 6's open.
    assert trade.entry_index == 6
    assert trade.entry_price == bars[6]["open"]


def test_fees_reduce_pnl():
    """Identical trade with fees must net less than without fees."""

    class FlipStrategy(Strategy):
        name = "flip"
        def reset(self): pass
        def on_bar(self, bar, history):
            if len(history) == 2:
                return Signal.LONG
            if len(history) == 10:
                return Signal.CLOSE
            return Signal.HOLD

    bars = generate_synthetic(n=30)

    no_fee = Broker(fee_pct=0, slippage_pct=0)
    BacktestEngine(FlipStrategy(), no_fee).run(bars)

    with_fee = Broker(fee_pct=0.001, slippage_pct=0)
    BacktestEngine(FlipStrategy(), with_fee).run(bars)

    assert with_fee.closed_trades[0].pnl < no_fee.closed_trades[0].pnl


def test_slippage_works_against_you():
    """Slippage must make a long entry fill higher than the signal price."""
    broker = Broker(fee_pct=0, slippage_pct=0.01)
    broker.enter(direction=1, signal_price=100.0, index=0)
    assert broker.open_trade.entry_price > 100.0


def test_max_drawdown():
    """Drawdown of a known curve is computed correctly."""
    # Peak 120, trough 90 -> dd = (120-90)/120 = 25%
    curve = [100, 110, 120, 100, 90, 130]
    assert _max_drawdown(curve) == pytest.approx(25.0)


def test_empty_trades_metrics():
    """Metrics must not crash when a strategy never trades."""
    m = compute_metrics([], [10_000, 10_000], 10_000)
    assert m["trades"] == 0
    assert m["profit_factor"] == 0.0


def test_ema_cross_runs_and_trades():
    """The worked-example strategy runs end to end and produces trades."""
    bars = generate_synthetic(n=500)
    result = BacktestEngine(EmaCrossStrategy(), Broker()).run(bars)
    assert result["metrics"]["trades"] > 0
    assert len(result["equity_curve"]) == 500


def test_reproducible_synthetic_data():
    """Same seed must produce an identical series."""
    a = generate_synthetic(n=100, seed=7)
    b = generate_synthetic(n=100, seed=7)
    assert [x["close"] for x in a] == [x["close"] for x in b]
