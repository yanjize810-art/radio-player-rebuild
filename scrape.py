# -*- coding: utf-8 -*-
"""UDP tracker scrape（BEP 15）：实时查询做种/下载人数"""
import random, socket, struct, threading

TRACKERS = [
    ("tracker.opentrackr.org", 1337),
    ("open.stealth.si", 80),
    ("tracker.torrent.eu.org", 451),
    ("exodus.desync.com", 6969),
    ("open.demonii.com", 1337),
    ("tracker.dler.org", 6969),
]


def _scrape_one(host, port, hashes, timeout):
    res = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        addr = (socket.gethostbyname(host), port)
        tx = random.getrandbits(32)
        s.sendto(struct.pack(">QII", 0x41727101980, 0, tx), addr)
        d, _ = s.recvfrom(2048)
        action, rtx, conn = struct.unpack(">IIQ", d[:16])
        if action != 0 or rtx != tx:
            return res
        for i in range(0, len(hashes), 70):
            chunk = hashes[i:i + 70]
            tx = random.getrandbits(32)
            pkt = struct.pack(">QII", conn, 2, tx) + b"".join(bytes.fromhex(h) for h in chunk)
            s.sendto(pkt, addr)
            d, _ = s.recvfrom(8 + 12 * len(chunk) + 64)
            action, rtx = struct.unpack(">II", d[:8])
            if action != 2 or rtx != tx:
                continue
            for j, h in enumerate(chunk):
                off = 8 + 12 * j
                if off + 12 > len(d):
                    break
                se, done, le = struct.unpack(">III", d[off:off + 12])
                res[h] = (se, le, done)
    except Exception:
        pass
    finally:
        s.close()
    return res


def scrape(hashes, timeout=4):
    """返回 {hash: (seeders, leechers, completed)}，多个 tracker 取最大值"""
    hs = [h.lower() for h in dict.fromkeys(hashes) if h and len(h) == 40]
    out, lock = {}, threading.Lock()
    if not hs:
        return out

    def run(host, port):
        r = _scrape_one(host, port, hs, timeout)
        with lock:
            for h, v in r.items():
                old = out.get(h, (0, 0, 0))
                out[h] = tuple(max(a, b) for a, b in zip(old, v))
    ths = [threading.Thread(target=run, args=t, daemon=True) for t in TRACKERS]
    for t in ths:
        t.start()
    for t in ths:
        t.join(timeout * 3 + 2)
    return out
