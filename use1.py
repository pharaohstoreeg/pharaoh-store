# -*- coding: utf-8 -*-
# Abo Arslan: where do the megabytes of this receiver go? Looks for 3 minutes, changes nothing, sends nothing anywhere.
# Names and addresses of IPTV servers are never written: they are only counted.
from __future__ import division
import glob, os, re, socket, struct, sys, time

LONG = int(sys.argv[1]) if len(sys.argv) > 1 else 180
KINDS = (("YouTube", r"youtube|googlevideo|ytimg|youtu\.be"), ("Google", r"google|gstatic|1e100"), ("GitHub (المتجر)", r"github"), ("تحديثات الصورة والبلجنز", r"openatv|egami|opendroid|openpli|openvix|openspa|oe-alliance|mynonpublic|feed|dreamosat|vuplus|pure2|opkg|debian|sourceforge"),
         ("الطقس", r"weather|msn|open-meteo|accuweather|meteo"), ("الساعة (NTP)", r"ntp|pool\.|time\."), ("Tailscale", r"tailscale|derp"), ("دليل القنوات EPG", r"epg|xmltv|rytec|iptv-org"), ("صور ولوجوهات", r"picon|tmdb|imdb|thetvdb|omdb|fanart|akamaized"), ("السكن والبلجنز", r"linuxsat|dropbox|pastebin|archive\.org"))

def print(*all, **more):
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((" ".join(str(x) for x in all) + "\n").encode("utf-8", "replace") if out is not sys.stdout else " ".join(str(x) for x in all) + "\n"); out.flush()

def read(path):
    try:
        with open(path) as f: return f.read()
    except Exception: return ""
def cards():
    out = {}
    for line in read("/proc/net/dev").split("\n"):
        a, b, c = line.partition(":")
        if b: n = c.split(); out[a.strip()] = (int(n[0]), int(n[8]))
    return out
