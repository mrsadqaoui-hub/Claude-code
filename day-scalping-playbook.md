# Day Scalping Playbook — synthesized from 10 YouTube channels

> Research notes, not financial advice. Every rule below needs to be backtested and sim-traded by you before real money touches it.

## 1. Sources and how deep each was analyzed

| Channel | Market / style | Core idea | Depth | Credibility |
|---|---|---|---|---|
| **Trader Tom** (Tom Hougaard) | Index CFDs (NASDAQ, Dow, FTSE), US open | No indicators. 5m bars: fade the *failed* push a few points beyond the prior bar's high/low. Add only to winners, cut losers in seconds. | Transcript | **High** – shows real-account statements, includes losing trades |
| **Futures Scalper** (@fspfutures) | NQ, 1m | Liquidity-sweep reversal: buy the *speed candle* that runs stops below a key low; 10 pt stop, 10–30 pt targets; stop after 3 failed tries | Transcript | Medium – concrete rules, prop-firm affiliate focus |
| **Dennis Anthony White** (@deeanthonytrades) | NQ / MNQ, 5m | 20 SMA "reason-why candle": a candle closes across the 20 SMA → enter on break of that candle, stop at its other extreme. Trade only the first 2 hours. | Transcript | Medium – simple, honest about drawdown; sells Discord |
| **Patrick Wieland** | NQ, ES, stocks | 15-minute Opening Range Breakout (ORB); no trades inside the range; size by stop distance; also 9/21 EMA, tick charts | Transcript | Medium – long track record, sells course |
| **Trade with Pat** | Forex, gold, NQ | 9:30 15m ORB + filters: need *displacement*, retest of FVG/demand, engulfing candle, respect HTF S/R | Transcript | Low–Med – good filters, but "81 % win rate" claims unverified; sells robot/VIP |
| **Day Trading with Matt** | ES/SPY, NQ, stocks | Act **only at levels** where options hedging concentrates volume ("hedge pressure", monthly hedge pressure, **half-gap**). Nothing in between. The S&P leads the Nasdaq. | Transcript (platform tutorial) | Low–Med – the levels come from a paid platform, but the "only act at levels" and half-gap ideas are free to use |
| **Stock Sniper Trading** | NAS100, gold, US30 (MT4) | Top-down (daily → 1h → 5m → 1m entry). Supply/demand zones. **Double-bottom false break + engulfing** at demand, RSI divergence as confluence. Scales in 3 orders, targets the prior higher-timeframe supply. | Transcript | Low–Med – sound structure; trades 10 lots per order, which is aggressive sizing |
| **StockTigerLive** | NQ futures, prop firm | Pullbacks to **VWAP** with limit orders; scales up to ~11 contracts; stop to breakeven after the push | Transcript (live clip) | Low – no stated rules, mostly live commentary |
| **Ultimate Scalper (Reece Cadaval)** | NQ / ES, 1m and 5m | Proprietary arrow signal, then enter on **break of the signal candle's high/low**; stop at his "backdoor" line; target **VWAP** or the next line; re-enters the same idea 2–3 times | Transcript | Low – the entry is just setup B with a paid arrow. Inflates results with "if you had 10 funded accounts…". |
| **XAUUSD Julia** | Gold (MT4) | Sells a $249 gold EA: dual take-profit, ADX / chop / Bollinger filters, **built-in martingale option**. Needs **DLL imports + web requests to a license server**. | Transcript (install video) | **Avoid** – no performance record, martingale option, and the DLL + web-request setup is a security risk on a funded account |

**What they agree on:**
- NQ/MNQ is the main instrument.
- The first 60–120 min after the 9:30 ET open has the best edge.
- Lunch is chop, so they sit it out.
- Price levels beat indicator soup. Do nothing in the space between levels (Matt, Stock Sniper).
- Stops are small and fixed.
- They take quick partial profits.
- Psychology and sizing matter more than the setup.

---

## 2. The combined system

**Instrument:** MNQ first (≈$2/pt), and NQ only once you're consistent over 40+ trades. The same logic works on ES/MES, and on gold during the NY session with adjusted point values.

### 2.1 Pre-market (by 9:15 ET)
1. Mark these levels: **previous-day high/low, overnight (Globex) high/low, pre-market high/low**, and obvious **1h support/resistance**.
2. Check the economic calendar. If there's a red-folder release at 10:00, ignore the 9:45–10:00 candle and don't hold through the release.
3. Write down your daily max loss (see §3) before the open.

