# Strategy Deep Dive: Opening Range Momentum Breakout (ORMB)

## Market context

NSE's intraday session runs 9:15 AM–3:30 PM IST. The opening minutes are
unusually information-dense: overnight global markets (US close, SGX/GIFT
Nifty pre-market), any company-specific news released after the previous
close, and the first wave of institutional (FII/DII) order flow all get
priced in within the first 15–30 minutes. This produces one of two regimes
on any given day:

1. **Trend day** — price breaks out of the early range and continues in one
direction, often accelerating into the last hour.
2. **Chop day** — price oscillates inside (or just outside) the opening
range all day with no follow-through.

The strategy's entire job is to participate in (1) while minimizing damage
from (2) — which is why every filter (volume, VWAP, ADX) exists specifically
to *reject* chop days rather than to add "more signals."

## Why each filter exists

- **Opening range breakout** — the core signal. A close beyond the OR
  suggests the market has resolved its early-session indecision in a
direction.
- **Volume ≥ 1.5× recent average** — a breakout on light volume is
  frequently a false move (stop-hunt, low-liquidity noise). Requiring
  above-average volume filters for genuine participation.
- **VWAP filter** — VWAP approximates the "fair value" institutions are
  trading around intraday. Only taking longs above VWAP (shorts below)
  avoids fighting the dominant intraday order flow.
- **ADX(14) ≥ 20** — ADX measures trend strength, not direction. On chop
  days ADX stays low; requiring it above 20 is a regime filter that keeps
  the strategy out of range-bound sessions where breakouts are more likely
to fail.

## Risk management design

- **Stop = opposite side of the opening range.** This isn't arbitrary — it's
  the level at which the breakout thesis is invalidated. If price round-trips
  back through the OR, the "momentum" thesis was wrong.
- **Target = 1.5× risk.** Combined with a win rate that doesn't need to be
  much above ~45% to be profitable (see breakeven math below), this keeps
  the strategy from needing an unrealistically high hit rate.
- **1% risk per trade, sized by stop distance**, not a fixed lot size —
  this equalizes risk across trades of different volatility.
- **Hard EOD flatten at 15:15** — removes overnight gap risk entirely; this
  is a pure intraday strategy by design.

### Breakeven win-rate math

With a 1.5:1 reward:risk ratio, breakeven win rate (ignoring costs) is:

```
breakeven_wr = 1 / (1 + reward_risk_ratio) = 1 / 2.5 = 40%
```

Costs (see `src/costs.py`) push the realistic breakeven win rate a few points
higher — this is exactly why the backtest reports gross vs. net numbers
side by side, so the true required edge is visible rather than assumed.

## Things I'd improve with more time / data (be upfront about these)

- Test across a basket of stocks, not one — single-symbol backtests are
  highly susceptible to that one stock's idiosyncratic behavior in the
  sample period.
- Add an explicit event filter to skip days with major scheduled news
  (results, RBI policy days, budget day) where gap risk and volatility
  regimes break the model's assumptions.
- Walk-forward test parameters instead of fixing them upfront, to check
  robustness rather than curve-fit performance.
