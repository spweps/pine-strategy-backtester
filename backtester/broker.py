"""
backtester/broker.py — Fill simulation.

Models the two things amateur backtests ignore and that make their
results fiction: trading fees and slippage.

A fill always happens at: signal_price * (1 +/- slippage), then a
percentage fee is deducted from the notional. Entry and exit both pay.
"""

from dataclasses import dataclass, field


@dataclass
class Trade:
    direction: int          # +1 long, -1 short
    entry_price: float
    entry_index: int
    exit_price: float = 0.0
    exit_index: int = 0
    size: float = 1.0
    fees_paid: float = 0.0

    @property
    def closed(self) -> bool:
        return self.exit_index != 0

    @property
    def pnl(self) -> float:
        """Net PnL after fees, in quote currency."""
        gross = (self.exit_price - self.entry_price) * self.direction * self.size
        return gross - self.fees_paid

    @property
    def return_pct(self) -> float:
        """Net return as a fraction of entry notional."""
        notional = self.entry_price * self.size
        return self.pnl / notional if notional else 0.0


@dataclass
class Broker:
    """Simulates order fills with fees and slippage."""

    fee_pct: float = 0.0006        # 0.06% per side (typical taker fee)
    slippage_pct: float = 0.0005   # 0.05% adverse price movement on fill
    equity: float = 10_000.0

    open_trade: Trade | None = None
    closed_trades: list[Trade] = field(default_factory=list)

    def _fill_price(self, signal_price: float, direction: int) -> float:
        """Slippage always works against you: buy higher, sell lower."""
        return signal_price * (1 + self.slippage_pct * direction)

    def _fee(self, price: float, size: float) -> float:
        return price * size * self.fee_pct

    def enter(self, direction: int, signal_price: float, index: int, size: float = 1.0):
        """Open a position. Ignored if one is already open."""
        if self.open_trade is not None:
            return
        fill = self._fill_price(signal_price, direction)
        fee = self._fee(fill, size)
        self.open_trade = Trade(
            direction=direction, entry_price=fill, entry_index=index,
            size=size, fees_paid=fee,
        )

    def close(self, signal_price: float, index: int):
        """Close the open position, if any. Realizes PnL into equity."""
        if self.open_trade is None:
            return
        t = self.open_trade
        # Exit fill: slippage works against the closing direction (-direction)
        fill = self._fill_price(signal_price, -t.direction)
        t.exit_price = fill
        t.exit_index = index
        t.fees_paid += self._fee(fill, t.size)
        self.equity += t.pnl
        self.closed_trades.append(t)
        self.open_trade = None

    def mark_to_market(self, price: float) -> float:
        """Current equity including unrealized PnL of the open trade."""
        if self.open_trade is None:
            return self.equity
        t = self.open_trade
        unrealized = (price - t.entry_price) * t.direction * t.size
        return self.equity + unrealized - 0  # fees already deducted at entry
