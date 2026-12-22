#include "shim.h"
#include "bot.inc"
#include <fstream>
std::vector<MqlRates> all; int bad=0;
void ck(const char*n,bool ok){printf("%s  %s\n",ok?"PASS":"FAIL",n);bad+=!ok;}
void fresh(){S=Sim();}
void tick(datetime t,double b,double sp){S.now=t;S.bid=b;S.ask=b+sp;S.stops();OnTick();OnTimer();}
void bar(const MqlRates&r,double sp=2){S.bars.push_back({r.time,r.open,r.open,r.open,r.open});double p[4]={r.open,r.low,r.high,r.close};int s[4]={0,60,120,240};
 for(int k=0;k<4;k++){auto&c=S.bars.back();c.high=std::max(c.high,p[k]);c.low=std::min(c.low,p[k]);c.close=p[k];tick(r.time+s[k],p[k],sp);}}
datetime D0=1767571200; // Mon 2026-01-05 00:00 server
// flat synthetic day: price px, cash session moves by mv
void day(datetime d,double px,double mv,double sp=2,int from=12,int to=288,int endcash=276){for(int i=from;i<to;i++){double a=px+(i>=198?mv*std::min(1.0,(i-198)/78.0):0),b=px+(i>=198?mv*std::min(1.0,(i-197)/78.0):0);if(i>=endcash)continue;bar({d+i*300,a,std::max(a,b),std::min(a,b),b},sp);}}
bool logged(string s){for(auto&l:S.log)if(l.find(s)!=string::npos)return true;return false;}
int main(int c,char**v){
 std::ifstream f(v[1]);double t,o,h,l,cl;while(f>>t>>o>>h>>l>>cl)all.push_back({(datetime)t,o,h,l,cl});
 fresh();if(OnInit())return 9;for(auto&b:all)bar(b);
 std::ofstream g(v[2]);g.precision(12);for(auto&x:S.fills)g<<x.in<<" "<<x.out<<" "<<x.pin<<" "<<x.pout<<" "<<x.lots<<" "<<x.why<<"\n";
 printf("replay: %zu trades, end balance %.0f\n",S.fills.size(),S.bal);
 datetime T=D0+86400;
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0);ck("down day -> one trade 01:00-11:00",S.fills.size()==1&&S.fills[0].in==T+3600&&S.fills[0].out==T+39600);
 ck("risk is 1% or less at the stop",S.fills[0].lots*S.fills[0].pin*0.03<=1000.01&&S.fills[0].lots*S.fills[0].pin*0.03>980);
 fresh();OnInit();day(D0,20000,100);day(T,20100,0);ck("up day -> no trade",S.buys==0);
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0,2,12,40);OnInit();day(T,19900,0,2,40,288);ck("restart mid-trade -> still exits on time, no 2nd trade",S.fills.size()==1&&S.buys==1&&S.fills[0].out==T+39600);
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0,2,12,13);tick(T+4000,19000,2);OnInit();for(int i=14;i<24;i++)tick(T+i*300+5,19000,2);ck("crash -> stopped out, no re-entry even after restart",S.fills.size()==1&&S.fills[0].why=="stop"&&S.buys==1);
 fresh();S.dropSL=true;OnInit();day(D0,20000,-100);day(T,19900,0,2,12,14);ck("broker drops the stop -> bot sets it",S.pos.size()==1&&S.pos[0].sl>19000);
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0,2,12,130);S.rejectClose=true;day(T,19900,0,2,130,140);bool held=S.pos.size()==1;S.rejectClose=false;day(T,19900,0,2,140,142);ck("close refused -> keeps retrying until closed",held&&S.pos.empty());
 fresh();S.rejectBuy=true;OnInit();day(D0,20000,-100);for(int i=0;i<1500;i++)tick(T+3600+i,19900,2);ck("buy refused -> stops after 10 tries",S.buys==10);
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0,9);ck("wide spread -> no trade",S.buys==0);
 fresh();OnInit();day(D0,20000,-100);tick(T+5700,19900,2);ck("PC started late (01:35) -> no trade",S.buys==0);
 fresh();S.mode=ACCOUNT_TRADE_MODE_REAL;ck("real account -> refuses to start",OnInit()==INIT_FAILED);
 fresh();_Symbol="GOLD";ck("wrong chart -> refuses to start",OnInit()==INIT_FAILED);_Symbol="US100Cash";
 fresh();S.clockErr=3600;OnInit();day(D0,20000,-100);day(T,19900,0);ck("server clock 1h off -> blocked",S.buys==0&&logged("clock"));
 fresh();S.bal=100;S.vmin=0.1;OnInit();day(D0,20000,-100);day(T,19900,0);ck("tiny account -> skips, never rounds risk up",S.buys==0&&logged("too small"));
 fresh();OnInit();day(D0,20000,-100);day(T,19900,0,2,12,14);S.bal-=3500;day(T,19900,0,2,14,16);bool dl=S.pos.empty();ck("daily loss limit -> closes and stops",dl&&S.buys==1);
 day(T,19900,-50,2,16,288);day(T+86400,19850,0);ck("   next day -> trades again",S.buys==2);
 S.bal-=9000;day(T+2*86400,19800,-50);S.bal+=1;day(T+3*86400,19750,0);ck("10% drawdown -> locked for good, survives restart",S.buys==2&&(OnInit(),true)&&(day(T+4*86400,19750,-50),day(T+7*86400,19700,0),S.buys==2));
 fresh();OnInit();day(D0,20000,-100);day(T,19900,100,2,12,288,240);S.buys=0;S.fills.clear();day(T+86400,20000,0);ck("half day is ignored, uses last full session",S.fills.size()==1&&S.fills[0].in>=T+86400+4200);
 fresh();S.margin=0;OnInit();day(D0,20000,-100);S.pos.push_back({999,D0,19900,0,1,7});day(T,19900,0);ck("netting account with a manual position -> leaves it alone",S.buys==0&&S.pos.size()==1);
 fresh();OnInit();day(D0,20000,-100);S.pos.push_back({999,D0,19900,0,0.1,7});day(T,19900,0);ck("hedging account -> manual position untouched",S.fills.size()==1&&S.pos.size()==1&&S.pos[0].magic==7);
 int ce=0,wrong=0;nyoff(D0);for(datetime x=D0;x<D0+3*365*86400LL;x+=3600){time_t g=x;struct tm b;localtime_r(&g,&b);fakeGmt=x;S.now=x+b.tm_gmtoff+7*3600;if(!ClockOk())ce++;S.now+=3600;if(ClockOk())wrong++;}fakeGmt=0;
 ck("clock check matches the OS time-zone data for 3 years",ce==0&&wrong==0);
 return bad;}
