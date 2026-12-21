#!/usr/bin/env python3
"""
Backtester for the 30-minute Opening Range Breakout (ORB) from Chart Fanatics x Matteo
("If You Only Watch One AI Trading Video Make It This", Dec 2026). Rules: strategies/orb30-nasdaq.md

  Opening range (OR)  09:30-10:00 New York (= 08:30-09:00 Chicago), six 5-minute bars
  Entry   long when a 5-minute bar closes ABOVE the OR high; filled at the next bar's open
  Stop    OR low
  Target  entry + RR x (entry - stop)          video's final pick: RR 0.75 (prop), 1.25 (max profit)
  Time    flat at 16:30 New York (= 15:30 Chicago) if neither stop nor target was hit
  Limits  one trade per day, fixed size, long only (--shorts adds the mirrored short leg)

Works on MT5 1-minute exports (same loader as backtest.py). Bars are BID; the spread is paid on
the ask side. If stop and target are both inside one 1m bar, the stop is assumed hit first.

Usage:
  python3 orb30_backtest.py USTEC_M1.csv                         # default rules, NQ $ per point
  python3 orb30_backtest.py USTEC_M1.csv --rr 1.25 --exit 16:00
  python3 orb30_backtest.py USTEC_M1.csv --optimize              # RR x exit-time grid, in-sample only
  python3 orb30_backtest.py USTEC_M1.csv --split 2025-01-01      # in-sample / out-of-sample report
"""
import argparse
import sys
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from backtest import NY, load_mt5, check_clock  # noqa: E402


def hhmm(s: str) -> time:
    h, m = s.split(":")
    return time(int(h), int(m))


def day_frames(df: pd.DataFrame):
    """Yield (date, 1m bars of that NY calendar day 09:30-17:00)."""
    rth = df.between_time("09:30", "16:59")
    for d, g in rth.groupby(rth.index.normalize()):
        yield d, g


def run_day(g: pd.DataFrame, rr: float, exit_t: time, last_entry: time, shorts: bool,
            min_or: float, max_or: float):
    """Simulate one day. Returns a trade dict or None."""
    d = g.index[0].normalize()
    at = lambda t: d + pd.Timedelta(hours=t.hour, minutes=t.minute)  # noqa: E731
    or_start, or_end = at(time(9, 30)), at(time(10, 0))
    orng = g[(g.index >= or_start) & (g.index < or_end)]
    if len(orng) < 20:                                  # holiday / missing data
        return None
    orh, orl = orng.high.max(), orng.low.min()
    width = orh - orl
    if not (min_or <= width <= max_or):
        return None

    after = g[g.index >= or_end]
    five = after.resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    t_exit, t_last = at(exit_t), at(last_entry)

    side = 0
    for ts, b in five.iterrows():
        close_ts = ts + pd.Timedelta("5min")
        if close_ts > t_last or close_ts >= t_exit:
            break
        if b.close > orh:
            side = 1
        elif shorts and b.close < orl:
            side = -1
        if side:
            break
    if not side:
        return None

    rest = after[after.index >= close_ts]
    if rest.empty:
        return None
    first = rest.iloc[0]
    spr = first.spread
    entry = first.open + (spr if side > 0 else 0.0)     # long buys the ask, short sells the bid
    stop = orl if side > 0 else orh                     # MT5: long SL fires on bid, short SL on ask
    risk = side * (entry - stop)
    if risk <= 0:                                       # gapped through the stop already
        return None
    target = entry + side * rr * risk

    exit_px, exit_ts, why = None, None, "time"
    for ts, b in rest.iterrows():
        if ts >= t_exit:
            exit_px = b.open + (b.spread if side < 0 else 0.0)
            exit_ts = ts
            break
        hi = b.high + (b.spread if side < 0 else 0.0)   # long exits on bid, short on ask
        lo = b.low + (b.spread if side < 0 else 0.0)
        if (side > 0 and lo <= stop) or (side < 0 and hi >= stop):
            exit_px, exit_ts, why = stop, ts, "stop"
            break
        if (side > 0 and hi >= target) or (side < 0 and lo <= target):
            exit_px, exit_ts, why = target, ts, "target"
            break
    if exit_px is None:                                 # data ended before exit time
        last = rest.iloc[-1]
        exit_px, exit_ts = last.close + (last.spread if side < 0 else 0.0), rest.index[-1]

    pts = side * (exit_px - entry)
    return dict(date=d.date(), side="long" if side > 0 else "short", or_high=orh, or_low=orl,
                entry_time=close_ts, entry=entry, stop=stop, target=target, exit_time=exit_ts,
                exit=exit_px, exit_reason=why, risk_pts=risk, pnl_pts=pts, r=pts / risk)


def backtest(days, rr, exit_t, last_entry, shorts, min_or, max_or) -> pd.DataFrame:
    rows = [run_day(g, rr, exit_t, last_entry, shorts, min_or, max_or) for _, g in days]
    return pd.DataFrame([r for r in rows if r])


