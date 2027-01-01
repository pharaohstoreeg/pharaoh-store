# -*- coding: utf-8 -*-
# Abo Arslan: what in the image itself reads Telegram? Looks at files only: changes nothing, sends nothing.
from __future__ import print_function
import glob, hashlib, marshal, os, re, sys, time
B = "/usr/lib/enigma2/python/"
HIDE = [(re.compile(r"\d{7,}:[\w-]{30,}"), "(token)"), (re.compile(r"(?i)\b\w*(oscam|ncam|cccam|mgcamd|gbox|softcam|osmini)\w*\b"), "(...)"), (re.compile(r"(?i)((?:pass(?:word)?|user(?:name)?|mac|token|key)[\"']?\s*[=:]\s*)\S+"), r"\1(hidden)")]
def say(t):
    for a, b in HIDE: t = a.sub(b, t)
    out = getattr(sys.stdout, "buffer", sys.stdout); out.write((t + "\n").encode("utf-8", "replace")); out.flush()
def read(p):
    try:
        with open(p, "rb") as f: return f.read()
    except (IOError, OSError): return b""
owned = {}
for i in ("/var/lib/opkg/info/", "/usr/lib/opkg/info/"):
    for p in glob.glob(i + "*.list"):
        for l in read(p).decode("utf-8", "replace").split("\n"):
            if l.startswith("/usr/lib/enigma2/python/"): owned[l.split("\t")[0]] = os.path.basename(p)[:-5]
def day(p): return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
def whose(p): return owned.get(p) or owned.get(p + "c") or owned.get(p[:-1]) or "NOBODY"
NET = re.compile(br"t\.me|telegram|urllib|requests|getaddrinfo|urlopen|workers\.dev|b64decode|zlib|marshal|exec\(", re.I)
def words(p):
    "names and texts of a file, packed or not"
    d = read(p)
    if p.endswith(".py"): return [l.strip() for l in d.decode("utf-8", "replace").split("\n") if NET.search(l.encode("utf-8"))]
    out = []
    try:
        def walk(c, where):
            hit = sorted(set(n for n in c.co_names if NET.search(n.encode()))); txt = [str(x) for x in c.co_consts if isinstance(x, (str, bytes)) and NET.search(x if isinstance(x, bytes) else x.encode("utf-8"))]
            if hit or txt: out.append("%s: %s | %s" % (where, ", ".join(hit), " ; ".join(x[:90] for x in txt[:4])))
            big = [x for x in c.co_consts if isinstance(x, (str, bytes)) and len(x) > 1500]
            if big: out.append("%s: a packed text of %d signs" % (where, len(big[0])))
            for x in c.co_consts:
                if hasattr(x, "co_code"): walk(x, where + "." + x.co_name)
        walk(marshal.loads(d[16:]), "")
    except Exception as e: out.append("unreadable: %s" % type(e).__name__)
    return out
say("== Components/Task ==")
for p in sorted(glob.glob(B + "Components/Task*")):
    say("%s  %d bytes  %s  md5 %s  package: %s" % (p.replace(B, ""), os.path.getsize(p), day(p), hashlib.md5(read(p)).hexdigest()[:12], whose(p)))
    for w in words(p)[:14]: say("    " + w[:190])
base = [os.path.getmtime(p) for p in glob.glob(B + "Components/*.py*")]; base.sort(); mid = base[len(base) // 2] if base else 0
say("== files of the image that belong to nobody, or are newer than it (the image: %s) ==" % time.strftime("%Y-%m-%d", time.localtime(mid)))
n = 0
for f in ("", "Components/", "Components/Converter/", "Components/Renderer/", "Components/Sources/", "Screens/", "Tools/"):
    for p in sorted(glob.glob(B + f + "*.py") + glob.glob(B + f + "*.pyc") + glob.glob(B + f + "*.so")):
        mine = re.search(r"(?i)pharaoh|abo|lcdweather|aqsa|haram|nabawi", p)
        if mine or not (whose(p) == "NOBODY" or os.path.getmtime(p) > mid + 86400 * 2): continue
        hit = [] if p.endswith(".so") else words(p)
        if NET.search(read(p)) or hit:
            n += 1
            if n <= 40: say("%s  %s  %s" % (p.replace(B, ""), day(p), whose(p))); [say("      " + w[:150]) for w in hit[:2]]
say("(%d)" % n)
say("== where the names stand ==")
for root in (B, "/usr/bin", "/usr/script", "/usr/share/enigma2", "/etc", "/home/root", "/var/spool/cron"):
    for d, s, names in os.walk(root):
        if "e2t_removed" in d or "NetWatch" in d or "/logs" in d: continue
        for x in names:
            p = os.path.join(d, x)
            try:
                if os.path.islink(p) or os.path.getsize(p) > 12000000 or x.endswith((".png", ".jpg", ".log")): continue
            except OSError: continue
            data = read(p); got = sorted(set(re.findall(br"fury-activation|workers\.dev|t\.me/s/[\w+]{3,40}|api\.telegram\.org", data)))
            if got: say("%s  %s" % (p.replace(B, ""), ", ".join(g.decode() for g in got)))
say("== end ==")