### 2.2 Bias: the 15-minute opening range (Patrick Wieland / Trade with Pat)
- OR = high and low of the **9:30–9:45 ET** candle.
- **No trades inside the OR.** This one rule removes most open-chop losses.
- Bias is set by the **first 5-minute *close*** outside the OR:
  - Close above OR high → longs only.
  - Close below OR low → shorts only.

### 2.3 The key filter: breakout vs. fakeout
This combines the breakout channels (Patrick, Pat) with the fade channels (Tom, FSP), which otherwise contradict each other:

| What price does at a level (OR edge, ON H/L, PDH/PDL) | Read | Play |
|---|---|---|
| 5m candle **closes** beyond the level with a large body, small wicks, and ideally 3+ same-color candles or an FVG (**displacement**) | Real breakout | Setup A or B *with* the break |
| Price **wicks** beyond the level on a fast "speed candle", then **closes back inside** | Liquidity sweep / fakeout | Setup C *against* the poke |
| Slow grind through the level with overlapping candles | No information | Don't trade it |

### 2.3b Extra filters from the last 5 channels
- **Half-gap level** (Day Trading with Matt): the midpoint between the previous NY close and today's 09:30 open. Treat it as one more key level for setups C and A. Gaps often stall or reverse there.
- **S&P leads the Nasdaq** (Matt): before an NQ/USTEC long, check that ES/US500 isn't making a lower low. If the two disagree, skip or halve size.
- **VWAP as magnet and target** (StockTigerLive, Reece Cadaval): if VWAP sits between entry and the 2R target, take the first partial at VWAP instead of at 1R.
- **Fresh hourly candles** (Stock Sniper): 10:00 and 10:30 NY bring new volatility. Don't enter in the last 1–2 minutes before them.
- **Double-bottom false break** (Stock Sniper): the W-shaped version of setup C. Price makes a second low that pokes under the first, then an engulfing candle closes back above. RSI making a higher low while price makes a lower low is optional confluence.

### 2.4 Setups (only 3, all defined in advance)

**Setup A: ORB displacement pullback** (Trade with Pat)
1. Bias is set and the break showed displacement.
2. Wait for price to come back into the **FVG** or the base of the impulse (demand/supply).
3. Entry: a **bullish/bearish engulfing** candle closes inside that zone (1m or 5m).
4. Stop: beyond the zone / FVG midline.
5. Target: next marked level, or 2R if nothing is in the way. At the first minor level, take 20–30 % off and move the stop to breakeven.

**Setup B: 20 SMA reason-why candle** (Dennis Anthony White)
1. On 5m, in the bias direction only, a candle **closes across the 20 SMA**. That's the signal candle.
2. Entry: stop order 1 tick beyond the signal candle's low (shorts) or high (longs). It must trigger within the next 2 candles, or the setup is cancelled.
3. Stop: the other extreme of the signal candle. Expect drawdown and don't widen the stop.
4. Target: 1.5–2R, then trail.

