# -*- coding: utf-8 -*-
# Abo Arslan: which plug-in was open when the screen fell? Shows what stands in the crash logs right before the fall, and looks through
# the plug-ins for pages that cover a name which the image itself needs. It only reads.
from __future__ import print_function
import glob, marshal, os, re, sys, types
R = os.environ.get("ABO_ROOT", "")


def say(text):
    out = getattr(sys.stdout, "buffer", sys.stdout)
    out.write((re.sub(r"([a-z]+)(://|%3a//)[^\s\"']+", r"\1://***", text) + u"\n").encode("utf-8", "replace")); out.flush()


say("=== ABO CRASH 1")
seen = 0
for path in sorted(glob.glob(R + "/home/root/logs/*crash*.log") + glob.glob(R + "/home/root/*crash*.log"), key=os.path.getmtime, reverse=True):
    with open(path, "rb") as f:
        rows = f.read().decode("utf-8", "replace").split("\n")
    at = [i for i, x in enumerate(rows) if "Traceback (most" in x]
    if not at or "checkBsodCallback" in "\n".join(rows[at[-1]:at[-1] + 4]) or seen > 2:
        continue
    seen += 1
    say("--- %s, before the fall:" % os.path.basename(path))
    before = [x for x in rows[max(0, at[-1] - 400):at[-1]] if x.strip()]
    told = [x for x in before if re.search(r"(?i)\[(screen|skin|startenigma|actionmap|plugin|infobar|egami|menu)|screen '|processing|extension|open", x)][-22:]
    for x in told:
        say("  " + x[:170])
    say("  ... last lines:")
    for x in before[-12:]:
        say("  " + x[:170])

WORDS = ("items", "values", "callback")
try:
    import opcode
    STORE, MORE = opcode.opmap["STORE_ATTR"], opcode.opmap["EXTENDED_ARG"]
except Exception:
    STORE = None


def stores(code):
    out, big = set(), 0
    for i in range(0, len(code.co_code) - 1, 2):
        op, arg = bytearray(code.co_code)[i], bytearray(code.co_code)[i + 1] | big
        if op == STORE and arg < len(code.co_names) and code.co_names[arg] in WORDS:
            out.add(code.co_names[arg])
        big = arg << 8 if op == MORE else 0
    return out


def walk(code, inside=""):
    for one in code.co_consts:
        if isinstance(one, types.CodeType):
            for word in stores(one):
                yield inside or one.co_name, word
            for x in walk(one, one.co_name if not inside else inside):
                yield x


say("--- plug-ins whose pages use such a name:")
found = {}
for top, folders, names in os.walk(R + "/usr/lib/enigma2/python/Plugins"):
    for name in names:
        path = os.path.join(top, name)
        try:
            if name.endswith(".py"):
                with open(path, "rb") as f:
                    code = compile(f.read(), name, "exec")
            elif name.endswith(".pyc") and "__pycache__" not in top and not os.path.exists(path[:-1]):
                with open(path, "rb") as f:
                    code = marshal.loads(f.read()[16:])
            else:
                continue
            if STORE is None or not any("Screen" in x for x in code.co_names):
                continue
            for where, word in walk(code):
                found.setdefault("/".join(path.split("/Plugins/")[1].split("/")[:2]), set()).add("%s: %s.%s" % (name, where, word))
        except Exception:
            continue
order = sorted(found, key=lambda x: (not any(y.endswith((".items", ".values")) for y in found[x]), x))
for one in order:
    say("  %s  ->  %s" % (one, ", ".join(sorted(found[one]))[:200]))
say("=== END")
