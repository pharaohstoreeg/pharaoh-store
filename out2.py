# -*- coding: utf-8 -*-
# Abo Arslan: Tailscale on the receiver, as the door of the house for his own devices only.
#   python3 out2.py fix        after a change of the image: brings program and sign-in over from the other image, so the address stays the same
#   python3 out2.py            puts it on (or renews it), starts it, and gives the link to sign in
#   python3 out2.py state      tells how it stands
#   python3 out2.py off / on   closes / opens the door
#   python3 out2.py remove     takes all of it away again
# The program comes from its own maker (pkgs.tailscale.com) and is compared with the maker's checksum. No password is asked or kept here.
from __future__ import print_function
import glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time
try:
    from urllib.request import urlopen, Request
except ImportError:
    from urllib2 import urlopen, Request
R = os.environ.get("ABO_ROOT", "")
FROM = os.environ.get("ABO_FROM", "https://pkgs.tailscale.com/stable/")
KEEP, INIT, SOCK = R + "/etc/tailscale", R + "/etc/init.d/abo-tailscale", R + "/var/run/tailscale.sock"
LAST = "1.106.6"


def say(*a):
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((u" ".join(u"%s" % x for x in a) + u"\n").encode("utf-8")); out.flush()


def end(text):
    say(text); say("=== END"); raise SystemExit(1)


def run(line):
    p = subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    out = p.communicate()[0].decode("utf-8", "replace").strip()
    return p.returncode, out


