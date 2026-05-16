"""Example strategies. Add your own by subclassing backtester.Strategy."""

from strategies.ema_cross import EmaCrossStrategy

# Registry: maps CLI names to strategy classes.
STRATEGIES = {
    "ema_cross": EmaCrossStrategy,
}
