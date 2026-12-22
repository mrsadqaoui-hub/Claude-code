//+------------------------------------------------------------------+
//| OvernightDrift.mq5 - long-only overnight Nasdaq bot (MT5 / XM)     |
//|                                                                    |
//| Buys at 18:00 New York if the last full cash session (09:30-16:00) |
//| closed DOWN, and sells at 04:00 New York. One trade a day.         |
//| XM's server clock is New York + 7h, so: buy 01:00, sell 11:00.     |
//|                                                                    |
//| DEMO ONLY by default. The timed exit needs MT5 running and online; |
//| the emergency stop sits at the broker and works without it.        |
//+------------------------------------------------------------------+
#property copyright "Research project - not financial advice"
#property version   "1.00"
#include <Trade/Trade.mqh>

input double InpRiskPct        = 1.0;    // Risk per trade, % of balance (max 2)
input double InpStopPct        = 3.0;    // Emergency stop, % below entry
input double InpDailyLossPct   = 3.0;    // Close and stop for the day at this equity loss, %
input double InpMaxDrawdownPct = 10.0;   // Close and stop for good at this fall from peak equity, %
input double InpMaxSpread      = 5.0;    // Max spread at entry, index points
input int    InpEntryWindowMin = 30;     // Minutes after 01:00 server in which entry is allowed
input bool   InpDemoOnly       = true;   // Refuse to trade on a real account
input bool   InpResetPeak      = false;  // Reset the drawdown lock (set true once, then back to false)
input long   InpMagic          = 20261222; // ID of this bot's trades

const int DAY_SEC       = 86400;
const int ENTRY_SEC     = 3600;          // 01:00 server = 18:00 New York
const int EXIT_SEC      = 39600;         // 11:00 server = 04:00 New York
const int CASH_OPEN     = 59400;         // 16:30 server = 09:30 New York
const int CASH_CLOSE    = 82800;         // 23:00 server = 16:00 New York
const int MIN_CASH_BARS = 60;            // of 78 M5 bars; skips holidays and half days
const int MAX_SIGNAL_AGE_DAYS = 5;
const int RETRY_SEC     = 5;
const int MAX_FAILS     = 10;

CTrade   trade;
datetime g_lastTry=0;
datetime g_skipDay=0;       // no (more) entries on this server day
datetime g_failDay=0;
int      g_fails=0;
string   g_status="";

datetime DayStart(const datetime t) { return t-(t%DAY_SEC); }

void Status(const string s)
  {
   if(s==g_status) return;
   g_status=s;
   Print("OvernightDrift: ",s);
   Comment("OvernightDrift: ",s);
  }

string Key(const string name)
  {
   return StringFormat("OND_%I64d_%I64d_%s",AccountInfoInteger(ACCOUNT_LOGIN),InpMagic,name);
  }

//--- US daylight saving: 2nd Sunday of March 07:00 GMT to 1st Sunday of November 06:00 GMT
datetime NthSunday(const int year,const int month,const int nth)
  {
   MqlDateTime d;
   TimeToStruct(0,d);
   d.year=year; d.mon=month; d.day=1; d.hour=0; d.min=0; d.sec=0;
   datetime first=StructToTime(d);
   TimeToStruct(first,d);
   int add=(7-d.day_of_week)%7+7*(nth-1);
   return first+add*DAY_SEC;
  }

int NewYorkOffsetHours(const datetime gmt)
  {
   MqlDateTime d;
   TimeToStruct(gmt,d);
   datetime from=NthSunday(d.year,3,2)+7*3600;
   datetime to=NthSunday(d.year,11,1)+6*3600;
   return (gmt>=from && gmt<to) ? -4 : -5;
  }

bool ClockOk()
  {
   if(MQLInfoInteger(MQL_TESTER)!=0) return true;   // GMT is not simulated in the tester
   datetime gmt=TimeGMT();
   long diff=(long)TimeTradeServer()-(long)gmt;
   long want=(NewYorkOffsetHours(gmt)+7)*3600;
   long err=diff-want;
   if(err<0) err=-err;
   return err<900;
  }

//--- this bot's open position; true if found
bool FindPosition(ulong &ticket,datetime &opened,double &sl,double &openPrice)
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong t=PositionGetTicket(i);
      if(t==0) continue;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      if(PositionGetInteger(POSITION_MAGIC)!=InpMagic) continue;
      ticket=t;
      opened=(datetime)PositionGetInteger(POSITION_TIME);
      sl=PositionGetDouble(POSITION_SL);
      openPrice=PositionGetDouble(POSITION_PRICE_OPEN);
      return true;
     }
   return false;
  }

