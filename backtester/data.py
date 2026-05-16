"""
backtester/data.py — OHLCV data loading.

Two sources:
  load_csv(path)        — read a real CSV with columns:
                          timestamp,open,high,low,close,volume
  generate_synthetic()  — deterministic random-walk OHLCV so the repo
                          runs out of the box with no data files.
"""

import csv
import math
import random


def load_csv(path: str) -> list[dict]:
    """Load OHLCV bars from a CSV. Columns: timestamp,open,high,low,close,volume."""
    bars: list[dict] = []
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            bars.append({
                "timestamp": row["timestamp"],
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row.get("volume", 0) or 0),
            })
    return bars


def generate_synthetic(n: int = 500, start_price: float = 50_000.0,
                        seed: int = 42) -> list[dict]:
    """
    Deterministic random-walk OHLCV. Same seed -> same series every time,
    so backtest results are reproducible.

    Includes a mild trend component so a trend-following strategy like
    EMA-cross has something to act on.
    """
    rng = random.Random(seed)
    bars: list[dict] = []
    price = start_price

    for i in range(n):
        # Mild cyclical drift + random noise.
        drift = 0.0008 * math.sin(i / 40)
        noise = rng.gauss(0, 0.012)
        ret = drift + noise

        open_p = price
        close_p = open_p * (1 + ret)
        high_p = max(open_p, close_p) * (1 + abs(rng.gauss(0, 0.004)))
        low_p = min(open_p, close_p) * (1 - abs(rng.gauss(0, 0.004)))
        volume = rng.uniform(100, 1000)

        bars.append({
            "timestamp": f"T{i:04d}",
            "open": round(open_p, 2),
            "high": round(high_p, 2),
            "low": round(low_p, 2),
            "close": round(close_p, 2),
            "volume": round(volume, 2),
        })
        price = close_p

    return bars
