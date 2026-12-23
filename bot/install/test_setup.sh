#!/bin/bash
# Runs setup.ps1 against a fake MetaTrader. Usage: test_setup.sh PATH_TO_PWSH   (checks the script, not real MT5)
P=$1; H=$(cd "$(dirname "$0")" && pwd); W=$(mktemp -d); bad=0
ck(){ if eval "$2"; then echo "PASS  $1"; else echo "FAIL  $1"; bad=1; fi; }
mk(){ rm -rf "$W/a b"; R="$W/a b"; mkdir -p "$R/pkg" "$R/XM MT5" "$R/App/MetaQuotes/Terminal/ABC/MQL5/Experts"; cp "$H/setup.ps1" "$H"/../*.mq5 "$R/pkg/"
 D="$R/App/MetaQuotes/Terminal/ABC"; printf '%s' "$R/XM MT5" | iconv -t UTF-16 > "$D/origin.txt"
 cat > "$R/XM MT5/metaeditor64.exe" <<X
#!/bin/bash
for a in "\$@"; do case "\$a" in /compile:*) f="\${a#/compile:}";; /log:*) l="\${a#/log:}";; esac; done
f="\${f//\"/}"; l="\${l//\"/}"; echo "Result: \${ERRS:-0} errors, 0 warnings" | iconv -t UTF-16 > "\$l"; [ "\${ERRS:-0}" = 0 ] && : > "\${f%.mq5}.ex5"; exit 1
X
 cat > "$R/XM MT5/terminal64.exe" <<X
#!/bin/bash
i="\${1#/config:}"; i="\${i//\"/}"; n=\$(grep -oP '^Report=\K\S+' "\$i"); [ -n "\$NOREP" ] || echo hi > "$D/\$n.htm"
X
 chmod +x "$R/XM MT5"/*.exe; }
run(){ APPDATA="$R/App" "$P" -NoProfile -File "$R/pkg/setup.ps1" < /dev/null > "$W/o" 2>&1; rc=$?; }
mk; run; ck "installs, compiles, makes all reports" '[ $rc = 0 ] && [ -f "$R/pkg/SEND-ME-THIS.zip" ] && grep -q "3 of 3" $W/o && [ -f "$D/MQL5/Experts/OvernightBias.ex5" ]'
ck "gold is tested on GOLD, 1 hour" 'grep -q "^Symbol=GOLD" "$R/pkg/results/GoldTrend.ini" && grep -q "^Period=H1" "$R/pkg/results/GoldTrend.ini" && grep -q "^Symbol=US100Cash" "$R/pkg/results/OvernightBias.ini"'
ck "the zip holds all reports" '[ $(python3 -m zipfile -l "$R/pkg/SEND-ME-THIS.zip" | grep -c "_report.htm") = 3 ]'
echo mine > "$D/MQL5/Experts/OvernightBias.mq5"; run; ck "an edited copy is backed up" 'grep -qx mine "$D"/MQL5/Experts/*.bak'
mk; ERRS=2 run; ck "compile errors stop it" '[ $rc = 1 ] && grep -q "did not compile" $W/o'
mk; NOREP=1 run; ck "no report is not called success" '[ $rc = 1 ] && [ ! -f "$R/pkg/SEND-ME-THIS.zip" ]'
mk; rm "$D/origin.txt"; run; ck "no MetaTrader gives a clear message" '[ $rc = 1 ] && grep -q "was not found" $W/o'
mk; rm "$R/pkg/OvernightDrift.mq5"; run; ck "missing bot file gives a clear message" '[ $rc = 1 ] && grep -q "Unzip" $W/o'
[ $bad = 0 ] || cat $W/o; rm -rf "$W"; exit $bad
