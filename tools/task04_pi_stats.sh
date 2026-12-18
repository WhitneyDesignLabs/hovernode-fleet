#!/bin/bash
# Task 4 bench script (not fleet code): once a minute, append one JSON line about the Pi and the stand-in process.
#   tools/task04_pi_stats.sh <stand-in pid> <file>
# Fields: time; stand-in RSS (MB) and CPU seconds (null once it has gone); Pi available memory (MB), temperature
# (C), load averages, and `vcgencmd get_throttled`. Runs until killed.
PID="$1"; OUT="$2"
[ -n "$PID" ] && [ -n "$OUT" ] || { echo "usage: $0 <stand-in pid> <file>" >&2; exit 2; }
TCK=$(getconf CLK_TCK)
while true; do
  rss=null; cpu=null
  if [ -r "/proc/$PID/stat" ]; then
    rss=$(awk '/^VmRSS:/{printf "%.2f", $2/1024}' "/proc/$PID/status")
    cpu=$(awk -v t="$TCK" '{printf "%.2f", ($14+$15)/t}' "/proc/$PID/stat")
  fi
  avail=$(awk '/^MemAvailable:/{printf "%.0f", $2/1024}' /proc/meminfo)
  temp=$(awk '{printf "%.1f", $1/1000}' /sys/class/thermal/thermal_zone0/temp)
  read -r l1 l5 l15 _ < /proc/loadavg
  thr=$(vcgencmd get_throttled 2>/dev/null | cut -d= -f2)
  printf '{"time":"%s","unix":%s,"standin":{"pid":%s,"rss_mb":%s,"cpu_s":%s},"pi":{"avail_mb":%s,"temp_c":%s,"load":[%s,%s,%s],"throttled":"%s"}}\n' \
    "$(date +%Y-%m-%dT%H:%M:%S)" "$(date +%s)" "$PID" "$rss" "$cpu" "$avail" "$temp" "$l1" "$l5" "$l15" "${thr:-unknown}" >> "$OUT"
  sleep 60
done
