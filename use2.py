# -*- coding: utf-8 -*-
# Abo Arslan: who on this receiver is talking to the internet all the time? Looks for 2 minutes, changes nothing, sends nothing anywhere.
# The machines that the IPTV channels come from are never named.
import glob, os, re, socket, struct, sys, time

LONG = int(sys.argv[1]) if len(sys.argv) > 1 else 120
ROOTS = ("/usr/lib/enigma2/python", "/usr/share/enigma2", "/usr/script", "/usr/bin", "/etc/init.d", "/etc/cron", "/var/spool/cron", "/etc/enigma2")

HUSH = re.compile(r"(?i)\b\w*(oscam|ncam|cccam|mgcamd|gbox|softcam|osmini)\w*\b")
def say(text=""):
    text = HUSH.sub("(...)", text)
    out = getattr(sys.stdout, "buffer", sys.stdout); out.write((text + "\n").encode("utf-8", "replace")); out.flush()
def read(path, much=-1):
    try:
        with open(path, "rb") as f: return f.read(much)
    except Exception: return b""
def mega(n): return "%.2f MB" % (n / 1e6) if n >= 1e5 else "%d KB" % (n // 1000)
def house(ip): return bool(re.match(r"10\.|192\.168\.|169\.254\.|127\.|0\.|172\.(1[6-9]|2\d|3[01])\.|22[4-9]\.|23\d\.|255\.", ip))

IPTV = set()
for name in glob.glob("/etc/enigma2/*.tv") + glob.glob("/etc/enigma2/*.radio") + glob.glob("/etc/enigma2/*.m3u*"):
    for one in re.findall(rb"(?:https?|rtmp)(?:://|%3a//)([^/:%\s?]+)", read(name), re.I): IPTV.add(one.decode("latin1").lower())

def who(port):
    "the program behind a port of ours"
    node = None
    for kind in ("tcp", "tcp6"):
        for line in read("/proc/net/" + kind).decode("latin1").split("\n")[1:]:
            p = line.split()
            if len(p) > 9 and int(p[1].split(":")[1], 16) == port and p[9] != "0": node = "socket:[%s]" % p[9]
    if not node: return None
    for link in glob.glob("/proc/[0-9]*/fd/*"):
        try:
            if os.readlink(link) != node: continue
        except OSError: continue
        pid = link.split("/")[2]
        line = read("/proc/%s/cmdline" % pid).replace(b"\0", b" ").decode("utf-8", "replace").strip()
        return re.sub(r"(https?://[^/\s]+)\S*", r"\1/...", line)[:110] or read("/proc/%s/comm" % pid).decode().strip()

def sni(data):
    "the name that a secret line asks for, said in the open at its beginning"
    try:
        if data[0] != 22 or data[5] != 1: return None
        k = 43; k += 1 + data[k]; k += 2 + struct.unpack("!H", data[k:k+2])[0]; k += 1 + data[k]
        end = k + 2 + struct.unpack("!H", data[k:k+2])[0]; k += 2
        while k + 4 <= min(end, len(data)):
            kind, size = struct.unpack("!HH", data[k:k+4])
            if kind == 0: return data[k+9:k+4+size].decode("ascii").lower()
            k += 4 + size
    except Exception: pass

def main():
    tap = socket.socket(17, socket.SOCK_DGRAM, socket.htons(3)); tap.settimeout(1); tap.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 << 20)
    mine = set(re.findall(r"inet (?:addr:)?([\d.]+)", os.popen("ip addr 2>/dev/null || ifconfig").read()))
    lines, first = {}, time.time(); end = first + LONG; buf = bytearray(1700)
    say("looking for %d seconds..." % LONG)
    while time.time() < end:
        try: n, at = tap.recvfrom_into(buf, 1700, socket.MSG_TRUNC)
        except socket.timeout: continue
        except Exception: continue
        if at[0] not in CARDS or at[1] != 0x0800 or buf[9] != 6: continue
        head = (buf[0] & 15) * 4; src, dst = socket.inet_ntoa(bytes(buf[12:16])), socket.inet_ntoa(bytes(buf[16:20]))
        out = src in mine; far = dst if out else src
        if house(far): continue
        sp, dp = struct.unpack("!HH", bytes(buf[head:head+4])); key = (sp, far, dp) if out else (dp, far, sp)
        one = lines.get(key)
        if one is None: one = lines[key] = {"in": 0, "out": 0, "name": None, "who": None, "at": time.time() - first, "tries": 0}
        one["out" if out else "in"] += n
        if one["who"] is None and one["tries"] < 4: one["tries"] += 1; one["who"] = who(key[0])
        if out and one["name"] is None:
            data = bytes(buf[head + (buf[head + 12] >> 4) * 4 + 0:min(n, 1700)])
            if data[:1] == b"\x16": one["name"] = sni(data)
            elif data[:4] in (b"GET ", b"POST", b"HEAD"):
                got = re.search(rb"(?i)\r\nhost: *([^\r\n:]+)", data); one["name"] = got and got.group(1).decode("latin1").lower()
    sums = {}
    for (port, far, there), one in lines.items():
        name = one["name"] or ("? (%s port %d)" % (far if far not in IPTV else "IPTV", there))
        if name in IPTV or far in IPTV: name = "(قناة IPTV)"
        s = sums.setdefault((name, one["who"] or "?"), [0, 0, 0, []]); s[0] += one["in"]; s[1] += one["out"]; s[2] += 1; s[3].append(int(one["at"]))
    say("== who talks ==")
    top = sorted(sums.items(), key=lambda x: -x[1][0])[:14]
    for (name, prog), (i, o, count, when) in top: say("%s in, %s out, %d times   %s\n      by: %s\n      at second: %s" % (mega(i), mega(o), count, name, prog, " ".join(map(str, sorted(when)[:14]))))
    names = sorted(set(name for (name, prog), x in top if re.match(r"[\w.-]+\.[a-z]+$", name)))
    if names:
        say("== where those names are written ==")
        found = dict((n, []) for n in names); stop = time.time() + 90
        for root in ROOTS:
            for folder, kids, files in os.walk(root):
                if time.time() > stop: break
                for f in files:
                    if not f.endswith((".py", ".pyc", ".pyo", ".sh", ".xml", ".conf", ".json", ".txt", "root", "settings", ".so")): continue
                    path = os.path.join(folder, f)
                    try:
                        if os.path.getsize(path) > 3000000: continue
                    except OSError: continue
                    data = read(path)
                    for n in names:
                        if n.encode() in data and len(found[n]) < 8: found[n].append(path.replace("/usr/lib/enigma2/python/", ""))
        for n in names: say(n + ":"); [say("      " + x) for x in found[n] or ["(مش مكتوب في ملف)"]]
    say("== plugins ==")
    say(", ".join(sorted(os.path.basename(x) for x in glob.glob("/usr/lib/enigma2/python/Plugins/Extensions/*") if os.path.isdir(x) and not x.endswith("__pycache__"))))
    skin = re.search(rb"(?m)^config\.skin\.primary_skin=(.*)$", read("/etc/enigma2/settings")); say("skin: " + (skin.group(1).decode() if skin else "?"))

CARDS = set()
for line in read("/proc/net/route").decode().split("\n")[1:]:
    p = line.split()
    if len(p) > 3 and p[1] == "00000000": CARDS.add(p[0])
main()
