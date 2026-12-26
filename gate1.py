# -*- coding: utf-8 -*-
# Abo Arslan: can the house be reached from outside without anybody in between? Only looks: it opens nothing and changes nothing.
# Addresses are shown without their last two numbers, so that the answer can be sent in a chat.
from __future__ import print_function
import os, re, socket, struct, subprocess, sys
try:
    from urllib.request import urlopen, Request
    from urllib.parse import urljoin
except ImportError:
    from urllib2 import urlopen, Request
    from urlparse import urljoin


def say(*a):
    print(" ".join("%s" % x for x in a)); sys.stdout.flush()


def run(line):
    try:
        p = subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.communicate()[0].decode("utf-8", "replace").strip()
    except Exception as e:
        return "? %s" % type(e).__name__


def half(ip):
    return ".".join(ip.split(".")[:2]) + ".x.x"


def kind(ip):
    a, b = [int(x) for x in ip.split(".")[:2]]
    if a == 10 or a == 192 and b == 168 or a == 172 and 16 <= b <= 31:
        return "PRIVATE"
    return "SHARED (CGNAT)" if a == 100 and 64 <= b <= 127 else "PUBLIC"


IP = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
say("=== ABO GATE 1")
way = re.search(r"default via (\S+)", run("ip route")) or re.search(r"^0\.0\.0\.0\s+(\S+)", run("route -n"), re.M)
router = way.group(1) if way else ""
say("router:", router or "?")
out = ""
for one in ("http://checkip.amazonaws.com", "http://api.ipify.org", "http://ifconfig.me/ip"):
    try:
        found = IP.search(urlopen(Request(one, headers={"User-Agent": "curl/8"}), timeout=8).read().decode("ascii", "replace"))
        if found:
            out = found.group(1); break
    except Exception:
        pass
say("seen from outside:", half(out) if out else "?")

# the router itself, asked which address it has outside
wan = ""
try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(4)
    s.sendto(b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\nST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n', ("239.255.255.250", 1900))
    text = s.recv(4096).decode("ascii", "replace"); s.close()
    place = re.search(r"(?i)location:\s*(\S+)", text).group(1)
    page = urlopen(place, timeout=6).read().decode("utf-8", "replace")
    name = re.search(r"<modelName>([^<]*)", page)
    say("router answers UPnP:", name.group(1)[:40] if name else "yes")
    for service in re.findall(r"(?s)<service>(.*?)</service>", page):
        t = re.search(r"<serviceType>([^<]*WAN(?:IP|PPP)Connection:\d)<", service)
        c = re.search(r"<controlURL>([^<]*)<", service)
        if t and c:
            body = '<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:GetExternalIPAddress xmlns:u="%s"/></s:Body></s:Envelope>' % t.group(1)
            answer = urlopen(Request(urljoin(place, c.group(1)), body.encode(), {"Content-Type": "text/xml", "SOAPAction": '"%s#GetExternalIPAddress"' % t.group(1)}), timeout=6).read().decode("utf-8", "replace")
            got = re.search(r"<NewExternalIPAddress>([\d.]+)<", answer)
            if got:
                wan = got.group(1)
except Exception as e:
    say("router answers UPnP: no (%s)" % type(e).__name__)
say("address the router has:", "%s  %s" % (half(wan), kind(wan)) if wan else "?")
hops = []
for x in run("traceroute -n -m 5 -w 2 -q 1 8.8.8.8").split("\n"):
    m = re.match(r"^\s*(\d+)\s+(\S+)", x)
    if m:
        hops.append("%s %s" % (half(m.group(2)), kind(m.group(2))) if IP.match(m.group(2)) else "*")
say("way out:", " > ".join(hops) or "?")
six = [x for x in re.findall(r"inet6 (\S+)", run("ip -6 addr show scope global")) if x[0] in "23"]
say("IPv6 from the net:", "yes" if six else "no")
if wan and out:
    say("RESULT:", "OPEN: the router has the address of the house itself" if wan == out else "CLOSED: the company stands in between")
elif any("SHARED" in h or "PRIVATE" in h for h in hops[1:3]):
    say("RESULT: most likely CLOSED: the company stands in between")
else:
    say("RESULT: not clear, look at the router's own page (WAN IP)")
say("kernel:", run("uname -rm"), "| tun:", "yes" if os.path.exists("/dev/net/tun") else run("find /lib/modules -name 'tun.ko*' | head -1") or "no")
for name in ("ssl", "cryptography", "twisted"):
    try:
        say("python", name + ":", getattr(__import__(name), "OPENSSL_VERSION", None) or getattr(sys.modules[name], "__version__", "yes"))
    except Exception:
        say("python", name + ": no")
say("tools:", ", ".join(x for x in ("wg", "openvpn", "dropbear", "sshd", "stunnel", "socat") if run("command -v " + x).startswith("/")) or "none")
say("=== END")