def get(url, most=1 << 27, tell=False):
    page = urlopen(Request(url, headers={"User-Agent": "curl/8"}), timeout=60)
    whole, all_, next_ = int(page.headers.get("Content-Length") or 0), [], 25
    n = 0
    while True:
        block = page.read(1 << 18)
        if not block:
            break
        all_.append(block); n += len(block)
        if n > most:
            raise IOError("too large")
        if tell and whole and n * 100 // whole >= next_:
            say("   %d%%  of %d MB" % (n * 100 // whole, whole >> 20)); next_ += 25
    if whole and n != whole:
        raise IOError("the download broke off")
    return b"".join(all_)


def room(path):
    try:
        s = os.statvfs(path); return s.f_bavail * s.f_frsize >> 20
    except OSError:
        return 0


def home():
    """Where the program lies: in the receiver itself when there is plenty of room, or else on the disk"""
    for one in (R + "/usr/lib/abo-tailscale", R + "/media/hdd/abo-tailscale"):
        if os.path.exists(one + "/tailscaled"):
            return one
    return R + "/usr/lib/abo-tailscale" if room(R + "/usr/lib") > 350 else R + "/media/hdd/abo-tailscale" if os.path.ismount(R + "/media/hdd") or R else ""


def net():
    """The network of the house, 192.168.8.0/24"""
    text = os.environ.get("ABO_ROUTE") or run("ip route")[1]
    out = re.search(r"default via (\d+\.\d+\.\d+)\.\d+", text)
    for x in re.findall(r"^(\d+\.\d+\.\d+\.\d+/\d+) dev", text, re.M):
        if out and x.startswith(out.group(1) + "."):
            return x
    return out.group(1) + ".0/24" if out else ""


def ts(what, wait=20):
    return run("timeout %d %s/tailscale --socket=%s %s" % (wait, home(), SOCK, what))


def status():
    try:
        return json.loads(ts("status --json")[1])
    except ValueError:
        return {}


def install():
    machine = os.environ.get("ABO_ARCH") or run("uname -m")[1]
    arch = "arm64" if machine == "aarch64" else "arm" if machine.startswith("armv7") else "mipsle" if machine == "mips" else ""
    if not arch:
        end("STOP: no program for %s" % machine)
    place = home()
    if not place:
        end("STOP: not enough room, and no hard disk")
    say("place:", place, "free %d MB" % room(os.path.dirname(place)))
    try:
        page = get(FROM, 1 << 22).decode("utf-8", "replace")
        found = re.search(r"tailscale_(\d+\.\d+\.\d+)_%s\.tgz" % arch, page)
        version = found.group(1) if found else LAST
    except Exception as e:
        end("STOP: the maker's page does not open: %s" % e)
    name = "tailscale_%s_%s.tgz" % (version, arch)
    here = run("%s/tailscale version" % place)[1].split("\n")[0].strip() if os.path.exists(place + "/tailscale") else ""
    if here == version:
        say("here already:", version); return
    say("fetching", name, "...")
    try:
        data = get(FROM + name, tell=True)
        want = re.search(r"[0-9a-f]{64}", get(FROM + name + ".sha256", 1 << 12).decode("ascii", "replace")).group(0)
    except Exception as e:
        end("STOP: %s. Nothing was changed, try again." % e)
    if hashlib.sha256(data).hexdigest() != want:
        end("STOP: the file is not the maker's. Nothing was changed.")
    say("checksum ok")
    new = place + ".new"
    shutil.rmtree(new, True); os.makedirs(new)
    pack = new + "/p.tgz"
    with open(pack, "wb") as f:
        f.write(data)
    with tarfile.open(pack) as t:
        for one in t.getmembers():
            base = os.path.basename(one.name)
            if one.isfile() and base in ("tailscale", "tailscaled"):
                with open(new + "/" + base, "wb") as f:
                    shutil.copyfileobj(t.extractfile(one), f)
                os.chmod(new + "/" + base, 0o755)
    os.remove(pack)
    code, text = run(new + "/tailscale version")
    if code or not os.path.exists(new + "/tailscaled"):
        shutil.rmtree(new, True); end("STOP: it does not run on this receiver: %s" % text[:200])
    if os.path.exists(INIT):
        run(INIT + " stop")
    shutil.rmtree(place, True); os.rename(new, place)
    say("put in place:", text.split("\n")[0])


def begin():
    if not os.path.isdir(KEEP):
        os.makedirs(KEEP)
    os.chmod(KEEP, 0o700)
    text = """#!/bin/sh
### BEGIN INIT INFO
# Provides: abo-tailscale
# Required-Start: $network
# Default-Start: 2 3 4 5
# Default-Stop: 0 1 6
### END INIT INFO
D=%s; K=%s; S=%s; T=userspace-networking
case "$1" in
start) [ -f $K/off ] && exit 0
  [ -x $D/tailscaled ] || { [ "$2" = late ] || { (sleep 40; "$0" start late) >/dev/null 2>&1 & }; exit 0; }
  modprobe tun 2>/dev/null; [ -e /dev/net/tun ] && T=tailscale0
  kill -0 "$(cat $K/pid 2>/dev/null)" 2>/dev/null && [ -S $S ] && exit 0
  mkdir -p "${S%%/*}"; X=$(command -v setsid); export HOME=$K; $X $D/tailscaled --tun=$T --statedir=$K --state=$K/tailscaled.state --socket=$S --no-logs-no-support >/dev/null 2>&1 </dev/null & echo $! > $K/pid;;
stop) kill "$(cat $K/pid 2>/dev/null)" 2>/dev/null; rm -f $K/pid; sleep 1;;
restart) $0 stop; $0 start;;
esac
""" % (home(), KEEP, SOCK)
    if not os.path.isdir(os.path.dirname(INIT)):
        os.makedirs(os.path.dirname(INIT))
    with open(INIT, "w") as f:
        f.write(text)
    os.chmod(INIT, 0o755)
    if os.path.exists("/usr/sbin/update-rc.d") and not R:
        run("update-rc.d abo-tailscale defaults 95 05")
    else:
        for n in "2345":
            d = R + "/etc/rc%s.d" % n
            if os.path.isdir(d) and not os.path.lexists(d + "/S95abo-tailscale"):
                os.symlink("../init.d/abo-tailscale", d + "/S95abo-tailscale")
    if os.path.exists(KEEP + "/off"):
        os.remove(KEEP + "/off")
    subprocess.call([INIT, "restart"])
    for n in range(20):
        time.sleep(1)
        if ts("status --json", 5)[1].startswith("{"):
            say("started"); return
    end("STOP: it does not start. Write: %s/tailscaled --tun=userspace-networking --statedir=/tmp/t --socket=/tmp/t.sock   and send the first lines" % home())


def join():
    where = net()
    if not where:
        end("STOP: the network of the house was not found")
    say("network of the house:", where)
    line = "--accept-dns=false --accept-routes=false --hostname=ultimo4k --advertise-routes=%s" % where
    if status().get("BackendState") in ("Running", "Starting"):
        ts("set " + line); say("signed in already"); return True
    log = "/tmp/abo_ts_%d" % os.getpid()
    os.close(os.open(log, os.O_CREAT | os.O_WRONLY, 0o600))
    subprocess.Popen("%s/tailscale --socket=%s up --reset %s >%s 2>&1 </dev/null &" % (home(), SOCK, line, log), shell=True)
    for n in range(40):
        time.sleep(1)
        with open(log) as f:
            link = re.search(r"https://\S+", f.read())
        if link:
            say(""); say(u">>> افتح اللينك ده على موبايلك وادخل بحسابك (ماتبعتهوش لحد، ولا في الشات):"); say(""); say("    " + link.group(0)); say("")
            for m in range(300):
                time.sleep(1)
                if status().get("BackendState") == "Running":
                    os.remove(log); return True
            end("still waiting for you. After signing in write: python3 /tmp/out2.py state")
        if status().get("BackendState") == "Running":
            os.remove(log); return True
    with open(log) as f:
        end("STOP: no link came: %s" % f.read()[:300])


def rooms():
    """The other images of the receiver, wherever its boot tool keeps them; what had to be opened for that is closed again by the caller"""
    if os.environ.get("ABO_ROOMS"):
        return os.environ["ABO_ROOMS"].split(":"), []
    mounts = [x.split() for x in open("/proc/mounts").read().split("\n") if x.startswith("/dev/")]
    places, opened = [x[1].replace("\\040", " ") for x in mounts if x[1] != "/"], []
    text = run("cat /proc/cmdline /boot/STARTUP* /media/*/STARTUP* 2>/dev/null")[1]
    parts = [x for x in re.findall(r"\broot=([^\s'\"]+)", text)] + sorted(glob.glob("/dev/mmcblk[0-9]p[0-9]*"))
    for one in parts:
        if one.startswith("UUID="):
            one = os.path.realpath("/dev/disk/by-uuid/" + one[5:])
        if not os.path.exists(one) or one in [x[0] for x in opened] or "ext" not in run("blkid %s" % one)[1]:
            continue
        at = "/tmp/abo_room%d" % len(opened)
        if not os.path.isdir(at):
            os.mkdir(at)
        if run("mount -o ro %s %s || mount %s %s" % (one, at, one, at))[0]:
            os.rmdir(at); continue
        opened.append((one, at)); places.append(at)
    found = []
    for p in places:
        for q in [p] + glob.glob(p + "/linuxrootfs*") + glob.glob(p + "/*[Bb]oot*/*") + glob.glob(p + "/*[Ii]mage*/*"):
            if os.path.isdir(q + "/etc/enigma2") and q not in found:
                found.append(q)
    return found, opened


def fix():
    """Same receiver, other image: the sign-in goes along"""
    had, prog = os.path.exists(KEEP + "/tailscaled.state"), bool(home()) and os.path.exists(home() + "/tailscaled")
    say("program:", "here" if prog else "NOT HERE", "| sign-in:", "here" if had else "NOT HERE", "| start file:", "here" if os.path.exists(INIT) else "NOT HERE",
        "| starts with the receiver:", "yes" if glob.glob(R + "/etc/rc3.d/S*abo-tailscale") else "NO", "| switched off by hand:", "YES" if os.path.exists(KEEP + "/off") else "no")
    if had and prog:
        return
    found, opened = rooms()
    try:
        say("other images:", len(found))
        for q in found:
            old = q + "/etc/tailscale/tailscaled.state"
            if not had and os.path.exists(old) and os.path.getsize(old) > 50 and not (os.path.isdir(KEEP) and os.path.samefile(q + "/etc/tailscale", KEEP)):
                if os.path.isdir(KEEP):
                    os.rename(KEEP, KEEP + ".old%d" % int(time.time()))
                shutil.copytree(q + "/etc/tailscale", KEEP, symlinks=True)
                for x in ("pid", "off"):
                    if os.path.exists(KEEP + "/" + x):
                        os.remove(KEEP + "/" + x)
                had = True; say("sign-in brought over from", q)
            old = q + "/usr/lib/abo-tailscale"
            if not prog and os.path.exists(old + "/tailscaled") and room(R + "/usr/lib") > 120:
                shutil.copytree(old, R + "/usr/lib/abo-tailscale"); prog = True; say("program brought over from", q)
            if had and prog:
                break
    finally:
        for one, at in reversed(opened):
            run("umount %s" % at)
            try:
                os.rmdir(at)
            except OSError:
                pass
    if not had:
        say("no sign-in found in the other images: a new one is needed")


def state():
    if not home() or not os.path.exists(home() + "/tailscaled"):
        say("not installed"); return
    s = status(); me = s.get("Self") or {}
    say("version:", s.get("Version", "?").split("-")[0], "| state:", s.get("BackendState", "not running"))
    say("address inside:", ", ".join(x for x in me.get("TailscaleIPs") or [] if ":" not in x) or "-")
    where, open_ = net(), me.get("PrimaryRoutes") or []
    say("house", where + ":", "OPEN" if where in open_ or where in (me.get("AllowedIPs") or []) else "NOT APPROVED YET (page Machines > ultimo4k > Subnets)")
    if me.get("KeyExpiry"):
        say("signs out on", me["KeyExpiry"][:10], "(Disable key expiry in the page Machines)")
    say("devices:", ", ".join("%s %s" % (x.get("HostName"), "on" if x.get("Online") else "off") for x in (s.get("Peer") or {}).values()) or "none yet")
    for x in (s.get("Health") or [])[:3]:
        say("note:", x[:150])


what = sys.argv[1] if len(sys.argv) > 1 else "install"
say("=== ABO OUT 2", what)
if what in ("install", "fix"):
    if what == "fix":
        fix()
    if what == "install" or not home() or not os.path.exists(home() + "/tailscaled"):
        install()
    begin()
    if join():
        time.sleep(3); say("SIGNED IN"); state()
        say(u"تمام. وهيشتغل لوحده مع كل تشغيل للريسيفر على الصورة دي.")
elif what == "state":
    state()
elif what == "off":
    open(KEEP + "/off", "w").close(); run(INIT + " stop"); say("closed")
elif what == "on":
    begin(); state()
elif what == "remove":
    ts("logout"); run(INIT + " stop")
    if os.path.exists("/usr/sbin/update-rc.d") and not R:
        run("update-rc.d -f abo-tailscale remove")
    for n in "2345":
        if os.path.lexists(R + "/etc/rc%s.d/S95abo-tailscale" % n):
            os.remove(R + "/etc/rc%s.d/S95abo-tailscale" % n)
    for one in (home(), KEEP):
        if one:
            shutil.rmtree(one, True)
    if os.path.exists(INIT):
        os.remove(INIT)
    say("taken away")
say("=== END")
