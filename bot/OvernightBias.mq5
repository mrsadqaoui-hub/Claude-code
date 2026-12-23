//+------------------------------------------------------------------+
//| OvernightBias.mq5 - Nasdaq overnight-bias breakout bot (MT5 / XM)  |
//|                                                                    |
//| Rules (M. Conti, IQCapital interview), New York time:              |
//|  1. Range = high/low from 01:00 to 09:30.                          |
//|  2. 09:30 open in the top third: longs only. Bottom third: shorts  |
//|     only. Middle: no trade.                                        |
//|  3. First 15-min close beyond the 09:30-09:45 range in that        |
//|     direction, with ADX(14, 15 min) above 20: enter at next bar.   |
//|  4. Stop 0.3 x average daily range (15 days), target 3 x the stop, |
//|     exit 15:30. One trade a day.                                   |
//| XM's server clock is New York + 7h.                                |
//|                                                                    |
//| DEMO ONLY by default. The timed exit needs MT5 running and online; |
//| stop and target sit at the broker and work without it.             |
//+------------------------------------------------------------------+
#property copyright "Research project - not financial advice"
#property version   "1.00"
#include <Trade/Trade.mqh>

input double InpRiskPct        = 0.5;    // Risk per trade, % of balance (max 2)
input double InpStopAtr        = 0.3;    // Stop, x average daily range
input double InpTargetR        = 3.0;    // Target, x the stop
input double InpMinAdx         = 20.0;   // Minimum ADX (0 = filter off)
input double InpDailyLossPct   = 3.0;    // Close and stop for the day at this equity loss, %
input double InpMaxDrawdownPct = 10.0;   // Close and stop for good at this fall from peak equity, %
input double InpMaxSpread      = 5.0;    // Max spread at entry, index points
input bool   InpDemoOnly       = true;   // Refuse to trade on a real account
input bool   InpResetPeak      = false;  // Reset the drawdown lock (set true once, then back to false)
input long   InpMagic          = 20261223; // ID of this bot's trades

const int DAY_SEC    = 86400;
const int NIGHT_FROM = 28800;            // 08:00 server = 01:00 New York
const int CASH_OPEN  = 59400;            // 16:30 server = 09:30 New York
const int OR_END     = 60300;            // 16:45 server = 09:45 New York
const int EXIT_SEC   = 81000;            // 22:30 server = 15:30 New York
const int BAR        = 900;
const int ENTRY_WAIT = 300;              // seconds after a bar close in which entry is allowed
const int ATR_DAYS   = 15;
const int ADX_LEN    = 14;
const int RETRY_SEC  = 5;
const int MAX_FAILS  = 10;

CTrade   trade;
datetime g_lastTry=0;
datetime g_skipDay=0;
datetime g_failDay=0;
int      g_fails=0;
string   g_status="";

datetime DayStart(const datetime t) { return t-(t%DAY_SEC); }

void Status(const string s)
  {
   if(s==g_status) return;
   g_status=s;
   Print("OvernightBias: ",s);
   Comment("OvernightBias: ",s);
  }

