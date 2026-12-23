# MatFinOg (Mattia/Matteo Conti): strategy review

Research notes, 22 Dec 2026. Not financial advice. Bot: see `bot/`.

**Correction:** the first version measured the "down day" from 9:00 instead of 9:30 New York, which made the
overnight results look better (NQ +$104,195, PF 1.42). The figures below are corrected.

**Update 23 Dec 2026:** see section 6 for the best setup found so far.

**Coverage on 22 Dec:** 3 of 17 long videos read as full transcripts (ORB, overnight, intraday bias), plus the written
summary of his ChartFanatics episode. The other 14 long videos were not read, and of ~850 Shorts only the titles of
the 50 most viewed. His backtests are his own claims; no trade log or live track record was seen.

## 1. Opening range breakout (ORB), Nasdaq futures, long only
Rules: range 9:30-10:00 ET; 5m close above the high = buy; stop at range low; target 1R (page: test 1R-2R);
time exit 15:00 ET (page: ~15:30); one trade a day; size so each trade risks the same dollars.

| Version (his backtest, 2021 to ~May 2026, 1 NQ unless noted) | Net profit | Max drawdown | Profit/DD |
|---|---|---|---|
| Base, with delta filter (846 trades, ~58% wins, PF 1.33) | ~$182,000 | ~$25,300 (17.6%) | ~7.2 |
| No delta filter | ~$170,000 | ~$26,500 | ~6.4 |
| Volatility-sized | ~$317,000 | not stated (~$36-37k implied) | ~8.7 |

He says: shorts add nothing; profit per trade is much smaller back to 2015.
Our check: exact rule on MNQ, last 60 days only: 25 long trades, +$2,556, DD $1,965 (t=1.2, proves nothing).
60-minute-range variant on QQQ since Jan 2024 (NOT his exact rule): long side about zero (-0.01R a trade, 332 trades).

## 2. Overnight drift, Nasdaq futures, long only
Rules: buy 18:00 ET, sell 04:00 ET, only if that day's 9:30-16:00 session closed down. No stop.

| Version (his backtest, 2021-mid 2026, 1 NQ, after costs) | Trades | Net | Win | PF |
|---|---|---|---|---|
| Overnight range breakout | 521 | ~$57,000 | 53% | 1.27 |
| Every night | 1,424 | ~$141,000 | n/a | n/a |
| Only after down days | 628 | ~$137,000 | 58% | 1.39 |

He gives **no drawdown** for any of these.

Our check, Aug 2024-Dec 2026, Yahoo hourly, $15 (NQ) / $17 (ES) round-trip cost, 1 contract:

| | Trades | Net | Win | PF | Max DD (closed trades) |
|---|---|---|---|---|---|
| NQ after down days | 271 | +$75,295 | 60% | 1.27 | $20,730 |
| NQ after up days | 307 | +$21,525 | 51% | 1.07 | $51,805 |
| NQ every night | 578 | +$96,820 | 55% | 1.17 | $63,865 |
| ES after down days | 272 | +$54,701 | 59% | 1.49 | $11,816 |

- NQ after down days: worst night -$15,080. Without the best 5 nights: $31,255.
- Worst unrealised loss across all nights: -$20,780 NQ.
- 1 MNQ after down days ($3 cost): +$7,123, DD $2,137. Bootstrap of one year: ~19% chance of a losing year,
  median DD ~$2,600, 5% chance of DD above ~$5,500, ~53% chance of DD above $2,500.
- The NQ result is not statistically significant (t = 1.4).
- Emergency stop (2 points cost): 1% to 2.5% stops cut total return from 14.6% to 6-12% of position value;
  a 3% stop was hit twice in 271 trades and kept 13.9%.
- Longer history (QQQ close to next open, a proxy): the down-day filter added nothing in 2010-2020.
- NY Fed, 1 Jul 2026, "The Disappearing Overnight Drift": the 2-3am ET return averaged about zero since 2021.

## 3. VWAP trend (1m): long above session VWAP, short below, exit on recross. No results given; not tested.
## 4. PEAD (stocks): beat + positive reaction, buy next open, hold ~60 days, 1-2% each. No results on the page; not tested.
## 5. Hour-of-day bias (ES): his own demo looked good in sample and was weak out of sample. Do not trade.

## 6. Update, 23 Dec 2026: seven more setups
Read in full: gold, Turtle trend, "$500k funded" and prop challenge videos. Read in large part: two IQCapital interviews
(auto-made transcripts). Now 7 of 17 long videos. All tests below are ours, on Yahoo data.

| Setup | Test | Result |
|---|---|---|
| **Overnight bias** | Exact rules, 50 sessions | 18 trades, +0.47R each, PF 1.88; trading against it loses |
| **Overnight bias** | Hourly proxy, Aug 2024-Dec 2026 | 172 trades, 51% wins, PF 1.53, +0.12R each, worst run -8R |
| Drift VWAP pullback ("golden ticket") | Exact, 50 sessions | 181 trades, 68% wins, PF 1.18, t=1.1 |
| Vault break | Exact, 50 sessions | 48 trades, PF 0.79, loses |
| VWAP + ADX | Exact, 20 sessions of 1-min data | 8 trades, no conclusion |
| Turtle trend 60m (2xATR read as a trailing stop) | NQ, ES, gold, 2.4 years | PF 1.16, 0.93, 1.13; drawdowns $60,000+ |
| Gold 4h spring | 2.4 years | PF 0.99-1.21 depending on where the 4h bars start; he would not trade it either |
| Noise bands (hourly variant) | 2.4 years, QQQ | PF 1.25, t=1.1, mostly in the first half |