//--- 1 = already entered today, 0 = not yet, -1 = history unavailable
int EnteredToday(const datetime now)
  {
   if(!HistorySelect(DayStart(now),now+DAY_SEC)) return -1;
   for(int i=HistoryDealsTotal()-1;i>=0;i--)
     {
      ulong t=HistoryDealGetTicket(i);
      if(t==0) continue;
      if(HistoryDealGetString(t,DEAL_SYMBOL)!=_Symbol) continue;
      if(HistoryDealGetInteger(t,DEAL_MAGIC)!=InpMagic) continue;
      if(HistoryDealGetInteger(t,DEAL_ENTRY)==DEAL_ENTRY_IN) return 1;
     }
   return 0;
  }

//--- last full cash session: 1 = down, 0 = not down, -1 = not found
int LastSession(const datetime now,datetime &sessionDay)
  {
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M5,0,2500,r);     // oldest first
   if(n<=0) return -1;
   datetime today=DayStart(now);
   datetime day=0;
   int bars=0;
   datetime firstBar=0,lastBar=0;
   double sOpen=0,sClose=0;
   for(int i=n-1;i>=-1;i--)
     {
      datetime d=0;
      int tod=0;
      if(i>=0)
        {
         d=DayStart(r[i].time);
         tod=(int)(r[i].time-d);
         if(d>=today || tod<CASH_OPEN || tod>=CASH_CLOSE) continue;
        }
      if(d!=day)                                    // the previous candidate session is complete
        {
         if(bars>=MIN_CASH_BARS && firstBar-day<=CASH_OPEN+600 && lastBar-day>=CASH_CLOSE-900)
           {
            if(today-day>MAX_SIGNAL_AGE_DAYS*DAY_SEC) return -1;
            sessionDay=day;
            return (sClose<sOpen) ? 1 : 0;
           }
         day=d;
         bars=0;
        }
      if(i<0) break;
      if(bars==0) { sClose=r[i].close; lastBar=r[i].time; }
      sOpen=r[i].open;
      firstBar=r[i].time;
      bars++;
     }
   return -1;
  }

datetime PreviousWeekday(const datetime today)
  {
   datetime d=today-DAY_SEC;
   MqlDateTime s;
   for(int i=0;i<3;i++)
     {
      TimeToStruct(d,s);
      if(s.day_of_week!=0 && s.day_of_week!=6) break;
      d-=DAY_SEC;
     }
   return d;
  }

//--- lots so that the emergency stop loses about InpRiskPct; 0 = do not trade
double LotsFor(const double ask,const double sl)
  {
   double profit=0;
   if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,ask,sl,profit) || profit>=0) return 0;
   double money=MathMin(AccountInfoDouble(ACCOUNT_BALANCE),AccountInfoDouble(ACCOUNT_EQUITY))*InpRiskPct/100.0;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   double vmin=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double vmax=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(step<=0) return 0;
   double lots=MathFloor(money/(-profit)/step+1e-9)*step;     // always round down
   if(lots>vmax) lots=vmax;
   if(lots<vmin-1e-9)
     {
      Status(StringFormat("skip: balance too small. Minimum %.2f lots would risk %.2f, limit is %.2f",vmin,-profit*vmin,money));
      return 0;
     }
   double margin=0;
   if(!OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,lots,ask,margin)) return 0;
   if(margin>0.5*AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     { Status("skip: trade would use more than half of the free margin"); return 0; }
   return NormalizeDouble(lots,8);
  }

void ClosePosition(const ulong ticket,const datetime now,const string why)
  {
   if(now-g_lastTry<RETRY_SEC) return;
   g_lastTry=now;
   bool sent=trade.PositionClose(ticket);
   uint code=trade.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_PLACED)) Status("closed: "+why);
   else Status(StringFormat("CLOSE FAILED (code %d), retrying: %s",(int)code,why));
  }

//--- equity limits; true = trading blocked. Counts the whole account, not only this bot
bool RiskBlocked(const datetime now,string &why)
  {
   double eq=AccountInfoDouble(ACCOUNT_EQUITY);
   if(eq<=0) { why="no account data yet"; return true; }
   if(!GlobalVariableCheck(Key("peak")) || eq>GlobalVariableGet(Key("peak"))) GlobalVariableSet(Key("peak"),eq);
   double today=(double)DayStart(now);
   if(!GlobalVariableCheck(Key("day")) || GlobalVariableGet(Key("day"))!=today)
     {
      GlobalVariableSet(Key("day"),today);
      GlobalVariableSet(Key("dayeq"),eq);
      GlobalVariableSet(Key("daylock"),0);
     }
   if(eq<=GlobalVariableGet(Key("peak"))*(1.0-InpMaxDrawdownPct/100.0)) GlobalVariableSet(Key("lock"),1);
   if(eq<=GlobalVariableGet(Key("dayeq"))*(1.0-InpDailyLossPct/100.0))  GlobalVariableSet(Key("daylock"),1);
   if(GlobalVariableCheck(Key("lock")) && GlobalVariableGet(Key("lock"))>0)
     { why="max drawdown reached, bot is locked"; return true; }
   if(GlobalVariableGet(Key("daylock"))>0) { why="daily loss limit reached"; return true; }
   return false;
  }

