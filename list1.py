# -*- coding: utf-8 -*-
# Abo Arslan: how the channel lists are arranged. Reads only. No address of an IPTV channel is shown or kept.
#   python3 list1.py
from __future__ import print_function
import collections, gzip, io, os, re, sys
D = os.environ.get("ABO_E2", "/etc/enigma2/")
TO = os.environ.get("ABO_TO", "/media/hdd/abo_list.txt.gz")
out = getattr(sys.stdout, "buffer", sys.stdout)


def say(text):
    out.write((text + u"\n").encode("utf-8"))


def read(name):
    try:
        with io.open(os.path.join(D, name), encoding="utf-8", errors="replace") as f:
            return f.read()
    except (IOError, OSError):
        return u""


def place(ns):
    n = ns >> 16
    return u"IP" if not n else u"T" if n == 0xEEEE else u"C" if n == 0xFFFF else u"%g%s" % ((n / 10.0, u"E") if n <= 1800 else ((3600 - n) / 10.0, u"W"))


names = {}
lines = read("lamedb").split(u"\n")
at = lines.index(u"services") + 1 if u"services" in lines else len(lines)
while at + 2 < len(lines) and lines[at] != u"end":
    p = lines[at].split(u":")
    try:
        names[(int(p[0], 16), int(p[1], 16), int(p[2], 16), int(p[3], 16))] = lines[at + 1]
    except (ValueError, IndexError):
        pass
    at += 3
everything = collections.Counter(place(k[1]) for k in names)
full, used, seen = [], collections.Counter(), set()


def count(c):
    return u" ".join(u"%s:%d" % x for x in c.most_common(5)) + (u" +%d" % (len(c) - 5) if len(c) > 5 else u"")


def bouquet(file, n, depth=0):
    rows = read(file).split(u"\n")
    title = rows[0][6:].strip() if rows and rows[0].startswith(u"#NAME") else file
    parts, sats, first, subs = [[u"", 0, collections.Counter()]], collections.Counter(), [], []
    kept = []
    for i, row in enumerate(rows):
        if not row.startswith(u"#SERVICE"):
            continue
        f = row[8:].strip(u": ").split(u":")
        said = rows[i + 1][12:].strip(u": ") if i + 1 < len(rows) and rows[i + 1].startswith(u"#DESCRIPTION") else u""
        try:
            kind, flags, ns = int(f[0]), int(f[1]), int(f[6], 16)
            key = (int(f[3], 16), ns, int(f[4], 16), int(f[5], 16))
        except (ValueError, IndexError):
            continue
        inner = re.search(u'FROM BOUQUET "([^"]+)"', row)
        if inner:
            subs.append(inner.group(1))
            continue
        if flags & 64:
            name = said or (f[11] if len(f) > 11 else u"") or u"---"
            parts.append([name, 0, collections.Counter()])
            kept.append(u"   == " + name)
            continue
        if flags & 512 or flags & 832:
            continue
        net = len(f) > 10 and bool(f[10])
        where = u"IP" if net else place(ns)
        name = said or (f[-1] if net and len(f) > 11 else u"") or names.get(key, u"?")
        if net and re.search(u"[/@=]|%3a|%2f", name, re.I):          # a piece of its address, not a name
            name = u"(IPTV)"
        parts[-1][1] += 1; parts[-1][2][where] += 1; sats[where] += 1; used[where] += 1; seen.add(key)
        first.append(name)
        kept.append(u"   %s\t%s" % (where, name))
    full.append(u"%s%s. %s" % (u"  " * depth, n, title)); full.extend(kept)
    say(u"%s%s. %s | %d | %s" % (u"  " * depth, n, title, sum(sats.values()), count(sats)))
    heads = [x for x in parts[1:]]
    if heads:
        say(u"%s     >> %s" % (u"  " * depth, u" / ".join(u"%s(%d)" % (x[0][:26], x[1]) for x in heads[:14]) + (u" +%d" % (len(heads) - 14) if len(heads) > 14 else u"")))
    elif first:
        say(u"%s     %s" % (u"  " * depth, u", ".join(x[:18] for x in first[:3])))
    if depth < 3:
        for k, one in enumerate(subs, 1):
            bouquet(one, u"%s.%d" % (n, k), depth + 1)


for root in ("bouquets.tv", "bouquets.radio"):
    say(u"=== " + root)
    full.append(u"=== " + root)
    for n, file in enumerate(re.findall(u'FROM BOUQUET "([^"]+)"', read(root)), 1):
        bouquet(file, u"%d" % n)
say(u"=== in all: %d channels known, %d in the lists" % (len(names), sum(used.values())))
say(u"known:  " + u" ".join(u"%s:%d" % x for x in everything.most_common(40)))
say(u"listed: " + u" ".join(u"%s:%d" % x for x in used.most_common(40)))
try:
    with gzip.open(TO, "wb") as f:
        f.write(u"\n".join(full).encode("utf-8"))
    say(u"all names: " + TO)
except (IOError, OSError) as e:
    say(u"the file was not written: %s" % e)
say(u"=== END")