def mega(n): return "%.1f MB" % (n / 1e6) if n >= 1e5 else "%d KB" % (n // 1000)
def house(ip):
    return bool(re.match(r"10\.|192\.168\.|169\.254\.|127\.|172\.(1[6-9]|2\d|3[01])\.|22[4-9]\.|23\d\.|255\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.", ip))

def owners():
    "local port -> program"
    nodes, out = {}, {}
    for kind in ("tcp", "udp", "tcp6", "udp6"):
        for line in read("/proc/net/" + kind).split("\n")[1:]:
            p = line.split()
            if len(p) > 9 and p[9] != "0": nodes[p[9]] = (kind[:3], int(p[1].split(":")[1], 16))
    for link in glob.glob("/proc/[0-9]*/fd/*"):
        try: to = os.readlink(link)
        except OSError: continue
        if to.startswith("socket:["):
            at = nodes.get(to[8:-1])
            if at: out[at] = (read("/proc/%s/comm" % link.split("/")[2]).strip() or "?")
    return out

def names(data, known):
    "the answers of the DNS that pass by: address -> name"
    try:
        n, at = struct.unpack("!H", data[6:8])[0], 12
        first, k = [], 12
        b = bytearray(data)
        while b[k]: first.append(bytes(b[k+1:k+1+b[k]]).decode("ascii", "replace")); k += b[k] + 1
        k += 5
        for i in range(n):
            while b[k] and b[k] < 192: k += b[k] + 1
            k += 2 if b[k] >= 192 else 1
            kind, size = struct.unpack("!H", data[k:k+2])[0], struct.unpack("!H", data[k+8:k+10])[0]
            if kind == 1 and size == 4: known[socket.inet_ntoa(data[k+10:k+14])] = ".".join(first).lower()
            k += 10 + size
    except Exception: pass

def main():
    print("== receiver ==")
    print("kernel", os.uname()[2], os.uname()[4], " python", sys.version.split()[0], " image", (re.search(r"(?m)^(?:distro|imagename)=(.*)$", read("/etc/image-version") + "\n" + read("/usr/lib/enigma.info")) or re.match("()", "")).group(1))
    up = float((read("/proc/uptime") or "0").split()[0])
    was = cards()
    print("on since %d:%02d h" % (up // 3600, up % 3600 // 60))
    for name, (i, o) in sorted(was.items()):
        if name != "lo" and i + o: print("  %-10s in %s   out %s" % (name, mega(i), mega(o)))
    print("can: conntrack", os.path.exists("/proc/net/nf_conntrack"), " iptables", any(os.path.exists(x + "/iptables") for x in ("/usr/sbin", "/sbin", "/usr/bin")), " psutil", bool(glob.glob("/usr/lib/python3*/site-packages/psutil")))
    try: tap = socket.socket(17, socket.SOCK_DGRAM, socket.htons(3))        # AF_PACKET: only the heads are read
    except Exception as e: print("no tap:", e); return
    tap.settimeout(1); tap.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
    mine = set(re.findall(r"inet (?:addr:)?([\d.]+)", os.popen("ip addr 2>/dev/null || ifconfig").read()))
    known, flows, ports, seen, cpu = {}, {}, owners(), time.time(), sum(os.times()[:2])
    print("looking for %d seconds..." % LONG); sys.stdout.flush()
    end = time.time() + LONG
    buf = bytearray(600)
    while time.time() < end:
        try: n, at = tap.recvfrom_into(buf, 600, socket.MSG_TRUNC)
        except socket.timeout: n = 0
        except Exception: continue
        if time.time() - seen > 5: seen = time.time(); ports.update(owners())
        if n < 20 or at[0] == "lo" or at[1] != 0x0800: continue
        head = (buf[0] & 15) * 4
        src, dst = socket.inet_ntoa(bytes(buf[12:16])), socket.inet_ntoa(bytes(buf[16:20]))
        kind = {6: "tcp", 17: "udp"}.get(buf[9], "other")
        sp, dp = struct.unpack("!HH", bytes(buf[head:head+4])) if kind != "other" else (0, 0)
        if kind == "udp" and sp == 53: names(bytes(buf[head+8:n]), known)
        out = src in mine
        far, port, there = (dst, sp, dp) if out else (src, dp, sp)
        key = (far, kind, ports.get((kind, port), "?"), port if port < 32768 and port != 0 else there)
        was_ = flows.setdefault(key, [0, 0]); was_[1 if out else 0] += n
    used = sum(os.times()[:2]) - cpu
    now = cards(); groups = {}
    for (far, kind, who, port), (i, o) in flows.items():
        if house(far): what = "جوه البيت: " + {23: "Telnet", 21: "FTP", 80: "الواجهة (برامج الموبايل)", 8001: "بث للموبايل", 8002: "بث للموبايل", 53: "DNS", 445: "الهارد الشبكي", 2049: "الهارد الشبكي", 139: "الهارد الشبكي"}.get(port, "منفذ %d" % port)
        else:
            name = known.get(far, "")
            what = next((k for k, pat in KINDS if re.search(pat, name)), None) or ("نت: " + ("اسم غير معروف" if name else "عنوان من غير اسم") + " (منفذ %d)" % port)
        g = groups.setdefault((what, who), [0, 0]); g[0] += i; g[1] += o
    print("== in these %d seconds ==" % LONG)
    for name, (i, o) in sorted(now.items()):
        a = was.get(name, (0, 0))
        if name != "lo" and i - a[0] + o - a[1]: print("  %-10s in %s   out %s" % (name, mega(i - a[0]), mega(o - a[1])))
    print("== who ==")
    for (what, who), (i, o) in sorted(groups.items(), key=lambda x: -sum(x[1]))[:25]: print("  %-9s in, %-9s out   %s   [%s]" % (mega(i), mega(o), what, who))
    print("cost of looking: %.1f%% of one core" % (100 * used / LONG))
main()
