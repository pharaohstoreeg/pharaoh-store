# -*- coding: utf-8 -*-
# Abo Arslan: why does a channel say "Tune failed"? Turns to a few channels in turn, measures how soon the tuner locks, and goes back
# to the channel that was on. It changes no file.
from __future__ import print_function
import glob, io, json, os, re, sys, time
try:
    from urllib.request import urlopen
    from urllib.parse import quote
except ImportError:
    from urllib import urlopen, quote
R = os.environ.get("ABO_ROOT", "")
E = R + "/etc/enigma2/"
HALF = float(os.environ.get("ABO_HALF", ".5"))


def say(*a):
    text = u" ".join(u"%s" % x for x in a)
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((text + u"\n").encode("utf-8")); out.flush()


def lines(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read().split("\n")
    except (IOError, OSError):
        return []


sets = dict(x.split("=", 1) for x in lines(E + "settings") if "=" in x)
WEB = os.environ.get("ABO_WEB") or "http://127.0.0.1:%s" % sets.get("config.OpenWebif.port", "80")


def web(what):
    return json.loads(urlopen(WEB + what, timeout=10).read().decode("utf-8", "replace"))


tp, names, part, all_ = {}, {}, "", lines(E + "lamedb")
for i, x in enumerate(all_):
    if x in ("transponders", "services"):
        part = x
    elif x == "end":
        part = ""
    elif part == "transponders" and re.match(r"^[0-9a-f]+:[0-9a-f]+:[0-9a-f]+$", x):
        tp[tuple(int(n, 16) for n in x.split(":"))] = all_[i + 1].strip()
    elif part == "services" and re.match(r"^[0-9a-f]+:[0-9a-f]+:[0-9a-f]+:[0-9a-f]+:\d+:", x):
        p = x.split(":")
        names[(int(p[0], 16),) + tuple(int(n, 16) for n in p[1:4])] = all_[i + 1]


def key(ref):
    p = ref.split(":")
    try:
        return tuple(int(p[n], 16) for n in (3, 6, 4, 5))
    except (ValueError, IndexError):
        return None


def about(ref):
    k = key(ref)
    return names.get(k, "?"), tp.get(k[1:], "no frequency") if k else "?"


def rows(path):
    title, some = os.path.basename(path), []
    for x in lines(path):
        if x.startswith("#NAME"):
            title = x[6:].strip()
        elif x.startswith("#SERVICE"):
            ref = x[8:].strip(" :\r")
            p = ref.split(":")
            if p[0] == "1" and len(p) >= 10 and p[1] == "0" and p[2] != "2" and "%3a" not in ref.lower() and key(ref) and key(ref)[1]:
                some.append(":".join(p[:10]) + ":")
    return title, some


def level():
    """dB while locked, otherwise 0"""
    try:
        s = web("/api/signal")
        db = float(re.sub(r"[^0-9.]", "", str(s.get("snr_db", s.get("snrdb", 0)))) or 0)
        n = float(re.sub(r"[^0-9.]", "", str(s.get("snr", 0))) or 0)
        return db or n / 10. if n > 0 else 0
    except Exception:
        return 0


def turn(ref):
    web("/api/zap?sRef=" + quote(ref))
    start = time.time()
    time.sleep(HALF)
    first = None
    while time.time() - start < 20 * HALF:
        v = level()
        if v and first is None:
            first = time.time() - start
        if first is not None and time.time() - start > first + 4 * HALF:
            break
        time.sleep(HALF)
    v = level()
    try:
        now = web("/api/getcurrent")["info"]["ref"]
    except Exception:
        now = "?"
    own = "" if now.upper().rstrip(":") == ref.upper().rstrip(":") else "   on air: " + (now.split(":")[0] + " (internet)" if not now.startswith("1:") else now)
    say("  %-22s %s%s" % (about(ref)[0][:22], "lock %.1f s, %.1f" % (first, v) if first is not None and v else "locked and LOST" if first is not None else "NO LOCK", own))
    return first is not None and v > 0


say("=== ABO TUNE 1")
boxes = [rows(x) for x in sorted(glob.glob(E + "userbouquet.*.tv"))]
like = re.compile(u"اسلام|إسلام|دين|قر[آا]ن|islam|relig|quran|دينى", re.I)
want = re.compile(u"sun+ah|السن[ةه]|qur.?a+n|القر[آا]ن", re.I)
box = sorted([b for b in boxes if like.search(b[0]) and b[1]], key=lambda b: -sum(1 for r in b[1][:4] if want.search(about(r)[0])))
if not box:
    box = [b for b in boxes if any(want.search(about(r)[0]) for r in b[1])]
if not box:
    say("no such bouquet. All:", ", ".join(b[0] for b in boxes)); raise SystemExit
title, some = box[0]
try:
    joined = json.load(io.open(E + "nile_links.json", encoding="utf-8")).get("links", {})
except Exception:
    joined = {}
say("bouquet:", title)
for r in some[:6]:
    n, t = about(r)
    say("  %-22s %s  [%s]%s" % (n[:22], r[:-1], t, "  JOINED" if r[:-1].upper() in joined else ""))
say("other rows with these names:")
seen = set(some[:6])
for b in boxes:
    for r in b[1]:
        if r not in seen and want.search(about(r)[0]) and len(seen) < 22:
            seen.add(r); say("  %-22s [%s]" % (about(r)[0][:22], about(r)[1]))
say("tuners:")
for k in sorted(sets):
    if re.match(r"config\.Nims\.\d+\.", k) and not re.search("password|user", k):
        say("  " + k[12:] + "=" + sets[k][:80])
for x in lines(R + "/proc/bus/nim_sockets"):
    if x.startswith("NIM") or "Name" in x:
        say("  " + x.strip())
for f in ("trimotor", "nile_player"):
    got = [x for x in lines(R + "/tmp/%s.log" % f) if not re.search("://", x)][-14:]
    if got:
        say("--- " + f); [say("  " + x[:150]) for x in got]
try:
    state = web("/api/statusinfo")
except Exception as e:
    say("web:", type(e).__name__, str(e)[:100]); raise SystemExit
if str(state.get("inStandby")).lower() == "true":
    say("STANDBY: wake the receiver and try again"); raise SystemExit
if str(state.get("isRecording")).lower() == "true":
    say("RECORDING: try again when it is over"); raise SystemExit
try:
    home = web("/api/getcurrent")["info"]["ref"]
except Exception:
    home = ""
test = some[:3]
place = lambda r: (key(r)[1] >> 16, tp.get(key(r)[1:], ""))
near = [r for b in boxes for r in b[1] if place(r)[0] == place(test[0])[0] and place(r)[1] and place(r)[1] not in [place(t)[1] for t in test]][:1]
far = [r for b in boxes for r in b[1] if place(r)[0] != place(test[0])[0] and place(r)[1]][:1]
try:
    for word, first in (("same satellite", near), ("other satellite", far)):
        for r in first:
            say("--- from a channel of the %s" % word)
            for t in test:
                turn(r)
                if not turn(t):
                    say("  again:"); turn(t); turn(r); turn(t)
    say("--- one after the other")
    for t in test:
        turn(t)
finally:
    if home:
        web("/api/zap?sRef=" + quote(home))
say("=== END")