string Key(const string name)
  {
   return StringFormat("ONB_%I64d_%I64d_%s",AccountInfoInteger(ACCOUNT_LOGIN),InpMagic,name);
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

//--- n-th given weekday (0=Sunday) of a month, as day start; n=5 means the last one
datetime NthWeekday(const int year,const int month,const int weekday,const int nth)
  {
   MqlDateTime d;
   datetime first=NthSunday(year,month,1);
   TimeToStruct(first,d);
   datetime t=first+weekday*DAY_SEC;
   if(d.day+weekday>7) t-=7*DAY_SEC;
   t+=7*(nth-1)*DAY_SEC;
   TimeToStruct(t,d);
   if(d.mon!=month) t-=7*DAY_SEC;
   return t;
  }

//--- US stock market closed or closing early. Good Friday has no 09:30 bar, so it is skipped anyway
bool UsHoliday(const datetime day)
  {
   MqlDateTime d;
   TimeToStruct(day,d);
   if(d.day_of_week==0 || d.day_of_week==6) return true;
   if(day==NthWeekday(d.year,1,1,3) || day==NthWeekday(d.year,2,1,3) || day==NthWeekday(d.year,5,1,5) ||
      day==NthWeekday(d.year,9,1,1) || day==NthWeekday(d.year,11,4,4) || day==NthWeekday(d.year,11,4,4)+DAY_SEC) return true;
   for(int k=-1;k<=1;k++)                            // fixed dates, moved off weekends
     {
      MqlDateTime h;
      TimeToStruct(day+k*DAY_SEC,h);
      bool fixed=(h.mon==1 && h.day==1) || (h.mon==6 && h.day==19) || (h.mon==7 && h.day==4) || (h.mon==12 && h.day==25);
      if(!fixed) continue;
      if(k==0) return true;
      if(k==1 && h.day_of_week==6 && h.mon!=1) return true;   // Saturday holiday, closed on Friday
      if(k==-1 && h.day_of_week==0) return true;              // Sunday holiday, closed on Monday
     }
   return (d.mon==7 && d.day==3) || (d.mon==12 && d.day==24); // early closes
  }

//--- average true range of the last 15 finished days; 0 = not available
double DailyRange(const datetime today)
  {
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_D1,0,ATR_DAYS+3,r);
   int last=n-1;
   while(last>=0 && r[last].time>=today) last--;
   if(last<ATR_DAYS || today-r[last].time>5*DAY_SEC) return 0;
   double sum=0;
   for(int i=last-ATR_DAYS+1;i<=last;i++)
      sum+=MathMax(r[i].high,r[i-1].close)-MathMin(r[i].low,r[i-1].close);
   return sum/ATR_DAYS;
  }

//--- 1 = longs only, -1 = shorts only, 0 = middle third, -2 = price history incomplete
int Bias(const datetime today)
  {
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M5,0,300,r);
   double hi=0,lo=0,open=0;
   int bars=0;
   for(int i=0;i<n;i++)
     {
      long tod=(long)r[i].time-(long)today;
      if(tod>=NIGHT_FROM && tod<CASH_OPEN)
        {
         if(bars==0 || r[i].high>hi) hi=r[i].high;
         if(bars==0 || r[i].low<lo)  lo=r[i].low;
         bars++;
        }
      if(tod==CASH_OPEN) open=r[i].open;
     }
   if(bars<95 || open<=0 || hi<=lo) return -2;
   double place=(open-lo)/(hi-lo);
   if(place>2.0/3.0) return 1;
   if(place<1.0/3.0) return -1;
   return 0;
  }

//--- open time of the first 15-min bar today that gave the entry signal; 0 = none yet, -1 = no data
long SignalBar(const datetime today,const datetime currentBar,const int side)
  {
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_M15,0,1200,r);
   if(n<300) return -1;
   double tr=0,up=0,dn=0,adx=0,orHigh=0,orLow=0;
   double a=1.0/ADX_LEN;
   for(int i=1;i<n;i++)
     {
      if(r[i].time>=currentBar) break;               // finished bars only
      double u=r[i].high-r[i-1].high;
      double d=r[i-1].low-r[i].low;
      double range=MathMax(r[i].high,r[i-1].close)-MathMin(r[i].low,r[i-1].close);
      tr+=a*(range-tr);                              // Wilder smoothing
      up+=a*(((u>d && u>0) ? u : 0)-up);
      dn+=a*(((d>u && d>0) ? d : 0)-dn);
      double dx=(up+dn>0) ? 100.0*MathAbs(up-dn)/(up+dn) : 0;
      adx+=a*(dx-adx);
      if(r[i].time==today+CASH_OPEN) { orHigh=r[i].high; orLow=r[i].low; }
      if(r[i].time<today+OR_END) continue;
      if(orHigh<=0) return -1;
      bool broke=(side>0) ? r[i].close>orHigh : r[i].close<orLow;
      if(broke && (InpMinAdx<=0 || adx>InpMinAdx)) return (long)r[i].time;
     }
   return 0;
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

