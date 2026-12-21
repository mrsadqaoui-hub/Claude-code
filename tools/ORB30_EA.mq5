//+------------------------------------------------------------------+
//| ORB30_EA.mq5                                                      |
//| 30-minute Opening Range Breakout on the Nasdaq 100 (USTEC / NQ)   |
//| Rules: strategies/orb30-nasdaq.md                                 |
//|                                                                   |
//|  OR      09:30-10:00 New York, built from M1 bars                 |
//|  Entry   long at market when an M5 bar CLOSES above the OR high   |
//|  Stop    OR low                                                   |
//|  Target  entry + RR x risk  (RR 0.75 default)                     |
//|  Time    close at 16:30 New York if still open                    |
//|  Limit   1 trade per day. Optional mirrored short leg.            |
//|                                                                   |
//| Attach to any chart of the symbol. Test in the Strategy Tester    |
//| ("Every tick based on real ticks") and on demo before going live. |
//| No DLLs, no web requests.                                         |
//+------------------------------------------------------------------+
#property copyright "Research tool, not financial advice"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input double InpLots          = 0.10;   // Fixed lots (used when InpRiskPercent = 0)
input double InpRiskPercent   = 0.0;    // Risk % of balance per trade (0 = fixed lots)
input double InpRR            = 0.75;   // Reward-to-risk of the target
input int    InpExitHourNY    = 16;     // Time exit, New York hour
input int    InpExitMinuteNY  = 30;     // Time exit, New York minute
input bool   InpAllowShorts   = false;  // Add mirrored short leg (video: adds no edge)
input int    InpServerMinusNY = 7;      // Server clock minus New York, hours (XM and most GMT+2/+3 brokers: 7, UTC server: 4 in summer / 5 in winter)
input double InpMaxSpreadPts  = 300;    // Skip entry if spread is wider (points)
input double InpMinORWidth    = 0;      // Skip day if OR narrower than this (price units, 0 = off)
input double InpMaxORWidth    = 0;      // Skip day if OR wider than this (price units, 0 = off)
input long   InpMagic         = 300930; // Magic number

CTrade   trade;
datetime g_lastM5Bar   = 0;
datetime g_tradedNYDay = 0;   // NY midnight of the last day a trade was opened
datetime g_orNYDay     = 0;
double   g_orHigh      = 0, g_orLow = 0;
bool     g_orValid     = false;

datetime ToNY(datetime srv)  { return srv - InpServerMinusNY * 3600; }
datetime ToSrv(datetime ny)  { return ny + InpServerMinusNY * 3600; }
datetime NYDay(datetime ny)  { return ny - (ny % 86400); }

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(50);
   if(InpRR <= 0) { Print("RR must be > 0"); return INIT_PARAMETERS_INCORRECT; }
   PrintFormat("ORB30 ready on %s. Server-NY offset %d h. Exit %02d:%02d NY.",
               _Symbol, InpServerMinusNY, InpExitHourNY, InpExitMinuteNY);
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
bool HasPosition(long &type)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
      {
         type = PositionGetInteger(POSITION_TYPE);
         return true;
      }
   }
   return false;
}

// Survives EA/terminal restarts: was a position of ours opened today (NY day)?
bool TradedToday(datetime nyDay)
{
   if(!HistorySelect(ToSrv(nyDay), TimeCurrent() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong d = HistoryDealGetTicket(i);
      if(HistoryDealGetString(d, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(d, DEAL_MAGIC) == InpMagic
         && HistoryDealGetInteger(d, DEAL_ENTRY) == DEAL_ENTRY_IN)
         return true;
   }
   return false;
}

void ClosePositions()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         if(!trade.PositionClose(tk))
            PrintFormat("Time exit close failed: %d %s", trade.ResultRetcode(), trade.ResultComment());
   }
}

