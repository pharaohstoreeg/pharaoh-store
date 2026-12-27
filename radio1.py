# -*- coding: utf-8 -*-
# Abo Arslan: the radio "Quran Kareem Cairo". It is kept with the number of a picture that does not exist and with no number of its
# own in the list of the transponder, so the receiver looks for both and often gives up. Here it is told to play the stored sound
# alone and to look for nothing. Every file is copied first; "back" as a word behind the command puts the copies back.
from __future__ import print_function
import io, os, re, shutil, subprocess, sys, time
R = os.environ.get("ABO_ROOT", "")
E = R + "/etc/enigma2/"
NAME, SOUND = re.compile(u"(?i)quran.*(cairo|kahera)|(cairo|kahera).*quran|إذاعة القر[آا]ن"), 1501
HOLD = 1 | 4 | 8                # its name is kept, and only the stored numbers are used


def say(text=u""):
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((text + u"\n").encode("utf-8", "replace")); out.flush()


def read(path):
    with io.open(path, "rb") as f:
        return f.read().decode("utf-8", "surrogateescape" if sys.version_info[0] > 2 else "replace")


def write(path, text):
    with io.open(path + ".new", "wb") as f:
        f.write(text.encode("utf-8", "surrogateescape" if sys.version_info[0] > 2 else "replace")); f.flush(); os.fsync(f.fileno())
    os.rename(path + ".new", path)


def mended(tail):
    """p:..,c:000..,c:010..,f:..  without a picture and its clock, with the sound, and with the marks"""
    part, flags = [], 0
    for x in tail.split(u","):
        if re.match(u"c:(00|03|11)", x):                    # picture, clock, kind of picture
            continue
        if x.startswith(u"f:"):
            flags = int(x[2:] or "0", 16)
            continue
        if x:
            part.append(x)
    return u",".join(part + [u"f:%x" % ((flags | HOLD) & ~64)])


def sound(tail):
    m = re.search(u"(?:^|,)c:01([0-9a-fA-F]+)", tail)
    return int(m.group(1), 16) if m else 0


def go(text, five):
    """(new text, [(name, before, after)])"""
    lines, done = text.split(u"\n"), []
    if five:
        for n, line in enumerate(lines):
            m = re.match(u'(s:[^,]*),"([^"]*)",?(.*)$', line)
            if m and NAME.search(m.group(2)) and sound(m.group(3)) == SOUND:
                lines[n] = u'%s,"%s",%s' % (m.group(1), m.group(2), mended(m.group(3)))
                done.append((m.group(2), line, lines[n]))
    else:
        at = [n for n, x in enumerate(lines) if x.strip() == u"services"]
        for n in range(at[0] + 1 if at else len(lines), len(lines) - 2, 3):
            if lines[n].strip() == u"end":
                break
            if NAME.search(lines[n + 1]) and sound(lines[n + 2]) == SOUND:
                old, lines[n + 2] = lines[n + 2], mended(lines[n + 2])
                done.append((lines[n + 1], lines[n] + u"  " + old, lines[n] + u"  " + lines[n + 2]))
    return u"\n".join(lines), done


def reload_():
    try:
        try:
            from urllib.request import urlopen
        except ImportError:
            from urllib2 import urlopen
        return b"rue" in urlopen("http://127.0.0.1/web/servicelistreload?mode=0", timeout=25).read()
    except Exception:
        return False


say(u"=== ABO RADIO 1   " + time.strftime("%Y-%m-%d %H:%M"))
files = [n for n in ("lamedb", "lamedb5") if os.path.isfile(E + n)]
ready = []
if sys.argv[1:2] == ["back"]:
    ready = [(n, read(E + n + ".abo_radio")) for n in files if os.path.isfile(E + n + ".abo_radio")]
    say(u"the copies go back: " + (u", ".join(n for n, t in ready) or u"none"))
else:
    for n in files:
        text = read(E + n)
        new, done = go(text, n == "lamedb5")
        for name, old, now in done:
            say(u"%s: %s\n  before  %s\n  after   %s" % (n, name, old, now))
        if new != text:
            ready.append((n, new))
        elif done:
            say(n + u": was mended before")
        else:
            say(n + u": not found with the sound %d. What looks like it:" % SOUND)
            for i, x in enumerate(text.split(u"\n")):
                if re.search(u"(?i)quran|kor[ae]an|قر[آا]ن", x):
                    q = text.split(u"\n"); say(u"  " + (x if n == "lamedb5" else u" | ".join(q[max(0, i - 1):i + 2]))[:200])
if ready:
    for n, t in ready:
        if sys.argv[1:2] != ["back"] and not os.path.isfile(E + n + ".abo_radio"):
            shutil.copy2(E + n, E + n + ".abo_radio")
        write(E + n, t)
    if R:
        say(u"RADIO OK (test)")
    elif reload_():
        say(u"RADIO OK: the list was read again. Go to another channel and back to the radio.")
    else:                           # the web page of the receiver wants a password: then while the interface is down
        say(u"RADIO OK: the screen goes off and comes back by itself now.")
        subprocess.call("init 4; sleep 6", shell=True)
        for n, t in ready:
            write(E + n, t)
        subprocess.call("sync; init 3", shell=True)
