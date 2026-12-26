# -*- coding: utf-8 -*-
# Abo Arslan: the receiver wakes the computer of the house.
#   python3 wake.py find    learns the computer while it is awake (it is the one that answers on the door of Remote Desktop)
#   python3 wake.py go      wakes it, and tells when it answers
#   python3 wake.py state   awake or not
from __future__ import print_function
import io, json, os, re, socket, subprocess, sys, threading, time
R = os.environ.get("ABO_ROOT", ""); KEPT = R + "/etc/enigma2/abo_wake.json"; PORT = int(os.environ.get("ABO_PORT", "3389"))


def run(line):
    p = subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.communicate()[0].decode("utf-8", "replace")


def open_(ip, wait=1.5):
    s = socket.socket(); s.settimeout(wait)
    try:
        s.connect((ip, PORT)); return True
    except (OSError, socket.error):
        return False
    finally:
        s.close()


def mac(ip):
    for text in (run("ip neigh show %s" % ip), run("cat /proc/net/arp | grep '^%s '" % ip)):
        m = re.search(r"\b((?:[0-9a-f]{2}:){5}[0-9a-f]{2})\b", text, re.I)
        if m and m.group(1) != "00:00:00:00:00:00":
            return m.group(1).lower()


def kept():
    try:
        with io.open(KEPT, encoding="utf-8") as f:
            return json.load(f)
    except (IOError, OSError, ValueError):
        return None


def packet(address):
    return b"\xff" * 6 + bytes(bytearray(int(x, 16) for x in address.split(":"))) * 16


def house():
    m = re.search(r"default via (\d+\.\d+\.\d+)\.", run("ip route"))
    return m.group(1) if m else ""


what = sys.argv[1] if len(sys.argv) > 1 else "state"
print("=== ABO WAKE 1", what)
if what == "find":
    net, found = house(), []

    def look(ip):
        if open_(ip):
            found.append(ip)
    each = [threading.Thread(target=look, args=("%s.%d" % (net, n),)) for n in range(1, 255)] if net else []
    for i in range(0, len(each), 64):
        [t.start() for t in each[i:i + 64]]; [t.join() for t in each[i:i + 64]]
    good = [(ip, mac(ip)) for ip in found if mac(ip)]
    if len(good) == 1:
        with open(KEPT, "w") as f:
            json.dump({"ip": good[0][0], "mac": good[0][1]}, f)
        print("FOUND the computer:", good[0][0], "-- kept")
    else:
        print("NOT FOUND: the computer must be awake, with Remote Desktop on" if not good else "MORE THAN ONE: " + ", ".join(x[0] for x in good))
elif not kept():
    print("write first: python3 wake.py find   (while the computer is awake)")
elif what == "state":
    print("AWAKE" if open_(kept()["ip"]) else "ASLEEP OR OFF")
elif what == "go":
    one = kept()
    if open_(one["ip"]):
        print("AWAKE already")
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for n in range(5):
            for to in ("255.255.255.255", one["ip"].rsplit(".", 1)[0] + ".255"):
                for port in (9, 7):
                    try:
                        s.sendto(packet(one["mac"]), (to, port))
                    except (OSError, socket.error):
                        pass
            time.sleep(.3)
        print("called. Waiting up to 90 seconds ..."); sys.stdout.flush()
        begin = time.time()
        while time.time() - begin < 90 and not open_(one["ip"]):
            time.sleep(2)
        print("AWAKE after %d seconds" % (time.time() - begin) if open_(one["ip"]) else "NO ANSWER: it did not wake")
print("=== END")