//--- lots so that the stop loses about InpRiskPct; 0 = do not trade
double LotsFor(const ENUM_ORDER_TYPE type,const double price,const double sl)
  {
   double profit=0;
   if(!OrderCalcProfit(type,_Symbol,1.0,price,sl,profit) || profit>=0) return 0;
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
   if(!OrderCalcMargin(type,_Symbol,lots,price,margin)) return 0;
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
   if(tod<OR_END+BAR || tod>=EXIT_SEC || tod%BAR>=ENTRY_WAIT) return;
   if(g_skipDay==today || now-g_lastTry<RETRY_SEC) return;
   g_lastTry=now;
   if(g_failDay!=today) { g_failDay=today; g_fails=0; }

   int entered=EnteredToday(now);
   if(entered<0) return;
   if(entered==1) { g_skipDay=today; return; }
   if(!ClockOk()) { Status("BLOCKED: server clock is not New York + 7h, or this PC's clock is wrong"); return; }
   if(UsHoliday(today)) { g_skipDay=today; Status("no trade today: US holiday or early close"); return; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING && PositionSelect(_Symbol))
     { Status("skip: netting account already holds this symbol"); return; }

   int side=Bias(today);
   if(side==-2) { Status("waiting: today's price history is incomplete"); return; }
   if(side==0)  { g_skipDay=today; Status("no trade today: opened in the middle third"); return; }
   double range=DailyRange(today);
   if(range<=0) { Status("waiting: daily price history is incomplete"); return; }
   datetime bar=now-(now%BAR);
   long signal=SignalBar(today,bar,side);
   if(signal<0) { Status("waiting: 15-minute price history is incomplete"); return; }
   if(signal==0) { Status((side>0) ? "bias LONG, waiting for a breakout" : "bias SHORT, waiting for a breakdown"); return; }
   if(signal!=(long)bar-BAR) { g_skipDay=today; Status("no trade today: today's signal was missed, not chasing it"); return; }

   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(ask<=0 || bid<=0) return;
   if(ask-bid>InpMaxSpread) { Status(StringFormat("waiting: spread above limit of %.1f",InpMaxSpread)); return; }
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double price=(side>0) ? ask : bid;
   double stop=InpStopAtr*range;
   double sl=NormalizeDouble(price-side*stop,digits);
   double tp=NormalizeDouble(price+side*stop*InpTargetR,digits);
   double lots=LotsFor((side>0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL,price,sl);
   if(lots<=0) return;

   bool sent=(side>0) ? trade.Buy(lots,_Symbol,0.0,sl,tp,"OvernightBias") : trade.Sell(lots,_Symbol,0.0,sl,tp,"OvernightBias");
   uint code=trade.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED))
     {
      g_skipDay=today;
      Status(StringFormat("%s %.2f lots, stop %.2f, target %.2f",(side>0) ? "bought" : "sold",lots,sl,tp));
      return;
     }
   g_fails++;
   Status(StringFormat("order rejected (code %d), attempt %d",(int)code,g_fails));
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
      if(blocked)                             ClosePosition(ticket,now,why);
      else if(now>=DayStart(opened)+EXIT_SEC) ClosePosition(ticket,now,"15:30 New York exit");
      else if(sl<=0)                          ClosePosition(ticket,now,"position has no stop");
      return;
     }
   if(blocked) { Status("BLOCKED: "+why); return; }
   TryEntry(now);
  }

int OnInit()
  {
   if(InpDemoOnly && MQLInfoInteger(MQL_TESTER)==0 && AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
     { Alert("OvernightBias: this is not a demo account. Bot stopped."); return INIT_FAILED; }
   if(InpRiskPct<=0 || InpRiskPct>2 || InpStopAtr<=0 || InpStopAtr>2 || InpTargetR<=0 || InpDailyLossPct<=0 ||
      InpMaxDrawdownPct<=0 || InpMaxSpread<=0)
     { Alert("OvernightBias: invalid settings."); return INIT_PARAMETERS_INCORRECT; }
   if(StringFind(_Symbol,"100")<0 && StringFind(_Symbol,"USTEC")<0)
     { Alert("OvernightBias: attach me to the Nasdaq chart (US100Cash on XM)."); return INIT_FAILED; }
   if(InpResetPeak) { GlobalVariableDel(Key("peak")); GlobalVariableDel(Key("lock")); }
   g_lastTry=0; g_skipDay=0; g_failDay=0; g_fails=0; g_status="";
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(500);
   if(!EventSetTimer(1)) return INIT_FAILED;
   Status(ClockOk() ? "running, waiting for 17:00 server time" : "WARNING: server clock is not New York + 7h");
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTick()  { Run(); }
void OnTimer() { Run(); }
//+------------------------------------------------------------------+