**Setup C: Liquidity sweep reversal** (Futures Scalper + Trader Tom)
1. Price runs a marked level (ON low, PDL, OR low, or the prior 5m bar's low) on a **speed candle**: a fast 10–20 pt move.
2. Price closes back inside / reclaims the level. Tom's version: price trades a couple of points beyond the prior 5m bar's extreme, then fails.
3. Entry: **market order**. Don't lose the fill over 1–2 ticks.
4. Stop: about 10 pts NQ beyond the sweep extreme.
5. Targets: scale out at 10 / 20 / 30 pts and trail the last piece.
6. If it hasn't worked within 30–60 s, scratch it.
7. **3 strikes:** after 3 failed sweep entries in the same direction, the market is trending. Stop fading and wait for consolidation.
8. A counter-trend sweep (against the OR bias) needs a higher-timeframe level behind it.

### 2.5 Trading window
- **9:45 – 11:30 ET**: main window, with most trades before 10:30.
- 11:30 – 14:00: no trading (lunch chop).
- 15:00 – 16:00: optional, only with A-quality setups.

**Other sessions.** The same rules apply to the **Asia (Tokyo 09:00)** and **London (08:00)** opens: 15-min OR, then a 105-min entry window, flat 150 min after the open. Each session has its own trade-count and loss-streak limits, but the **−2R daily stop is shared** across a trading day (18:00–18:00 New York). Index CFDs like USTEC are thin in Asia, so spread costs a bigger share of each trade. Check each session's backtest separately before trading it.

### 2.6 Two tracks: indices and gold
The setups (A, B, C) and risk rules are the same. What changes is *when* and *how big*:

| | **Track 1: Nasdaq + S&P** (USTEC, US500) | **Track 2: Gold** (XAUUSD) |
|---|---|---|
| Main session | **NY 09:30** open (OR 09:30–09:45) | **COMEX 08:20 NY** open (OR 08:20–08:35, which contains the 08:30 data release) |
| Second session | London 08:00 (optional, thinner for US indices) | **London 08:00**, a genuine gold session |
| Avoid | Asia (thin, wide spread relative to range) | Asia; NY 09:30 while a COMEX trade is still open |
| "Previous day" levels | NY cash session 09:30–16:00 high/low | Full 24h trading day (18:00–18:00 NY) high/low |
| Typical stop | USTEC 10–25 pts, US500 2–6 pts | 1.5–5 $ (150–500 points on a 2-decimal quote) |
| Best setup fit (channels) | ORB + 20 SMA (Patrick, Dee), sweeps at the open (FSP, Tom) | Liquidity sweeps of the Asia range at London open; zone-to-zone (Stock Sniper, Trade with Pat gold videos) |
| Extra risk | CPI/FOMC days: no trades until 30 min after the release | Gold spikes on USD news (CPI, NFP, FOMC) and geopolitics, and spreads widen then. Halve size or skip. |
| Correlation | USTEC and US500 move together, so count them as **one** position | Often moves opposite the USD; don't stack with index trades for "diversification" without checking |

**One account, two tracks:** the −2R daily stop covers **both** tracks combined, not each one.

Backtest each track separately, using M1 exports from XM MT5 (symbols US100Cash, US500Cash, GOLD):
```
python3 backtest/backtest.py US100Cash_M1.csv --instrument ustec
python3 backtest/backtest.py US500Cash_M1.csv --instrument us500
python3 backtest/backtest.py GOLD_M1.csv      --instrument xauusd
```
The default server clock is XM's (GMT+2 / GMT+3, i.e. New York + 7h). For an Exness export, add `--server-tz UTC`. The script prints a clock check: if it says WRONG TIME ZONE, the sessions are misaligned and the results are meaningless.

---

## 3. Risk rules (the part that actually decides the outcome)
- **Risk per trade:** 0.5–1 % of the account, or of the prop-firm trailing drawdown. Size from the stop distance, never a fixed contract count (Patrick Wieland).
- **Daily stop:** −2R **or** 3 consecutive losses. The day is over either way (FSP's three-strikes rule).
- **Max 4 trades/day.**
- **Daily goal:** at +3R, stop or trade only with house money at half size.
- **Add only to winners, never to losers** (Trader Tom).
- **No revenge re-entries** after a stop-out. Wait for a fresh setup that meets all the rules (FSP's "tilt" story).
- **Costs:** use a broker/feed with tight, fixed spreads and low commission. Scalping profit lives inside the spread (Trader Tom).
- **Prop firms:** know the trailing-drawdown mechanics before trading the evaluation.

---

## 4. Process
1. **Judge in blocks of 20–40 trades**, not single days. Don't change the system mid-block (Dennis Anthony White).
2. **Nightly review:** print or screenshot the day and ask "where was the A-setup, and did I take it?" (Trader Tom).
3. Journal every trade: setup (A/B/C), time, R result, rule followed (Y/N), and emotion.
4. Track win rate and average R **per setup**. Cut the setup that's negative after 40 trades.

## 5. What to ignore
- Robots/EAs and "AI" signal indicators sold by the channel (XAUUSD Julia, Ultimate Scalper, paid Rocket Scooter tools). None of them showed verifiable live results.
- **Any EA that needs "Allow DLL imports" plus web requests to an unknown server.** That gives outside code control of your terminal and account. Julia Scalper requires both, and also ships a martingale mode (doubling down on losers), which is the classic way gold EAs blow accounts.
- **P&L multiplied by accounts** ("if you had 10 funded accounts that's $5,000"). Copy-trading multiplies losses by the same factor.
- Win-rate claims without published trade logs ("81 %", "+20,988 % ROI").
- Prop-firm payout interviews. They're survivorship-biased marketing.

---

## 6. Pre-market checklist (copy into your journal)
```
[ ] Levels marked: PDH ____ PDL ____ ONH ____ ONL ____ PMH ____ PML ____
[ ] HTF (1h) S/R: ____________
[ ] News today / times: ____________
[ ] Max loss today ($): ____  Risk per trade ($): ____  Contracts per 10pt stop: ____
[ ] 9:45 OR high ____ low ____   Bias after first 5m close: LONG / SHORT / NONE
[ ] Setups allowed today: A  B  C
[ ] I stop at -2R or 3 losses. I stop at 11:30.
```
