"""
backtest_runner.py
--------------------
Loads intraday OHLCV data, runs the Opening Range Momentum Breakout strategy
through backtrader with a realistic Indian-market cost model, and prints a
performance report (CAGR, Sharpe, Max Drawdown, win rate, profit factor,
gross vs net-of-costs comparison) plus saves an equity curve chart.

Usage:
    python src/backtest_runner.py --data data/SYNTH_RELIANCE_5m.csv --cash 100000
"""

import argparse
import os

import backtrader as bt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from strategy import OpeningRangeMomentumBreakout
from costs import apply_cost_model


def load_feed(csv_path: str) -> bt.feeds.PandasData:
    df = pd.read_csv(csv_path, index_col="datetime", parse_dates=True)
    if df.index.tz is not None:
        df.index = df.index.tz_localize(None)  # backtrader wants naive datetimes
    df = df[["open", "high", "low", "close", "volume"]].sort_index()
    return bt.feeds.PandasData(
        dataname=df,
        datetime=None,  # use the index
        open=0, high=1, low=2, close=3, volume=4,
        openinterest=-1,  # no OI column -- must be disabled explicitly or backtrader errors
    )


def run_backtest(data_path: str, cash: float, apply_costs: bool, risk_per_trade: float):
    cerebro = bt.Cerebro()
    cerebro.adddata(load_feed(data_path))
    cerebro.addstrategy(OpeningRangeMomentumBreakout, risk_per_trade=risk_per_trade)
    cerebro.broker.setcash(cash)

    if apply_costs:
        apply_cost_model(cerebro)

    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe", timeframe=bt.TimeFrame.Days,
                          riskfreerate=0.065, annualize=True)
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")
    cerebro.addanalyzer(bt.analyzers.Returns, _name="returns")
    cerebro.addanalyzer(bt.analyzers.TimeReturn, _name="time_return", timeframe=bt.TimeFrame.Days)

    start_value = cerebro.broker.getvalue()
    results = cerebro.run()
    end_value = cerebro.broker.getvalue()
    strat = results[0]

    return dict(
        cerebro=cerebro,
        strat=strat,
        start_value=start_value,
        end_value=end_value,
        sharpe=strat.analyzers.sharpe.get_analysis(),
        drawdown=strat.analyzers.drawdown.get_analysis(),
        trades=strat.analyzers.trades.get_analysis(),
        returns=strat.analyzers.returns.get_analysis(),
        time_return=strat.analyzers.time_return.get_analysis(),
    )


def summarize(label: str, result: dict) -> dict:
    trades = result["trades"]
    total_trades = trades.get("total", {}).get("closed", 0)
    won = trades.get("won", {}).get("total", 0)
    lost = trades.get("lost", {}).get("total", 0)
    win_rate = (won / total_trades * 100) if total_trades else 0.0

    gross_won = trades.get("won", {}).get("pnl", {}).get("total", 0.0) or 0.0
    gross_lost = trades.get("lost", {}).get("pnl", {}).get("total", 0.0) or 0.0
    profit_factor = (gross_won / abs(gross_lost)) if gross_lost else float("inf")

    return dict(
        label=label,
        start_value=result["start_value"],
        end_value=result["end_value"],
        net_pnl=result["end_value"] - result["start_value"],
        return_pct=(result["end_value"] / result["start_value"] - 1) * 100,
        sharpe=result["sharpe"].get("sharperatio"),
        max_drawdown_pct=result["drawdown"].get("max", {}).get("drawdown"),
        total_trades=total_trades,
        won=won,
        lost=lost,
        win_rate=win_rate,
        profit_factor=profit_factor,
    )


def print_report(gross_summary: dict, net_summary: dict):
    from tabulate import tabulate

    rows = []
    for key, label in [
        ("start_value", "Starting Capital (Rs)"),
        ("end_value", "Ending Capital (Rs)"),
        ("net_pnl", "Net P&L (Rs)"),
        ("return_pct", "Return (%)"),
        ("sharpe", "Sharpe Ratio (annualized)"),
        ("max_drawdown_pct", "Max Drawdown (%)"),
        ("total_trades", "Total Closed Trades"),
        ("won", "Winning Trades"),
        ("lost", "Losing Trades"),
        ("win_rate", "Win Rate (%)"),
        ("profit_factor", "Profit Factor"),
    ]:
        g = gross_summary.get(key)
        n = net_summary.get(key)
        fmt = lambda v: f"{v:,.2f}" if isinstance(v, (int, float)) else str(v)
        rows.append([label, fmt(g), fmt(n)])

    print("\n" + "=" * 60)
    print("PERFORMANCE REPORT: Opening Range Momentum Breakout")
    print("=" * 60)
    print(tabulate(rows, headers=["Metric", "Gross (no costs)", "Net (with costs)"]))
    print("=" * 60)
    print("Note: 'Gross' ignores brokerage/STT/slippage -- shown ONLY to")
    print("quantify how much of the edge costs eat up. Never trade on gross numbers.")
    print("=" * 60 + "\n")


def plot_equity_curve(net_result: dict, out_path: str):
    time_return = net_result["time_return"]
    if not time_return:
        print("No daily returns recorded, skipping equity curve plot.")
        return
    dates = list(time_return.keys())
    rets = list(time_return.values())
    equity = [net_result["start_value"]]
    for r in rets:
        equity.append(equity[-1] * (1 + r))
    equity = equity[1:]

    plt.figure(figsize=(11, 5))
    plt.plot(dates, equity, linewidth=1.6, color="#1f6feb")
    plt.title("Equity Curve -- Opening Range Momentum Breakout (net of costs)")
    plt.xlabel("Date")
    plt.ylabel("Portfolio Value (Rs)")
    plt.grid(alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    plt.savefig(out_path, dpi=150)
    print(f"Equity curve saved to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Run the ORMB intraday backtest")
    parser.add_argument("--data", type=str, required=True, help="Path to 5m OHLCV CSV")
    parser.add_argument("--cash", type=float, default=100000.0)
    parser.add_argument("--risk-per-trade", type=float, default=0.01)
    parser.add_argument("--out-dir", type=str, default="results")
    args = parser.parse_args()

    print("Running GROSS backtest (no costs) ...")
    gross_result = run_backtest(args.data, args.cash, apply_costs=False,
                                  risk_per_trade=args.risk_per_trade)
    print("Running NET backtest (realistic Indian intraday costs) ...")
    net_result = run_backtest(args.data, args.cash, apply_costs=True,
                                risk_per_trade=args.risk_per_trade)

    gross_summary = summarize("gross", gross_result)
    net_summary = summarize("net", net_result)
    print_report(gross_summary, net_summary)

    plot_equity_curve(net_result, os.path.join(args.out_dir, "equity_curve.png"))


if __name__ == "__main__":
    main()
