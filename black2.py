# -*- coding: utf-8 -*-
# Abo Arslan: how does the receiver itself know that a channel has no picture? Turns to some open and some locked channels of Nilesat,
# writes what the receiver tells of the picture, and goes back to the channel that was on. It changes no file.
from __future__ import print_function
import glob, io, json, os, sys, time
try:
    from urllib.request import urlopen
    from urllib.parse import quote
except ImportError:
    from urllib import urlopen, quote
R = os.environ.get("ABO_ROOT", ""); LONG = int(os.environ.get("ABO_LONG", "9"))


def say(text):
    out = getattr(sys.stdout, "buffer", sys.stdout); out.write((text + u"\n").encode("utf-8")); out.flush()


def read(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read(60).strip()
    except (IOError, OSError):
        return "-"


port = "80"
for x in io.open(R + "/etc/enigma2/settings", encoding="utf-8", errors="replace") if os.path.exists(R + "/etc/enigma2/settings") else []:
    if x.startswith("config.OpenWebif.port="):
        port = x.split("=")[1].strip()
WEB = os.environ.get("ABO_WEB") or "http://127.0.0.1:" + port


def web(what):
    try:
        return json.loads(urlopen(WEB + what, timeout=5).read().decode("utf-8", "replace"))
    except Exception:
        return {}


say("=== ABO BLACK 3")
say("in vmpeg/0: " + " ".join(sorted(os.path.basename(x) for x in glob.glob(R + "/proc/stb/vmpeg/0/*")))[:400])
WHAT = [n for n in ("xres", "yres", "framerate", "progressive", "aspect", "fallback", "gamma") if os.path.exists(R + "/proc/stb/vmpeg/0/" + n)]
last = None


def state(word):
    global last
    i = web("/api/getcurrent").get("info", {}) or {}
    try:
        ecm = "yes" if time.time() - os.path.getmtime(R + "/tmp/ecm.info") < 15 else "old"
    except OSError:
        ecm = "-"
    now = "%-18s web %sx%s | %s | ecm %s" % (str(i.get("name", "?"))[:18], i.get("width"), i.get("height"), " ".join("%s=%s" % (k, read(R + "/proc/stb/vmpeg/0/" + k)) for k in WHAT if k not in ("fallback", "gamma")), ecm)
    if now != last:
        say("  %-5s %s" % (word, now)); last = now


def lines(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read().split("\n")
    except (IOError, OSError):
        return []


# which channels are open and which are not: the receiver has it in lamedb (C: = a system of locking)
locked, name, all_ = {}, {}, lines(R + "/etc/enigma2/lamedb")
for n, x in enumerate(all_[:-2]):
    p = x.split(":")
    if len(p) >= 6 and len(p[1]) == 8 and p[4] in ("1", "25", "31", "22", "17"):
        k = tuple(int(q, 16) for q in p[:4]); locked[k] = "C:" in all_[n + 2]; name[k] = all_[n + 1]
opened, shut, web_ = [], [], []
for f in sorted(glob.glob(R + "/etc/enigma2/userbouquet.*.tv")):
    for x in lines(f):
        if not x.startswith("#SERVICE "):
            continue
        ref = x[9:].strip("\r"); p = ref.split(":")
        if len(p) > 9 and "%3a" in ref.lower():
            web_.append(ref)
        elif len(p) > 9 and p[0] == "1" and p[1] == "0":
            k = tuple(int(p[q], 16) for q in (3, 6, 4, 5))
            if k in locked and k[1] >> 16 == 0xDCA:              # Nilesat, where the dish stands
                (shut if locked[k] else opened).append(":".join(p[:10]) + ":")
one = lambda some: list(dict.fromkeys(some)) if sys.version_info[0] > 2 else sorted(set(some))
opened, shut = one(opened), one(shut); say("open %d, locked %d, internet %d" % (len(opened), len(shut), len(web_)))
if str(web("/api/statusinfo").get("inStandby")).lower() == "true":
    say("STANDBY: wake the receiver and try again"); raise SystemExit
if str(web("/api/statusinfo").get("isRecording")).lower() == "true":
    say("RECORDING: try again when it is over"); raise SystemExit
home = (web("/api/getcurrent").get("info") or {}).get("ref", ""); state("now")
step = max(1, len(shut) // 4); turn = [("open", x) for x in opened[:1]] + [("lock", x) for x in shut[::step][:4]] + [("open", x) for x in opened[1:2]] + [("web", x) for x in web_[:1]] + [("lock", x) for x in shut[1:2]]
try:
    for word, ref in turn:
        r = web("/api/zap?sRef=" + quote(ref)); say("--- %s  %s" % (word, "" if r.get("result") else "NOT TURNED: %s" % (str(r)[:120] or "no answer")))
        for n in range(LONG):
            time.sleep(1); state("%ds" % (n + 1))
finally:
    if home:
        web("/api/zap?sRef=" + quote(home))
say("=== END")
