//+------------------------------------------------------------------+
//| ExportM1.mq5 - export 1-minute bars for the backtester            |
//|                                                                    |
//| Drag onto any chart. Writes, into  File > Open Data Folder >       |
//| MQL5 > Files :                                                     |
//|   <SYMBOL>_M1.csv   bars in MT5 "Export Bars" format               |
//|   symbols_info.txt  digits, point, contract size, spread per symbol |
//| Read-only: it never places, changes or closes any order.          |
//+------------------------------------------------------------------+
#property script_show_inputs

input string InpSymbols = "US100Cash,US500Cash,GOLD"; // symbols to export (comma separated)
input int    InpMonths  = 12;                          // how many months back

//--- fallbacks if the account uses other names for the same markets
string Fallback(const string s)
  {
   if(s=="US100Cash") return "NAS100,US100,USTEC,NDX100";
   if(s=="US500Cash") return "SP500,US500,SPX500";
   if(s=="GOLD")      return "XAUUSD,GOLDm,XAUUSDm";
   return "";
  }

bool PickSymbol(const string want,string &got)
  {
   if(SymbolSelect(want,true)) { got=want; return true; }
   string alts[];
   int n=StringSplit(Fallback(want),',',alts);
   for(int i=0;i<n;i++)
      if(SymbolSelect(alts[i],true)) { got=alts[i]; return true; }
   return false;
  }

int LoadRates(const string sym,datetime from,datetime to,MqlRates &rates[])
  {
   ArraySetAsSeries(rates,false);
   for(int attempt=0; attempt<60 && !IsStopped(); attempt++)
     {
      int got=CopyRates(sym,PERIOD_M1,from,to,rates);
      if(got>0) return got;
      Sleep(1000);                       // history is still downloading from the server
     }
   return -1;
  }

void OnStart()
  {
   string list[];
   int n=StringSplit(InpSymbols,',',list);
   datetime to=TimeCurrent();
   datetime from=to-(datetime)InpMonths*31*24*3600;

   int info=FileOpen("symbols_info.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(info!=INVALID_HANDLE)
      FileWrite(info,"symbol\tdigits\tpoint\tcontract_size\tspread_points_now\tserver_time\tgmt_time");

   for(int i=0;i<n;i++)
     {
      string want=list[i];
      StringTrimLeft(want); StringTrimRight(want);
      string sym;
      if(!PickSymbol(want,sym))
        { PrintFormat("ExportM1: symbol %s not found on this account - skipped",want); continue; }

      MqlRates rates[];
      int got=LoadRates(sym,from,to,rates);
      if(got<=0)
        { PrintFormat("ExportM1: no M1 history for %s (error %d)",sym,GetLastError()); continue; }

      int digits=(int)SymbolInfoInteger(sym,SYMBOL_DIGITS);
      string fname=sym+"_M1.csv";
      int h=FileOpen(fname,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t');
      if(h==INVALID_HANDLE)
        { PrintFormat("ExportM1: cannot write %s (error %d)",fname,GetLastError()); continue; }
      FileWrite(h,"<DATE>","<TIME>","<OPEN>","<HIGH>","<LOW>","<CLOSE>","<TICKVOL>","<VOL>","<SPREAD>");
      for(int k=0;k<got;k++)
         FileWrite(h,
                   TimeToString(rates[k].time,TIME_DATE),
                   TimeToString(rates[k].time,TIME_SECONDS),
                   DoubleToString(rates[k].open,digits),
                   DoubleToString(rates[k].high,digits),
                   DoubleToString(rates[k].low,digits),
                   DoubleToString(rates[k].close,digits),
                   (string)rates[k].tick_volume,
                   (string)rates[k].real_volume,
                   (string)rates[k].spread);
      FileClose(h);

      if(info!=INVALID_HANDLE)
         FileWrite(info,sym+"\t"+(string)digits+"\t"+DoubleToString(SymbolInfoDouble(sym,SYMBOL_POINT),digits)+"\t"+
                   DoubleToString(SymbolInfoDouble(sym,SYMBOL_TRADE_CONTRACT_SIZE),2)+"\t"+
                   (string)SymbolInfoInteger(sym,SYMBOL_SPREAD)+"\t"+
                   TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS)+"\t"+
                   TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS));

      PrintFormat("ExportM1: %s -> %s  (%d bars, %s to %s)",sym,fname,got,
                  TimeToString(rates[0].time),TimeToString(rates[got-1].time));
     }
   if(info!=INVALID_HANDLE) FileClose(info);
   Print("ExportM1: done. Files are in File > Open Data Folder > MQL5 > Files");
  }
//+------------------------------------------------------------------+
