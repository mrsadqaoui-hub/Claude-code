#!/usr/bin/env python3
"""
Backtester for the three setups in day-scalping-playbook.md, on MT5 1-minute bar exports.

  A  ORB displacement pullback  (FVG retest + engulfing)
  B  20 SMA "reason-why" candle  (5m close across SMA, stop-entry on break)
  C  Liquidity sweep reversal    (speed candle through a key level, closes back)

Each session (Asia/Tokyo 09:00, London 08:00, New York 09:30, local times) gets its own
15-minute opening range and a 105-minute entry window. The -2R daily stop is shared across
sessions of one trading day (which starts 18:00 New York); trade-count and loss-streak limits
reset each session.

Usage:
  python3 backtest.py USTEC_M1.csv --account 10000 --risk-pct 1
  python3 backtest.py XAUUSD_M1.csv --point 0.01 --spread 25   # spread in points

MT5 export format (Symbols -> Bars -> Export Bars), tab separated:
  <DATE> <TIME> <OPEN> <HIGH> <LOW> <CLOSE> <TICKVOL> <VOL> <SPREAD>
MT5 bars are BID prices. Spread (in points) is added on the ask side.

Fill assumptions (conservative):
  * If stop and target are both inside one 1m bar, the stop is assumed hit first.
  * Market entries (C, A) fill at the signal bar close; stop entries (B) fill at the trigger price.
"""
import argparse
import sys
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path

import numpy as np
import pandas as pd

NY = "America/New_York"

# Session opens in each market's local time, so daylight-saving shifts are handled automatically.
SESSIONS = {
    "asia": ("Asia/Tokyo", time(9, 0)),
    "london": ("Europe/London", time(8, 0)),
    "ny": (NY, time(9, 30)),
    "comex": (NY, time(8, 20)),   # COMEX gold pit open; 08:30 US data lands inside this OR
}

# Two tracks. Values are STARTING defaults: check point size and spread in MT5 (Specification)
# and override with flags. Risk limits are in price units and filter out silly stop sizes.
#   daily_ref = "rth": previous-day high/low from the 09:30-16:00 NY cash session (indices)
#   daily_ref = "full": previous trading-day high/low, 18:00-18:00 NY (gold trades around the clock)
PRESETS = {
    "ustec":  dict(point=0.01, sessions="ny,london", min_risk=5.0, max_risk=60.0,
                   sweep_buffer=2.0, daily_ref="rth"),
    "us500":  dict(point=0.01, sessions="ny,london", min_risk=1.5, max_risk=15.0,
                   sweep_buffer=0.5, daily_ref="rth"),
    # gold: don't add "ny" to the sessions, it overlaps the comex session
    "xauusd": dict(point=0.01, sessions="london,comex", min_risk=1.0, max_risk=12.0,
                   sweep_buffer=0.3, daily_ref="full"),
    "custom": dict(point=0.01, sessions="asia,london,ny", min_risk=0.0, max_risk=1e18,
                   sweep_buffer=0.0, daily_ref="rth"),
}


# ---------------------------------------------------------------- data loading
def load_mt5(path: Path, server_tz: str, point: float, spread_override: float | None) -> pd.DataFrame:
    df = pd.read_csv(path, sep=None, engine="python")
    df.columns = [c.strip("<>").strip().upper() for c in df.columns]
    if "DATE" in df.columns and "TIME" in df.columns:
        ts = pd.to_datetime(df["DATE"].astype(str) + " " + df["TIME"].astype(str), format="mixed")
    elif "DATETIME" in df.columns:
        ts = pd.to_datetime(df["DATETIME"], format="mixed")
    else:
        sys.exit(f"Unrecognized columns: {list(df.columns)}")
    if server_tz.upper() in ("NY+7", "NYCLOSE"):
        # "New York close" servers (XM, many others): GMT+2 winter / GMT+3 summer, switching on
        # US daylight-saving dates, i.e. always New York time + 7 hours.
        idx = (ts - pd.Timedelta("7h")).dt.tz_localize(NY, ambiguous="NaT", nonexistent="NaT")
    else:
        idx = ts.dt.tz_localize(server_tz).dt.tz_convert(NY)
    out = pd.DataFrame(
        {k.lower(): df[k].astype(float).to_numpy() for k in ["OPEN", "HIGH", "LOW", "CLOSE"]},
        index=idx,
    )
    if spread_override is not None:
        out["spread"] = spread_override * point
    elif "SPREAD" in df.columns:
        out["spread"] = df["SPREAD"].astype(float).to_numpy() * point
    else:
        out["spread"] = 0.0
    out = out[out.index.notna()]
    out = out[~out.index.duplicated()].sort_index()
    return out


