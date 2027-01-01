# -*- coding: utf-8 -*-
# Abo Arslan: which file holds the line to Telegram at this very moment? Only looks; changes nothing, sends nothing.
from __future__ import print_function
import glob, json, os, re, socket, struct, sys, time
LONG = int(os.environ.get("F_LONG", "100")); SITES = os.environ.get("F_SITES", "t.me,fury-activation.yassin-s76m.workers.dev").split(","); B = os.environ.get("F_BASE", "/usr/lib/enigma2/python/")
HIDE = [(re.compile(r"\d{7,}:[\w-]{30,}"), "(token)"), (re.compile(r"(?i)\b\w*(oscam|ncam|cccam|mgcamd|gbox|softcam|osmini)\w*\b"), "(...)")]
def say(t):
    for a, b in HIDE: t = a.sub(b, t)
    out = getattr(sys.stdout, "buffer", sys.stdout); out.write((t + "\n").encode("utf-8", "replace")); out.flush()
def read(p):
    try:
        with open(p, "rb") as f: return f.read()
    except (IOError, OSError): return b""
def pid():
    want = os.environ.get("F_PID")
    if want: return want
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        if re.search(br"(^|/)enigma2\0", read(p)): return p.split("/")[2]
say("== FuryBiss ==")
say("in its place: %s   kept aside: %s   waiting: %s" % (os.path.isdir(B + "Plugins/Extensions/FuryBiss"), os.path.isdir("/home/root/e2t_removed/FuryBiss"), read("/home/root/e2t_removed/.wait.json").decode("utf-8", "replace") or "-"))
P = pid()
if not P: say("the screen is not running"); sys.exit()
W = 4 if read("/proc/%s/exe" % P)[4:5] == b"\x01" else 8
maps = []
def look():
    del maps[:]
    for l in read("/proc/%s/maps" % P).decode("utf-8", "replace").split("\n"):
        q = l.split(None, 5)
        if len(q) == 6 and "x" in q[1] and q[5].startswith("/"): a, b = q[0].split("-"); maps.append((int(a, 16), int(b, 16), q[5]))
look()
say("== packed code that the screen has loaded ==")
for n in sorted(set(m[2] for m in maps if "/enigma2/" in m[2] or B in m[2])): say("  " + n.replace(B, ""))
ours = [m for m in maps if '/enigma2/' in m[2] or B in m[2]]; low, high = min([m[0] for m in ours] or [0]), max([m[1] for m in ours] or [0])
far = set()
try:
    got = json.loads(read("/tmp/netwatch/open.json").decode("utf-8"))["ips"]
    far |= set(ip for ip, v in got.items() if v[0] in SITES)
except Exception: pass
for s in SITES:
    try: far |= set(x[4][0] for x in socket.getaddrinfo(s, 443, socket.AF_INET))
    except Exception: pass
def num(ip): return "%08X" % struct.unpack("=I", socket.inet_aton(ip))[0]
want = dict((num(ip), ip) for ip in far)
mem = open("/proc/%s/mem" % P, "rb", 0)
def grab(at, n):
    while n >= 1024:
        try: mem.seek(at); return mem.read(n)
        except (OSError, IOError, ValueError, OverflowError): n //= 2
    return b""
def nodes():
    out = {}
    for k in ("tcp", "tcp6"):
        for l in read("/proc/net/" + k).decode().split("\n")[1:]:
            q = l.split()
            if len(q) > 9 and q[2].split(":")[0][-8:] in want: out["socket:[%s]" % q[9]] = want[q[2].split(":")[0][-8:]]
    return out
hits, seen, lines, how, t0, bare = {}, 0, set(), {}, time.time(), {}
say("== watching for %d seconds ==" % LONG)
while time.time() - t0 < LONG:
    live = nodes()
    if not live: time.sleep(.05); continue
    fds = {}
    for f in glob.glob("/proc/%s/fd/*" % P):
        try: l = os.readlink(f)
        except OSError: continue
        if l in live: fds[int(f.split("/")[-1])] = l; lines.add(l)
    if not fds: time.sleep(.03); continue
    for t in glob.glob("/proc/%s/task/*" % P):
        q = read(t + "/syscall").split()
        if len(q) >= 9:
            args, sp = [int(x, 16) for x in q[1:7]], int(q[7], 16); mine = args[0] in fds
            if not mine and args[0] > 65536:
                d = grab(args[0], 1024)[:4]; mine = len(d) == 4 and struct.unpack("=i", d)[0] in fds
            if not mine: continue
            how["syscall"] = how.get("syscall", 0) + 1
        else: continue
        seen += 1; stack = grab(sp, 131072); n = len(stack) // W
        names = []
        for v in struct.unpack("=%d%s" % (n, "I" if W == 4 else "Q"), stack[:n * W]):
            if low <= v < high:
                for a, b, name in ours:
                    if a <= v < b:
                        if name not in names: names.append(name)
                        break
        for name in names: hits[name] = hits.get(name, 0) + 1
        if not names: bare["python"] = bare.get("python", 0) + 1
    if seen >= 40: break
    time.sleep(.03)
say("lines to the sites: %d   looks that caught one: %d" % (len(lines), seen))
for name, n in sorted(hits.items(), key=lambda x: -x[1]): say("  %d x  %s" % (n, name.replace(B, "")))
if bare: say("  %d x  plain Python, no packed file" % bare["python"])
if not seen: say("  syscall file: %s" % (read("/proc/%s/task/%s/syscall" % (P, P))[:60].decode() or "none"))
say("== texts in the memory of the screen ==")
told = {}; rule = re.compile(br"[\x20-\x7e]{0,70}(?:t\.me/|fury-activation)[\x20-\x7e]{0,60}")
mods = {}
for l in read("/proc/%s/maps" % P).decode("utf-8", "replace").split("\n"):
    q = l.split(None, 5)
    if len(q) < 5 or not q[1].startswith("rw") or len(q) == 6 and q[5].startswith("/dev"): continue
    a, b = [int(x, 16) for x in q[0].split("-")]
    while a < b:
        try: mem.seek(a); d = mem.read(min(b - a, 4 << 20))
        except (OSError, IOError, ValueError, OverflowError): break
        if not d: break
        for m in rule.findall(d): told[m] = told.get(m, 0) + 1
        for m in re.findall(br"Plugins\.Extensions\.[A-Za-z0-9_]*[Ff]ury[\w.]*|/Extensions/[\w/.-]*[Ff]ury[\w/.-]*", d): mods[m] = mods.get(m, 0) + 1
        a += len(d)
short = {}
for m, n in told.items():
    u = re.search(br"(?:https?://)?(?:t\.me/|[\w.-]*fury-activation)[\w./?=&%+-]{0,50}", m)
    if u: short[u.group(0)] = short.get(u.group(0), 0) + n
for m, n in sorted(short.items(), key=lambda x: -x[1])[:25]: say("  %d x  %s" % (n, m.decode("latin1")))
for m, n in sorted(mods.items(), key=lambda x: -x[1])[:12]: say("  %d x  %s" % (n, m.decode("latin1")))
say("== end ==")