// Build the 09:30-10:00 NY range from M1 bars. Returns false if data is incomplete.
bool BuildOR(datetime nyDay)
{
   datetime from = ToSrv(nyDay + 9 * 3600 + 30 * 60);
   datetime to   = ToSrv(nyDay + 10 * 3600) - 1;
   MqlRates r[];
   int n = CopyRates(_Symbol, PERIOD_M1, from, to, r);
   if(n < 20) return false;               // holiday, half day or missing history
   double hi = r[0].high, lo = r[0].low;
   for(int i = 1; i < n; i++) { hi = MathMax(hi, r[i].high); lo = MathMin(lo, r[i].low); }
   g_orHigh = hi; g_orLow = lo;
   double w = hi - lo;
   if(InpMinORWidth > 0 && w < InpMinORWidth) return false;
   if(InpMaxORWidth > 0 && w > InpMaxORWidth) return false;
   return true;
}

double LotsFor(double riskPrice)
{
   double lots = InpLots;
   if(InpRiskPercent > 0)
   {
      double tickVal  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
      double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
      if(tickVal <= 0 || tickSize <= 0) return 0;
      double moneyPerLot = riskPrice / tickSize * tickVal;
      lots = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0 / moneyPerLot;
   }
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   lots = MathFloor(lots / step) * step;
   if(lots < vmin) return 0;               // risk too small for the minimum lot: skip, don't oversize
   return MathMin(lots, vmax);
}

//+------------------------------------------------------------------+
void OnTick()
{
   datetime nowNY  = ToNY(TimeCurrent());
   datetime today  = NYDay(nowNY);
   datetime exitNY = today + InpExitHourNY * 3600 + InpExitMinuteNY * 60;
   long ptype;
   bool inPos = HasPosition(ptype);

   // 1) time exit
   if(inPos && nowNY >= exitNY) { ClosePositions(); return; }

   // 2) act only once per new M5 bar (signal = the bar that just closed)
   datetime m5 = iTime(_Symbol, PERIOD_M5, 0);
   if(m5 == 0 || m5 == g_lastM5Bar) return;
   g_lastM5Bar = m5;

   if(inPos || g_tradedNYDay == today) return;
   if(TradedToday(today)) { g_tradedNYDay = today; return; }
   MqlDateTime dt; TimeToStruct(nowNY, dt);
   if(dt.day_of_week == 0 || dt.day_of_week == 6) return;

   datetime barCloseNY = ToNY(m5);           // close time of the bar at index 1
   if(barCloseNY <= today + 10 * 3600 || barCloseNY >= exitNY) return;

   if(g_orNYDay != today) { g_orNYDay = today; g_orValid = BuildOR(today); }
   if(!g_orValid) return;

   double c1 = iClose(_Symbol, PERIOD_M5, 1);
   int side = 0;
   if(c1 > g_orHigh) side = 1;
   else if(InpAllowShorts && c1 < g_orLow) side = -1;
   if(side == 0) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if((ask - bid) / _Point > InpMaxSpreadPts) { Print("Spread too wide, skipping signal bar"); return; }

   int    dg     = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double minDst = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double entry  = side > 0 ? ask : bid;
   double sl     = side > 0 ? g_orLow : g_orHigh;
   double risk   = side * (entry - sl);
   if(risk <= minDst) return;                 // price already back through the stop
   double tp     = entry + side * InpRR * risk;
   if(MathAbs(tp - entry) < minDst) return;

   double lots = LotsFor(risk);
   if(lots <= 0) { Print("Lot size below broker minimum for this risk, skipping"); g_tradedNYDay = today; return; }

   sl = NormalizeDouble(sl, dg); tp = NormalizeDouble(tp, dg);
   bool ok = side > 0 ? trade.Buy(lots, _Symbol, 0, sl, tp, "ORB30 long")
                      : trade.Sell(lots, _Symbol, 0, sl, tp, "ORB30 short");
   if(ok && (trade.ResultRetcode() == TRADE_RETCODE_DONE || trade.ResultRetcode() == TRADE_RETCODE_PLACED))
   {
      g_tradedNYDay = today;
      PrintFormat("ORB30 %s %.2f lots @ %.2f  SL %.2f  TP %.2f  (OR %.2f-%.2f)",
                  side > 0 ? "BUY" : "SELL", lots, entry, sl, tp, g_orLow, g_orHigh);
   }
   else
      PrintFormat("Order failed: %d %s", trade.ResultRetcode(), trade.ResultComment());
}
//+------------------------------------------------------------------+
