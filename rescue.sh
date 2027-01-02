#!/bin/sh
# For a receiver whose screen does not come up. Deletes nothing: what it takes aside is kept, and it says where.
trap '' HUP
R=${ROOT:-}; OUT=$R/home/root/rescue.txt; P=$R/usr/lib/enigma2/python/Plugins/Extensions; SET=$R/etc/enigma2/settings
W=${WAIT:-5}
mkdir -p $R/home/root
say() { echo "$*"; echo "$*" >> $OUT; }
alive() {
  a=$(timeout 9 wget -q -O - http://127.0.0.1/api/statusinfo 2>/dev/null | grep -c inStandby)
  [ "$a" -gt 0 ] 2>/dev/null && return 0
  timeout 9 wget -O /dev/null http://127.0.0.1/api/statusinfo 2>&1 | grep -q 401
}
pid() { ps | grep '[/ ]enigma2' | grep -v 'grep\|\.sh\|rescue' | awk '{print $1}' | tail -1; }
state() {
  n=$(pid); say "enigma2: ${n:-not running}"
  [ -n "$n" ] && { say "state $(grep State /proc/$n/status 2>/dev/null) wait $(cat /proc/$n/wchan 2>/dev/null)"; say "$(cat /proc/$n/stack 2>/dev/null | head -8)"; say "$(ls -l /proc/$n/fd 2>/dev/null | grep -i 'bt\|blue\|hci' | awk '{print $NF}' | head -5)"; }
}
wait_up() { k=0; while [ $k -lt 20 ]; do sleep $W; k=$((k+1)); alive && return 0; echo "... $k/20"; done; return 1; }
again() { init 4; sleep $W; killall -9 enigma2 2>/dev/null; sleep 1; "$@"; init 3; }
aside() { mv $P/AboConnect $R/home/root/AboConnect.off; }
plain() { cp $SET $R/home/root/settings.before_rescue && sed -i '/^config\.skin\.primary_skin=/d' $SET; }

: > $OUT
say "rescue 1  $(date)  up $(cut -d. -f1 /proc/uptime)s"
say "skin: $(grep '^config.skin.primary_skin' $SET)"
say "$(opkg list-installed 2>/dev/null | grep -i 'aboconnect\|skins-.*fhd\|dailyskin\|bluetooth')"
say "sound: $(cat /proc/stb/audio/btaudio 2>/dev/null)"
state
L=$(ls -t $R/home/root/logs/*crash*.log $R/media/hdd/*crash*.log 2>/dev/null | head -1)
[ -n "$L" ] && { say "last crash: $(ls -l $L)"; say "$(grep -A25 Traceback $L | tail -26)"; }
if alive; then say "RESULT 0: the screen is alive, nothing was changed"; exit 0; fi
if [ -d $P/AboConnect ]; then
  say "1: Connect is taken aside"; again aside
  if wait_up; then say "RESULT 1: up without Connect"; exit 0; fi
  state
fi
say "2: the image's own skin"; again plain
if wait_up; then say "RESULT 2: up with the image's own skin"; exit 0; fi
state
say "RESULT 3: still not up"
