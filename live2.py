# Receiver Live: how the small stream really comes out with other settings of the encoder. Everything is put back at the end.
import json, os, re, socket, sys, time
TRY = (('now', {}), ('gop59', {'gop_framep': 59}), ('main59', {'gop_framep': 59, 'profile': 'main'}), ('high99', {'gop_framep': 99, 'profile': 'high'}), ('apply', {'gop_framep': 59, 'profile': 'main', 'apply': 1}), ('mid', {'gop_framep': 59, 'profile': 'main', 'bitrate': 1200000, 'height': 576, 'display_format': '576p'}))
BASE = {'bitrate': 500000, 'display_format': '480p', 'width': 720, 'height': 480, 'framerate': 25000}
ENC = [d for d in ('/proc/stb/encoder/0/', '/proc/stb/encoder/1/') if os.path.isdir(d)]

def put(d, name, value):
    try:
        with open(d + name, 'w') as f: f.write(str(value))
    except (IOError, OSError): pass
def have(d, name):
    try: return open(d + name).read().split('\n')[0].strip()
    except (IOError, OSError): return '-'

def fetch(port, path, wait, most=16 << 20):
    s = socket.create_connection(('127.0.0.1', port), 5); s.settimeout(1); t = time.time(); data = bytearray(); first = None
    s.sendall(('GET %s HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n' % path).encode())
    try:
        while time.time() - t < 25 and (first is None or time.time() - first < wait) and len(data) < most:
            try: part = s.recv(65536)
            except socket.timeout: continue
            if not part: break
            data += part
            if first is None and len(data) > 2000: first = time.time()
    finally: s.close()
    cut = data.find(b'\r\n\r\n')
    return bytes(data[cut + 4:]), 0 if first is None else first - t

def golomb(b, at):
    n = 0
    while at + n < len(b) * 8 and not b[(at + n) >> 3] >> (7 - (at + n) % 8) & 1: n += 1
    v = 0
    for i in range(at + n, min(at + 2 * n + 1, len(b) * 8)): v = v << 1 | b[i >> 3] >> (7 - i % 8) & 1
    return v - 1, at + 2 * n + 1

def measure(ts):
    at = next((i for i in range(400) if ts[i:i + 1] == ts[i + 188:i + 189] == ts[i + 376:i + 377] == b'G'), -1) if len(ts) > 1000 else -1
    if at < 0: return 'no stream (%d bytes)' % len(ts)
    es, pts, vpid = bytearray(), [], None
    for i in range(at, len(ts) - 187, 188):
        p = ts[i:i + 188]
        if p[0] != 0x47 or not p[3] & 0x10: continue
        pid = (p[1] & 31) << 8 | p[2]; o = 4 + (1 + p[4] if p[3] & 0x20 else 0)
        if o >= 188: continue
        if p[1] & 0x40 and p[o:o + 3] == b'\0\0\1' and o + 14 < 188 and p[o + 3] & 0xf0 == 0xe0 and vpid in (None, pid):
            vpid = pid
            if p[o + 7] & 0x80: q = p[o + 9:o + 14]; pts.append(((q[0] >> 1 & 7) << 30 | q[1] << 22 | q[2] >> 1 << 15 | q[3] << 7 | q[4] >> 1) / 90000.)
            es += p[o + 9 + p[o + 8]:]
        elif pid == vpid: es += p[o:]
    marks = [m.start() for m in re.finditer(b'\0\0\1', bytes(es))] + [len(es)]
    frames, sps = [], '-'
    for a, b in zip(marks, marks[1:]):
        if a + 5 > len(es): continue
        kind = es[a + 3] & 31
        if kind == 7: sps = 'profile %d level %d' % (es[a + 4], es[a + 6])
        if kind in (1, 5):
            head = es[a + 4:a + 14]; mb, k = golomb(head, 0); typ, _ = golomb(head, k)
            if mb == 0: frames.append([typ % 5 == 2, 0, kind])
            if frames: frames[-1][1] += b - a
    if len(frames) < 3 or len(pts) < 3: return 'few pictures (%d)' % len(frames)
    keys = [i for i, f in enumerate(frames) if f[0]]; gaps = [b - a for a, b in zip(keys, keys[1:])]; span = max(pts) - min(pts)
    big = [f[1] for f in frames if f[0]]; small = [f[1] for f in frames if not f[0]] or [0]
    return '%s | %.1f pic/s | whole one every %s | whole %d B, others %d B | %d kbit/s' % (sps, (len(pts) - 1) / max(.1, span), ','.join(map(str, gaps[:8])) or '-', sum(big) // max(1, len(big)), sum(small) // len(small), len(es) * 8 / 1000 / max(.1, span))

def main():
    if len(sys.argv) > 1: print(measure(open(sys.argv[1], 'rb').read())); return
    print('== live2')
    try: ref = json.loads(fetch(80, '/api/statusinfo', 3)[0].decode('utf-8', 'replace')).get('currservice_serviceref', '')
    except ValueError: print('no status'); return
    if not re.match('1(:[0-9A-Fa-f]+){9}:$', ref): print('choose a satellite channel and run again'); return
    names = ('bitrate', 'display_format', 'width', 'height', 'framerate', 'gop_framep', 'profile')
    old = [(d, dict((n, have(d, n)) for n in names)) for d in ENC]
    try:
        for name, extra in TRY:
            want = dict(BASE, gop_framep=29, profile='baseline'); want.update(extra); last = want.pop('apply', None)
            for d in ENC:
                for n in names: put(d, n, want[n])
                if last: put(d, 'apply', last)
            try: ts, first = fetch(8002, '/' + ref, 8); print('%-6s %.1f s | %s' % (name, first, measure(ts)))
            except Exception as e: print('%-6s %s: %s' % (name, type(e).__name__, e))
            print('       set', ' '.join('%s=%s' % (n[:4], have(ENC[0], n)) for n in names) if ENC else '-'); sys.stdout.flush()
            time.sleep(4)
    finally:
        for d, was in old:
            for n in names:
                if was[n] not in ('-', ''): put(d, n, was[n])
    print('== end, everything is back')
main()
