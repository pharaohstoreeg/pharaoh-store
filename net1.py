# -*- coding: utf-8 -*-
# Abo Arslan: the cable. What the running system says of the network port, and what the Abo Arslan system has kept of its own starts.
# It works from either system and only reads.
from __future__ import print_function
import glob, io, os, re, subprocess, sys, time
R = os.environ.get("ABO_ROOT", "")


def say(text=u""):
    text = re.sub(r"([a-z]+)(://|%3a//)[^\s\"']+", r"\1://***", text)
    text = re.sub(r"(?i)((?:pass|psk|key|secret)\w*\s*[=:]\s*)\S+", r"\1***", text)
    text = re.sub(r"\b([0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){2}):[0-9A-Fa-f:]{8}\b", r"\1:..", text)
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((text + u"\n").encode("utf-8", "replace")); out.flush()


def read(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except (IOError, OSError):
        return u""


def run(line):
    try:
        return subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).communicate()[0].decode("utf-8", "replace")
    except OSError:
        return u""


def when(path):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(path)))


NET = re.compile(r"(?i)\beth0\b|link (?:is )?(?:up|down)|bcmgenet|unimac|\bphy\b|udhcpc|no carrier")
say(u"=== ABO NET 1   " + time.strftime("%Y-%m-%d %H:%M"))
here = read(R + "/etc/abo_system")
say(u"running now: " + (u"Abo Arslan System" if here else (read(R + "/etc/image-version") or read(R + "/etc/issue")).strip()[:90].replace(u"\n", u" ")))
say(u"up for: %d min    kernel %s" % (float((read("/proc/uptime") or u"0").split()[0]) // 60, os.uname()[2]))
for n in ("operstate", "carrier", "speed", "duplex", "carrier_changes"):
    say(u"  eth0 %s: %s" % (n, read("/sys/class/net/eth0/" + n).strip() or u"-"))
say(run("ip -4 addr show eth0 2>/dev/null | grep inet || ifconfig eth0 2>/dev/null | grep 'inet '").strip() or u"  no address")
say(u"--- kernel, network lines")
for x in [x for x in run("dmesg 2>/dev/null").split(u"\n") if NET.search(x)][-25:]:
    say(u"  " + x[:170])

roots = [R + "/"] if here else sorted(set(os.path.dirname(os.path.dirname(p)) + "/" for deep in ("*/*", "*/*/*", "*/*/*/*") for p in glob.glob(R + "/media/" + deep + "/etc/abo_system")))
if not roots:
    say(u"the Abo Arslan system was not found on the disks")
for root in roots:
    say(u"")
    say(u"=== system: " + root)
    say(read(root + "etc/abo_system").strip())
    say(u"--- interfaces")
    say(read(root + "etc/network/interfaces").strip()[:900] or u"  none")
    say(u"starts with the box: " + u" ".join(sorted(os.path.basename(p) for p in glob.glob(root + "etc/rc[S2345].d/S*") if re.search("net|tailscale|ifup|connman|dhcp", p))))
    say(u"guard: " + (read(root + "etc/enigma2/abo_system_guard.txt").strip() or u"never needed"))
    for x in read(root + "etc/enigma2/settings").split(u"\n"):
        if re.match(r"config\.(misc\.(locale|language|firstrun)|osd\.language|skin\.primary_skin|network|usage\.deep|misc\.DeepStandby)", x):
            say(u"  " + x)
    for path in (root + "var/log/messages", root + "var/log/syslog"):
        rows = [x for x in read(path).split(u"\n") if NET.search(x)]
        if rows:
            say(u"--- " + path)
            for x in rows[-20:]:
                say(u"  " + x[:170])
    falls = sorted(set(glob.glob(root + "home/root/logs/*crash*.log") + glob.glob(root + "home/root/*crash*.log") + (glob.glob(R + "/media/hdd/*crash*.log") if here else [])), key=os.path.getmtime)
    say(u"--- crashes: %d" % len(falls))
    for path in falls[-2:]:
        rows = read(path).split(u"\n")
        at = [i for i, x in enumerate(rows) if "Traceback (most" in x]
        say(u"%s  %s" % (when(path), os.path.basename(path)))
        for x in rows[at[-1]:at[-1] + 25] if at else rows[-12:]:
            say(u"  " + x[:170])
say(u"=== END")
