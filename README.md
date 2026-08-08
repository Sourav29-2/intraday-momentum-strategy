# Intraday Momentum Breakout Strategy — NSE (India)

A backtested intraday trend-following strategy for liquid NSE stocks, built with
[backtrader](https://www.backtrader.com/), realistic Indian-market transaction
costs, and disciplined risk management.

> **Disclaimer:** This is an educational/portfolio project demonstrating
> backtesting methodology. It is **not** trading advice, and past backtest
> performance (especially on limited or synthetic data) is not indicative of
> future results. Do not deploy this with real capital without extensive
> further validation, walk-forward testing, and paper trading.

---

## Strategy: Opening Range Momentum Breakout (ORMB)

**Thesis:** The first 15 minutes of the NSE session (9:15–9:30 IST) absorbs
overnight global cues, SGX/GIFT Nifty gaps, and early FII/DII order flow. A
5-minute candle that closes outside that opening range, backed by above-average
volume and confirmed by price relative to VWAP, tends to see intraday follow-through
— a well-documented momentum effect in liquid, F&O-eligible names.

| Component | Rule |
|---|---|
| Universe | Liquid NSE stocks (Nifty 50/100, F&O eligible) |
| Timeframe | 5-minute bars, 9:15–15:30 IST |
| Opening range | High/Low of first 15 minutes |
| Entry (long) | Close > OR-High, Close > VWAP, Volume ≥ 1.5× 10-bar avg, ADX(14) ≥ 20 |
| Entry (short) | Mirror of the above (Close < OR-Low, Close < VWAP) |
| Stop-loss | Opposite side of the opening range |
| Target | 1.5× the risk (reward:risk ≈ 1.5:1) |
| Position size | Risk 1% of equity per trade (volatility-adjusted via stop distance) |
| EOD rule | Force-flatten all positions by 15:15 IST — no overnight risk |

Full rationale is in [`STRATEGY.md`](STRATEGY.md) (or see the write-up below).

---

## Why costs matter (and why this repo takes them seriously)

Most "profitable" retail intraday backtests fall apart once real costs are
applied. This project explicitly models Indian intraday equity costs — brokerage
(flat/capped), STT, exchange transaction charges, stamp duty, GST, and slippage
— and reports **gross vs. net-of-costs performance side by side**
(see [`src/costs.py`](src/costs.py)). If a strategy's edge disappears once
costs are applied, that's the backtest doing its job, not a bug.

---

## Project Structure

```
intraday-momentum-strategy/
├── src/
│   ├── strategy.py              # ORMB strategy (backtrader Strategy class)
│   ├── costs.py                 # Indian intraday cost model + slippage
│   ├── backtest_runner.py       # Runs the backtest, prints report, plots equity curve
│   ├── data_fetcher.py          # Pulls real NSE 5m data via yfinance
│   └── generate_synthetic_data.py  # Generates demo data (see note below)
├── data/                        # OHLCV CSVs (a synthetic demo dataset is included)
├── results/                     # Equity curve output
├── tests/
│   └── test_costs.py            # Unit tests for the cost model
├── requirements.txt
└── README.md
```

---

## Quickstart

```bash
git clone <your-repo-url>
cd intraday-momentum-strategy
pip install -r requirements.txt

# Run the backtest on the included synthetic demo dataset
python src/backtest_runner.py --data data/SYNTH_RELIANCE_5m.csv --cash 100000
```

This prints a gross-vs-net performance report and saves an equity curve to
`results/equity_curve.png`.

### Using real data

Yahoo Finance (via `yfinance`) only serves 5-minute bars for the trailing ~60
days. Pull real NSE data with:

```bash
python src/data_fetcher.py --symbol RELIANCE.NS --days 59 --interval 5m
python src/backtest_runner.py --data data/RELIANCE_NS_5m.csv --cash 100000
```

For longer history you'll need a paid intraday data vendor (Kite Connect
historical API, Global Datafeeds, TrueData, etc.) — swap the CSV in, same
column format (`datetime, open, high, low, close, volume`), and everything
else works unchanged.

### ⚠️ About the included demo dataset

`data/SYNTH_RELIANCE_5m.csv` is **synthetically generated** (see
`generate_synthetic_data.py`), not real market data — this environment didn't
have internet access at the time this project was scaffolded. It exists so
the pipeline is runnable and inspectable immediately after cloning. **Before
citing any performance numbers in an interview, re-run the backtest on real
data pulled via `data_fetcher.py`, and say so explicitly.** Being upfront
about this in an interview is a mark of intellectual honesty that experienced
traders and hiring managers respect — claiming synthetic results as real edge
is the fastest way to lose credibility.

---

## Methodology notes (things a real quant/trading interview will probe)

- **No lookahead bias:** entries only trigger on a fully-closed 5-min bar;
  the opening range is locked in before any trading decision is evaluated.
- **Realistic costs:** brokerage, STT, exchange charges, stamp duty, GST, and
  slippage are all modeled — see gross-vs-net in the report.
- **Position sizing is risk-based**, not fixed-lot — size = (equity × risk%) / stop distance.
- **Hard daily discipline:** EOD flatten, one position at a time, no adding to losers.
- **Known limitations (be ready to discuss these):**
  - Single-symbol backtest by default — a real edge should be validated across
    a basket of 10–15 liquid stocks to check consistency, not luck on one name.
  - No walk-forward/out-of-sample split included yet (see "Next steps").
  - Volume-based filters can behave inconsistently around results/news days —
    not explicitly excluded here.
  - Backtest fills assume bar-close execution + a flat slippage %, which is a
    simplification vs. real order-book depth/impact.

## Next steps (good talking points / future work)

- [ ] Multi-symbol portfolio backtest (Nifty 50 basket) with correlation-aware sizing
- [ ] Walk-forward optimization / out-of-sample validation
- [ ] Parameter sensitivity analysis (OR window, volume multiplier, ADX threshold)
- [ ] Live paper-trading via a broker API (e.g., Zerodha Kite Connect) for forward validation
- [ ] Compare ORMB against a simple buy-and-hold / index benchmark

---

## Tech Stack

Python · [backtrader](https://www.backtrader.com/) · pandas · yfinance · matplotlib

## License

MIT — see [LICENSE](LICENSE).
