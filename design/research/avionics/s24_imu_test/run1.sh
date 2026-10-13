#!/bin/bash
# usage: run1.sh <name> <dur_ms> [extra am args...]
S="/c/Users/a3162/AppData/Local/Temp/claude/c--Users-a3162-Desktop----/27548596-eef5-4a58-bd39-e92ba44d822c/scratchpad/android"
ADB="$S/platform-tools/adb.exe"; OUT="/c/Users/a3162/Desktop/비행기/design/research/avionics/latency_runs"
name=$1; dur=$2; shift 2
"$ADB" shell am force-stop com.quadplane.imurate
"$ADB" logcat -c
"$ADB" shell am start -n com.quadplane.imurate/.MainActivity --ez native true --el dur $dur --es name $name "$@" >/dev/null
end=$(( $(date +%s) + dur/1000 + 60 ))
while [ $(date +%s) -lt $end ]; do
  if "$ADB" logcat -d -s IMURATE:I | grep -q DONE; then break; fi
  sleep 3
done
{ echo "# $name $(date '+%F %T') args: --ez native true --el dur $dur $*"; "$ADB" shell "cmd power get-fixed-performance-mode-enabled 2>/dev/null; dumpsys thermalservice | grep -E 'Thermal Status|mName=AP|mName=SKIN'"; "$ADB" logcat -d -s IMURATE:I | grep RESULT | sed 's/^.*RESULT /RESULT /'; } > "$OUT/$name.txt"
grep -E "ALL|SPIKES|CANARY|loopGap|AAUDIO|SPIKE " "$OUT/$name.txt"
