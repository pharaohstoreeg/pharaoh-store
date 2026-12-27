# -*- coding: utf-8 -*-
# Abo Arslan System: takes a fresh OpenATV of this receiver, puts all our skins and plug-ins into it, and makes one file of it, to be installed like any other image.
# It works in a folder of its own on the disk. The image that runs and the others in the receiver are not touched.
#   python3 system1.py            what it would do, and how far it is
#   python3 system1.py build      makes the personal one (with your channels and settings)
#   python3 system1.py clean      makes one without anything personal
#   python3 system1.py stop | remove
from __future__ import print_function
import base64, bz2, hashlib, io, json, os, re, shutil, signal, subprocess, sys, tarfile, time, traceback, zipfile, zlib
try:
    from urllib.request import Request, urlopen
except ImportError:
    from urllib2 import Request, urlopen
VERSION = "1.0"
R = os.environ.get("ABO_ROOT", "")
STORE = os.environ.get("ABO_STORE", "https://raw.githubusercontent.com/pharaohstoreeg/pharaoh-store/main/")
BASES = os.environ.get("ABO_BASES", "https://images.mynonpublic.com/openatv/json/%s")
SERIES = "8.0"
LOG, HERE = R + "/tmp/abo_system.log", os.path.abspath(__file__)
NEED = 4 << 30
SKIN = "Ancient-Egypt-FHD/skin.xml"
AGENT = {"User-Agent": "Mozilla/5.0 (AboArslanSystem)"}


TOOLS = """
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
"""

class Stop(Exception):
    pass


