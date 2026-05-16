"""
backtester/engine.py — Event-driven backtest loop.

The core guarantee: NO LOOKAHEAD BIAS.

The strategy is fed bars one at a time. On bar i, the strategy sees
bar i and `history` = bars 0..i-1. It can never see bar i+1. This is
enforced structurally — the engine simply does not pass future data.

Signals act on the NEXT bar's open, not the current bar's close. This
models reality: you see a bar close, you act on the following bar. Acting
on the same close you used to decide is a classic lookahead cheat.
"""

from backtester.strategy import Strategy, Signal
from backtester.broker import Broker
from backtester.metrics import compute_metrics


class BacktestEngine:
    def __init__(self, strategy: Strategy, broker: Broker | None = None):
        self.strategy = strategy
        self.broker = broker or Broker()

    def run(self, bars: list[dict]) -> dict:
        """
        Run the strategy over `bars` (oldest first).

        Returns a dict: {metrics, trades, equity_curve}.
        """
        self.strategy.reset()
        starting_equity = self.broker.equity
        equity_curve: list[float] = []

        pending: Signal | None = None   # signal generated last bar, executed this bar

        for i, bar in enumerate(bars):
            # 1. Execute the signal decided on the PREVIOUS bar, at this bar's open.
            if pending is not None:
                self._execute(pending, price=bar["open"], index=i)
                pending = None

            # 2. Strategy sees only this bar and everything strictly before it.
            history = bars[:i]
            signal = self.strategy.on_bar(bar, history)

            # 3. Defer the signal to next bar's open. No same-bar execution.
            if signal != Signal.HOLD:
                pending = signal

            # 4. Record equity marked at this bar's close.
            equity_curve.append(self.broker.mark_to_market(bar["close"]))

        # Close any still-open position at the final close.
        if self.broker.open_trade is not None:
            self.broker.close(bars[-1]["close"], len(bars) - 1)
            equity_curve[-1] = self.broker.equity

        metrics = compute_metrics(
            self.broker.closed_trades, equity_curve, starting_equity
        )
        return {
            "metrics": metrics,
            "trades": self.broker.closed_trades,
            "equity_curve": equity_curve,
        }

    def _execute(self, signal: Signal, price: float, index: int):
        """Translate a Signal into broker actions."""
        if signal == Signal.CLOSE:
            self.broker.close(price, index)
        elif signal == Signal.LONG:
            # Flip-aware: close any short before going long.
            if self.broker.open_trade and self.broker.open_trade.direction == -1:
                self.broker.close(price, index)
            self.broker.enter(direction=1, signal_price=price, index=index)
        elif signal == Signal.SHORT:
            if self.broker.open_trade and self.broker.open_trade.direction == 1:
                self.broker.close(price, index)
            self.broker.enter(direction=-1, signal_price=price, index=index)
