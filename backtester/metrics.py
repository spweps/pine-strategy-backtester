"""
backtester/metrics.py — Performance metrics.

Honest stats only. Profit factor and max drawdown are included because
they are the numbers that reveal whether a strategy is actually viable
or just got lucky.
"""

from backtester.broker import Trade


def compute_metrics(trades: list[Trade], equity_curve: list[float],
                     starting_equity: float) -> dict:
    """Return a dict of performance metrics from closed trades + equity curve."""
    if not trades:
        return {
            "trades": 0, "net_profit": 0.0, "return_pct": 0.0,
            "win_rate": 0.0, "profit_factor": 0.0, "expectancy": 0.0,
            "max_drawdown_pct": 0.0, "avg_win": 0.0, "avg_loss": 0.0,
        }

    wins = [t for t in trades if t.pnl > 0]
    losses = [t for t in trades if t.pnl <= 0]

    gross_profit = sum(t.pnl for t in wins)
    gross_loss = abs(sum(t.pnl for t in losses))
    net_profit = sum(t.pnl for t in trades)

    profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float("inf")
    win_rate = len(wins) / len(trades)
    expectancy = net_profit / len(trades)

    avg_win = (gross_profit / len(wins)) if wins else 0.0
    avg_loss = (gross_loss / len(losses)) if losses else 0.0

    return {
        "trades": len(trades),
        "net_profit": round(net_profit, 2),
        "return_pct": round(100 * net_profit / starting_equity, 2),
        "win_rate": round(100 * win_rate, 2),
        "profit_factor": round(profit_factor, 3),
        "expectancy": round(expectancy, 2),
        "max_drawdown_pct": round(_max_drawdown(equity_curve), 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
    }


def _max_drawdown(equity_curve: list[float]) -> float:
    """Largest peak-to-trough decline in the equity curve, as a percentage."""
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    max_dd = 0.0
    for value in equity_curve:
        peak = max(peak, value)
        if peak > 0:
            dd = (peak - value) / peak
            max_dd = max(max_dd, dd)
    return 100 * max_dd


def format_report(metrics: dict, strategy_name: str) -> str:
    """Human-readable metrics block for CLI output."""
    lines = [
        f"\n=== Backtest Report: {strategy_name} ===",
        f"  Trades:          {metrics['trades']}",
        f"  Net profit:      {metrics['net_profit']:>12,.2f}",
        f"  Return:          {metrics['return_pct']:>11.2f}%",
        f"  Win rate:        {metrics['win_rate']:>11.2f}%",
        f"  Profit factor:   {metrics['profit_factor']:>12.3f}",
        f"  Expectancy:      {metrics['expectancy']:>12,.2f} / trade",
        f"  Max drawdown:    {metrics['max_drawdown_pct']:>11.2f}%",
        f"  Avg win:         {metrics['avg_win']:>12,.2f}",
        f"  Avg loss:        {metrics['avg_loss']:>12,.2f}",
        "=" * 40,
    ]
    return "\n".join(lines)
