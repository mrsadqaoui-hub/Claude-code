#include "shim.h"
#include "bot.inc"
#include <fstream>
int bad=0; std::vector<MqlRates> all; const double SP=0.3;
void ck(const char*n,bool ok){printf("%s  %s\n",ok?"PASS":"FAIL",n);bad+=!ok;}
void tick(datetime t,double b,double sp){S.now=t;S.bid=b;S.ask=b+sp;S.stops();OnTick();}
void bar(const MqlRates&r,double sp=SP,bool run=true){S.bars.push_back({r.time,r.open,r.open,r.open,r.open});
 // straight line from open to close in steps of about $0.25, at most one tick a second
 int n=std::max(1,std::min(240,(int)std::ceil(std::fabs(r.close-r.open)/0.25-1e-9)));
 for(int k=0;k<=n;k++){double x=std::floor((r.open+(r.close-r.open)*k/n)*100+0.5)/100;auto&c=S.bars.back();c.high=std::max(c.high,x);c.low=std::min(c.low,x);c.close=x;if(run)tick(r.time+240*k/n,x,sp);}}
size_t a,z; // bars before / at the entry of a chosen trade
void prep(){S=Sim();S.bars.assign(all.begin()+(a-6000),all.begin()+a);S.now=all[a].time;}
void play(size_t f,size_t t,double sp=SP){for(size_t i=f;i<t&&i<all.size();i++)bar(all[i],sp);}
bool logged(string s){for(auto&l:S.log)if(l.find(s)!=string::npos)return true;return false;}
int main(int,char**v){_Symbol="GOLD";std::ifstream f(v[1]);double t,o,h,l,cl;while(f>>t>>o>>h>>l>>cl)all.push_back({(datetime)t,o,h,l,cl});
double r0=InpRiskPct,dd0=InpMaxDrawdownPct,dl0=InpDailyLossPct;
 for(double r:{0.5,0.25}){S=Sim();InpRiskPct=r;OnInit();double pk=1e5,mx=0;for(auto&b:all){bar(b);pk=std::max(pk,S.eq());mx=std::max(mx,1-S.eq()/pk);}
  printf("default limits, %.2f%% risk: %zu trades, %+.1f%%, worst drop %.1f%%, %s\n",r,S.fills.size(),S.eq()/1e3-100,mx*100,logged("locked")?"LOCKED by the 10% limit":"never locked");}
 S=Sim();InpRiskPct=0.05;InpMaxDrawdownPct=InpDailyLossPct=99;OnInit();for(auto&b:all)bar(b);auto F=S.fills;InpRiskPct=r0;InpMaxDrawdownPct=dd0;InpDailyLossPct=dl0;std::ofstream g(v[2]);g.precision(12);for(auto&x:F)g<<x.in<<" "<<x.out<<" "<<x.pin<<" "<<x.pout<<" "<<x.lots<<" "<<x.why<<"\n";printf("replay: %zu trades\n",F.size());
 Fill w=F[0];for(size_t i=1;i<F.size();i++)if(F[i].in>all[7000].time&&F[i].pout>F[i].pin&&F[i].out-F[i].in>20*3600&&F[i].in-F[i-1].out>7200){w=F[i];break;}
 for(z=0;all[z].time+300<=w.in;z++);
 a=z-12;size_t e=z;while(all[e].time+300<=w.out)e++;size_t end=e+1;
 prep();OnInit();play(a,end);ck("same stretch alone gives the same trade",!S.fills.empty()&&S.fills[0].in==w.in&&S.fills[0].out==w.out);
 prep();OnInit();play(a,z+40);double s1=S.pos.empty()?0:S.pos[0].sl;OnInit();play(z+40,end);ck("restart mid-trade -> same exit, no 2nd trade",s1>0&&S.fills[0].out==w.out&&S.fills[0].pout==w.pout);
 prep();OnInit();double prev=0;bool up=true;int raised=0;for(size_t i=a;i<end;i++){bar(all[i]);if(!S.pos.empty()&&S.fills.empty()){double q=S.pos[0].sl;if(q<prev)up=false;if(prev>0&&q>prev)raised++;prev=q;}}ck("stop is raised and never lowered",up&&raised>2);
 prep();S.rejectMod=true;OnInit();size_t j=a;while(j<end&&!logged("NOT RAISED"))bar(all[j++]);bool kept=!S.pos.empty()&&S.pos[0].sl>0&&logged("NOT RAISED");S.rejectMod=false;play(j,end);ck("stop change refused -> old stop stays, then retried",kept&&S.fills[0].out==w.out);
 prep();S.rejectBuy=true;OnInit();play(a,z);for(int i=0;i<200;i++)tick(w.in+i,w.pin,SP);ck("order refused -> stops after 10 tries in the hour",S.buys==10);
 prep();OnInit();play(a,z+1);int b0=S.buys;double q=S.pos[0].sl-1;tick(all[z].time+270,q,SP);OnInit();for(int i=0;i<8;i++)tick(all[z].time+275+i,w.pin+1,SP);ck("stopped out, then restarted -> no 2nd trade that hour",b0==1&&S.buys==1&&S.fills.size()==1);
 prep();OnInit();play(a,z);tick(w.in,w.pin+500,SP);ck("huge jump above the breakout -> does not chase",S.buys==0&&logged("too far"));
 prep();OnInit();play(a,end,3);ck("wide spread -> no trade",S.buys==0);
 prep();S.bars.erase(S.bars.begin(),S.bars.end()-600);OnInit();play(a,z+1);ck("too little history -> no trade",S.buys==0&&logged("incomplete"));
 prep();S.mode=ACCOUNT_TRADE_MODE_REAL;ck("real account -> refuses to start",OnInit()==INIT_FAILED);
 prep();_Symbol="US100Cash";ck("wrong chart -> refuses to start",OnInit()==INIT_FAILED);_Symbol="GOLD";
 prep();S.bal=100;S.vmin=0.1;OnInit();play(a,end);ck("tiny account -> skips",S.buys==0&&logged("too small"));
 prep();S.dropSL=true;OnInit();play(a,z+2);ck("broker drops the stop -> closes at once",S.buys>=1&&S.pos.empty());
 prep();OnInit();play(a,z+1);S.bal-=3500;play(z+1,z+3);ck("daily loss limit -> closes and stops",S.buys==1&&S.pos.empty());
 prep();OnInit();play(a,z);S.bal-=11000;play(z,end);ck("10% drawdown -> locked",S.buys==0&&logged("locked"));
 prep();S.pos.push_back({999,S.now,1,0,0.01,7});OnInit();play(a,end);ck("your manual trade is untouched",S.fills.size()>=1&&S.pos[0].t==999&&S.pos[0].sl==0);
 prep();S.margin=0;S.pos.push_back({999,S.now,1,0,0.01,7});OnInit();play(a,end);ck("netting account in use -> stays out",S.buys==0);
 return bad;}