def check_clock(df: pd.DataFrame, instrument: str):
    """Warn if volatility does not jump at the expected open (a sign of a wrong --server-tz)."""
    expected = {"ustec": "09:30", "us500": "09:30", "xauusd": "08:30"}.get(instrument)
    if not expected:
        return
    rng = (df.high - df.low)
    mins = df.index.hour * 60 + df.index.minute
    t0 = int(expected[:2]) * 60 + int(expected[3:])
    after = rng[(mins >= t0) & (mins < t0 + 15)].mean()
    before = rng[(mins >= t0 - 15) & (mins < t0)].mean()
    ratio = after / before if before else float("inf")
    verdict = "OK" if ratio >= 1.4 else "WRONG TIME ZONE? check --server-tz"
    print(f"Clock check: volatility jumps x{ratio:.1f} at {expected} New York time -> {verdict}")


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    r = df.resample(rule, label="left", closed="left")
    o = pd.DataFrame({"open": r["open"].first(), "high": r["high"].max(),
                      "low": r["low"].min(), "close": r["close"].last()})
    return o.dropna()


# ---------------------------------------------------------------- trade model
@dataclass
class Trade:
    setup: str
    side: int                # +1 long, -1 short
    entry_time: pd.Timestamp
    entry: float
    stop: float
    target: float
    level: str = ""
    with_bias: bool = True
    risk: float = 0.0
    exit_time: pd.Timestamp | None = None
    exit: float = np.nan
    r: float = np.nan
    partial_done: bool = False
    notes: str = ""
    session: str = ""

    def __post_init__(self):
        self.risk = abs(self.entry - self.stop)


@dataclass
class Params:
    target_r: float = 2.0
    partial: bool = True            # 50% off at 1R, stop to breakeven
    or_minutes: int = 15            # opening range length
    entry_window: int = 105         # minutes after OR end during which new entries are allowed
    flat_after: int = 150           # minutes after session open when everything is closed
    max_trades: int = 4
    daily_stop_r: float = -2.0
    max_consec_losses: int = 3
    min_risk: float = 0.0           # price units; skip trades with smaller risk
    max_risk: float = 1e18          # price units; skip trades with larger risk
    sweep_speed_mult: float = 2.0   # C: bar range >= mult * ATR(20) of 1m bars
    sweep_stop_buffer: float = 0.0  # C: extra distance beyond sweep extreme
    tick: float = 0.25
    disp_body_frac: float = 0.6     # A: impulse candle body / range
    setups: str = "ABC"


def manage(tr: Trade, bar, spread: float, p: Params) -> bool:
    """Advance an open trade by one 1m bar. Returns True when the trade is closed."""
    s = tr.side
    # prices the exit side sees: longs exit on bid, shorts exit on ask
    hi = bar.high + (spread if s < 0 else 0.0)
    lo = bar.low + (spread if s < 0 else 0.0)
    adverse = lo if s > 0 else hi
    favorable = hi if s > 0 else lo

    def hit(level, px):  # did price reach level in the trade's favor/against
        return px >= level if s > 0 else px <= level

    stop_hit = (adverse <= tr.stop) if s > 0 else (adverse >= tr.stop)
    if stop_hit:
        close_trade(tr, bar.name, tr.stop)
        return True
    one_r = tr.entry + s * tr.risk
    if p.partial and not tr.partial_done and hit(one_r, favorable):
        tr.partial_done = True
        tr.stop = tr.entry  # breakeven on the runner
    if hit(tr.target, favorable):
        close_trade(tr, bar.name, tr.target)
        return True
    return False


