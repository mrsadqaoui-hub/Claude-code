# 30-minute Opening Range Breakout: Nasdaq 100 (NQ / USTEC)

**Source:** Chart Fanatics with Matteo Conti, a former institutional market maker, in *"If You Only Watch One AI Trading Video Make It This (Ex Market Maker)"* (20 Dec 2026, https://youtu.be/tjwA25Hi2qs). The idea comes from the academic paper *Market Intraday Momentum*: the first 30 minutes of the cash session show an imbalance, and the rest of the day tends to keep moving in that direction.

> Research notes, not financial advice. All numbers below are the video's, **before commissions and slippage**, on NQ futures (Rithmic data, MultiCharts). Re-test on your own data with `backtest/orb30_backtest.py` before risking money.

---

## 1. The rules

| | Rule |
|---|---|
| Instrument | NQ (Nasdaq 100 futures). MNQ or the USTEC CFD track it. |
| Timeframe | 5-minute bars |
| Opening range (OR) | High and low of **09:30–10:00 New York** (08:30–09:00 Chicago), i.e. the first six 5m bars |
| Entry | **Long** at market as soon as a 5m bar **closes above the OR high** |
| Stop loss | **OR low** |
| Take profit | entry + **RR × (entry − stop)** |
| Time exit | close at **16:30 New York** (15:30 Chicago) if neither stop nor target was hit. The first version used 15:00 NY. |
| Trades/day | **1**. Once a trade has been taken, no more that day. |
| Direction | **Long only** |
| Size | 1 contract fixed. Can be swapped for fixed-$ risk or volatility sizing. |
| Overnight | Never. Flat before the close (prop-firm rule, and it avoids the overnight gap). |

### Chosen parameters (optimized in-sample 2021–2024)
| Goal | RR | Exit (NY) | Why |
|---|---|---|---|
| **Prop-firm challenge** (video's final pick) | **0.75** | 16:30 | High win rate (~60 %+) maximizes the chance of passing. Matteo: "RR below 1 with win rate above 60 % maximizes pass probability." |
| Max net profit / own capital | 1.25 | 16:30 | Best net profit in-sample; avg trade $167 |
| Original rule | 1.0 | 15:00 | Starting point before optimization |

The exit-time test (11:00 → 15:30 Chicago, 30-min steps) was **monotonic**: the later the exit, the better. Holding a fixed number of bars was worse; 5 bars lost money.

---

## 2. Results shown in the video (NQ, 1 contract, no costs)

| | Avg trade | Profit factor | Win % |
|---|---|---|---|
| In-sample 2021–2024, RR 1.0, hold 75 bars | — | 1.22 | 57 % |
| **In-sample 2021–2024, RR 0.75, exit 15:30 CT** | **~$150** | **1.23** | **61 %** |
| **Out-of-sample 2025–2026, same settings** | **$207** | **1.22** | **58.4 %** |
| Long + short, in-sample | $93 | 1.13 | 58 % |

- In- and out-of-sample stats are close, so the strategy isn't obviously overfit.
- **The out-of-sample equity curve ends in a sizable current drawdown (late 2026).** Matteo: keep monitoring. If it keeps falling, the edge may be broken.
- **The short leg adds nothing.** Net profit came almost entirely from longs. Adding shorts gave ~400 more trades, a lower PF and a deeper drawdown. Reason: the market's positive drift, and buyers keep pushing after an imbalance longer than sellers do.
- **Prop-firm simulation:** a Monte Carlo on the out-of-sample trades gave a **~28 % pass rate** per challenge, so about 3 of every 10 pass.
- Video's tradability rule: on NQ, the **avg trade must be ≥ $80 before costs**. Real costs are about $5 commission plus about $5 slippage per round trip, so $10 in total.

---

## 3. How he built and validated it (the process to copy)

1. **Split the data first:** in-sample 2021–2024 for building and tuning, out-of-sample 2025–2026 to check it. Never tune on out-of-sample.
2. **Build iteratively with AI** (ChatGPT/Claude), one piece at a time, saving a checkpoint version each time:
   - V1: entry only, exit after N bars, max 1 trade/day. Check on the chart that trades open where they should.
   - V2: add stop at the OR low and target at RR, with **RR as an input**.
   - V3: replace the bar exit with a **time exit as an input**.
   - V4 (test): mirror the logic for shorts, one trade per day in either direction.
3. **Optimize one input at a time** in-sample: hold bars 5–100, then exit time, then RR 0.25–2.0.
4. **Judge with 3 metrics:** **average trade** (≈ expected value), **profit factor** (>2 excellent, ~1.2 OK), **% profitable** (most important for prop firms).
5. **Out-of-sample check:** those 3 metrics should stay close. If the avg trade drops from 150 to 50, or the PF collapses, it's overfit.
6. Export the trade list and run Monte Carlo/prop-challenge simulations, including sizing: Matteo asks whether 25 MNQ (= 2.5 NQ of exposure) would beat 1 NQ.
7. **Automate** on a VPS (~$50/month) near the exchange (Chicago) so it runs with your PC off.
8. **Trust it.** Don't move stops or targets by hand. Pause the strategy during a clearly directional equity drawdown, and redeploy as the curve recovers toward its high. Winners and losers cluster.

---

## 4. Bot implementation in this repo

| File | What it does |
|---|---|
| `backtest/orb30_backtest.py` | Backtests the rules on MT5 M1 exports (same format and loader as `backtest.py`). Prints in-sample / out-of-sample stats in the video's 3 metrics. `--optimize` runs the RR × exit-time grid on in-sample data only. `--shorts` adds the mirrored leg. |
| `tools/ORB30_EA.mq5` | MT5 Expert Advisor that trades the rules live. Default RR 0.75, exit 16:30 NY, long only, 1 trade/day. Fixed lots or risk-%. Spread filter. Restart-safe one-trade-per-day check. No DLLs, no web requests. |

### Fill assumptions (backtest)
- Signal = 5m bar close above the OR high. Fill = the next 1m bar's open on the **ask** (bid + spread).
- Stop and target are checked on 1m bars. If both are inside one bar, **the stop is counted first** (conservative).
- Time exit at the first bar at/after the exit time.

### Quick start
```bash
# 1. Export USTEC M1 history from MT5 with tools/ExportM1.mq5 (or Symbols > Bars > Export)
# 2. Rules as in the video (RR 0.75, exit 16:30 NY), split at 2025-01-01:
python3 backtest/orb30_backtest.py USTEC_M1.csv --usd-per-point 1 --cost 0
# 3. Tune on in-sample only:
python3 backtest/orb30_backtest.py USTEC_M1.csv --optimize
# 4. Does the short leg help on your data?
python3 backtest/orb30_backtest.py USTEC_M1.csv --shorts
```
Set `--usd-per-point` for your contract: NQ 20, MNQ 2. For a CFD, use the $ per 1.0 move for the lot size you trade (check the MT5 symbol Specification).
`--server-tz`: `NY+7` for XM and most GMT+2/+3 servers, `UTC` for Exness.

### EA setup
1. Copy `tools/ORB30_EA.mq5` to `MQL5/Experts/`, then compile it in MetaEditor.
2. **Strategy Tester first:** "Every tick based on real ticks", 2021 → today. Compare with the Python backtest.
3. Set `InpServerMinusNY` correctly: 7 for XM / NY-close servers. Check that the OR printed in the Journal matches 09:30–10:00 NY on the chart.
4. Run on demo for at least 20–40 trades, then live on a VPS.

---

## 5. Caveats before trading it with money
- **CFD vs. futures:** USTEC spreads and swap differ from NQ. A $150 avg trade on NQ is only ~7.5 points, so a 1–3 point spread eats a real share of the edge. Run the backtest with your broker's actual spread.
- **The edge is small:** PF 1.22, and it leans on the market's upward drift ("positive beta"). In a bear market, expect worse.
- **A drawdown was in progress at recording time.** Check how 2026 looks on your data.
- **Entry cutoff:** the video never says when entries stop. By default, the bot can still enter late in the day. Late entries have little time to reach the target and mostly exit on time. Test `--last-entry 12:00` or similar *in-sample*.
- **Wide OR days** mean a big stop and (with fixed size) big $ risk. Use risk-% sizing in the EA, or test `--max-or`.
- **Ads in the video** (Apex, NinjaTrader, TradeZella) are sponsorships, not part of the strategy.
