# -*- coding: utf-8 -*-
# Abo Arslan: how does the receiver itself know that a channel has no picture? Watches for one minute while YOU change channels.
# It changes no file and no channel.
from __future__ import print_function
import glob, io, json, os, sys, time
try:
    from urllib.request import urlopen
except ImportError:
    from urllib import urlopen
R = os.environ.get("ABO_ROOT", ""); MANY = int(os.environ.get("ABO_MANY", "60"))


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


say("=== ABO BLACK 1")
say("in vmpeg/0: " + " ".join(sorted(os.path.basename(x) for x in glob.glob(R + "/proc/stb/vmpeg/0/*")))[:400])
WHAT = [n for n in ("xres", "yres", "framerate", "progressive", "aspect", "fallback", "gamma") if os.path.exists(R + "/proc/stb/vmpeg/0/" + n)]
last = None
for n in range(MANY):
    i = web("/api/getcurrent").get("info", {}) or {}
    ecm = "-"
    try:
        ecm = "%d s old" % (time.time() - os.path.getmtime(R + "/tmp/ecm.info"))
    except OSError:
        pass
    now = "%-18s web %sx%s crypt=%s | %s" % (str(i.get("name", "?"))[:18], i.get("width"), i.get("height"), i.get("iscrypted", i.get("isCrypted")), " ".join("%s=%s" % (k, read(R + "/proc/stb/vmpeg/0/" + k)) for k in WHAT))
    if now != last:
        say("%3d  %s | ecm %s" % (n, now, ecm)); last = now
    time.sleep(1)
say("=== END")
