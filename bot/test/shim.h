// Minimal MQL5 look-alike + simulated broker, so the real bot source can run on Linux.
#pragma once
#include <string>
#include <vector>
#include <map>
#include <cmath>
#include <ctime>
#include <cstdio>
#include <iostream>
#include <sstream>
#include <algorithm>
typedef long long datetime; typedef unsigned long long ulong_; typedef unsigned int uint; typedef std::string string;
#define ulong ulong_
#define long long long
struct MqlRates{datetime time;double open,high,low,close;};
struct MqlDateTime{int year,mon,day,hour,min,sec,day_of_week,day_of_year;};
enum{ACCOUNT_LOGIN,ACCOUNT_BALANCE,ACCOUNT_EQUITY,ACCOUNT_MARGIN_FREE,ACCOUNT_MARGIN_MODE,ACCOUNT_TRADE_MODE,MQL_TESTER,POSITION_SYMBOL,POSITION_MAGIC,POSITION_TIME,POSITION_SL,POSITION_PRICE_OPEN,DEAL_SYMBOL,DEAL_MAGIC,DEAL_ENTRY,SYMBOL_VOLUME_STEP,SYMBOL_VOLUME_MIN,SYMBOL_VOLUME_MAX,SYMBOL_ASK,SYMBOL_BID,SYMBOL_DIGITS,PERIOD_M5=300,PERIOD_M15=900,PERIOD_H1=3600,PERIOD_D1=86400,TIME_DATE};
enum{ACCOUNT_MARGIN_MODE_RETAIL_NETTING=0,ACCOUNT_MARGIN_MODE_RETAIL_HEDGING=2,ACCOUNT_TRADE_MODE_DEMO=0,ACCOUNT_TRADE_MODE_REAL=2,DEAL_ENTRY_IN=0,DEAL_ENTRY_OUT=1};
enum ENUM_ORDER_TYPE{ORDER_TYPE_BUY,ORDER_TYPE_SELL};
enum{INIT_SUCCEEDED=0,INIT_FAILED=1,INIT_PARAMETERS_INCORRECT=2};
enum{TRADE_RETCODE_REJECT=10006,TRADE_RETCODE_PLACED=10008,TRADE_RETCODE_DONE=10009,TRADE_RETCODE_DONE_PARTIAL=10010,TRADE_RETCODE_MARKET_CLOSED=10018};
struct Pos{ulong t;datetime tm;double px,sl,lots;long magic;int side=1;double tp=0;}; struct Deal{ulong t;datetime tm;int entry;long magic;};
struct Fill{datetime in,out;double pin,pout,lots;string why;};
struct Sim{datetime now=0;double bid=0,ask=0,bal=100000;std::vector<MqlRates> bars;std::vector<Pos> pos;std::vector<Deal> deals,sel;std::vector<Fill> fills;
 std::map<string,double> gv;std::vector<string> log;int cur=-1;ulong next=1;long clockErr=0;long mode=0,margin=2;bool tester=false,rejectBuy=false,rejectMod=false,rejectClose=false,dropSL=false,histStale=false;double vmin=0.01;int buys=0;
 double eq(){double e=bal;for(auto&p:pos)e+=((p.side>0?bid:ask)-p.px)*p.side*p.lots;return e;}
 void close(size_t i,double px,string w){Pos p=pos[i];bal+=(px-p.px)*p.side*p.lots;fills.push_back({p.tm,now,p.px,px,p.lots,w});deals.push_back({next++,now,DEAL_ENTRY_OUT,p.magic});pos.erase(pos.begin()+i);}
 void stops(){for(size_t i=pos.size();i-->0;){auto p=pos[i];double q=p.side>0?bid:ask;if(p.sl>0&&(q-p.sl)*p.side<=0)close(i,q,"stop");else if(p.tp>0&&(q-p.tp)*p.side>=0)close(i,p.tp,"target");}}
};
inline Sim S; inline string _Symbol="US100Cash";
inline datetime TimeCurrent(){return S.now;} inline datetime TimeTradeServer(){return S.now+S.clockErr;}
inline int nyoff(datetime srv){ // independent of the bot: OS time zone database
  setenv("TZ","America/New_York",1);tzset();time_t g=srv-2*3600;struct tm b;localtime_r(&g,&b);return b.tm_isdst?-4:-5;}
