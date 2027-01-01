# -*- coding: utf-8 -*-
# Abo Arslan: which plug-in reads a page of Telegram (t.me) again and again? Only reads files.
import os, re, sys, time
HUSH = re.compile(r"(?i)\b\w*(oscam|ncam|cccam|mgcamd|gbox|softcam|osmini)\w*\b")
def say(text):
    out = getattr(sys.stdout, "buffer", sys.stdout); out.write((HUSH.sub("(...)", text) + "\n").encode("utf-8", "replace")); out.flush()
BASE = "/usr/lib/enigma2/python/"; real = re.compile(rb"(?:https?://|(?<![\w.-]))t\.me(?:/[\w+/%{}.-]{0,40}|(?=[\"'\x00/]))"); tele = re.compile(rb"(?i)telegram"); auto = re.compile(rb"WHERE_(?:SESSIONSTART|AUTOSTART)"); packed = re.compile(rb"(?i)b64decode|marshal|zlib\.decompress|fernet|pyarmor")
found = {}
for root in (BASE + "Plugins", BASE + "Components", BASE + "Screens", BASE + "Tools", "/usr/share/enigma2", "/usr/script", "/usr/bin", "/etc"):
    for folder, kids, files in os.walk(root):
        for f in files:
            path = os.path.join(folder, f)
            try:
                if os.path.islink(path) or not 20 < os.path.getsize(path) < 12000000: continue
                if re.search(r"\.(png|jpg|jpeg|gif|svg|ttf|otf|mp[34]|wav|ogg|ts|zip|gz|ipk|html|js|css)$", f, re.I): continue
                with open(path, "rb") as g: data = g.read()
            except (OSError, IOError): continue
            short = path.replace(BASE + "Plugins/", ""); top = "/".join(short.split("/")[:2]) if short != path else os.path.dirname(path)
            one = found.setdefault(top, {"t": {}, "tele": 0, "auto": False, "packed": 0})
            hits = set(x.decode("latin1") for x in real.findall(data))
            if hits: one["t"].setdefault(short.split("/")[-1], set()).update(hits)
            one["tele"] += bool(tele.search(data)); one["auto"] |= bool(auto.search(data)); one["packed"] += bool(packed.search(data)) and f.endswith((".py", ".pyc"))
say("== reads Telegram ==")
for top, one in sorted(found.items(), key=lambda x: (not x[1]["auto"], x[0])):
    if one["t"] or one["tele"]:
        say("%s   %s" % (top, "[starts by itself]" if one["auto"] else "[only when opened]"))
        for f, hits in sorted(one["t"].items()): say("      %s: %s" % (f, ", ".join(sorted(hits))[:160]))
        if not one["t"]: say("      (the word telegram, no address)")
say("== starts by itself, its code is packed ==")
say(", ".join(sorted(t.replace("Extensions/", "") for t, o in found.items() if o["auto"] and o["packed"])))
