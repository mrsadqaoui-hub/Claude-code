# TradingView scripts (Pine v6)

| Script | Chart | Timeframe | Trades |
|---|---|---|---|
| `overnight-bias.pine` | Nasdaq futures `MNQ1!` (or `NQ1!`) | 15 minutes | Long or short, about 09:45-15:30 New York, one a day |
| `gold-trend.pine` | Gold futures `MGC1!` (or `GC1!`) | 1 hour | Long only, holds overnight and over weekends |

Do not use the overnight bias on gold: our tests found no edge there.

## Add a script
1. Open the chart and set the timeframe above.
2. Open **Pine Editor**, paste the whole script, **Save**, **Add to chart**.
3. Open **Strategy Tester** for the past trades. New trades are simulated as bars close while the script stays on the chart.
4. For messages, create an alert on the strategy and put `{{strategy.order.alert_message}}` in the message box.
   Enter those trades by hand in **Paper Trading**; to our knowledge a script cannot place paper orders itself.

Costs are set for micro contracts: $0.75 a side plus 1 tick of slippage. For NQ or GC, change them under Properties.
Free data may be delayed, so hand-entered fills can differ. Neither script skips holidays or news.

## Checks done
Run offline in an open-source Pine engine, never in TradingView itself, on Yahoo futures data and before costs.
- Overnight bias: 18 of 18 trades identical to our Python version. The daily-range line was fed in, not tested.
- Gold trend: 228 trades against 222 in Python, 211 at the same time. The gaps come from trades that enter and stop in the
  same hour, where the two assume a different price path. After $3.50 a trade on MGC: +$9,654 (PF 1.35) against +$10,488 (PF 1.40).
  Those runs fill exactly at the breakout price. With $0.30 spread and about $0.25 of slippage, the MT5 version of the same
  rules drops to PF 1.15, so expect less than TradingView shows.