def close_trade(tr: Trade, t, px):
    tr.exit_time, tr.exit = t, px
    runner_r = tr.side * (px - tr.entry) / tr.risk
    tr.r = 0.5 * 1.0 + 0.5 * runner_r if tr.partial_done else runner_r


# ---------------------------------------------------------------- per-day engine
def run_session(df: pd.DataFrame, open_ts: pd.Timestamp, ctx: dict, five: pd.DataFrame, p: Params,
                atr1: pd.Series, day_r: float, session_name: str):
    """Trade one session open. day_r carries the running R of the trading day (shared daily stop)."""
    trades: list[Trade] = []
    or_end = open_ts + pd.Timedelta(minutes=p.or_minutes)
    last_entry = or_end + pd.Timedelta(minutes=p.entry_window)
    flat_ts = open_ts + pd.Timedelta(minutes=p.flat_after)
    orng = df[(df.index >= open_ts) & (df.index < or_end)]
    if len(orng) < 0.66 * p.or_minutes or day_r <= p.daily_stop_r:
        return trades, day_r
    orh, orl = orng.high.max(), orng.low.min()
    levels = {"ORH": orh, "ORL": orl, **{k: v for k, v in ctx.items() if v is not None and not np.isnan(v)}}
    used_levels: set = set()

    f5 = five[(five.index >= open_ts) & (five.index < flat_ts)]

    bias = 0
    bias_time = None
    fvg = None           # dict(side, top, bottom, touched)
    a_done = False
    b_pending = None     # dict(side, trigger, stop, expires)
    c_losses = {1: 0, -1: 0}
    consec, n_trades = 0, 0
    open_tr: Trade | None = None
    prev = None

    session = df[(df.index >= or_end) & (df.index <= flat_ts)]
    for t, bar in session.iterrows():
        spread = bar.spread
        # 1) manage open position
        if open_tr is not None:
            if manage(open_tr, bar, spread, p):
                day_r += open_tr.r
                consec = consec + 1 if open_tr.r < 0 else 0
                if open_tr.setup == "C" and open_tr.r < 0:
                    c_losses[open_tr.side] += 1
                trades.append(open_tr)
                open_tr = None
            elif t >= flat_ts:
                close_trade(open_tr, t, bar.close + (spread if open_tr.side < 0 else 0))
                open_tr.notes = "time exit"
                day_r += open_tr.r
                trades.append(open_tr)
                open_tr = None
        # 2) can we open a new one?
        can_trade = (open_tr is None and t < last_entry and n_trades < p.max_trades
                     and day_r > p.daily_stop_r and consec < p.max_consec_losses)

        # B pending stop-entry triggers intrabar
        if b_pending and t <= b_pending["expires"] and can_trade:
            s = b_pending["side"]
            ask_hi, bid_lo = bar.high + spread, bar.low
            if (s > 0 and ask_hi >= b_pending["trigger"]) or (s < 0 and bid_lo <= b_pending["trigger"]):
                tr = Trade("B", s, t, b_pending["trigger"], b_pending["stop"],
                           b_pending["trigger"] + s * p.target_r * abs(b_pending["trigger"] - b_pending["stop"]))
                if p.min_risk <= tr.risk <= p.max_risk:
                    open_tr, n_trades = tr, n_trades + 1
                    if manage(open_tr, bar, spread, p):   # same-bar resolution
                        day_r += open_tr.r; consec = consec + 1 if open_tr.r < 0 else 0
                        trades.append(open_tr); open_tr = None
                b_pending = None
        if b_pending and t > b_pending["expires"]:
            b_pending = None

        # 5m bar completion -> bias / A FVG / B signal
        bar_end = t + pd.Timedelta("1min")
        if bar_end.minute % 5 == 0:
            k = bar_end - pd.Timedelta("5min")
            if k in f5.index:
                c5 = f5.loc[k]
                if bias == 0 and k >= or_end:
                    if c5.close > orh: bias, bias_time = 1, k
                    elif c5.close < orl: bias, bias_time = -1, k
                hist = f5[f5.index <= k]
                if bias != 0 and len(hist) >= 3 and fvg is None and not a_done:
                    b0, b1, b2 = hist.iloc[-3], hist.iloc[-2], hist.iloc[-1]
                    body_ok = abs(b1.close - b1.open) >= p.disp_body_frac * max(b1.high - b1.low, 1e-12)
                    if bias > 0 and b2.low > b0.high and b1.close > b1.open and body_ok:
                        fvg = dict(side=1, top=b2.low, bottom=b0.high, touched=False)
                    elif bias < 0 and b2.high < b0.low and b1.close < b1.open and body_ok:
                        fvg = dict(side=-1, top=b0.low, bottom=b2.high, touched=False)
                if "B" in p.setups and bias != 0 and k in five.index:
                    i = five.index.get_loc(k)
                    if i >= 21:
                        c_now, c_prev = five.close.iloc[i], five.close.iloc[i - 1]
                        s_now, s_prev = five.sma20.iloc[i], five.sma20.iloc[i - 1]
                        if bias > 0 and c_prev <= s_prev and c_now > s_now:
                            b_pending = dict(side=1, trigger=c5.high + p.tick, stop=c5.low,
                                             expires=bar_end + pd.Timedelta("10min"))
                        elif bias < 0 and c_prev >= s_prev and c_now < s_now:
                            b_pending = dict(side=-1, trigger=c5.low - p.tick, stop=c5.high,
                                             expires=bar_end + pd.Timedelta("10min"))

        can_trade = (open_tr is None and t < last_entry and n_trades < p.max_trades
                     and day_r > p.daily_stop_r and consec < p.max_consec_losses)

        # A: FVG retest + 1m engulfing
        if "A" in p.setups and fvg and can_trade and prev is not None:
            s = fvg["side"]
            if (s > 0 and bar.close < fvg["bottom"]) or (s < 0 and bar.close > fvg["top"]):
                fvg = None  # invalidated
            else:
                if (s > 0 and bar.low <= fvg["top"]) or (s < 0 and bar.high >= fvg["bottom"]):
                    fvg["touched"] = True
                engulf = (s > 0 and prev.close < prev.open and bar.close > bar.open
                          and bar.close >= prev.open and bar.open <= prev.close) or \
                         (s < 0 and prev.close > prev.open and bar.close < bar.open
                          and bar.close <= prev.open and bar.open >= prev.close)
                if fvg["touched"] and engulf:
                    entry = bar.close + (spread if s > 0 else 0)
                    stop = fvg["bottom"] - p.tick if s > 0 else fvg["top"] + p.tick
                    tr = Trade("A", s, t, entry, stop, entry + s * p.target_r * abs(entry - stop))
                    if p.min_risk <= tr.risk <= p.max_risk and s * (entry - stop) > 0:
                        open_tr, n_trades, a_done, fvg = tr, n_trades + 1, True, None
                        prev = bar
                        continue

        # C: liquidity sweep
        if "C" in p.setups and can_trade and not np.isnan(atr1.get(t, np.nan)):
            rng = bar.high - bar.low
            if rng >= p.sweep_speed_mult * atr1[t]:
                for name, lvl in levels.items():
                    for s in (1, -1):
                        key = (name, s)
                        if key in used_levels or c_losses[s] >= 3:
                            continue
                        swept = (s > 0 and bar.low < lvl < bar.close) or (s < 0 and bar.high > lvl > bar.close)
                        if not swept:
                            continue
                        entry = bar.close + (spread if s > 0 else 0)
                        stop = (bar.low - p.sweep_stop_buffer) if s > 0 else (bar.high + p.sweep_stop_buffer)
                        tr = Trade("C", s, t, entry, stop, entry + s * p.target_r * abs(entry - stop),
                                   level=name, with_bias=(bias == 0 or bias == s))
                        used_levels.add(key)
                        if p.min_risk <= tr.risk <= p.max_risk:
                            open_tr, n_trades = tr, n_trades + 1
                            break
                    if open_tr is not None:
                        break
        prev = bar

    if open_tr is not None:  # session data ended
        last = session.iloc[-1]
        close_trade(open_tr, last.name, last.close)
        open_tr.notes = "data end"
        day_r += open_tr.r
        trades.append(open_tr)
    for x in trades:
        x.session = session_name
    return trades, day_r