void TryEntry(const datetime now)
  {
   datetime today=DayStart(now);
   int tod=(int)(now-today);
   if(tod<ENTRY_SEC || tod>=ENTRY_SEC+InpEntryWindowMin*60) return;
   if(g_skipDay==today || now-g_lastTry<RETRY_SEC) return;
   g_lastTry=now;
   if(g_failDay!=today) { g_failDay=today; g_fails=0; }

   int entered=EnteredToday(now);
   if(entered<0) return;
   if(entered==1) { g_skipDay=today; return; }
   if(!ClockOk()) { Status("BLOCKED: server clock is not New York + 7h, or this PC's clock is wrong"); return; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING && PositionSelect(_Symbol))
     { Status("skip: netting account already holds this symbol"); return; }

   datetime sessionDay=0;
   int signal=LastSession(now,sessionDay);
   // An older session than expected is either a holiday or price history still downloading: wait 10 min
   if((signal<0 || sessionDay<PreviousWeekday(today)) && tod<ENTRY_SEC+600)
     { Status("waiting: yesterday's session not in the price history yet"); return; }
   if(signal<0) { Status("no trade today: no full recent session found"); return; }
   if(signal==0)
     { Status("no trade today: last session closed up ("+TimeToString(sessionDay,TIME_DATE)+")"); g_skipDay=today; return; }

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(ask<=0 || bid<=0) return;
   if(ask-bid>InpMaxSpread) { Status(StringFormat("waiting: spread above limit of %.1f",InpMaxSpread)); return; }
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double sl=NormalizeDouble(ask*(1.0-InpStopPct/100.0),digits);
   double lots=LotsFor(ask,sl);
   if(lots<=0) return;

   bool sent=trade.Buy(lots,_Symbol,0.0,sl,0.0,"OvernightDrift");
   uint code=trade.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED))
     {
      g_skipDay=today;
      Status(StringFormat("bought %.2f lots, emergency stop %.2f",lots,sl));
      return;
     }
   g_fails++;
   Status(StringFormat("buy rejected (code %d), attempt %d",(int)code,g_fails));
   if(g_fails>=MAX_FAILS) { g_skipDay=today; Status("no trade today: too many rejected orders"); }
  }

void Run()
  {
   datetime now=TimeCurrent();
   if(now<=0) return;
   string why="";
   bool blocked=RiskBlocked(now,why);
   ulong ticket=0;
   datetime opened=0;
   double sl=0,price=0;
   if(FindPosition(ticket,opened,sl,price))
     {
      if(blocked)                                { ClosePosition(ticket,now,why); return; }
      if(now>=DayStart(opened)+EXIT_SEC)         { ClosePosition(ticket,now,"04:00 New York exit"); return; }
      if(sl<=0)                                  // never hold without the emergency stop
        {
         double want=NormalizeDouble(price*(1.0-InpStopPct/100.0),(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS));
         if(!trade.PositionModify(ticket,want,0.0) || trade.ResultRetcode()!=TRADE_RETCODE_DONE)
            ClosePosition(ticket,now,"could not set the emergency stop");
        }
      return;
     }
   if(blocked) { Status("BLOCKED: "+why); return; }
   TryEntry(now);
  }

int OnInit()
  {
   if(InpDemoOnly && MQLInfoInteger(MQL_TESTER)==0 && AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
     { Alert("OvernightDrift: this is not a demo account. Bot stopped."); return INIT_FAILED; }
   if(InpRiskPct<=0 || InpRiskPct>2 || InpStopPct<=0 || InpStopPct>=20 || InpDailyLossPct<=0 ||
      InpMaxDrawdownPct<=0 || InpMaxSpread<=0 || InpEntryWindowMin<1 || InpEntryWindowMin>120)
     { Alert("OvernightDrift: invalid settings."); return INIT_PARAMETERS_INCORRECT; }
   if(StringFind(_Symbol,"100")<0 && StringFind(_Symbol,"USTEC")<0)
     { Alert("OvernightDrift: attach me to the Nasdaq chart (US100Cash on XM)."); return INIT_FAILED; }
   if(InpResetPeak) { GlobalVariableDel(Key("peak")); GlobalVariableDel(Key("lock")); }
   g_lastTry=0; g_skipDay=0; g_failDay=0; g_fails=0; g_status="";
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(500);
   if(!EventSetTimer(1)) return INIT_FAILED;
   Status(ClockOk() ? "running, waiting for 01:00 server time" : "WARNING: server clock is not New York + 7h");
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTick()  { Run(); }
void OnTimer() { Run(); }
//+------------------------------------------------------------------+
