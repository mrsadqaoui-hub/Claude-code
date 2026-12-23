//+------------------------------------------------------------------+
//| GoldTrend.mq5 - gold trend bot, buys only (MT5 / XM, symbol GOLD)  |
//|                                                                    |
//| Turtle-style rules (idea: M. Conti; trailing stop is our reading), |
//| all on finished 1-hour bars:                                       |
//|  1. Last close above the 200-bar average.                          |
//|  2. Buy when price reaches the highest high of the last 40 bars.   |
//|  3. Stop 2 x ATR(14) below entry, raised after each close to       |
//|     close - 2 x ATR. It is never lowered. No target.               |
//| Holds overnight and over weekends, so swap is charged and a gap    |
//| can fill the stop worse.                                           |
//|                                                                    |
//| DEMO ONLY by default. The stop sits at the broker, but raising it  |
//| needs MT5 running and online.                                      |
//+------------------------------------------------------------------+
#property copyright "Research project - not financial advice"
#property version   "1.00"
#include <Trade/Trade.mqh>

input double InpRiskPct        = 0.25;   // Risk per trade, % of balance (max 2)
input double InpStopAtr        = 2.0;    // Stop, x ATR
input double InpMaxChaseAtr    = 1.0;    // No entry further than this above the breakout, x ATR
input double InpDailyLossPct   = 3.0;    // Close and stop for the day at this equity loss, %
input double InpMaxDrawdownPct = 10.0;   // Close and stop for good at this fall from peak equity, %
input double InpMaxSpread      = 1.0;    // Max spread at entry, dollars per ounce
input bool   InpDemoOnly       = true;   // Refuse to trade on a real account
input bool   InpResetPeak      = false;  // Reset the drawdown lock (set true once, then back to false)
input long   InpMagic          = 20261224; // ID of this bot's trades

const int DAY_SEC   = 86400;
const int BAR       = 3600;
const int TREND_LEN = 200;
const int BREAK_LEN = 40;
const int ATR_LEN   = 14;
const int RETRY_SEC = 5;
const int MAX_FAILS = 10;

CTrade   trade;
datetime g_lastTry=0;
datetime g_failBar=0;
int      g_fails=0;
string   g_status="";
datetime g_levelBar=0;      // hour the values below belong to
datetime g_lastBar=0;       // last finished bar
double   g_close=0,g_trend=0,g_top=0,g_atr=0;

datetime DayStart(const datetime t) { return t-(t%DAY_SEC); }
datetime BarStart(const datetime t) { return t-(t%BAR); }

void Status(const string s)
  {
   if(s==g_status) return;
   g_status=s;
   Print("GoldTrend: ",s);
   Comment("GoldTrend: ",s);
  }

string Key(const string name)
  {
   return StringFormat("GTR_%I64d_%I64d_%s",AccountInfoInteger(ACCOUNT_LOGIN),InpMagic,name);
  }

//--- trend, breakout level and ATR from finished 1-hour bars; false = not enough history
bool Levels(const datetime now)
  {
   datetime bar=BarStart(now);
   if(g_levelBar==bar) return true;
   MqlRates r[];
   int n=CopyRates(_Symbol,PERIOD_H1,0,TREND_LEN+5,r);
   int last=n-1;
   while(last>=0 && r[last].time>=bar) last--;
   if(last<TREND_LEN-1 || bar-r[last].time>5*DAY_SEC) return false;
   double sum=0,top=0,tr=0;
   for(int i=last-TREND_LEN+1;i<=last;i++) sum+=r[i].close;
   for(int i=last-BREAK_LEN+1;i<=last;i++) top=MathMax(top,r[i].high);
   for(int i=last-ATR_LEN+1;i<=last;i++) tr+=MathMax(r[i].high,r[i-1].close)-MathMin(r[i].low,r[i-1].close);
   if(tr<=0) return false;
   g_close=r[last].close;
   g_lastBar=r[last].time;
   g_trend=sum/TREND_LEN;
   g_top=top;
   g_atr=tr/ATR_LEN;
   g_levelBar=bar;
   return true;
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

//--- 1 = already entered in this hour, 0 = not yet, -1 = history unavailable
int EnteredThisBar(const datetime now)
  {
   if(!HistorySelect(BarStart(now),now+DAY_SEC)) return -1;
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

//--- raise the stop to last close - 2 x ATR, once the entry bar has closed
void Trail(const ulong ticket,const datetime opened,const double sl,const datetime now)
  {
   if(!Levels(now) || g_lastBar<BarStart(opened)) return;
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double want=NormalizeDouble(g_close-InpStopAtr*g_atr,digits);
   if(want<sl+0.005) return;
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(bid<=0) return;
   if(bid<=want) { ClosePosition(ticket,now,"price is below the trailing stop"); return; }
   if(now-g_lastTry<RETRY_SEC) return;
   g_lastTry=now;
   bool sent=trade.PositionModify(ticket,want,0.0);
   uint code=trade.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_PLACED)) Status(StringFormat("holding, stop raised to %.2f",want));
   else Status(StringFormat("STOP NOT RAISED (code %d), retrying",(int)code));
  }

