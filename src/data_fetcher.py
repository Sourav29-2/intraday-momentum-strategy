"""
data_fetcher.py
----------------
Pulls historical 5-minute intraday OHLCV data for NSE-listed stocks using yfinance.

IMPORTANT (Yahoo Finance limitation, not ours):
Yahoo Finance only serves 5-minute interval data for the last ~60 calendar days.
For a longer backtest history, you'd need a paid data vendor (e.g. Kite Connect
historical API, Global Datafeeds, Truedata, AlphaVantage premium, etc.). This
script is written so you can swap the data source later without touching the
strategy or backtest code -- it just needs to output a CSV with columns:
datetime, open, high, low, close, volume

Usage:
    python src/data_fetcher.py --symbol RELIANCE.NS --days 59 --interval 5m
"""

import argparse
import os
import sys

import pandas as pd

NSE_SUFFIX = ".NS"
IST = "Asia/Kolkata"


def fetch_intraday(symbol: str, period_days: int = 59, interval: str = "5m") -> pd.DataFrame:
    """
    Fetch intraday OHLCV data for an NSE symbol via yfinance.

    Parameters
    ----------
    symbol : str
        e.g. "RELIANCE.NS", "TCS.NS". Must include the .NS suffix for NSE.
    period_days : int
        How many days back to fetch. yfinance caps 5m data at ~60 days.
    interval : str
        yfinance interval string: "1m", "5m", "15m", etc.

    Returns
    -------
    pd.DataFrame indexed by datetime (IST), columns: open, high, low, close, volume
    """
    try:
        import yfinance as yf
    except ImportError:
        print("yfinance is not installed. Run: pip install -r requirements.txt")
        sys.exit(1)

    if not symbol.endswith(NSE_SUFFIX):
        print(f"Warning: '{symbol}' does not end in {NSE_SUFFIX} -- "
              f"are you sure this is an NSE symbol?")

    period_str = f"{period_days}d"
    df = yf.download(
        tickers=symbol,
        period=period_str,
        interval=interval,
        progress=False,
        auto_adjust=False,
    )

    if df.empty:
        raise ValueError(
            f"No data returned for {symbol}. Check the symbol, or that the "
            f"requested period ({period_str}) / interval ({interval}) combo "
            f"is supported by Yahoo Finance."
        )

    # yfinance sometimes returns a MultiIndex column set for a single ticker
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0].lower() for c in df.columns]
    else:
        df.columns = [c.lower() for c in df.columns]

    df = df.rename(columns={"adj close": "adj_close"})
    df.index.name = "datetime"

    # Localize / convert to IST so session windows (9:15-3:30) line up correctly
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC").tz_convert(IST)
    else:
        df.index = df.index.tz_convert(IST)

    keep_cols = ["open", "high", "low", "close", "volume"]
    df = df[keep_cols].dropna()

    return df


def save_csv(df: pd.DataFrame, symbol: str, out_dir: str = "data") -> str:
    os.makedirs(out_dir, exist_ok=True)
    clean_symbol = symbol.replace(".", "_")
    out_path = os.path.join(out_dir, f"{clean_symbol}_5m.csv")
    df.to_csv(out_path)
    print(f"Saved {len(df)} rows to {out_path}")
    return out_path


def main():
    parser = argparse.ArgumentParser(description="Fetch NSE intraday data via yfinance")
    parser.add_argument("--symbol", type=str, default="RELIANCE.NS",
                          help="NSE ticker with .NS suffix, e.g. RELIANCE.NS")
    parser.add_argument("--days", type=int, default=59,
                          help="Days of history to fetch (yfinance caps 5m data at ~60d)")
    parser.add_argument("--interval", type=str, default="5m",
                          help="Bar interval: 1m, 5m, 15m, etc.")
    parser.add_argument("--out-dir", type=str, default="data")
    args = parser.parse_args()

    df = fetch_intraday(args.symbol, args.days, args.interval)
    save_csv(df, args.symbol, args.out_dir)


if __name__ == "__main__":
    main()