def stats(t: pd.DataFrame, usd_per_pt: float, cost: float) -> dict:
    if t.empty:
        return dict(trades=0)
    usd = t.pnl_pts * usd_per_pt - cost
    eq = usd.cumsum()
    wins, losses = usd[usd > 0], usd[usd < 0]
    return {
        "trades": len(t),
        "win_%": round(100 * (usd > 0).mean(), 1),
        "avg_trade_$": round(usd.mean(), 1),
        "profit_factor": round(wins.sum() / -losses.sum(), 2) if len(losses) else np.inf,
        "net_$": round(usd.sum()),
        "max_dd_$": round((eq - eq.cummax()).min()),
        "avg_R": round(t.r.mean(), 3),
        "avg_risk_pts": round(t.risk_pts.mean(), 1),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--server-tz", default="NY+7", help="MT5 server clock (NY+7 for XM, UTC for Exness)")
    ap.add_argument("--point", type=float, default=0.01, help="symbol point size, for the CSV spread column")
    ap.add_argument("--spread", type=float, default=None, help="fixed spread in points (overrides CSV)")
    ap.add_argument("--rr", type=float, default=0.75, help="reward-to-risk of the target (default 0.75)")
    ap.add_argument("--exit", default="16:30", help="time exit, New York (default 16:30 = 15:30 Chicago)")
    ap.add_argument("--last-entry", default=None, help="no new entries after this NY time (default = exit)")
    ap.add_argument("--shorts", action="store_true", help="add the mirrored short leg")
    ap.add_argument("--min-or", type=float, default=0.0, help="skip days with a narrower OR (price units)")
    ap.add_argument("--max-or", type=float, default=1e18, help="skip days with a wider OR (price units)")
    ap.add_argument("--usd-per-point", type=float, default=20.0, help="NQ=20, MNQ=2, CFD: per lot")
    ap.add_argument("--cost", type=float, default=0.0,
                    help="extra $ per round trip (commission + slippage; video suggests ~10 for NQ)")
    ap.add_argument("--split", default="2025-01-01", help="out-of-sample starts on this date")
    ap.add_argument("--optimize", action="store_true", help="RR x exit grid on in-sample data")
    ap.add_argument("--out", type=Path, default=None, help="trades CSV output path")
    a = ap.parse_args()

    df = load_mt5(a.csv, a.server_tz, a.point, a.spread)
    print(f"Loaded {len(df):,} bars  {df.index[0]} -> {df.index[-1]} (New York time)")
    check_clock(df, "ustec")
    split = pd.Timestamp(a.split, tz=NY)
    days = list(day_frames(df))
    ins = [x for x in days if x[0] < split]
    oos = [x for x in days if x[0] >= split]
    exit_t = hhmm(a.exit)
    last_entry = hhmm(a.last_entry) if a.last_entry else exit_t

    if a.optimize:
        print(f"\nIn-sample optimisation ({len(ins)} days before {a.split}). "
              "Do NOT look at out-of-sample until you have picked your values.")
        grid = []
        for rr in np.arange(0.25, 2.01, 0.25):
            for ex in ["12:00", "13:00", "14:00", "15:00", "15:30", "16:00", "16:30"]:
                t = backtest(ins, rr, hhmm(ex), hhmm(ex), a.shorts, a.min_or, a.max_or)
                grid.append({"rr": rr, "exit": ex, **stats(t, a.usd_per_point, a.cost)})
        g = pd.DataFrame(grid)
        print(g.sort_values("avg_trade_$", ascending=False).head(20).to_string(index=False))
        return

    t_in = backtest(ins, a.rr, exit_t, last_entry, a.shorts, a.min_or, a.max_or)
    t_out = backtest(oos, a.rr, exit_t, last_entry, a.shorts, a.min_or, a.max_or)
    t_all = pd.concat([t_in, t_out], ignore_index=True)
    if t_all.empty:
        print("No trades. Check --server-tz and that the data covers 09:30-16:30 New York.")
        return

    rows = {f"in-sample (<{a.split})": stats(t_in, a.usd_per_point, a.cost),
            f"out-of-sample (>={a.split})": stats(t_out, a.usd_per_point, a.cost),
            "ALL": stats(t_all, a.usd_per_point, a.cost)}
    if a.shorts:
        rows["  longs"] = stats(t_all[t_all.side == "long"], a.usd_per_point, a.cost)
        rows["  shorts"] = stats(t_all[t_all.side == "short"], a.usd_per_point, a.cost)
    print(f"\nRR {a.rr}  exit {a.exit} NY  last entry {last_entry.strftime('%H:%M')}  "
          f"{'long+short' if a.shorts else 'long only'}  ${a.usd_per_point}/pt  cost ${a.cost}/trade")
    print(pd.DataFrame(rows).T.to_string())
    print("\nExit reasons:", t_all.exit_reason.value_counts().to_dict())
    print("Video reference (NQ, no costs): in-sample avg $150, PF 1.23, win 61%; "
          "out-of-sample avg $207, PF 1.22, win 58.4%")
    print("Overfitting check: out-of-sample avg trade, PF and win % should stay close to in-sample.")

    out = a.out or a.csv.with_name(a.csv.stem + "_orb30_trades.csv")
    t_all.to_csv(out, index=False)
    print(f"Trades written to {out}")


if __name__ == "__main__":
    main()
