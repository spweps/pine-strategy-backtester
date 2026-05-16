# pine-strategy-backtester

An event-driven backtesting engine for porting **TradingView Pine Script strategies to Python** — with realistic fees, slippage, and a structural guarantee against lookahead bias.

Built for traders who want to know whether a strategy *actually* works before risking capital, not whether it looks good in TradingView's optimistic strategy tester.

> Built and maintained by [@spweps](https://github.com/spweps). Available for consulting on porting specific Pine Script strategies to Python, custom indicator implementation, and backtesting infrastructure. DM on GitHub.

---

## Why this exists

TradingView's strategy tester is convenient but flatters results: it is easy to accidentally introduce lookahead bias, and default backtests often understate fees and slippage. A strategy showing a 2.0 profit factor in Pine can be a losing system in production.

This engine is built around three principles:

1. **No lookahead bias — by construction.** The strategy is fed bars one at a time and physically cannot see future data. This is enforced by the engine's structure, not by discipline. There is a [test that proves it](tests/test_backtester.py).
2. **Signals execute on the next bar's open.** You see a bar close, you act on the following bar. Acting on the same close you used to decide is a classic backtest cheat — this engine doesn't allow it.
3. **Fees and slippage are always modeled.** Every fill pays a configurable fee and is subject to adverse slippage. The numbers you get are the numbers you'd live with.

---

## Architecture

```
   OHLCV bars (CSV or synthetic)
              │
              ▼
   ┌────────────────────┐
   │  BacktestEngine     │  engine.py — bar-by-bar loop, no lookahead
   │   for each bar:     │
   │   1. fill pending   │  signal from last bar fills at this open
   │   2. ask strategy   │  strategy sees bar + history[:i] only
   │   3. defer signal   │  this bar's signal waits for next open
   └─────────┬──────────┘
             │
       ┌─────┴─────┐
       ▼           ▼
  ┌─────────┐  ┌──────────┐
  │ Strategy│  │  Broker  │  broker.py — fees, slippage, PnL
  │ (yours) │  │          │
  └─────────┘  └────┬─────┘
                    ▼
              ┌──────────┐
              │ Metrics  │  metrics.py — PF, drawdown, expectancy
              └──────────┘
```

---

## Quick start

```bash
git clone https://github.com/spweps/pine-strategy-backtester.git
cd pine-strategy-backtester
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Runs out of the box on bundled synthetic data — no data files needed:
python run.py --strategy ema_cross
```

Run on your own data:

```bash
python run.py --strategy ema_cross --csv data/your_data.csv --fee 0.001
```

CSV format: `timestamp,open,high,low,close,volume`.

---

## Porting a Pine Script strategy

A Pine strategy becomes a Python class implementing one method: `on_bar`. The included [`strategies/ema_cross.py`](strategies/ema_cross.py) is a complete worked example. Here is the pattern.

**Pine Script (v5):**

```pinescript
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
```

**Python port:**

```python
class EmaCrossStrategy(Strategy):
    name = "EMA Cross (12/26)"

    def reset(self):
        self._fast = None
        self._slow = None
        self._prev_fast_above = None

    def on_bar(self, bar, history):
        close = bar["close"]
        self._fast = _ema_next(self._fast, close, 12)
        self._slow = _ema_next(self._slow, close, 26)
        fast_above = self._fast > self._slow

        if self._prev_fast_above is None:
            self._prev_fast_above = fast_above
            return Signal.HOLD

        signal = Signal.HOLD
        if fast_above and not self._prev_fast_above:      # ta.crossover
            signal = Signal.LONG
        elif not fast_above and self._prev_fast_above:    # ta.crossunder
            signal = Signal.CLOSE

        self._prev_fast_above = fast_above
        return signal
```

**Porting notes:**

| Pine concept | Python equivalent |
|---|---|
| `ta.ema(close, n)` | incremental EMA recurrence (`_ema_next`) — stateful, not recomputed |
| `ta.crossover(a, b)` | track previous `a > b` relationship, detect the flip |
| `strategy.entry("long", ...)` | `return Signal.LONG` |
| `strategy.close("long")` | `return Signal.CLOSE` |
| evaluation on bar close | `on_bar` runs at close; engine fills next open |

The engine handles all position bookkeeping, fills, and fees — the strategy only decides.

---

## Metrics

Every backtest reports: number of trades, net profit, return %, win rate, **profit factor**, expectancy per trade, **max drawdown**, average win, and average loss.

Profit factor and max drawdown are emphasized because they reveal whether a strategy is viable or merely got lucky. A strategy with a high win rate and a profit factor below 1.0 still loses money.

---

## A note on honest results

Run the bundled example and you will see the EMA-cross strategy *loses* on the synthetic sample data (profit factor around 0.5). That is intentional and left as-is. A backtester's job is to tell the truth, including when the truth is "this strategy has no edge." An engine that only ever shows green is not a tool — it is a sales prop.

---

## Tests

```bash
pytest tests/ -v
```

The key test is `test_no_lookahead`: it runs a spy strategy that records exactly what data it was shown on every bar, and asserts the strategy never had access to a single future bar.

---

## What this is and isn't

**It is:** an honest, extensible backtesting engine and a demonstrated pattern for porting Pine Script strategies to Python.

**It is not:** a Pine Script transpiler (porting is done by implementing a class, not by automatic translation), a profitable strategy, or trading advice.

---

## License

MIT — see [LICENSE](LICENSE).

---

## Consulting

Open to paid work:
- Porting specific Pine Script strategies to Python
- Custom indicator implementation (`ta.*` equivalents)
- Backtesting infrastructure and walk-forward / holdout validation
- Connecting a validated strategy to a live execution bot

Reach out via GitHub.
