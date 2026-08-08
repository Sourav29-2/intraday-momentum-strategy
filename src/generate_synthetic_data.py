"""
generate_synthetic_data.py
---------------------------
Generates realistic-looking synthetic 5-minute NSE-style intraday OHLCV data.

Why this exists: real intraday data (via yfinance) is only available for the
trailing ~60 days, and this dev environment has no internet access to pull it
right now. This script produces a *stand-in* dataset with:
  - Correct NSE session structure (9:15 -> 15:30 IST, 75 five-min bars/day)
  - Randomized opening gaps (like real overnight gap risk)
  - An intraday drift/volatility regime per day (trend day vs choppy day)
  - Volume that spikes on breakout bars (so the strategy's volume filter
    actually has something meaningful to filter on)

This is ONLY for validating that the strategy code runs correctly end-to-end.
Do NOT use results from this synthetic data as evidence of real edge --
swap in real data via data_fetcher.py before drawing any conclusions.
"""

import argparse
import os

import numpy as np
import pandas as pd

IST = "Asia/Kolkata"
BARS_PER_DAY = 75  # 9:15 to 15:30 in 5-min bars


def generate_day(date, start_price, rng, regime):
    """Generate one day's worth of 5-min OHLCV bars."""
    times = pd.date_range(
        start=pd.Timestamp(date).replace(hour=9, minute=15),
        periods=BARS_PER_DAY,
        freq="5min",
        tz=IST,
    )

    # Regime controls the day's character
    if regime == "trend":
        drift = rng.choice([1, -1]) * rng.uniform(0.0006, 0.0015)
        vol = rng.uniform(0.0009, 0.0016)
    elif regime == "choppy":
        drift = rng.uniform(-0.0002, 0.0002)
        vol = rng.uniform(0.0004, 0.0009)
    else:  # "volatile"
        drift = rng.choice([1, -1]) * rng.uniform(0.0002, 0.0008)
        vol = rng.uniform(0.0018, 0.0030)

    returns = rng.normal(drift, vol, BARS_PER_DAY)
    # Give the opening range (first 3 bars) a slight push in the day's direction
    # about 55% of the time -- mimics some days genuinely trending post-open
    if rng.random() < 0.55:
        returns[3:8] += np.sign(drift) * rng.uniform(0.0005, 0.0018)

    log_prices = np.cumsum(returns) + np.log(start_price)
    closes = np.exp(log_prices)

    opens = np.empty_like(closes)
    opens[0] = start_price
    opens[1:] = closes[:-1]

    highs = np.maximum(opens, closes) * (1 + rng.uniform(0.0002, 0.0012, BARS_PER_DAY))
    lows = np.minimum(opens, closes) * (1 - rng.uniform(0.0002, 0.0012, BARS_PER_DAY))

    base_vol = rng.uniform(80_000, 250_000, BARS_PER_DAY)
    bar_range = (highs - lows) / opens
    # volume correlates with range (bigger moves -> more participation)
    volumes = (base_vol * (1 + bar_range * 40)).astype(int)
    # opening bars always have elevated volume (real market behaviour)
    volumes[:3] = (volumes[:3] * rng.uniform(1.8, 2.6, 3)).astype(int)

    df = pd.DataFrame(
        {"open": opens, "high": highs, "low": lows, "close": closes, "volume": volumes},
        index=times,
    )
    return df, closes[-1]


def generate_synthetic_series(start_date="2025-05-01", num_days=60, start_price=1400.0, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start_date, periods=num_days)  # business days only
    regimes = rng.choice(["trend", "choppy", "volatile"], size=num_days, p=[0.4, 0.45, 0.15])

    frames = []
    price = start_price
    for date, regime in zip(dates, regimes):
        # small overnight gap
        price = price * (1 + rng.normal(0, 0.004))
        day_df, price = generate_day(date, price, rng, regime)
        frames.append(day_df)

    return pd.concat(frames)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic NSE-style 5m OHLCV data")
    parser.add_argument("--symbol", type=str, default="SYNTH_RELIANCE")
    parser.add_argument("--days", type=int, default=60)
    parser.add_argument("--start-price", type=float, default=1400.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=str, default="data")
    args = parser.parse_args()

    df = generate_synthetic_series(
        num_days=args.days, start_price=args.start_price, seed=args.seed
    )
    os.makedirs(args.out_dir, exist_ok=True)
    out_path = os.path.join(args.out_dir, f"{args.symbol}_5m.csv")
    df.index.name = "datetime"
    df.to_csv(out_path)
    print(f"Generated {len(df)} synthetic bars across {args.days} sessions -> {out_path}")


if __name__ == "__main__":
    main()