void TryEntry(const datetime now)
  {
   if(!Levels(now)) { Status("waiting: 1-hour price history is incomplete"); return; }
   if(g_close<=g_trend) { Status("no trade: price is below the 200-hour average"); return; }
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   if(ask<=0 || bid<=0) return;
   if(ask<g_top) { Status(StringFormat("waiting to buy at %.2f",g_top)); return; }
   datetime bar=BarStart(now);
   if(now-g_lastTry<RETRY_SEC) return;
   g_lastTry=now;
   if(g_failBar!=bar) { g_failBar=bar; g_fails=0; }
   if(g_fails>=MAX_FAILS) return;
   if(EnteredThisBar(now)!=0) return;
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING && PositionSelect(_Symbol))
     { Status("skip: netting account already holds this symbol"); return; }
   if(ask-g_top>InpMaxChaseAtr*g_atr) { Status("skip: price is too far above the breakout"); return; }
   if(ask-bid>InpMaxSpread) { Status(StringFormat("waiting: spread above limit of %.2f",InpMaxSpread)); return; }
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double sl=NormalizeDouble(ask-InpStopAtr*g_atr,digits);
   double lots=LotsFor(ORDER_TYPE_BUY,ask,sl);
   if(lots<=0) return;
   bool sent=trade.Buy(lots,_Symbol,0.0,sl,0.0,"GoldTrend");
   uint code=trade.ResultRetcode();
   if(sent && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED))
     { Status(StringFormat("bought %.2f lots, stop %.2f",lots,sl)); return; }
   g_fails++;
   Status(StringFormat("order rejected (code %d), attempt %d",(int)code,g_fails));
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
      if(blocked)    ClosePosition(ticket,now,why);
      else if(sl<=0) ClosePosition(ticket,now,"position has no stop");
      else           Trail(ticket,opened,sl,now);
      return;
     }
   if(blocked) { Status("BLOCKED: "+why); return; }
   TryEntry(now);
  }

int OnInit()
  {
   if(InpDemoOnly && MQLInfoInteger(MQL_TESTER)==0 && AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)
     { Alert("GoldTrend: this is not a demo account. Bot stopped."); return INIT_FAILED; }
   if(InpRiskPct<=0 || InpRiskPct>2 || InpStopAtr<=0 || InpStopAtr>10 || InpMaxChaseAtr<=0 || InpDailyLossPct<=0 ||
      InpMaxDrawdownPct<=0 || InpMaxSpread<=0)
     { Alert("GoldTrend: invalid settings."); return INIT_PARAMETERS_INCORRECT; }
   if(StringFind(_Symbol,"GOLD")<0 && StringFind(_Symbol,"XAUUSD")<0)
     { Alert("GoldTrend: attach me to the gold chart (GOLD on XM)."); return INIT_FAILED; }
   if(InpResetPeak) { GlobalVariableDel(Key("peak")); GlobalVariableDel(Key("lock")); }
   g_lastTry=0; g_failBar=0; g_fails=0; g_levelBar=0; g_status="";
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(100);
   if(!EventSetTimer(1)) return INIT_FAILED;
   Status("running");
   return INIT_SUCCEEDED;
  }

void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTick()  { Run(); }
void OnTimer() { Run(); }
//+------------------------------------------------------------------+