def read(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except (IOError, OSError):
        return ""


def say(text):
    print(text)
    sys.stdout.flush()


def call(command, **more):
    p = subprocess.Popen(command, shell=not isinstance(command, list), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **more)
    out = p.communicate()[0].decode("utf-8", "replace")
    return p.returncode, out


# ---- the receiver ----
def model():
    for name in ("vumodel", "hwmodel", "boxtype", "model"):
        m = re.sub(r"[^a-z0-9]", "", read(R + "/proc/stb/info/" + name).lower())
        if m:
            return "vu" + m if name == "vumodel" and not m.startswith("vu") else m
    return ""


def mounts():
    out = []
    for line in read("/proc/mounts").split("\n"):
        p = line.split()
        if len(p) > 3:
            out.append((p[0], p[1].replace("\\040", " "), p[2], p[3]))
    return out


def room(path):
    s = os.statvfs(path)
    return s.f_bavail * s.f_frsize


def disk():
    """The place with the most room that can hold a system's files as they are (links, owners)"""
    if os.environ.get("ABO_DISK"):
        return os.environ["ABO_DISK"]
    best = ("", 0)
    for dev, at, kind, how in mounts():
        if at.startswith("/media/") and dev.startswith("/dev/") and kind in ("ext3", "ext4", "btrfs", "xfs") and "noexec" not in how.split(",") and how.split(",")[0] == "rw" and room(at) > best[1]:
            best = (at, room(at))
    return best[0]


def uploads():
    """Where EGAMI's boot tool looks for images to install"""
    for dev, at, kind, how in mounts():
        if at.startswith("/media/"):
            for name in ("EgamiBootUpload", "ImagesUpload"):
                if os.path.isdir(os.path.join(at, name)):
                    return os.path.join(at, name)
    return os.environ.get("ABO_UPLOAD", "")


# ---- fetching ----
def ask(url, tries=3):
    for n in range(tries):
        try:
            return urlopen(Request(url, None, AGENT), timeout=30).read()
        except Exception as e:
            if n == tries - 1:
                raise Stop("النت: ماقدرتش أجيب %s (%s)" % (url.split("/")[2], e))
            time.sleep(3)


def fetch(url, to, size, name, sha=None):
    """Goes on where it was cut off."""
    for n in range(8):
        have = os.path.getsize(to) if os.path.exists(to) else 0
        if size and have >= size:
            break
        try:
            answer = urlopen(Request(url, None, dict(AGENT, **({"Range": "bytes=%d-" % have} if have else {}))), timeout=40)
            with open(to, "ab" if have and answer.getcode() == 206 else "wb") as f:
                have, told = have if answer.getcode() == 206 else 0, 0
                while True:
                    part = answer.read(1 << 18)
                    if not part:
                        break
                    f.write(part)
                    have += len(part)
                    if size and have * 10 // size > told:
                        told = have * 10 // size
                        if size > 60 << 20:
                            say("   %s: %d%%" % (name, told * 10))
            if not size or have >= size:
                break
        except Exception as e:
            if n == 7:
                raise Stop("النت بيقطع وأنا بنزّل %s (%s)" % (name, e))
            time.sleep(4)
    if size and os.path.getsize(to) != size:
        os.remove(to)
        raise Stop("%s نزل مش مطابق للأصل" % name)
    if sha:
        h = hashlib.sha256()
        with open(to, "rb") as f:
            for part in iter(lambda: f.read(1 << 20), b""):
                h.update(part)
        if h.hexdigest() != sha:
            os.remove(to)
            raise Stop("%s نزل مش مطابق للأصل. جرّب بعد 5 دقايق." % name)
    return to


def base(box):
    """The newest released image of the series for this very receiver"""
    found = []
    for group, images in json.loads(ask(BASES % box).decode("utf-8")).items():
        if not re.match(r"\D*" + re.escape(SERIES) + r"(\D|$)", group) or re.search("beta|eol", group, re.I):
            continue
        for key, one in images.items():
            name = one.get("name") or key
            link = one.get("link", "")
            if name.endswith("_usb.zip") and box in name:
                found.append((int(one.get("date") or 0), name, link, int(one.get("size") or 0)))
    if not found:
        raise Stop("مالقيتش OpenATV %s لجهاز %s" % (SERIES, box))
    date, name, link, size = max(found)
    try:
        answer = urlopen(Request(link, None, AGENT), timeout=30)
        size = int(answer.headers.get("Content-Length") or size)
        answer.close()
    except Exception as e:
        raise Stop("النت: ماقدرتش أوصل لملف OpenATV (%s)" % e)
    return name, link, size


# ---- the workshop ----
def free(root):
    """Nothing of the running receiver may hang in there when the folder is packed or thrown away."""
    root = os.path.realpath(root)
    for n in range(3):
        hanging = [at for dev, at, kind, how in mounts() if at.startswith(root + "/")]
        if not hanging:
            return True
        for at in sorted(hanging, key=len, reverse=True):
            call(["umount", at] if n < 2 else ["umount", "-l", at])
    return not [1 for dev, at, kind, how in mounts() if at.startswith(root + "/")]


def throw(folder):
    if not os.path.isdir(folder):
        return
    if os.path.basename(folder) != "abo_system" or not free(folder):
        raise Stop("مش هقدر أمسح فولدر الشغل دلوقتي: " + folder)
    shutil.rmtree(folder)


class Inside(object):
    """Commands inside the new system"""
    def __init__(self, root):
        self.root = root

    def __enter__(self):
        for name in ("dev", "proc"):
            path = os.path.join(self.root, name)
            if not os.path.isdir(path):
                os.makedirs(path)
        if call(["mount", "-o", "bind", "/dev", self.root + "/dev"])[0] or call(["mount", "-t", "proc", "proc", self.root + "/proc"])[0]:
            free(self.root)
            raise Stop("ماقدرتش أدخل جوه النظام الجديد")
        return self

    def __exit__(self, *rest):
        free(self.root)

    def do(self, command):
        return call(["chroot", self.root, "/bin/sh", "-c", "export PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/home/root; cd /; mkdir -p /var/volatile/tmp /var/volatile/log /run/lock 2>/dev/null; " + command])


def again(name, version, to):
    """The package as it lies installed in the running image, made into a package again: nothing to download."""
    for folder in (R + "/var/lib/opkg/info/", R + "/usr/lib/opkg/info/"):
        control = read(folder + name + ".control")
        if not re.search(r"(?m)^Version: %s\s*$" % re.escape(version), control) or not os.path.isfile(folder + name + ".list"):
            continue
        paths = [x.split("\t")[0] for x in read(folder + name + ".list").split("\n") if x.startswith("/")]
        files = [x for x in paths if os.path.isfile(R + x)]
        if not files or [x for x in paths if not os.path.exists(R + x)]:
            return False

        def tgz(what):
            out = io.BytesIO()
            with tarfile.open(fileobj=out, mode="w:gz", compresslevel=1, format=tarfile.GNU_FORMAT) as tar:
                made = set()
                for short, path, mode in what:
                    parts = short.split("/")[:-1]
                    for n in range(2, len(parts) + 1):
                        d = "/".join(parts[:n])
                        if d not in made:
                            made.add(d)
                            one = tarfile.TarInfo(d)
                            one.type, one.mode, one.mtime = tarfile.DIRTYPE, 0o755, int(time.time())
                            tar.addfile(one)
                    with open(path, "rb") as f:
                        data = f.read()
                    one = tarfile.TarInfo(short)
                    one.size, one.mode, one.mtime = len(data), mode, int(time.time())
                    tar.addfile(one, io.BytesIO(data))
            return out.getvalue()
        head = [("./control", folder + name + ".control", 0o644)] + [("./" + k, folder + name + "." + k, 0o755) for k in ("preinst", "postinst", "prerm", "postrm") if os.path.isfile(folder + name + "." + k)]
        with open(to, "wb") as f:
            f.write(b"!<arch>\n")
            for n, d in (("debian-binary", b"2.0\n"), ("control.tar.gz", tgz(head)), ("data.tar.gz", tgz([("." + x, R + x, os.stat(R + x).st_mode & 0o777) for x in files]))):
                f.write(("%-16s%-12d%-6d%-6d%-8s%-10d`\n" % (n, 0, 0, 0, "100644", len(d))).encode() + d + (b"\n" if len(d) % 2 else b""))
        return True
    return False


def installed(root):
    out = {}
    for path in ("/var/lib/opkg/status", "/usr/lib/opkg/status"):
        name = version = ""
        for line in read(root + path).split("\n"):
            if line.startswith("Package: "):
                name = line[9:].strip()
            elif line.startswith("Version: "):
                version = line[9:].strip()
            elif line.startswith("Status: ") and line.endswith(" installed"):
                out[name] = version
    return out


def unpack(archive, root):
    """Owners by their numbers: the names mean other people here."""
    with open(archive, "rb") as raw_:
        whole, told = os.path.getsize(archive), 0
        with tarfile.open(fileobj=bz2.BZ2File(raw_), mode="r|") as tar:
            for one in tar:
                if one.name.startswith("/") or ".." in one.name.split("/"):
                    continue
                try:
                    tar.extract(one, root, numeric_owner=True, **({"filter": "fully_trusted"} if hasattr(tarfile, "fully_trusted_filter") else {}))
                except TypeError:
                    tar.extract(one, root)
                if raw_.tell() * 4 // whole > told:
                    told = raw_.tell() * 4 // whole
                    say("   %d%%" % (told * 25))


class Told(object):
    def __init__(self, to, whole):
        self.to, self.whole, self.have, self.told = to, max(1, whole), 0, 0

    def write(self, data):
        self.to.write(data)
        self.have += len(data)
        if self.have * 10 // self.whole > self.told:
            self.told = self.have * 10 // self.whole
            say("   %d%%" % min(100, self.told * 10))
        return len(data)


def weight(root):
    total = 0
    for at, subs, names in os.walk(root):
        for n in names:
            try:
                s = os.lstat(os.path.join(at, n))
                total += (s.st_size + 1023) // 512 * 512
            except OSError:
                pass
    return total


def pack(root, archive):
    def clean(one):
        one.uname = one.gname = ""
        return one
    with open(archive, "wb") as raw_:
        zipped = bz2.BZ2File(raw_, "wb", compresslevel=6)
        tar = tarfile.open(fileobj=Told(zipped, weight(root)), mode="w|", format=tarfile.GNU_FORMAT)
        for name in sorted(os.listdir(root)):
            tar.add(os.path.join(root, name), "./" + name, filter=clean)
        tar.close()
        zipped.close()
    # read it once more from the beginning to the end: a broken one would only show when it is started
    n = 0
    with tarfile.open(archive, "r|bz2") as tar:
        for one in tar:
            n += 1
    return n


def lines_in(path, want, drop=()):
    old = [x for x in read(path).split("\n") if x.strip()]
    keys = tuple(k + "=" for k in list(want) + list(drop))
    text = "\n".join([x for x in old if not x.startswith(keys)] + ["%s=%s" % (k, want[k]) for k in sorted(want)]) + "\n"
    folder = os.path.dirname(path)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(text if isinstance(text, type(u"")) else text.decode("utf-8"))


GUARD = """#!/bin/sh
# Abo Arslan System: should the interface fall four times, each time within a minute and a half, it goes back to the image's own skin.
F=/tmp/abo_starts; S=/etc/enigma2/settings
U=$(cut -d. -f1 /proc/uptime); N=0; L=0; [ -s $F ] && read N L < $F
[ $((U-L)) -gt 90 ] && N=0
N=$((N+1)); echo "$N $U" > $F
if [ "$N" -ge 4 ]; then
  sed -i '/^config.skin.primary_skin=/d' $S; echo "the skin was put away after $N short starts" >> /etc/enigma2/abo_system_guard.txt; rm -f $F
fi
# a fixed address and only a name server of IPv6 without its card: no name would be found
I=/etc/network/interfaces; D=/etc/resolv.conf
if grep -q '^iface eth0 inet static' $I 2>/dev/null && { ! grep -q '^nameserver [0-9]*[.]' $D 2>/dev/null || [ -x /etc/network/if-up.d/odhcp6c ]; }; then
  chmod -x /etc/network/if-up.d/odhcp6c /etc/network/if-down.d/odhcp6c 2>/dev/null; killall odhcp6c 2>/dev/null      # it writes that server again every few minutes
  W=$(sed -n '/^iface eth0 inet static/,/^auto/s/^[[:space:]]*gateway[[:space:]]*//p' $I | head -n1)
  sed -i 's/^iface eth0 inet6 dhcp/# &/' $I; { [ -n "$W" ] && echo "nameserver $W"; echo "nameserver 8.8.8.8"; } > $D
fi
exit 0
"""


def personal(root, tell):
    """His channels, tuners, plug-in settings, the output to the television and the way in from outside"""
    tools = {"__name__": "tools"}
    exec(compile(zlib.decompress(base64.b64decode(TOOLS)), "settings", "exec"), tools)
    copy = os.path.join(os.path.dirname(root), "mine.tar.gz")
    tools["save"](copy, R + "/")
    note, files = tools["load"](copy)
    os.remove(copy)
    result = tools["bring"](note, files, root, ("tuners", "channels", "general", "plugins"))
    tell("   %d باقة، %d إعداد" % (note["bouquets"], note["settings"]))
    if result["left"]:
        tell("   تيونرات اتسابت: " + ", ".join(result["left"]))
    old = root + "/home/root/e2t_settings_before.tar.gz"
    if os.path.exists(old):
        os.remove(old)
    mine = tools["read"](read(R + "/etc/enigma2/settings"))
    want = dict((k, v) for k, v in mine.items() if re.match(r"config\.av\.(videoport|videomode\.|videorate\.|aspect|aspectratio|osd_alpha|autores$)", k))
    want.update({"config.misc.firstrun": "false", "config.misc.videowizardenabled": "false"})
    lines_in(root + "/etc/enigma2/settings", want)
    # the same key to the door
    key = [x for x in read(R + "/etc/shadow").split("\n") if x.startswith("root:")]
    if key and os.path.exists(root + "/etc/shadow"):
        mode = os.stat(root + "/etc/shadow").st_mode & 0o777
        text = "\n".join(key[0] if x.startswith("root:") else x for x in read(root + "/etc/shadow").split("\n"))
        with open(root + "/etc/shadow", "w") as f:
            f.write(text)
        os.chmod(root + "/etc/shadow", mode)
    got = []
    for name in ("/etc/tailscale", "/usr/lib/abo-tailscale", "/etc/init.d/abo-tailscale"):
        if os.path.isdir(R + name):
            if not os.path.exists(root + name):
                shutil.copytree(R + name, root + name, symlinks=True)
            got.append(name)
        elif os.path.isfile(R + name):
            if not os.path.isdir(os.path.dirname(root + name)):
                os.makedirs(os.path.dirname(root + name))
            shutil.copy2(R + name, root + name)
            got.append(name)
    for name in ("abo_wake.py", "abo_wake.json"):
        if os.path.isfile(R + "/etc/enigma2/" + name):
            shutil.copy2(R + "/etc/enigma2/" + name, root + "/etc/enigma2/" + name)
    return "/etc/init.d/abo-tailscale" in got


def make(kind):
    started = time.time()
    if kind == "build" and not os.path.isfile(R + "/etc/enigma2/lamedb"):
        raise Stop("مالقيتش قنواتك على النظام ده")
    box, place = model(), disk()
    if not box:
        raise Stop("ماعرفتش موديل الريسيفر")
    if not place:
        raise Stop("مفيش هارد عليه مكان ينفع أشتغل فيه")
    if room(place) < NEED:
        raise Stop("محتاج 4 جيجا فاضية، والموجود %.1f" % (room(place) / 1073741824.0))
    work, out = place + "/abo_system", uploads() or place
    root, flash, packs = work + "/root", work + "/flash", work + "/packs"
    say("الجهاز: %s     الشغل على: %s (%d GB فاضية)" % (box, place, room(place) >> 30))
    throw(work)
    for one in (root, flash, packs):
        os.makedirs(one)

    say("1/7  بجيب OpenATV نضيف")
    name, link, size = base(box)
    store = place + "/abo_system_base"
    if not os.path.isdir(store):
        os.makedirs(store)
    for old in os.listdir(store):
        if old != name:
            os.remove(os.path.join(store, old))
    zipped = fetch(link, os.path.join(store, name), size, name)
    try:
        with zipfile.ZipFile(zipped) as z:
            if z.testzip():
                raise zipfile.BadZipfile
            z.extractall(flash)
            order = [i.filename for i in z.infolist()]
    except zipfile.BadZipfile:
        os.remove(zipped)
        raise Stop("ملف OpenATV نزل بايظ. شغّل الأمر تاني.")
    core = [n for n in order if re.search(r"(^|/)rootfs\.tar\.bz2$", n)]
    if len(core) != 1:
        raise Stop("شكل ملف OpenATV مش اللي أعرفه: " + ", ".join(order)[:300])
    say("   %s  (%d MB)" % (name, size >> 20))

    say("2/7  بفتحه")
    unpack(os.path.join(flash, core[0]), root)
    os.remove(os.path.join(flash, core[0]))
    if not os.path.exists(root + "/usr/bin/opkg") or not os.path.isdir(root + "/usr/lib/enigma2/python"):
        raise Stop("النظام مافتحش كامل")

    say("3/7  بجهّز سكناتنا وبلجناتنا")
    items = [i for i in json.loads(ask(STORE + "catalog.json").decode("utf-8"))["items"] if i["kind"] in ("skin", "plugin")]
    global VERSION
    VERSION = ([i["version"] for i in items if i["package"] == "enigma2-plugin-extensions-abosystem"] or [VERSION])[0]
    with io.open(root + "/etc/abo_system", "w", encoding="utf-8") as f:      # the package of the system asks for it
        f.write(u"name=Abo Arslan System\nversion=%s\n" % VERSION)
    here = 0
    for i in items:
        to = os.path.join(packs, i["package"] + ".ipk")
        if again(i["package"], i["version"], to):
            here += 1
        else:
            say("   بنزّل %s %s  (%d MB)" % (i["en"], i["version"], (i["size"] >> 20) + 1))
            fetch(STORE + i["file"], to, i["size"], i["en"], i["sha256"])
    others = place + "/abo_system_extra"
    if not os.path.isdir(others):
        os.makedirs(others)
    others = [os.path.join(others, n) for n in sorted(os.listdir(others)) if n.endswith(".ipk")]
    say("   %d من عندنا (%d منهم من على الريسيفر من غير تنزيل)، و%d من بره" % (len(items), here, len(others)))

    say("4/7  بركّبهم جوه النظام الجديد")
    if kind == "build":                             # the looks that were chosen, before the skins are put in: they dress themselves by them
        for n in os.listdir(R + "/etc/enigma2"):
            if n.endswith("_skin.json") or n == "pharaoh_city.json":
                if not os.path.isdir(root + "/etc/enigma2"):
                    os.makedirs(root + "/etc/enigma2")
                shutil.copy2(R + "/etc/enigma2/" + n, root + "/etc/enigma2/" + n)
    wrong = []
    with Inside(root) as new:
        for i in items:
            shutil.copy(os.path.join(packs, i["package"] + ".ipk"), root + "/abo_one.ipk")
            code, told = new.do("opkg install --force-reinstall --force-overwrite /abo_one.ipk 2>&1")
            fine = installed(root).get(i["package"]) == i["version"]
            say("   %s %s %s" % ("✔" if fine else "✖", i["en"], i["version"]))
            if not fine:
                wrong.append(i["en"])
                say("      " + told.strip()[-400:].replace("\n", "\n      "))
        for path in others:
            shutil.copy(path, root + "/abo_one.ipk")
            code, told = new.do("opkg install --force-overwrite /abo_one.ipk 2>&1")
            say("   %s %s" % ("✔" if code == 0 else "✖", os.path.basename(path)))
            if code:
                say("      " + told.strip()[-300:].replace("\n", "\n      "))
        # Arabic is a package of its own there
        names, link = root + "/etc/resolv.conf", None
        if os.path.islink(names):
            link = os.readlink(names)
            os.remove(names)
        elif os.path.exists(names):
            link = False
            os.rename(names, names + ".abo")
        shutil.copyfile(os.path.realpath("/etc/resolv.conf"), names)
        code, told = new.do("opkg update >/dev/null 2>&1; opkg install enigma2-locale-ar 2>&1")
        os.remove(names)
        if link:
            os.symlink(link, names)
        elif link is False:
            os.rename(names + ".abo", names)
        say("   %s اللغة العربية" % ("✔" if code == 0 else "- (تتضاف بعدين من إعدادات اللغة)"))
        if os.path.exists(root + "/abo_one.ipk"):
            os.remove(root + "/abo_one.ipk")
        if len(wrong) > 3:
            raise Stop("حاجات كتير ماتركبتش، فماكملتش. صوّرلي الشاشة دي.")

        say("5/7  بحط " + ("قنواتك وإعداداتك واسم النظام" if kind == "build" else "اسم النظام"))
        outside = personal(root, say) if kind == "build" else False
        if outside:
            code, told = new.do("command -v update-rc.d >/dev/null 2>&1 && update-rc.d abo-tailscale defaults 95 05 2>&1")
            if code:
                for level in "2345":
                    if os.path.isdir(root + "/etc/rc%s.d" % level) and not os.path.lexists(root + "/etc/rc%s.d/S95abo-tailscale" % level):
                        os.symlink("../init.d/abo-tailscale", root + "/etc/rc%s.d/S95abo-tailscale" % level)
            say("   Tailscale معاه")
    if not free(root):
        raise Stop("ماقدرتش أقفل النظام الجديد")
    # without this OpenATV starts in German
    tongue = "ar_AE" if os.path.isdir(root + "/usr/share/enigma2/po/ar") else "en_US"
    had = re.search(r"^config\.(?:misc\.locale|osd\.language)=([a-z]{2}_[A-Z]{2})", read(R + "/etc/enigma2/settings") or "", re.M) if kind == "build" else None
    if had and os.path.isdir(root + "/usr/share/enigma2/po/" + had.group(1)[:2]):
        tongue = had.group(1)
    lines_in(root + "/etc/enigma2/settings", {"config.usage.service_icon_enable": "true", "config.misc.locale": tongue, "config.misc.language": tongue[:2], "config.osd.language": tongue})
    if os.path.isfile(root + "/usr/share/enigma2/" + SKIN):
        lines_in(root + "/etc/enigma2/settings", {"config.skin.primary_skin": SKIN})
    film = ask(STORE + "system_boot.mvi")
    for n in ("bootlogo.mvi", "backdrop.mvi"):
        with open(root + "/etc/enigma2/" + n, "wb") as f:
            f.write(film)
    if not os.path.exists(root + "/usr/bin/abo_system_guard.sh"):      # the package of the system brings a newer one
        with open(root + "/usr/bin/abo_system_guard.sh", "w") as f:
            f.write(GUARD)
    os.chmod(root + "/usr/bin/abo_system_guard.sh", 0o755)
    hook = root + "/usr/bin/enigma2_pre_start.sh"
    text = read(hook) or "#!/bin/sh\n"
    if "abo_system_guard" not in text:
        first, rest = (text.split("\n", 1) + [""])[:2]
        with open(hook, "w") as f:
            f.write(first + "\n/usr/bin/abo_system_guard.sh  # Abo Arslan System\n" + rest)
        os.chmod(hook, 0o755)
    with io.open(root + "/etc/abo_system", "w", encoding="utf-8") as f:
        f.write(u"name=Abo Arslan System\nversion=%s\nbase=%s\nkind=%s\nmade=%s\n" % (VERSION, name, "personal" if kind == "build" else "clean", time.strftime("%Y-%m-%d %H:%M")))
    for n in os.listdir(root + "/tmp") if os.path.isdir(root + "/tmp") and not os.path.islink(root + "/tmp") else ():
        path = root + "/tmp/" + n
        shutil.rmtree(path) if os.path.isdir(path) and not os.path.islink(path) else os.remove(path)
    for folder in ("/var/lib/opkg/lists", "/var/cache/opkg"):
        if os.path.isdir(root + folder) and not os.path.islink(root + folder):
            for n in os.listdir(root + folder):
                if os.path.isfile(root + folder + "/" + n):
                    os.remove(root + folder + "/" + n)

    say("6/7  بقفله في ملف واحد (أطول خطوة)")
    if os.listdir(root + "/proc"):
        raise Stop("ماقدرتش أقفل النظام الجديد")
    n = pack(root, os.path.join(flash, core[0]))
    say("   %d ملف، واتقرا كله تاني سليم" % n)
    final = "AboArslan-%s-%s-%s%s_usb.zip" % (VERSION, box, time.strftime("%Y%m%d"), "" if kind == "build" else "-clean")
    if room(out) < 1500 << 20:
        out = place
    with zipfile.ZipFile(os.path.join(work, final), "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for one in order:
            if not one.endswith("/"):
                z.write(os.path.join(flash, one), one)
    with zipfile.ZipFile(os.path.join(work, final)) as z:
        if z.testzip():
            raise Stop("الملف الأخير طلع بايظ")
    shutil.copyfile(os.path.join(work, final), os.path.join(out, final + ".part"))
    if os.path.getsize(os.path.join(out, final + ".part")) != os.path.getsize(os.path.join(work, final)):
        raise Stop("الملف مانتقلش كامل")
    os.rename(os.path.join(out, final + ".part"), os.path.join(out, final))

    say("7/7  بنضّف مكان الشغل")
    throw(work)
    call(["sync"])
    say("")
    say("SYSTEM READY  %d MB  في %d دقيقة" % (os.path.getsize(os.path.join(out, final)) >> 20, (time.time() - started) // 60 + 1))
    say(os.path.join(out, final))
    if wrong:
        say("ماتركبش: " + ", ".join(wrong))
    if kind == "build":
        say("فيه قنواتك وإعداداتك وكلمة السر، فماتبعتهوش لحد.")


# ---- the work goes on when the phone leaves ----
def worker():
    m = re.search(r"^PID (\d+)", read(LOG), re.M)
    line = read("/proc/%s/cmdline" % m.group(1)).split("\0") if m else []
    return int(m.group(1)) if "work" in line and [1 for x in line if os.path.basename(x) == os.path.basename(HERE)] else 0


def follow():
    seen, quiet = 0, 0
    while True:
        text = read(LOG)
        if len(text) > seen:
            sys.stdout.write("\n".join(x for x in text[seen:].split("\n") if not x.startswith("PID ")))
            sys.stdout.flush()
            seen, quiet = len(text), 0
        if not worker():
            text = read(LOG)
            if len(text) > seen:
                sys.stdout.write(text[seen:])
            print("")
            return
        quiet += 1
        if quiet % 20 == 0:
            sys.stdout.write(".")
            sys.stdout.flush()
        time.sleep(1)


def main(args):
    do = args[0] if args else ""
    if do in ("build", "clean"):
        if not worker():
            say("النظام الجديد: Abo Arslan System %s" % VERSION)
            with open(LOG, "wb") as log:
                subprocess.Popen([sys.executable or "python3", "-u", HERE, "work", do], stdin=open(os.devnull), stdout=log, stderr=log, close_fds=True, preexec_fn=os.setsid, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            time.sleep(1)
        return follow()
    if do == "work":
        print("PID %d" % os.getpid())
        sys.stdout.flush()
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        try:
            os.nice(10)
        except OSError:
            pass
        try:
            return make(args[1])
        except Stop as e:
            say("\nوقف: %s" % e)
        except BaseException as e:
            say("\nوقف من غلطة عندي. صوّرلي الشاشة دي.")
            say(traceback.format_exc()[-1500:])
        place = disk()
        if place:
            free(place + "/abo_system/root")
            try:
                throw(place + "/abo_system")
            except (Stop, OSError):
                pass
        say("مفيش حاجة اتغيرت في أنظمتك.")
        return
    if do == "stop":
        pid = worker()
        if pid:
            os.killpg(pid, signal.SIGTERM)
            time.sleep(2)
        place = disk()
        if place:
            throw(place + "/abo_system")
        return say("وقف، ومكان الشغل اتنضف.")
    if do == "remove":
        if worker():
            return say("لسه شغال. وقّفه الأول: stop")
        place = disk()
        throw(place + "/abo_system")
        for folder in set((uploads(), place, place + "/abo_system_base")):
            for n in os.listdir(folder) if folder and os.path.isdir(folder) else ():
                if re.match(r"AboArslan-.*_usb\.zip(\.part)?$", n) or folder.endswith("_base"):
                    os.remove(os.path.join(folder, n))
                    say("اتمسح " + n)
        return say("خلاص. الأنظمة المتركبة زي ما هي.")
    if worker():
        return follow()
    place = disk()
    say("Abo Arslan System %s" % VERSION)
    say("الجهاز: %s     الهارد: %s (%s GB فاضية)     ملفات الأنظمة: %s" % (model() or "?", place or "مفيش", room(place) >> 30 if place else 0, uploads() or "مفيش فولدر"))
    if read(LOG):
        say("آخر مرة:\n" + "\n".join(x for x in read(LOG).split("\n") if not x.startswith("PID "))[-900:])


if __name__ == "__main__":
    main(sys.argv[1:])
