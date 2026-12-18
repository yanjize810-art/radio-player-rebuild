# -*- coding: utf-8 -*-
"""磁力搜索：各搜索源"""
import socket, time, re, threading
import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"}
TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://open.demonii.com:1337/announce",
]

COMMON_PROXIES = [
    (7890, "http", "Clash / FlClash"),
    (7897, "http", "Mihomo / Clash Verge"),
    (10809, "http", "v2rayNG HTTP"),
    (2081, "http", "NekoBox HTTP"),
    (8080, "http", "通用 HTTP"),
    (10808, "socks5h", "v2rayNG SOCKS5"),
    (2080, "socks5h", "NekoBox SOCKS5"),
    (1080, "socks5h", "通用 SOCKS5"),
]


def is_port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def make_magnet(h, name=""):
    m = f"magnet:?xt=urn:btih:{h}"
    if name:
        m += "&dn=" + quote(name)
    for t in TRACKERS:
        m += "&tr=" + quote(t, safe="")
    return m


def human_size(n):
    try:
        n = float(n)
    except Exception:
        return "?"
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {u}" if u != "B" else f"{int(n)} B"
        n /= 1024
    return f"{n:.1f} PB"


def _item(name, h, size, seeders, leechers, date, src, magnet=None):
    h = (h or "").strip().lower()
    return {"name": name or "(无名)", "hash": h, "size": int(size or 0),
            "seeders": int(seeders or 0), "leechers": int(leechers or 0),
            "date": date or "", "source": src, "magnet": magnet or make_magnet(h, name)}


def s_knaben(q, sess, timeout):
    body = {"search_type": "100%", "search_field": "title", "query": q, "order_by": "seeders",
            "order_direction": "desc", "size": 100, "hide_unsafe": True, "hide_xxx": False}
    r = sess.post("https://api.knaben.org/v1", json=body, timeout=timeout)
    r.raise_for_status()
    out = []
    for x in r.json().get("hits", []):
        if not x.get("hash"):
            continue
        m = re.search(r"\d{4}-\d{2}-\d{2}", x.get("date") or ""); d = m.group(0) if m else ""
        out.append(_item(x.get("title"), x["hash"], x.get("bytes"), x.get("seeders"),
                         x.get("peers"), d, "Knaben", x.get("magnetUrl")))
    return out


def s_tcsv(q, sess, timeout):
    r = sess.get("https://torrents-csv.com/service/search", params={"q": q, "size": 50}, timeout=timeout)
    r.raise_for_status()
    out = []
    for x in r.json().get("torrents", []):
        d = time.strftime("%Y-%m-%d", time.gmtime(x.get("created_unix") or 0))
        out.append(_item(x.get("name"), x.get("infohash"), x.get("size_bytes"),
                         x.get("seeders"), x.get("leechers"), d, "Torrents-CSV"))
    return out


def s_sukebei(q, sess, timeout):
    return s_nyaa(q, sess, timeout, "https://sukebei.nyaa.si/", "Sukebei")


def s_nyaa(q, sess, timeout, base="https://nyaa.si/", label="Nyaa"):
    r = sess.get(base, params={"page": "rss", "q": q}, timeout=timeout)
    r.raise_for_status()
    ns = {"nyaa": "https://nyaa.si/xmlns/nyaa"}
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        g = lambda k: (it.findtext(k, default="", namespaces=ns) or "").strip()
        size_txt = g("nyaa:size")
        out.append(_item(g("title"), g("nyaa:infoHash"), parse_size(size_txt), g("nyaa:seeders"),
                         g("nyaa:leechers"), _rfc_date(g("pubDate")), label))
    return out


def s_tpb(q, sess, timeout):
    r = sess.get("https://apibay.org/q.php", params={"q": q, "cat": "0"}, timeout=timeout)
    r.raise_for_status()
    out = []
    for x in r.json():
        h = x.get("info_hash", "")
        if not h or set(h) == {"0"}:
            continue
        d = time.strftime("%Y-%m-%d", time.gmtime(int(x.get("added") or 0)))
        out.append(_item(x.get("name"), h, x.get("size"), x.get("seeders"), x.get("leechers"), d, "海盗湾"))
    return out


