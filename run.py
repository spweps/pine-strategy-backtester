"""
run.py — CLI entry point for the backtester.

Examples:
    python run.py --strategy ema_cross
    python run.py --strategy ema_cross --csv data/my_btc.csv
    python run.py --strategy ema_cross --fee 0.001 --slippage 0.0005
"""

import argparse
import sys

from backtester import BacktestEngine, Broker, format_report
from backtester.data import load_csv, generate_synthetic
from strategies import STRATEGIES


def main():
    parser = argparse.ArgumentParser(description="Pine-style strategy backtester")
    parser.add_argument("--strategy", required=True, choices=list(STRATEGIES),
                        help="strategy to run")
    parser.add_argument("--csv", default=None,
                        help="path to OHLCV CSV; omit to use bundled synthetic data")
    parser.add_argument("--fee", type=float, default=0.0006,
                        help="per-side fee fraction (default 0.0006 = 0.06%%)")
    parser.add_argument("--slippage", type=float, default=0.0005,
                        help="slippage fraction (default 0.0005 = 0.05%%)")
    parser.add_argument("--equity", type=float, default=10_000.0,
                        help="starting equity (default 10000)")
    args = parser.parse_args()

    if args.csv:
        bars = load_csv(args.csv)
        source = args.csv
    else:
        bars = generate_synthetic()
        source = "synthetic (seed=42, 500 bars)"

    if len(bars) < 30:
        print(f"Not enough bars to backtest ({len(bars)}).", file=sys.stderr)
        sys.exit(1)

    strategy = STRATEGIES[args.strategy]()
    broker = Broker(fee_pct=args.fee, slippage_pct=args.slippage, equity=args.equity)
    engine = BacktestEngine(strategy, broker)

    result = engine.run(bars)

    print(f"\nData source: {source}  ({len(bars)} bars)")
    print(f"Fees: {args.fee*100:.3f}% / side   Slippage: {args.slippage*100:.3f}%")
    print(format_report(result["metrics"], strategy.name))


if __name__ == "__main__":
    main()
