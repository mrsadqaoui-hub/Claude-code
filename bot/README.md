# Demo bots for MT5 / XM (US100Cash and GOLD)

| Bot | Trades | Attach to |
|---|---|---|
| **OvernightBias** (main) | Long or short, 17:00-22:30 server time | US100Cash chart, any timeframe |
| **OvernightDrift** | Long only, 01:00-11:00 server time | A second US100Cash chart |
| **GoldTrend** (weak, experimental) | Long only, any hour, holds overnight and weekends | GOLD chart, any timeframe |

## Quick start (Windows laptop)
1. Install MT5 from XM and log in once to a **demo** account (hedging). Then close MT5.
2. Unzip the whole folder and double-click **START-HERE.cmd**. It copies and compiles the three bots and backtests them on
   US100Cash and GOLD from 2020 to today with a 10,000 USD deposit. It places no live trades and does not log in for you.
3. Send me **SEND-ME-THIS.zip**, which it makes next to it. It holds the reports and compile logs.
4. After we have read the report: open MT5, open a US100Cash chart, turn on **Algo Trading**, drag OvernightBias onto it.
   The chart's top-left corner should say `running, waiting for 17:00 server time`.

If the symbol has another name, run in PowerShell: `powershell -ExecutionPolicy Bypass -File setup.ps1 -Symbol NAME -GoldSymbol NAME`.
The backtest uses 1-minute prices. A run that hits the 10% drawdown lock stops trading from there on; the report will show it.

Each has its own ID, so they can run together on a hedging account. The two loss limits in each bot watch the whole account.
Install and backtest OvernightBias exactly like OvernightDrift below.

## GoldTrend
On finished 1-hour bars: last close above the 200-bar average, then buy when price reaches the 40-bar high. Stop 2 x ATR(14),
raised after each close, never lowered. No target. It risks 0.25% a trade (`InpRiskPct`), not 0.5%: in our replay 0.5% hit the 10% loss lock.

Replay of the bot on Yahoo gold futures, Aug 2024-Dec 2026, $0.30 spread, about $0.25 of slippage: 247 trades, 35% wins,
**PF 1.15**, +4.3% at 0.25% risk, worst drop 6.6%, 2024 negative. Swap of $0.50 a night per ounce cuts PF to 1.12. This is a
weak result in a strong gold bull market. The broker-side stop works with the laptop off, but it is only raised while MT5 is running.
Tests: `python3 bot/test/run_gold.py GOLD_HOURLY.json`.

## OvernightBias
New York time: range 01:00-09:30; 09:30 open in the top third = longs only, bottom third = shorts only, middle = no trade.
Enter after the first 15-minute close beyond the 09:30-09:45 range in that direction with ADX above 20.
Stop 0.3 x the 15-day average daily range, target 3 x the stop, exit 15:30. One trade a day.

| Setting | Default | Meaning |
|---|---|---|
| InpRiskPct | 0.5 | % of balance lost if the stop is hit (max 2) |
| InpStopAtr / InpTargetR | 0.3 / 3.0 | Stop and target, his values |
| InpMinAdx | 20 | Trend filter (0 = off) |
| InpDailyLossPct / InpMaxDrawdownPct | 3 / 10 | Stop for the day / lock the bot |
| InpMaxSpread | 5.0 | No entry above this spread, in index points |

It skips US holidays and early closes. It does not avoid news. The laptop must be on and online from 17:00 to 22:30 server
time. Tests: `python3 bot/test/run_bias.py NQ_HOURLY.json QQQ_DAILY.json`.

---

# OvernightDrift: MT5 demo bot

Buys US100Cash at 18:00 New York (01:00 XM server time) if the last full cash session closed down.
Sells at 04:00 New York (11:00 server). One trade a day, long only. Not financial advice.

## Install on your laptop
1. Log MT5 in to an **XM demo account** (hedging).
2. MT5: **File > Open Data Folder**, then open `MQL5/Experts` and copy `OvernightDrift.mq5` there.
3. Press **F4** (MetaEditor), open the file, press **F7**. It should say **0 errors**. If not, send me the messages.
4. In MT5 open a **US100Cash** chart, turn on **Algo Trading**, and drag OvernightDrift from the Navigator onto it.
   In the Common tab, tick **Allow Algo Trading**.
5. The chart's top-left corner should say `running, waiting for 01:00 server time`.

## Backtest it first (Strategy Tester, Ctrl+R)
Expert OvernightDrift, symbol US100Cash, M5, the longest period available, modelling **Every tick based on real ticks**,
your demo balance as the deposit. Save the report and send it to me. The clock check is off in the tester, so confirm that
trades open at 01:00 and close at 11:00.

## Keep the laptop on
The timed exit needs MT5 running, online and awake from 01:00 to 11:00 server time. If it is off, only the emergency stop
protects the trade; the bot sells as soon as MT5 is back, and overnight swap may be charged.

## Settings
| Setting | Default | Meaning |
|---|---|---|
| InpRiskPct | 1.0 | % of balance lost if the emergency stop is hit (max 2) |
| InpStopPct | 3.0 | Emergency stop, % below entry. A gap can fill worse |
| InpDailyLossPct | 3.0 | Closes the trade and stops for the day |
| InpMaxDrawdownPct | 10.0 | Closes the trade and locks the bot. Unlock with InpResetPeak |
| InpMaxSpread | 5.0 | No entry above this spread, in index points |
| InpEntryWindowMin | 30 | How long after 01:00 it may still enter |
| InpDemoOnly | true | Refuses real accounts |

The two loss limits watch the whole account. Losses from your other trades, and withdrawals, count towards them.

## Tests
`python3 bot/test/run.py NQ_HOURLY.json` (needs g++, pandas, numpy) runs the bot's source against a simulated broker.
It checks the code's behaviour. It is not a MetaTrader compile and does not measure profit on XM prices.