def s_btdig(q, sess, timeout):
    import html as _h
    r = sess.get("https://btdig.com/search", params={"q": q, "order": "0"}, timeout=timeout)
    r.raise_for_status()
    t = r.text
    if "one_result" not in t:
        if "One more step" in t or "captcha" in t.lower():
            raise RuntimeError("网站要求人机验证，换个代理节点再试")
        return []
    out = []
    for blk in t.split('class="one_result"')[1:]:
        m = re.search(r'href="(magnet:\?xt=urn:btih:([0-9a-fA-F]{40})[^"]*)"', blk)
        if not m:
            continue
        nm = re.search(r'class="torrent_name"[^>]*>.*?<a[^>]*>(.*?)</a>', blk, re.S)
        name = _h.unescape(re.sub(r"<[^>]+>", "", nm.group(1))).strip() if nm else ""
        sz = re.search(r'class="torrent_size"[^>]*>([^<]+)<', blk)
        age = re.search(r'class="torrent_age"[^>]*>([^<]+)<', blk)
        size = parse_size((sz.group(1) if sz else "").replace("\xa0", " ").replace("B", "B"))
        out.append(_item(name, m.group(2), size, 0, 0, (age.group(1).strip() if age else ""), "BTDigg",
                         _h.unescape(m.group(1))))
    return out


def s_bitsearch(q, sess, timeout):
    import html as _h
    r = sess.get("https://bitsearch.eu/search", params={"q": q}, timeout=timeout)
    r.raise_for_status()
    out = []
    for blk in r.text.split("torrent-result-card")[1:]:
        m = re.search(r'magnet:\?xt(?:=|&#x3D;)urn:btih:([0-9A-Fa-f]{40})', blk)
        if not m:
            continue
        nm = re.search(r'data-listed-torrent="[^"]*"[^>]*>\s*(.*?)\s*</a>', blk, re.S)
        name = _h.unescape(re.sub(r"<[^>]+>", "", nm.group(1))).strip() if nm else ""
        sz = re.search(r'fa-download"></i>\s*<span>([^<]+)</span>', blk)
        dt = re.search(r'fa-calendar"></i>\s*<span>([^<]+)</span>', blk)
        se = re.search(r'data-swarm-field="seeders">(\d+)', blk)
        le = re.search(r'data-swarm-field="leechers">(\d+)', blk)
        d = ""
        if dt:
            p = dt.group(1).strip().split("/")
            d = f"{p[2]}-{int(p[0]):02d}-{int(p[1]):02d}" if len(p) == 3 else dt.group(1)
        out.append(_item(name, m.group(1), parse_size(sz.group(1) if sz else ""),
                         se.group(1) if se else 0, le.group(1) if le else 0, d, "BitSearch"))
    return out


def s_yts(q, sess, timeout):
    r = sess.get("https://yts.lt/api/v2/list_movies.json", params={"query_term": q, "limit": 50}, timeout=timeout)
    r.raise_for_status()
    out = []
    for mv in (r.json().get("data") or {}).get("movies") or []:
        for t in mv.get("torrents") or []:
            name = f"{mv.get('title_long')} [{t.get('quality')} {t.get('type', '')} {t.get('video_codec', '')}] YTS"
            out.append(_item(name, t.get("hash"), t.get("size_bytes"), t.get("seeds"), t.get("peers"),
                             (t.get("date_uploaded") or "")[:10], "YTS 电影"))
    return out


def s_dmhy(q, sess, timeout):
    r = sess.get("https://share.dmhy.org/topics/rss/rss.xml", params={"keyword": q}, timeout=timeout)
    r.raise_for_status()
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        enc = it.find("enclosure")
        mg = enc.get("url") if enc is not None else ""
        m = re.search(r"btih:([0-9A-Za-z]{32,40})", mg or "")
        if not m:
            continue
        h = m.group(1)
        if len(h) == 32:
            import base64
            h = base64.b32decode(h.upper()).hex()
        out.append(_item((it.findtext("title") or "").strip(), h, 0, 0, 0,
                         _rfc_date(it.findtext("pubDate") or ""), "动漫花园"))
    return out


