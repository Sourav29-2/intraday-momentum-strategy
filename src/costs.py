"""
costs.py
---------
A realistic Indian intraday equity cost model for backtrader.

Ignoring costs is the #1 reason retail backtests look profitable and then
lose money live. This models (approximately, using 2024-25 typical discount
broker + regulatory rates -- verify current rates before relying on this for
real trading, exchange/SEBI/STT rates do change):

  - Brokerage: flat Rs 20 per executed order OR 0.03%, whichever is lower
    (typical discount broker intraday equity delivery pricing)
  - STT (Securities Transaction Tax): 0.025% on the SELL side only (intraday equity)
  - Exchange transaction charges: ~0.00297% (NSE) on turnover, both sides
  - SEBI charges: negligible (~0.0001%), included for completeness
  - Stamp duty: 0.003% on buy side (varies by state, this is a common rate)
  - GST: 18% on (brokerage + exchange transaction charges)
  - Slippage: modeled separately, applied as a price adjustment, not a fee
    (see SLIPPAGE_PCT below) -- real fills are never exactly at your signal
    price, especially on breakout bars where you're chasing momentum.
"""

import backtrader as bt

SLIPPAGE_PCT = 0.0007  # 0.07% per leg -- reasonable for liquid F&O-stock intraday


class IndianIntradayCommission(bt.CommInfoBase):
    """
    Approximate all-in cost model for NSE intraday equity trades.
    Returns a single blended commission designed to be *close* to reality
    without needing bar-by-bar knowledge of buy vs sell side within backtrader's
    simplified commission hook.
    """

    params = (
        ("commission", 0.0003),   # 0.03% brokerage (or flat Rs 20, capped below)
        ("stocklike", True),
        ("commtype", bt.CommInfoBase.COMM_PERC),
        ("percabs", True),
        ("flat_brokerage_cap", 20.0),  # Rs 20 flat cap per order (typical discount broker)
        ("stt_pct", 0.00025),          # 0.025% STT (sell side; averaged across round-trip here)
        ("exchange_txn_pct", 0.0000297),
        ("stamp_duty_pct", 0.00003),
        ("gst_pct", 0.18),
    )

    def _getcommission(self, size, price, pseudoexec):
        turnover = abs(size) * price
        brokerage = min(turnover * self.p.commission, self.p.flat_brokerage_cap)
        stt = turnover * self.p.stt_pct
        exch_txn = turnover * self.p.exchange_txn_pct
        stamp = turnover * self.p.stamp_duty_pct
        gst = (brokerage + exch_txn) * self.p.gst_pct
        total = brokerage + stt + exch_txn + stamp + gst
        return total


def apply_cost_model(cerebro: bt.Cerebro):
    """Attach the Indian intraday cost model + slippage to a Cerebro instance."""
    comminfo = IndianIntradayCommission()
    cerebro.broker.addcommissioninfo(comminfo)
    cerebro.broker.set_slippage_perc(SLIPPAGE_PCT, slip_open=True, slip_limit=True)
    return cerebro