Overnight bias evidence:
- Proxy = 60-minute instead of 15-minute opening range, no ADX filter, his stop, target and exit, 0.02% cost.
- For: shuffling the signal across days matched the real result in 0.7% of 150 shuffles.
- Against: on the S&P 500 the signal adds nothing (PF 1.12; 47% of shuffles did as well). About 9 setups were tried, so
  one good-looking result is partly expected. R by year: 2024 +14.8, 2025 +0.6, 2026 +5.8.
- Doubling the cost to 0.04% cuts PF to 1.36. Correlation with the overnight drift strategy: -0.03.
- His claim: 53% wins, profitable long and short. In the live video this setup did not trigger that day.
- Prop firms: he quotes ~39% pass odds per challenge for his three-strategy mix. He also says the golden ticket is
  unlikely to make money on your own capital.

## 7. Independent check and more setups, 23 Dec 2026 (later)
- The Algovibes channel rebuilt 21 of his strategies with costs. **Overnight bias since 2020: PF 1.5, 53% wins, $236,000 on
  one contract, every year positive, better than all of 1,000 random-entry versions.** His claim was PF 1.4, 53%, ~$200,000.
  We read a transcript; we have not seen the code or trades. That channel sells its code. No drawdown was given.
- Same source: overnight range breakout PF 1.29, but it lost in 2021 and 2022. Golden ticket: 63.5% wins, 43% challenge pass
  rate (his: 49.8%). Vault break $131,000 against $107,000 for simply buying daily at the same time. His improved
  Valentini ORB made ~40% less than he showed. "70% continuation after CPI" measured 47%.
- A second channel tested the 1-minute VWAP flip (671% claim): fees left 33% on Nasdaq, nothing on the S&P 500.
- Our overnight range breakout test: hourly approximation, 2.4 years, 177 trades, PF 1.26, max DD $18,185, but -0.01R a
  trade. Exact rule, last 60 days: 18 trades, PF 0.82. Not worth a bot.
- ChartFanatics podcast (four paper-based ideas): market intraday momentum/ORB, VWAP flip, post-earnings drift (small and
  mid caps, ~60 days, needs earnings data we lack), overnight drift. No new Nasdaq setup beyond those tested.

## 8. Overnight bias on gold futures, 23 Dec 2026
Our tests, 1 GC contract, $25 round-trip cost. **No edge found: do not run the Nasdaq bot on gold.**

| Test | Trades | Win | PF | Net | Max DD |
|---|---|---|---|---|---|
| Exact rules, 09:30 open, ~60 days | 18 | 50% | 0.77 | -$4,473 | $6,159 |
| Same, 08:20 gold open | 20 | 60% | 1.71 | +$10,312 | $11,768 |
| Hourly approximation, 08:00 open, 2.4 years | 208 | 45% | 0.99 | -$1,486 | $39,616 |
| Hourly approximation, 09:00 open, 2.4 years | 146 | 45% | 0.70 | -$30,516 | $32,959 |

The 08:20 result is 20 trades, lost money in its second half, and the longer 08:00 test does not support it.
The hourly method is rough: the same method with a 09:00 open gives only PF 1.09 on Nasdaq.
Best gold candidate so far: Turtle trend, 60 minutes, long only, PF 1.40, +$105,000, max DD $31,000 per contract, but all of
the profit came in the second half of a gold bull market.
Replaying the MT5 bot with realistic fills cut that to PF 1.15 (+$499 per ounce, 247 trades): the edge is very sensitive to cost.

## Sources
- https://sozai.app/transcript/matteo-conti-didnt-like-my-video-tested-everything/ , https://sozai.app/transcript/matteo-conti-vwap-strategy-backtested/ , https://sozai.app/transcript/institutional-scalping-strategies-market-makers-secret/
- https://www.youtube.com/watch?v=mUeDgNf84o0 , https://www.youtube.com/watch?v=rNC90QEgp-Q , https://www.youtube.com/watch?v=_p0sQu9wsnk , https://www.youtube.com/watch?v=Ipyf-0HYVUg
- https://sozai.app/transcript/hedge-fund-manager-cracks-prop-trading/ , https://sozai.app/transcript/market-maker-golden-ticket-vwap-strategy/
- https://www.youtube.com/watch?v=wm6XQFw1GHI , https://www.youtube.com/watch?v=ueVIjmC9glg , https://www.youtube.com/watch?v=WUh7nIIRo9g
- https://www.chartfanatics.com/strategies/institutional-strategy-development-framework
- https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ (read via search extracts)
- https://www.mql5.com/en/blogs/post/776235 (ORB replication, read via search extracts)
