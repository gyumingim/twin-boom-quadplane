#!/bin/sh
# S24 read-only probe. Only get/dumpsys/getprop/cat/ls/pm list/help. Changes nothing.
# usage: sh s24_readonly_probe.sh <adb.exe> <outdir>
A="$1"; O="$2"; mkdir -p "$O"
S() { "$A" shell "$2" > "$O/$1.txt" 2>&1; echo "$1 rc=$?"; }
"$A" devices -l > "$O/00_devices.txt" 2>&1
S 01_getprop_filtered "getprop | grep -iE 'aaudio|sensor|ro\.hardware|ro\.board|ro\.soc|chub|contexthub'"
S 02_sensorservice "dumpsys sensorservice"
S 03_thermalservice "dumpsys thermalservice"
S 04_power_help "cmd power help"
S 05_game_help "cmd game help"
S 06_device_config "cmd device_config list | grep -iE 'sensor|thermal|power|adpf|hint'"
S 07_interrupts "cat /proc/interrupts"
S 08_cpusets "for f in /dev/cpuset/*/cpus; do echo \$f \$(cat \$f); done"
S 09_cpufreq "for c in /sys/devices/system/cpu/cpu[0-9]*; do echo \$c \$(cat \$c/cpufreq/cpuinfo_max_freq 2>&1) \$(cat \$c/cpufreq/scaling_governor 2>&1); done; ls /sys/devices/system/cpu/cpufreq"
S 10_usb "dumpsys usb"
S 11_features "pm list features | grep -iE 'usb|sensor'"
S 12_adb_wifi "settings get global adb_wifi_enabled; settings get global adb_enabled; settings get global development_settings_enabled"
S 13_cpuinfo_features "grep -m2 -iE 'Features|CPU part' /proc/cpuinfo"
S 14_perf_hint "dumpsys performance_hint"
S 15_media_aaudio "dumpsys media.aaudio"
S 16_power_hal "dumpsys power | grep -iE 'mode|fixed|sustained|boost' | head -60"
S 17_ps_sensor "ps -A -T -o PID,TID,POLICY,RTPRIO,NI,PSR,CMD | grep -iE 'sensor|chub|shub|SensorService'"
S 18_kernel "uname -a; cat /proc/version"
S 19_irq_dir "ls /proc/irq | head -400"
