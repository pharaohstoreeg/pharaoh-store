# -*- coding: utf-8 -*-
# Abo Arslan: why does a channel say "Tune failed"? Second test: which way of writing the frequency does the tuner lock on at once?
# It writes the frequency in the channel file in a few ways, one after the other, and measures each. At the end, and also when it is
# broken off, the file is put back exactly as it was.
from __future__ import print_function
import glob, io, json, os, re, shutil, signal, sys, time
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


def turn(ref, quiet=False):
    web("/api/zap?sRef=" + quote(ref))
    start = time.time()
    time.sleep(HALF)
    first = None
    while time.time() - start < 17 * HALF:
        v = level()
        if v and first is None:
            first = time.time() - start
        if first is not None and time.time() - start > first + 2 * HALF:
            break
        time.sleep(HALF)
    v = level()
    return first if first is not None and v else None, v


FILES = [f for f in ("lamedb", "lamedb5") if os.path.isfile(E + f)]
OLD = ".abo_before"


def back():
    for f in FILES:
        if os.path.isfile(E + f + OLD):
            shutil.copy2(E + f + OLD, E + f + ".abo_new"); os.rename(E + f + ".abo_new", E + f)
    urlopen(WEB + "/web/servicelistreload?mode=0", timeout=20).read()
    for f in FILES:
        if os.path.isfile(E + f + OLD):
            os.remove(E + f + OLD)


def put(k, line):
    """The frequency k gets this line; everything else stays byte for byte. From the kept file, not from the last try."""
    for f in FILES:
        with open(E + f + OLD, "rb") as x:
            data = x.read()
        name = "0*%x:0*%x:0*%x" % k
        if f == "lamedb":
            new, n = re.subn(("(?im)^(%s\r?\n\\s*s )[-0-9:]+" % name).encode(), lambda m: m.group(1) + line.encode(), data, count=1)
        else:
            new, n = re.subn(("(?im)^(t:%s,s:)[-0-9:]+" % name).encode(), lambda m: m.group(1) + line.encode(), data, count=1)
        if not n:
            say("  not found in", f); raise SystemExit
        with open(E + f + ".abo_new", "wb") as x:
            x.write(new)
        shutil.copystat(E + f + OLD, E + f + ".abo_new"); os.rename(E + f + ".abo_new", E + f)
    urlopen(WEB + "/web/servicelistreload?mode=0", timeout=20).read()


def halt(*a):
    raise KeyboardInterrupt


for s in ("SIGHUP", "SIGTERM"):
    signal.signal(getattr(signal, s), halt)
say("=== ABO TUNE 2")
if any(os.path.isfile(E + f + OLD) for f in FILES):
    say("a test was broken off before: the file is put back first"); back(); say("start it again"); raise SystemExit
state = web("/api/statusinfo")
if str(state.get("inStandby")).lower() == "true":
    say("STANDBY: wake the receiver and try again"); raise SystemExit
if str(state.get("isRecording")).lower() == "true":
    say("RECORDING: try again when it is over"); raise SystemExit
boxes = [rows(x) for x in sorted(glob.glob(E + "userbouquet.*.tv"))]
refs = [r for b in boxes for r in b[1]]
line = lambda r: re.sub("^s ", "", tp.get(key(r)[1:], ""))
part_ = lambda r: line(r).split(":")
near = [r for r in refs if line(r).startswith("11862000:") and ":-70:" in line(r)][:1]
goal = []
for mhz in ("12284", "10834", "12360"):
    goal += [r for r in refs if line(r).startswith(mhz) and ":-70:" in line(r) and len(part_(r)) > 7][:1]
if not near or not goal:
    say("the channels were not found"); raise SystemExit
try:
    home = web("/api/getcurrent")["info"]["ref"]
except Exception:
    home = ""
WAYS = (("as it is", None, None, None), ("pilot off", None, None, "0"), ("pilot on", None, None, "1"), ("FEC auto", "0", None, None), ("all auto", "0", "0", None), ("QPSK auto", "0", "1", None))
try:
    for f in FILES:
        shutil.copy2(E + f, E + f + OLD)
    for n, r in enumerate(goal):
        say("--- %s   [%s]" % (about(r)[0], line(r)))
        for word, fec, mod, pilot in WAYS:
            f = part_(r)
            f[3], f[8], f[10] = fec or f[3], mod or f[8], pilot or f[10]
            put(key(r)[1:], ":".join(f))
            got = []
            for i in range(3 if n == 0 else 2):
                if turn(near[0])[0] is None:
                    got.append("(the other one did not lock)")
                first, v = turn(r)
                got.append("%.1fs/%.1f" % (first, v) if first is not None else "NO")
            say("  %-10s %s" % (word, "  ".join(got)))
except KeyboardInterrupt:
    pass
finally:
    back()
    same = [x for x in lines(E + "lamedb")] == all_
    if home:
        web("/api/zap?sRef=" + quote(home))
    say("the channel file is back as it was:", "yes" if same else "NO")
say("=== END")
