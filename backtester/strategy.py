"""
backtester/strategy.py — Abstract Strategy interface.

Porting a Pine Script strategy means implementing this one class.
The engine feeds your strategy one bar at a time and asks for a signal.

Pine Script equivalence:
    Pine `strategy.entry("long", ...)`  ->  return Signal.LONG
    Pine `strategy.close("long")`       ->  return Signal.CLOSE
    Pine no-op (do nothing this bar)    ->  return Signal.HOLD
"""

from abc import ABC, abstractmethod
from enum import Enum


class Signal(Enum):
    HOLD = 0
    LONG = 1
    SHORT = -1
    CLOSE = 2


class Strategy(ABC):
    """
    Subclass this to define a strategy.

    The engine calls `on_bar` once per bar, in order, oldest to newest.
    Your strategy NEVER receives future bars — no lookahead is possible
    by construction.
    """

    name: str = "unnamed"

    @abstractmethod
    def on_bar(self, bar: dict, history: list[dict]) -> Signal:
        """
        Decide what to do on this bar.

        bar:     the current bar  {open, high, low, close, volume, timestamp}
        history: all bars BEFORE this one (oldest first). Empty on bar 0.

        Return a Signal. The engine handles position bookkeeping.
        """

    def reset(self) -> None:
        """Override if the strategy holds internal state between runs."""
