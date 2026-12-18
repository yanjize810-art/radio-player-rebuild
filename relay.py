# reconstructed approx: original module docstring was stripped by optimized bytecode
# (line 2 in the original source)


import threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import requests

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android) WorldRadio/1.0", "Icy-MetaData": "0"}
KEEP = 1048576
PREBUF = 98304


class Stream:
    def __init__(self, url, proxy=None):
        self.url = url
        self.proxy = proxy
        self.buf = bytearray()
        self.base = 0
        self.total = 0
        self.ctype = "audio/mpeg"
        self.cond = threading.Condition()
        self.alive = True
        self.connected = False
        self.fatal = None
        self.note = ""
        self.last_data = time.time()
        self.reconnects = 0
        threading.Thread(target=self._pull, daemon=True).start()

    def _pull(self):
        s = requests.Session()
        s.trust_env = False
        s.headers.update(UA)
        if self.proxy:
            s.proxies = {"http": self.proxy, "https": self.proxy}
        backoff = 1
        first_fail = None
        while self.alive:
            try:
                r = s.get(self.url, stream=True, timeout=(8, 15), allow_redirects=True)
                if r.status_code in (400, 401, 403, 404, 410, 451) or r.status_code >= 500:
                    if not self.connected:
                        self.fatal = ("dead", "HTTP %d" % r.status_code)
                        break
                r.raise_for_status()
                ct = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if ct and not ct.startswith("text/html"):
                    self.ctype = ct
                elif ct.startswith("text/html") and not self.connected:
                    self.fatal = ("dead", "返回的是网页不是音频")
                    break
                self.connected = True
                first_fail = None
                backoff = 1
                self.note = ""
                for chunk in r.iter_content(16384):
                    if not self.alive:
                        break
                    if not chunk:
                        continue
                    with self.cond:
                        self.buf += chunk
                        self.total += len(chunk)
                        if len(self.buf) > KEEP:
                            cut = len(self.buf) - KEEP
                            del self.buf[:cut]
                            self.base += cut
                        self.last_data = time.time()
                        self.cond.notify_all()
                r.close()
            except Exception as e:
                if not self.alive:
                    break
                first_fail = first_fail or time.time()
                if not self.connected and time.time() - first_fail > 20:
                    self.fatal = ("network", "%s" % type(e).__name__)
                    break
            if not self.alive:
                break
            self.reconnects += 1
            self.note = "网络波动，正在后台补流…"
            time.sleep(backoff)
            backoff = min(backoff * 2, 8)
        with self.cond:
            self.cond.notify_all()

    def close(self):
        self.alive = False
        with self.cond:
            self.cond.notify_all()


streams = {}
_lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def do_GET(self):
        key = self.path.strip("/").split("?")[0]
        st = streams.get(key)
        if st is None:
            self.send_error(404)
            return

        t0 = time.time()
        with st.cond:
            while st.alive and not st.fatal and st.total < PREBUF and time.time() - t0 < 25:
                st.cond.wait(0.5)
        if st.fatal or not st.alive or st.total == 0:
            self.send_error(502)
            return
        self.send_response(200)
        self.send_header("Content-Type", st.ctype)
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        with st.cond:
            pos = st.base
        try:
            while st.alive:
                with st.cond:
                    while st.alive and st.total <= pos:
                        st.cond.wait(1)
                    if not st.alive:
                        return  # reconstructed approx: return/break are equivalent here
                    if pos < st.base:
                        pos = st.base
                    data = bytes(st.buf[pos - st.base:])
                    pos = st.total
                self.wfile.write(data)
                self.wfile.flush()
        except Exception:
            pass


_server = None


def start():
    global _server
    if _server is None:
        _server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        _server.daemon_threads = True
        threading.Thread(target=_server.serve_forever, daemon=True).start()
    return _server.server_address[1]


def open_stream(key, url, proxy=None):
    port = start()
    with _lock:
        for k in list(streams):
            streams.pop(k).close()
        streams[key] = Stream(url, proxy)
    return ("http://127.0.0.1:%d/%s" % (port, key), streams[key])


def close_all():
    with _lock:
        for k in list(streams):
            streams.pop(k).close()
