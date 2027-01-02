#!/bin/sh
# Why does the screen not come up? Reads, starts the screen once by hand and listens to it, then starts it the usual way. Changes no file but its own.
trap '' HUP
R=${ROOT:-}; OUT=$R/home/root/look.txt; LOG=${LOG:-/tmp/e2run.log}; W=${WAIT:-5}; BIN=${BIN:-/usr/bin/enigma2.sh}
mkdir -p $R/home/root 2>/dev/null
say() { echo "$*"; echo "$*" >> $OUT 2>/dev/null; }
clean() { sed 's#[a-zA-Z]*://[^ ]*#URL#g;s#\([Pp]ass[a-z]*[=: ]*\)[^ ]*#\1***#g' | cut -c1-230; }
alive() { a=$(timeout 9 wget -q -O - http://127.0.0.1/api/statusinfo 2>/dev/null | grep -c inStandby); [ "$a" -gt 0 ] && return 0; timeout 9 wget -O /dev/null http://127.0.0.1/api/statusinfo 2>&1 | grep -q 401; }
: > $OUT 2>/dev/null || echo "CANNOT WRITE: the memory is full or read-only"
say "look 1  $(date)  up $(cut -d. -f1 /proc/uptime)s  $(runlevel 2>/dev/null)"
say "== space"; say "$(df -h 2>/dev/null | grep -v 'tmpfs\|devtmp\|//\|:/' | head -12)"; say "$(df -i / 2>/dev/null | tail -1)"; say "$(grep 'MemTotal\|MemFree\|MemAvail\|SwapFree' /proc/meminfo)"
t=$R/usr/lib/.look; (echo 1 > $t) 2>/dev/null && { rm -f $t; say "writing works"; } || say "WRITING FAILS"
say "== running"; say "$(ps w 2>/dev/null | grep -i 'enigma\|egami\|e2\|opkg\|python\|showiframe\|mount' | grep -v 'grep\|look' | clean | head -20)"
say "== settings $(wc -l < $R/etc/enigma2/settings) lines, $(ls -l $R/etc/enigma2/settings | awk '{print $5}') bytes"
say "== logs"; say "$(ls -lt $R/home/root/logs 2>/dev/null | head -5)"
N=$(ls -t $R/home/root/logs/*crash*.log 2>/dev/null | head -1); [ -n "$N" ] && find $N -mmin -120 2>/dev/null | grep -q . && say "$(tail -40 $N | clean)"
say "== starter"; say "$(grep -v '^ *#\|^ *$' $BIN | clean | head -50)"
say "== by hand"
init 4; sleep $W; killall -9 enigma2 2>/dev/null; sleep 1
sh $BIN > $LOG 2>&1 & S=$!
k=0; up=""; while [ $k -lt 14 ]; do sleep $W; k=$((k+1)); alive && { up=1; break; }; kill -0 $S 2>/dev/null || { say "the starter ended after $((k*5)) s"; break; }; echo "... $k/14"; done
[ -n "$up" ] && say "ANSWERS after about $((k*5)) s"
n=$(pidof enigma2 2>/dev/null | awk '{print $1}'); say "process: ${n:-none}"
if [ -n "$n" ]; then for t in $(ls /proc/$n/task | head -40); do echo "$(cat /proc/$n/task/$t/comm 2>/dev/null) $(cat /proc/$n/task/$t/wchan 2>/dev/null)"; done | sort | uniq -c | sort -rn | head -12 > /tmp/look.t; say "$(cat /tmp/look.t)"; fi
say "== faults"; say "$(grep -n -i -A14 'traceback\|segmentation\|fatal\|no space\|read-only\|FC_\|cannot open\|signal 11' $LOG | clean | head -70)"
say "== last words"; say "$(tail -45 $LOG | clean)"
kill $S 2>/dev/null; killall -9 enigma2 2>/dev/null; sleep 1; init 3
k=0; while [ $k -lt 30 ]; do sleep $W; k=$((k+1)); alive && { say "RESULT UP after $((k*5)) s"; exit 0; }; echo "... $k/30"; done
say "RESULT STILL NOT UP"
