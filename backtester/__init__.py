"""Event-driven backtesting engine with realistic fee/slippage modeling."""

from backtester.strategy import Strategy, Signal
from backtester.broker import Broker, Trade
from backtester.engine import BacktestEngine
from backtester.metrics import compute_metrics, format_report

__all__ = [
    "Strategy", "Signal", "Broker", "Trade",
    "BacktestEngine", "compute_metrics", "format_report",
]
