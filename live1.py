# Receiver Live: which way of asking does the small stream of this receiver answer to? Reads only. Run on the receiver.
import glob, json, os, re, socket, sys, time
HOST = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1'
WEB, SMALL, BIG = [int(x) for x in (sys.argv[2:5] or (80, 8002, 8001))]

def ask(port, path, most, wait):
    """first line of the answer, body, seconds until the first byte of the body, seconds in all"""
    s = socket.create_connection((HOST, port), 5)
    s.settimeout(1)
    s.sendall(('GET %s HTTP/1.0\r\nHost: %s\r\nUser-Agent: E2Telnet\r\n\r\n' % (path, HOST)).encode())
    t = time.time(); data = b''; first = None; cut = -1
    try:
        while time.time() - t < wait and len(data) < most:
            try: part = s.recv(65536)
            except socket.timeout: continue
            if not part: break
            data += part
            if cut < 0: cut = data.find(b'\r\n\r\n')
            if cut >= 0 and first is None and len(data) > cut + 4: first = time.time() - t
    finally: s.close()
    head = data[:cut] if cut >= 0 else data[:80]
    return head.split(b'\r\n')[0].decode('latin1'), (data[cut + 4:] if cut >= 0 else b''), first, time.time() - t

def kinds(data):
    """programmes and stream types of a transport stream"""
    at = next((i for i in range(min(len(data) - 564, 400)) if data[i] == data[i + 188] == data[i + 376] == 0x47), -1) if len(data) > 564 else -1
    if at < 0: return 'no TS'
    pmts, out = {}, []
    for i in range(at, len(data) - 187, 188):
        p = data[i:i + 188]
        if p[0] != 0x47 or not p[1] & 0x40: continue
        pid = (p[1] & 31) << 8 | p[2]; o = 4 + (1 + p[4] if p[3] & 0x20 else 0)
        if o >= 183 or not p[3] & 0x10: continue
        if pid == 0 and not pmts:
            o += 1 + p[o]; end = min(188, o + 3 + ((p[o + 1] & 15) << 8 | p[o + 2]) - 4)
            for k in range(o + 8, end - 3, 4):
                n = p[k] << 8 | p[k + 1]
                if n: pmts[(p[k + 2] & 31) << 8 | p[k + 3]] = n
        elif pid in pmts:
            o += 1 + p[o]
            if p[o] != 2: continue
            end = min(188, o + 3 + ((p[o + 1] & 15) << 8 | p[o + 2]) - 4); k = o + 12 + ((p[o + 10] & 15) << 8 | p[o + 11])
            while k + 4 < end: out.append('%02x@%x' % (p[k], (p[k + 1] & 31) << 8 | p[k + 2])); k += 5 + ((p[k + 3] & 15) << 8 | p[k + 4])
            return 'sid %x of %d: %s' % (pmts[pid], len(pmts), ' '.join(out))
    return 'TS, no tables (%d)' % len(pmts)

def main():
    print('== live1')
    line, body, _, _ = ask(WEB, '/api/statusinfo', 1 << 20, 8)
    try: ref = json.loads(body.decode('utf-8', 'replace')).get('currservice_serviceref', '')
    except ValueError: print('statusinfo:', line); return
    m = re.match('(1(?::[0-9A-Fa-f]+){9}:)$', ref)
    if not m: print('not a satellite channel now; choose one and run again'); return
    ref = m.group(1); print('ref', ref)
    line, body, _, _ = ask(WEB, '/web/stream.m3u?ref=%s&name=x&device=phone' % ref.replace(':', '%3A'), 1 << 16, 8)
    print('m3u', re.sub('//[^@/]*@', '//', ' '.join(x for x in body.decode('latin1').split() if x.startswith('http')))[-150:] or line)
    here = '/proc/stb/encoder/0/'
    print('enc', ' '.join('%s=%s' % (n, open(here + n).read().split('\n')[0][:24]) for n in ('bitrate', 'width', 'height', 'framerate', 'vcodec', 'display_format', 'aspectratio', 'interlaced') if os.path.exists(here + n)))
    q = ('bitrate=1200000', 'width=720', 'height=576', 'aspectratio=2', 'interlaced=0')
    for name, port, path in (('big', BIG, ''), ('plain', SMALL, ''), ('?', SMALL, '?' + '?'.join(q)), ('&', SMALL, '?' + '&'.join(q))):
        try:
            line, body, first, all_ = ask(port, '/' + ref + path, 24 << 20 if port == SMALL else 6 << 20, 14 if port == SMALL else 5)
            run = all_ - (first or 0)
            print('%-5s %s | first %s s | %d KB | %d kbit/s | %s' % (name, line[:44], '-' if first is None else '%.1f' % first, len(body) // 1024, len(body) * 8 / 1000 / max(.5, run), kinds(body)))
        except Exception as e: print('%-5s %s: %s' % (name, type(e).__name__, e))
        time.sleep(3)
    for f in glob.glob('/tmp/transtreamproxy*'):
        if os.path.isfile(f): print('log', f, '|', open(f, errors='replace').read()[-400:].strip().replace('\n', ' / '))
    print('== end')
main()