# ---------------------------------------------------------------- reporting
def stats(rs: pd.Series) -> dict:
    if rs.empty:
        return dict(trades=0)
    eq = rs.cumsum()
    wins, losses = rs[rs > 0], rs[rs < 0]
    return dict(
        trades=len(rs),
        win_rate=f"{(rs > 0).mean():.0%}",
        avg_R=round(rs.mean(), 3),
        total_R=round(rs.sum(), 1),
        profit_factor=round(wins.sum() / -losses.sum(), 2) if len(losses) else np.inf,
        max_dd_R=round((eq - eq.cummax()).min(), 1),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--server-tz", default="NY+7",
                    help="MT5 server clock: NY+7 for XM and other GMT+2/+3 servers (default), UTC for Exness")
    ap.add_argument("--instrument", default="custom", choices=sorted(PRESETS),
                    help="preset: ustec / us500 (index track) or xauusd (gold track)")
    ap.add_argument("--point", type=float, default=None, help="symbol point size (Specification > Digits)")
    ap.add_argument("--spread", type=float, default=None, help="fixed spread in points (overrides CSV)")
    ap.add_argument("--tick", type=float, default=None, help="price increment for stop-entries (default = point)")
    ap.add_argument("--target-r", type=float, default=2.0)
    ap.add_argument("--no-partial", action="store_true", help="disable 50%% at 1R + breakeven")
    ap.add_argument("--setups", default="ABC")
    ap.add_argument("--sessions", default=None, help="comma list of: " + ", ".join(SESSIONS))
    ap.add_argument("--sweep-mult", type=float, default=2.0)
    ap.add_argument("--min-risk", type=float, default=None, help="price units")
    ap.add_argument("--max-risk", type=float, default=None, help="price units")
    ap.add_argument("--sweep-buffer", type=float, default=None, help="C: stop distance beyond sweep extreme")
    ap.add_argument("--account", type=float, default=10000)
    ap.add_argument("--risk-pct", type=float, default=1.0)
    ap.add_argument("--out", type=Path, default=None, help="trades CSV output path")
    a = ap.parse_args()
    preset = PRESETS[a.instrument]
    for k in ("point", "sessions", "min_risk", "max_risk", "sweep_buffer"):
        if getattr(a, k) is None:
            setattr(a, k, preset[k])
    print(f"Instrument preset: {a.instrument}  point={a.point}  sessions={a.sessions}  "
          f"risk range={a.min_risk}-{a.max_risk}  daily levels={preset['daily_ref']}")

    p = Params(target_r=a.target_r, partial=not a.no_partial, setups=a.setups.upper(),
               sweep_speed_mult=a.sweep_mult, min_risk=a.min_risk, max_risk=a.max_risk,
               sweep_stop_buffer=a.sweep_buffer,
               tick=a.tick if a.tick else a.point)

    df = load_mt5(a.csv, a.server_tz, a.point, a.spread)
    print(f"Loaded {len(df):,} bars  {df.index[0]} -> {df.index[-1]} (New York time)")
    print(f"Median spread: {df.spread.median():.4g} price units")
    check_clock(df, a.instrument)
    five = resample(df, "5min")
    five["sma20"] = five.close.rolling(20).mean()
    tr_range = pd.concat([df.high - df.low, (df.high - df.close.shift()).abs(),
                          (df.low - df.close.shift()).abs()], axis=1).max(axis=1)
    atr1 = tr_range.rolling(20).mean().shift(1)  # ATR known before the bar

    # --- build the session calendar, grouped into trading days (a trading day starts 18:00 New York)
    wanted = [x.strip().lower() for x in a.sessions.split(",") if x.strip()]
    for w in wanted:
        if w not in SESSIONS:
            sys.exit(f"Unknown session {w!r}; choose from {', '.join(SESSIONS)}")
    first, last = df.index[0], df.index[-1]
    opens = []
    for name in wanted:
        tz, t_open = SESSIONS[name]
        for d in pd.date_range(first.tz_convert(tz).date() - pd.Timedelta("1D"),
                               last.tz_convert(tz).date() + pd.Timedelta("1D"), freq="D"):
            if d.weekday() >= 5:
                continue
            ts = pd.Timestamp.combine(d.date(), t_open).tz_localize(tz).tz_convert(NY)
            if first <= ts and ts + pd.Timedelta(minutes=p.flat_after) <= last:
                opens.append((ts, name))
    opens.sort()

    # previous-day high/low: NY cash session (indices) or full 18:00-18:00 trading day (gold)
    if preset["daily_ref"] == "rth":
        rth = df.between_time("09:30", "15:59")
        rth_daily = rth.groupby(rth.index.normalize()).agg(high=("high", "max"), low=("low", "min"),
                                                           close=("close", "last"), n=("close", "size"))
        rth_daily = rth_daily[rth_daily.n > 60]
        rth_daily.index = rth_daily.index + pd.Timedelta("16h")       # known after 16:00
    else:
        key = (df.index + pd.Timedelta("6h")).normalize()
        rth_daily = df.groupby(key).agg(high=("high", "max"), low=("low", "min"), n=("close", "size"))
        rth_daily = rth_daily[rth_daily.n > 300]
        rth_daily.index = rth_daily.index + pd.Timedelta("18h")       # known at the 18:00 roll

    all_trades: list[Trade] = []
    day_r, cur_day = 0.0, None
    for ts, name in opens:
        trading_day = (ts + pd.Timedelta("6h")).normalize()
        if trading_day != cur_day:
            cur_day, day_r = trading_day, 0.0
        prior = rth_daily[rth_daily.index <= ts]
        on = df[(df.index >= trading_day - pd.Timedelta("6h")) & (df.index < ts)]
        ctx = {
            "PDH": prior.high.iloc[-1] if len(prior) else None,
            "PDL": prior.low.iloc[-1] if len(prior) else None,
            "ONH": on.high.max() if len(on) >= 30 else None,
            "ONL": on.low.min() if len(on) >= 30 else None,
        }
        # half-gap: midpoint of previous cash close and today's cash open (index track, NY session only)
        if name == "ny" and preset["daily_ref"] == "rth" and len(prior) and ts in df.index:
            ctx["HG"] = (prior.close.iloc[-1] + df.at[ts, "open"]) / 2
        tr, day_r = run_session(df, ts, ctx, five, p, atr1, day_r, name)
        for x in tr:
            x.trading_day = trading_day.date()
        all_trades += tr

    if not all_trades:
        print("No trades generated. Check the time zone (--server-tz) and that the data covers the session opens.")
        return
    t = pd.DataFrame([vars(x) for x in all_trades])
    t["date"] = t.trading_day

    n_days = len({(ts + pd.Timedelta("6h")).normalize() for ts, _ in opens})
    print(f"\nSessions: {', '.join(wanted)}   trading days with trades: {t.date.nunique()} / {n_days}")
    rows = {"ALL": stats(t.r)}
    for s in "ABC":
        rows[f"Setup {s}"] = stats(t[t.setup == s].r)
    for ses in wanted:
        rows[f"{ses.upper()} session"] = stats(t[t.session == ses].r)
        for s in "ABC":
            rows[f"  {ses} / {s}"] = stats(t[(t.session == ses) & (t.setup == s)].r)
    if (t.setup == "C").any():
        c = t[t.setup == "C"]
        rows["C with bias"] = stats(c[c.with_bias].r)
        rows["C against bias"] = stats(c[~c.with_bias].r)
        for lv in sorted(c.level.unique()):
            rows[f"C @ {lv}"] = stats(c[c.level == lv].r)
    print(pd.DataFrame(rows).T.fillna("").to_string())

    risk_usd = a.account * a.risk_pct / 100
    print(f"\nAt ${risk_usd:,.0f} risk per trade ({a.risk_pct}% of ${a.account:,.0f}): "
          f"total ${t.r.sum() * risk_usd:,.0f}, max drawdown ${stats(t.r)['max_dd_R'] * risk_usd:,.0f}")
    print(f"Avg risk per trade in price: A={t[t.setup=='A'].risk.mean():.2f} "
          f"B={t[t.setup=='B'].risk.mean():.2f} C={t[t.setup=='C'].risk.mean():.2f}")

    out = a.out or a.csv.with_name(a.csv.stem + "_trades.csv")
    t.to_csv(out, index=False)
    print(f"Trades written to {out}")


if __name__ == "__main__":
    main()
