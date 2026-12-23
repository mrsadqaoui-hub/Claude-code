# Installs, compiles and backtests the three demo bots in MetaTrader 5.
# It never logs in, never places a trade and never closes a program. Windows PowerShell 5.1 or newer.
param(
  [string]$Symbol   = 'US100Cash',
  [string]$GoldSymbol = 'GOLD',
  [string]$From     = '2020.01.01',
  [string]$To       = (Get-Date -Format 'yyyy.MM.dd'),
  [int]   $Deposit  = 10000,
  [string]$Currency = 'USD',
  [int]   $MaxMinutes = 90
)
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$bots = @('OvernightBias', 'OvernightDrift', 'GoldTrend')
function Say($t) { Write-Host $t }
function Stop-Setup($t) { Write-Host ''; Write-Host "STOPPED: $t" -ForegroundColor Yellow; exit 1 }

try {
  # 1. Find MetaTrader 5
  $found = @()
  $root = Join-Path (Join-Path $env:APPDATA 'MetaQuotes') 'Terminal'
  if (Test-Path $root) {
    foreach ($d in Get-ChildItem $root -Directory) {
      $o = Join-Path $d.FullName 'origin.txt'
      if (-not (Test-Path $o)) { continue }
      $exeDir = ((Get-Content $o -Raw) -replace '[\0\uFEFF]', '').Trim()
      if ($exeDir -and (Test-Path (Join-Path $exeDir 'terminal64.exe')) -and (Test-Path (Join-Path $d.FullName 'MQL5'))) {
        $found += [pscustomobject]@{ Data = $d.FullName; Exe = $exeDir }
      }
    }
  }
  if ($found.Count -eq 0) { Stop-Setup 'MetaTrader 5 was not found. Install it from XM, log in to a demo account once, then run this again.' }
  $mt = $found[0]
  if ($found.Count -gt 1) {
    Say 'More than one MetaTrader 5 is installed:'
    for ($i = 0; $i -lt $found.Count; $i++) { Say ("  {0}. {1}" -f ($i + 1), $found[$i].Exe) }
    $n = 0
    $ok = [int]::TryParse((Read-Host 'Type the number of your XM demo one'), [ref]$n)
    if (-not $ok -or $n -lt 1 -or $n -gt $found.Count) { Stop-Setup 'That is not one of the numbers.' }
    $mt = $found[$n - 1]
  }
  Say "MetaTrader 5: $($mt.Exe)"
  $terminal = Join-Path $mt.Exe 'terminal64.exe'

  # 2. It must be closed, or it ignores the backtest request
  while (@(Get-Process | Where-Object { $_.Path -eq $terminal }).Count -gt 0) {
    Read-Host 'Please close MetaTrader 5 yourself, then press Enter' | Out-Null
  }

  # 3. Copy and compile
  $editor = $null
  foreach ($e in 'metaeditor64.exe', 'MetaEditor64.exe') { if (Test-Path (Join-Path $mt.Exe $e)) { $editor = Join-Path $mt.Exe $e; break } }
  if (-not $editor) { Stop-Setup 'MetaEditor was not found next to MetaTrader 5.' }
  $experts = Join-Path (Join-Path $mt.Data 'MQL5') 'Experts'
  $out = Join-Path $here 'results'
  New-Item -ItemType Directory -Force $experts, $out | Out-Null
  foreach ($b in $bots) {
    $src = Join-Path $here "$b.mq5"
    if (-not (Test-Path $src)) { Stop-Setup "$b.mq5 is missing. Unzip the whole folder first, then run it from there." }
    $dst = Join-Path $experts "$b.mq5"
    if ((Test-Path $dst) -and (Get-FileHash $dst).Hash -ne (Get-FileHash $src).Hash) {
      Copy-Item $dst "$dst.$(Get-Date -Format 'yyyyMMdd-HHmmss').bak"
    }
    Copy-Item $src $dst -Force
    $ex5 = Join-Path $experts "$b.ex5"
    $log = Join-Path $out "$b-compile.log"
    if (Test-Path $log) { Remove-Item $log }
    $start = Get-Date
    Start-Process $editor -ArgumentList "/compile:`"$dst`"", "/log:`"$log`"" -Wait
    $text = ''
    if (Test-Path $log) { $text = (Get-Content $log -Raw) -replace '\0', '' }
    if ($text -notmatch '\b0 errors?' -or -not (Test-Path $ex5) -or (Get-Item $ex5).LastWriteTime -lt $start.AddSeconds(-5)) {
      Stop-Setup "$b did not compile. Send me this file: $log"
    }
    Say "Compiled $b with 0 errors"
  }

  # 4. Backtest
  $done = 0
  foreach ($b in $bots) {
    $name = "${b}_report"
    $sym = $Symbol; $period = 'M5'
    if ($b -eq 'GoldTrend') { $sym = $GoldSymbol; $period = 'H1' }
    $places = @($mt.Data, $mt.Exe) | Select-Object -Unique
    $ini = Join-Path $out "$b.ini"
    @('[Tester]', "Expert=$b", "Symbol=$sym", "Period=$period", 'Model=1', 'ExecutionMode=0', 'Optimization=0', 'ForwardMode=0',
      "FromDate=$From", "ToDate=$To", "Deposit=$Deposit", "Currency=$Currency", 'Leverage=1:100', 'Visual=0',
      "Report=$name", 'ReplaceReport=1', 'ShutdownTerminal=1') | Set-Content $ini -Encoding Ascii
    Say "Backtesting $b on $sym from $From. MetaTrader opens and closes by itself; the first run downloads prices and can be slow..."
    $start = Get-Date
    $p = Start-Process $terminal -ArgumentList "/config:`"$ini`"" -PassThru
    if (-not $p.WaitForExit($MaxMinutes * 60000)) {
      Stop-Setup "the $b backtest is still running after $MaxMinutes minutes. Leave it to finish, or close MetaTrader and run this again."
    }
    $files = @($places | ForEach-Object { Get-ChildItem $_ -File -Filter "$name*" -ErrorAction SilentlyContinue } |
      Where-Object { $_.LastWriteTime -ge $start.AddSeconds(-5) })
    if (@($files | Where-Object { $_.Extension -match '^\.html?$' }).Count -eq 0) {
      Write-Host "  No report for $b. Open MetaTrader, check you are logged in and that $sym is in Market Watch, then run this again." -ForegroundColor Yellow
      continue
    }
    $files | Copy-Item -Destination $out -Force
    $done++
    Say "  Report saved"
  }
  if ($done -eq 0) { Stop-Setup 'The bots are installed, but no backtest report was produced.' }
  $zip = Join-Path $here 'SEND-ME-THIS.zip'
  Compress-Archive -Path (Join-Path $out '*') -DestinationPath $zip -Force
  Write-Host ''
  Write-Host "$done of $($bots.Count) backtests finished. Send me this file: $zip" -ForegroundColor Green
  Say 'The bots are installed but NOT trading. README.md shows how to put them on a demo chart.'
}
catch { Stop-Setup $_.Exception.Message }
