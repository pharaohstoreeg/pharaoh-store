# -*- coding: utf-8 -*-
# Why does the Wi-Fi of the receiver let go? Looks, tries once for 25 seconds, and tells. Changes no setting and never shows the password.
from __future__ import print_function, unicode_literals
import io, os, re, subprocess, sys


def run(line, most=60):
    p = subprocess.Popen(line, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = p.communicate()[0].decode("utf-8", "replace")
    return "\n".join(text.strip().split("\n")[-most:])


def read(path):
    try:
        with io.open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except (IOError, OSError):
        return ""


def clean(text):
    """No password, no key, in whatever line it stands."""
    return re.sub(r"(?im)^(.*\b(dik|psk|sae_password|password|wep_key\d?|wpa-psk|wpa_passphrase|wireless-key)\b\s*[= ]\s*).*$", r"\1(hidden)", text)


def main(root="/"):
    names = sorted(x for x in (os.listdir(root + "sys/class/net") if os.path.isdir(root + "sys/class/net") else []) if x.startswith(("wlan", "ra")))
    print("--- cards", names, "cable:", read(root + "sys/class/net/eth0/carrier").strip() or "-")
    if not names:
        print("no Wi-Fi card is seen")
        return
    card = names[-1]
    print("--- interfaces\n" + clean(read(root + "etc/network/interfaces")).strip()[:1500])
    conf = next((p for p in (root + "etc/wpa_supplicant/wpa_supplicant.%s.conf" % card, root + "etc/wpa_supplicant.%s.conf" % card, root + "etc/wpa_supplicant.conf") if os.path.exists(p)), "")
    print("--- " + (conf or "no wpa file") + "\n" + clean(read(conf)).strip()[:1500])
    print("--- now\n" + run("ip addr show %s; ip route; wpa_cli -i%s status" % (card, card), 30))
    print("--- kernel\n" + run("dmesg | grep -i 'wlan\\|brcm\\|dhd\\|cfg80211\\|wl[0-9]\\|usb.*disconnect'", 20))
    if read(root + "sys/class/net/eth0/carrier").strip() != "1":
        print("--- no cable: the trial is left out, for it would cut this connection")
        return
    print("--- trial, 25 seconds")
    sys.stdout.flush()
    run("ifdown %s; killall wpa_supplicant; ifconfig %s up; wl -i %s up; sleep 1" % (card, card, card))
    log = "/tmp/abo_wifi.log"
    run("(wpa_supplicant -i%s -c%s -t > %s 2>&1 & echo $! > /tmp/abo_wifi.pid); sleep 25; wpa_cli -i%s status > /tmp/abo_wifi.end 2>&1; kill $(cat /tmp/abo_wifi.pid)" % (card, conf, log, card))
    print(clean(run("cat " + log, 45)))
    print("--- at the end\n" + run("cat /tmp/abo_wifi.end", 14))
    run("rm -f /tmp/abo_wifi.log /tmp/abo_wifi.pid /tmp/abo_wifi.end; sleep 1; ifup " + card)
    print("done")


if __name__ == "__main__":
    main()
