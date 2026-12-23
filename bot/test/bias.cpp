#include "shim.h"
#include "bot.inc"
#include <fstream>
int bad=0; std::vector<MqlRates> all;
void ck(const char*n,bool ok){printf("%s  %s\n",ok?"PASS":"FAIL",n);bad+=!ok;}
void tick(datetime t,double b,double sp){S.now=t;S.bid=b;S.ask=b+sp;S.stops();OnTick();}
void bar(const MqlRates&r,double sp=2,bool run=true){S.bars.push_back({r.time,r.open,r.open,r.open,r.open});double p[4]={r.open,r.low,r.high,r.close};int s[4]={0,60,120,240};
 for(int k=0;k<4;k++){auto&c=S.bars.back();c.high=std::max(c.high,p[k]);c.low=std::min(c.low,p[k]);c.close=p[k];if(run)tick(r.time+s[k],p[k],sp);}}
size_t from; datetime day0;
void prep(){auto gv=S.gv;S=Sim();size_t b=from>8000?from-8000:0;S.bars.assign(all.begin()+b,all.begin()+from);S.now=all[from].time;}
void play(double sp=2,int a=0,int b=288){for(size_t i=from;i<all.size()&&all[i].time<day0+86400;i++){int k=(all[i].time-day0)/300;if(k>=a&&k<b)bar(all[i],sp);}}
bool logged(string s){for(auto&l:S.log)if(l.find(s)!=string::npos)return true;return false;}
int main(int c,char**v){std::ifstream f(v[1]);double t,o,h,l,cl;while(f>>t>>o>>h>>l>>cl)all.push_back({(datetime)t,o,h,l,cl});
 OnInit();for(auto&b:all)bar(b);auto F=S.fills;std::ofstream g(v[2]);g.precision(12);for(auto&x:F)g<<x.in<<" "<<x.out<<" "<<x.pin<<" "<<x.pout<<" "<<x.lots<<" "<<x.why<<"\n";
 printf("replay: %zu trades\n",F.size());
 Fill w=F[F.size()/2];for(auto&x:F)if(x.why=="bot"&&x.in%86400<64800&&x.in>all[20000].time){w=x;break;}
 day0=w.in-w.in%86400;for(from=0;all[from].time<day0;from++);int kin=(w.in-day0)/300;
 prep();OnInit();play();ck("same day alone gives the same trade",S.fills.size()==1&&S.fills[0].in==w.in&&S.fills[0].out==w.out);
 prep();OnInit();play(2,0,kin+3);OnInit();play(2,kin+3);ck("restart mid-trade -> exits on time, no 2nd trade",S.fills.size()==1&&S.buys==1&&S.fills[0].out==w.out);
 prep();OnInit();play(2,0,kin);{double q=all[from+kin].open;tick(w.in,q,2);bool in=S.pos.size()==1;double far=in?S.pos[0].sl-S.pos[0].side*5:q;tick(w.in+10,far,2);OnInit();for(int k=20;k<290;k+=10)tick(w.in+k,q,2);ck("stopped out fast, then restarted -> no 2nd trade",in&&S.fills.size()==1&&S.buys==1);}
 prep();for(size_t i=from;all[i].time<day0+(kin+3)*300;i++)bar(all[i],2,false);OnInit();play(2,kin+3);ck("started after the signal -> does not chase",S.buys==0&&logged("missed"));
 prep();S.rejectBuy=true;OnInit();play(2,0,kin);for(int i=0;i<290;i++)tick(w.in+i,all[from+kin].open,2);ck("order refused -> stops after 10 tries",S.buys==10);
 prep();OnInit();play(9);ck("wide spread -> no trade",S.buys==0);
 prep();S.clockErr=3600;OnInit();play();ck("server clock 1h off -> blocked",S.buys==0);
 prep();S.mode=ACCOUNT_TRADE_MODE_REAL;ck("real account -> refuses to start",OnInit()==INIT_FAILED);
 prep();_Symbol="GOLD";ck("wrong chart -> refuses to start",OnInit()==INIT_FAILED);_Symbol="US100Cash";
 prep();S.bal=100;S.vmin=0.1;OnInit();play();ck("tiny account -> skips",S.buys==0&&logged("too small"));
 prep();S.dropSL=true;OnInit();play(2,0,kin+2);ck("broker drops the stop -> closes at once",S.buys==1&&S.pos.empty());
 prep();OnInit();play(2,0,kin+2);S.bal-=3500;play(2,kin+2);ck("daily loss limit -> closes and stops",S.buys==1&&S.fills[0].out<w.out);
 prep();OnInit();play(2,0,kin-3);S.bal-=11000;play(2,kin-3);ck("10% drawdown -> locked",S.buys==0&&logged("locked"));
 prep();S.pos.push_back({999,day0,1,0,0.01,7});OnInit();play();ck("your manual trade is untouched",S.fills.size()==1&&S.pos.size()==1);
 prep();S.margin=0;S.pos.push_back({999,day0,1,0,0.01,7});OnInit();play();ck("netting account in use -> stays out",S.buys==0);
 bool risk=true;for(auto&x:F)if(x.why=="stop"&&std::fabs(x.pout-x.pin)*x.lots>2500)risk=false;ck("no stopped trade lost far above 0.5%",risk);
 std::ifstream q(v[3]);long d,open;int m=0,n=0;while(q>>d>>open){n++;if(UsHoliday(d)!=(open==0)){m++;printf("  calendar differs: %s\n",TimeToString(d,0).c_str());}}printf("calendar: %d weekdays, %d differences\n",n,m);ck("holiday calendar matches real sessions",m<=8);
 return bad;}
