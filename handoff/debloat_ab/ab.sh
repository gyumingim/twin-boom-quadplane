#!/bin/bash
S="/c/Users/a3162/AppData/Local/Temp/claude/c--Users-a3162-Desktop----/27548596-eef5-4a58-bd39-e92ba44d822c/scratchpad"
ADB="$S/android/platform-tools/adb.exe"; OUT="/c/Users/a3162/Desktop/비행기/design/research/avionics/latency_runs"
RAW="$S/debloat_ab/raw"; mkdir -p "$RAW"
LOG="$S/debloat_ab/ab.log"
PK="com.samsung.android.bixby.agent com.samsung.android.bixby.wakeup com.samsung.android.bixby.ondevice.dede com.samsung.android.bixby.ondevice.enus com.samsung.android.bixby.ondevice.jajp com.samsung.android.bixby.ondevice.kokr com.samsung.android.bixbyvision.framework com.samsung.android.visionintelligence com.samsung.android.smartsuggestions com.samsung.android.rubin.app com.samsung.android.service.peoplestripe com.samsung.android.aremojieditor com.samsung.android.kidsinstaller com.samsung.android.app.watchmanagerstub com.samsung.android.app.routines com.samsung.android.app.sharelive com.samsung.android.mdx com.samsung.android.mdx.kit com.microsoft.appmanager com.samsung.android.forest com.samsung.android.scloud"
DUR=180000
ARGS="--ei nice -10 --ei affinity 512 --ez aaudio true --ei aaspin 1500 --ez canary true --ei canaryaff 256 --ez dual true --ei dualaff 128"
skin(){ "$ADB" shell "dumpsys thermalservice" | tr -d '\r' | sed -n '/Current temperatures from HAL/,/cooling/p' | grep 'mName=SKIN' | sed 's/.*mValue=\([0-9.]*\).*/\1/'; }
setcond(){ # $1 = OFF|ON
  local cmd=""; for p in $PK; do if [ "$1" = OFF ]; then cmd="$cmd pm disable-user --user 0 $p >/dev/null;"; else cmd="$cmd pm enable $p >/dev/null;"; fi; done
  "$ADB" shell "$cmd"
  local n=$("$ADB" shell "pm list packages -d" | tr -d '\r' | grep -c -x -F -f <(echo $PK | tr ' ' '\n' | sed 's/^/package:/;s/$//') )
  echo "$n"
}
echo "START $(date '+%F %T')" >> "$LOG"
FP=$("$ADB" shell "cmd power set-fixed-performance-mode-enabled true; echo rc=\$?" | tr -d '\r' | tail -1)
echo "fixed-perf on: $FP" >> "$LOG"
prev=""
i=0
for cond in OFF ON ON OFF OFF ON ON OFF; do
  i=$((i+1)); name=$(printf "d%02d_%s" $i $(echo $cond | tr A-Z a-z))
  if [ "$cond" != "$prev" ]; then cnt=$(setcond $cond); changed=yes; else cnt=$("$ADB" shell "pm list packages -d" | tr -d '\r' | grep -c -x -F -f <(echo $PK | tr ' ' '\n' | sed 's/^/package:/')); changed=no; fi
  prev=$cond
  tchg=$(date '+%F %T')
  sleep 90
  t0=$(skin); waited=0
  while awk "BEGIN{exit !($t0 > 35.5)}"; do sleep 20; waited=$((waited+20)); t0=$(skin); [ $waited -ge 1800 ] && break; done
  start=$(date '+%F %T')
  { echo "# $name condition=$cond (21 debloat apps $( [ $cond = OFF ] && echo disabled || echo enabled ); disabled-count-of-21=$cnt) changed_this_run=$changed cond_set_at=$tchg"
    echo "# start=$start skin_start=${t0}C cool_wait_s=$waited fixed_perf=$FP radios=as-is(wifi/bt/mobile/location on)"
    echo "# args: --ez native true --el dur $DUR --es name $name $ARGS"; } > "$OUT/$name.txt"
  "$ADB" shell am force-stop com.quadplane.imurate
  "$ADB" logcat -c
  "$ADB" shell am start -n com.quadplane.imurate/.MainActivity --ez native true --el dur $DUR --es name $name $ARGS >/dev/null
  end=$(( $(date +%s) + DUR/1000 + 60 ))
  while [ $(date +%s) -lt $end ]; do "$ADB" logcat -d -s IMURATE:I | grep -q DONE && break; sleep 3; done
  t1=$(skin)
  { echo "# end=$(date '+%F %T') skin_end=${t1}C"; "$ADB" shell "dumpsys thermalservice | grep -E 'Thermal Status'"; "$ADB" logcat -d -s IMURATE:I | grep RESULT | sed 's/^.*RESULT /RESULT /'; } | tr -d '\r' >> "$OUT/$name.txt"
  "$ADB" pull /storage/emulated/0/Android/data/com.quadplane.imurate/files/$name.csv "$RAW/$name.csv" >/dev/null 2>&1
  "$ADB" shell am force-stop com.quadplane.imurate
  echo "$name done $(date '+%T') skin $t0 -> $t1 cnt=$cnt" >> "$LOG"
done
FP2=$("$ADB" shell "cmd power set-fixed-performance-mode-enabled false; echo rc=\$?" | tr -d '\r' | tail -1)
echo "fixed-perf off: $FP2" >> "$LOG"
echo "END $(date '+%F %T')" >> "$LOG"