def s_mikan(q, sess, timeout):
    r = sess.get("https://mikanani.me/RSS/Search", params={"searchstr": q}, timeout=timeout)
    r.raise_for_status()
    out = []
    ns = "{https://mikanani.me/0.1/}"
    for it in ET.fromstring(r.content).iter("item"):
        link = it.findtext("link") or ""
        m = re.search(r"([0-9a-f]{40})", link)
        if not m:
            continue
        tor = it.find(ns + "torrent")
        size = tor.findtext(ns + "contentLength") if tor is not None else 0
        d = (tor.findtext(ns + "pubDate") or "")[:10] if tor is not None else ""
        out.append(_item((it.findtext("title") or "").strip(), m.group(1), size, 0, 0, d, "蜜柑计划"))
    return out


STOP = {"the", "a", "an", "of", "and", "to", "in", "on", "for", "with", "by", "at", "is"}


def _norm(t):
    return re.sub(r"[^0-9a-z\u3040-\u30ff\u3400-\u9fff]+", " ", (t or "").lower())


def relevant(name, q):
    n = _norm(name)
    toks = [x for x in _norm(q).split() if x not in STOP] or _norm(q).split()
    if not toks:
        return True
    hit = sum(1 for t in toks if t in n)
    need = len(toks) if len(toks) <= 2 else max(2, int(len(toks) * 0.7 + 0.5))
    return hit >= need


def parse_size(t):
    m = re.search(r"([\d.]+)\s*([KMGT]?i?B)", t or "")
    if not m:
        return 0
    mul = {"B": 1, "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4,
           "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4}.get(m.group(2), 1)
    return int(float(m.group(1)) * mul)


def _rfc_date(t):
    try:
        return time.strftime("%Y-%m-%d", time.strptime(t[5:16], "%d %b %Y"))
    except Exception:
        return ""


SOURCES = [("Knaben 聚合", s_knaben), ("BitSearch", s_bitsearch), ("BTDigg 中文多", s_btdig),
           ("海盗湾", s_tpb), ("YTS 电影", s_yts), ("Torrents-CSV", s_tcsv),
           ("Nyaa 动漫", s_nyaa), ("动漫花园", s_dmhy), ("蜜柑计划", s_mikan), ("Sukebei 成人", s_sukebei)]


def search(q, enabled, proxy=None, timeout=20, log=print):
    sess = requests.Session()
    sess.headers.update(UA)
    if proxy:
        sess.proxies = {"http": proxy, "https": proxy}
    results, lock = [], threading.Lock()

    def run(name, fn):
        t0 = time.time()
        try:
            raw = fn(q, sess, timeout)
            r = [x for x in raw if relevant(x["name"], q)]
            with lock:
                results.extend(r)
            drop = len(raw) - len(r)
            log(f"[+] {name}: {len(r)} 条" + (f"（滤掉不相关 {drop}）" if drop else "") + f"（{time.time() - t0:.1f} 秒）")
        except Exception as e:
            log(f"[!] {name} 失败: {type(e).__name__}: {str(e)[:120]}")

    ths = [threading.Thread(target=run, args=(n, f), daemon=True) for n, f in SOURCES if n in enabled]
    for t in ths:
        t.start()
    for t in ths:
        t.join(timeout + 5)
    best = {}
    for x in results:
        k = x["hash"] or x["name"]
        if k not in best or x["seeders"] > best[k]["seeders"]:
            if k in best:
                x["source"] = best[k]["source"] + "/" + x["source"] if x["source"] not in best[k]["source"] else best[k]["source"]
            best[k] = x
    items = list(best.values())
    try:
        import scrape
        t0 = time.time()
        live = scrape.scrape([x["hash"] for x in items])
        for x in items:
            v = live.get(x["hash"])
            if v:
                x["seeders"] = max(x["seeders"], v[0])
                x["leechers"] = max(x["leechers"], v[1])
                x["live"] = True
        log(f"[+] 实时活跃度: 查到 {len(live)}/{len(items)} 个（{time.time() - t0:.1f} 秒）")
    except Exception as e:
        log(f"[!] 实时活跃度查询失败: {e}")
    return sorted(items, key=lambda x: (x["seeders"], x["size"]), reverse=True)
