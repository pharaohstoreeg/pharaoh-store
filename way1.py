# -*- coding: utf-8 -*-
# Abo Arslan: cable and Wi-Fi at the same time. Finds which of the two has the internet, and sends the receiver that way; the other one stays open for the house.
#   python3 way1.py          looks and puts it right (until the next start; nothing is written into the settings)
#   python3 way1.py look     looks only
from __future__ import print_function
import os, re, subprocess, sys, time
RESOLV = os.environ.get("ABO_RESOLV", "/etc/resolv.conf")
TRY = ("1.1.1.1", "9.9.9.9")


def say(*a):
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((u" ".join(u"%s" % x for x in a) + u"\n").encode("utf-8")); out.flush()


def run(line):
    p = subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.communicate()[0].decode("utf-8", "replace").strip()


def ok(line):
    return subprocess.call(line, shell=True, stdout=open(os.devnull, "w"), stderr=subprocess.STDOUT) == 0


def cards():
    out, name = [], ""
    for x in run("ip -4 addr").split("\n"):
        m = re.match(r"\d+: ([^:@ ]+)", x)
        if m:
            name = m.group(1)
        m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/(\d+)", x)
        if m and re.match(r"(eth|wlan|ra|wl|en)", name):
            out.append((name, m.group(1), int(m.group(2))))
    return out


def doors(card, own):
    """The routers of one card: those the routes name, then the usual one, then whoever answers there"""
    found = re.findall(r"^default via (\S+) dev %s\b" % re.escape(card), run("ip route"), re.M)
    base = own.rsplit(".", 1)[0]
    found += re.findall(r"^(\d+\.\d+\.\d+\.\d+) .*lladdr", run("ip neigh show dev %s" % card), re.M)
    found += [base + ".1", base + ".254"]
    out = []
    for x in found:
        if x not in out and x != own:
            out.append(x)
    return out[:8]


def net(card, door):
    """Does this router lead to the internet? Asked over a way for this one address only, which is taken away again."""
    for where in TRY:
        had = bool(re.search(r"^%s " % re.escape(where), run("ip route"), re.M))
        if had:
            continue
        if not ok("ip route add %s via %s dev %s" % (where, door, card)):
            continue
        try:
            for n in range(2):
                if ok("ping -c 1 -W 2 -I %s %s" % (card, where)):
                    return True
        finally:
            ok("ip route del %s via %s dev %s" % (where, door, card))
    return False


def name_():
    t = time.time()
    good = ok("python3 -c \"import socket; socket.setdefaulttimeout(8); socket.gethostbyname('raw.githubusercontent.com')\"")
    return good, time.time() - t


def main():
    look = "look" in sys.argv[1:]
    say("=== ABO WAY 1")
    say("--- before"); say(run("ip route"))
    say("name servers:", ", ".join(re.findall(r"^nameserver (\S+)", open(RESOLV).read() if os.path.exists(RESOLV) else "", re.M)) or "none")
    good, took = name_(); say("a name of the internet: %s, %.1f s" % ("found" if good else "NOT FOUND", took))
    say("--- the cards")
    ways = []
    for card, own, size in cards():
        door = next((d for d in doors(card, own) if net(card, d)), "")
        say("%s %s: %s" % (card, own, "internet through " + door if door else "NO internet"))
        if door:
            ways.append((card, door))
    if not ways:
        say(u"ولا الكابل ولا الواي فاي عليهم نت دلوقتي. ماغيرتش حاجة."); say("=== END"); return
    if look:
        say("=== END"); return
    ways.sort(key=lambda w: not w[0].startswith("eth"))               # both have it: the cable
    card, door = ways[0]
    for other, by in re.findall(r"^default via (\S+) dev (\S+)", run("ip route"), re.M):
        while ok("ip route del default via %s dev %s" % (other, by)):
            pass
    if not (ok("ip route add default via %s dev %s" % (door, card)) or ok("route add default gw %s %s" % (door, card))):
        say("STOP: the way could not be set"); say("=== END"); return
    old = open(RESOLV).read() if os.path.exists(RESOLV) else ""
    if not os.path.exists("/tmp/abo_resolv.old"):
        with open("/tmp/abo_resolv.old", "w") as f:
            f.write(old)
    with open(RESOLV, "w") as f:
        f.write("nameserver %s\nnameserver 1.1.1.1\noptions timeout:2 attempts:1\n" % door)
    say("--- after"); say(run("ip route"))
    good, took = name_(); say("a name of the internet: %s, %.1f s" % ("found" if good else "NOT FOUND", took))
    say(u"تمام: النت دلوقتي من %s، والتاني لسه شغال للبيت." % (u"الكابل" if card.startswith("eth") else u"الواي فاي") if good else u"الطريق اتغير بس الأسماء لسه مش بتيجي. ابعت الصورة دي.")
    say("=== END")


main()