inline datetime fakeGmt=0;
inline datetime TimeGMT(){return fakeGmt?fakeGmt:S.now-(nyoff(S.now)+7)*3600;}
inline void TimeToStruct(datetime t,MqlDateTime&d){time_t x=t;struct tm b;gmtime_r(&x,&b);d={b.tm_year+1900,b.tm_mon+1,b.tm_mday,b.tm_hour,b.tm_min,b.tm_sec,b.tm_wday,b.tm_yday};}
inline datetime StructToTime(MqlDateTime&d){struct tm b{};b.tm_year=d.year-1900;b.tm_mon=d.mon-1;b.tm_mday=d.day;b.tm_hour=d.hour;b.tm_min=d.min;b.tm_sec=d.sec;return timegm(&b);}
inline string TimeToString(datetime t,int){MqlDateTime d;TimeToStruct(t,d);char b[32];snprintf(b,32,"%04d.%02d.%02d",d.year,d.mon,d.day);return b;}
inline const char*cv(const string&s){return s.c_str();} template<class T>T cv(T x){return x;}
template<class...A>string StringFormat(string f,A...a){size_t p;while((p=f.find("%I64d"))!=string::npos)f.replace(p,5,"%lld");char b[512];snprintf(b,512,f.c_str(),cv(a)...);return b;}
template<class...A>void Print(A...a){std::ostringstream o;(o<<...<<a);S.log.push_back(o.str());} template<class...A>void Alert(A...a){Print(a...);} template<class...A>void Comment(A...){}
inline int StringFind(const string&a,const string&b){auto p=a.find(b);return p==string::npos?-1:(int)p;}
inline double MathMin(double a,double b){return std::min(a,b);} inline double MathFloor(double a){return std::floor(a);} inline double NormalizeDouble(double x,int d){double k=std::pow(10,d);return std::round(x*k)/k;}
inline long AccountInfoInteger(int k){return k==ACCOUNT_LOGIN?42:k==ACCOUNT_MARGIN_MODE?S.margin:S.mode;}
inline double AccountInfoDouble(int k){return k==ACCOUNT_BALANCE?S.bal:S.eq();} inline long MQLInfoInteger(int){return S.tester;}
inline int PositionsTotal(){return S.pos.size();} inline ulong PositionGetTicket(int i){S.cur=i;return S.pos[i].t;} inline bool PositionSelect(string){return !S.pos.empty();}
inline string PositionGetString(int){return _Symbol;} inline long PositionGetInteger(int k){return k==POSITION_MAGIC?S.pos[S.cur].magic:S.pos[S.cur].tm;} inline double PositionGetDouble(int k){return k==POSITION_SL?S.pos[S.cur].sl:S.pos[S.cur].px;}
inline bool HistorySelect(datetime a,datetime b){S.sel.clear();for(auto&d:S.deals)if(d.tm>=a&&d.tm<=b)S.sel.push_back(d);return true;} inline int HistoryDealsTotal(){return S.sel.size();} inline ulong HistoryDealGetTicket(int i){return S.sel[i].t;}
inline string HistoryDealGetString(ulong,int){return _Symbol;} inline long HistoryDealGetInteger(ulong t,int k){for(auto&d:S.sel)if(d.t==t)return k==DEAL_MAGIC?d.magic:d.entry;return -1;}
inline int CopyRates(string,int tf,int,int n,std::vector<MqlRates>&r){r.clear();size_t e=S.bars.size();if(S.histStale)e=e>400?e-400:0;
 for(size_t i=e;i-->0;){auto&b=S.bars[i];datetime t=b.time-b.time%tf;if(r.empty()||r.back().time!=t){if((int)r.size()==n)break;r.push_back({t,b.open,b.high,b.low,b.close});}else{auto&x=r.back();x.open=b.open;x.high=std::max(x.high,b.high);x.low=std::min(x.low,b.low);}}
 std::reverse(r.begin(),r.end());return r.size();}
inline double SymbolInfoDouble(string,int k){return k==SYMBOL_ASK?S.ask:k==SYMBOL_BID?S.bid:k==SYMBOL_VOLUME_MAX?100:k==SYMBOL_VOLUME_MIN?S.vmin:0.01;} inline long SymbolInfoInteger(string,int){return 2;}
inline double MathMax(double a,double b){return std::max(a,b);} inline double MathAbs(double a){return std::fabs(a);}
inline bool OrderCalcProfit(int t,string,double l,double a,double b,double&p){p=(b-a)*l*(t==ORDER_TYPE_SELL?-1:1);return true;} inline bool OrderCalcMargin(int,string,double l,double p,double&m){m=l*p/100;return true;}
inline bool GlobalVariableCheck(string k){return S.gv.count(k);} inline double GlobalVariableGet(string k){return S.gv[k];} inline void GlobalVariableSet(string k,double v){S.gv[k]=v;} inline void GlobalVariableDel(string k){S.gv.erase(k);}
inline bool EventSetTimer(int){return true;} inline void EventKillTimer(){}
struct CTrade{long m=0;uint rc=0;void SetExpertMagicNumber(long x){m=x;}void SetTypeFillingBySymbol(string){}void SetDeviationInPoints(int){}uint ResultRetcode(){return rc;}
 bool Sell(double l,string,double,double sl,double tp,string){S.buys++;if(S.rejectBuy){rc=TRADE_RETCODE_REJECT;return false;}S.pos.push_back({S.next++,S.now,S.bid,S.dropSL?0:sl,l,m,-1,tp});S.deals.push_back({S.next++,S.now,DEAL_ENTRY_IN,m});rc=TRADE_RETCODE_DONE;return true;}
 bool Buy(double l,string,double,double sl,double tp,string){S.buys++;if(S.rejectBuy){rc=TRADE_RETCODE_REJECT;return false;}S.pos.push_back({S.next++,S.now,S.ask,S.dropSL?0:sl,l,m,1,tp});S.deals.push_back({S.next++,S.now,DEAL_ENTRY_IN,m});rc=TRADE_RETCODE_DONE;return true;}
 bool PositionClose(ulong t){if(S.rejectClose){rc=TRADE_RETCODE_MARKET_CLOSED;return false;}for(size_t i=0;i<S.pos.size();i++)if(S.pos[i].t==t){S.close(i,S.pos[i].side>0?S.bid:S.ask,"bot");rc=TRADE_RETCODE_DONE;return true;}return false;}
 bool PositionModify(ulong t,double sl,double){if(S.rejectMod){rc=TRADE_RETCODE_REJECT;return false;}for(auto&p:S.pos)if(p.t==t){p.sl=sl;rc=TRADE_RETCODE_DONE;return true;}return false;}};
