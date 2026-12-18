# -*- coding: utf-8 -*-
"""aria2c 后台进程 + JSON-RPC 控制"""
import json, os, secrets, socket, subprocess, time

import requests

DEFAULT_TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.demonii.com:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://tracker.dler.org:6969/announce",
    "udp://explodie.org:6969/announce",
    "udp://tracker.moeking.me:6969/announce",
    "udp://opentracker.io:6969/announce",
    "http://tracker.opentrackr.org:1337/announce",
]
TRACKER_URLS = [
    "https://cdn.jsdelivr.net/gh/ngosang/trackerslist@master/trackers_best.txt",
    "https://ngosang.github.io/trackerslist/trackers_best.txt",
]


def free_port(start=6800):
    for p in range(start, start + 50):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return start


def fetch_trackers(log=print):
    for u in TRACKER_URLS:
        try:
            r = requests.get(u, timeout=6)
            if r.ok:
                t = [x.strip() for x in r.text.splitlines() if x.strip()]
                if len(t) > 5:
                    log(f"已更新 {len(t)} 个 tracker")
                    return list(dict.fromkeys(t + DEFAULT_TRACKERS))
        except Exception:
            pass
    return DEFAULT_TRACKERS


class Aria2:
    def __init__(self, binary, data_dir, save_dir, ca=None):
        self.bin, self.data, self.save_dir, self.ca = binary, data_dir, save_dir, ca
        self.proc = None
        self.port = None
        self.secret = secrets.token_hex(8)
        self.sess = requests.Session()
        self.sess.trust_env = False  # 本地 RPC 不走代理

    def version(self):
        try:
            r = subprocess.run([self.bin, "-v"], capture_output=True, timeout=10)
            out = r.stdout.decode("utf-8", "ignore")
            return out.splitlines()[0] if r.returncode == 0 and out else "无法运行: " + r.stderr.decode("utf-8", "ignore")[:200]
        except Exception as e:
            return f"无法运行: {e}"

    def start(self, trackers):
        os.makedirs(self.data, exist_ok=True)
        os.makedirs(self.save_dir, exist_ok=True)
        session = os.path.join(self.data, "aria2.session")
        if not os.path.exists(session):
            open(session, "w").close()
        self.port = free_port()
        args = [
            self.bin, "--enable-rpc", f"--rpc-listen-port={self.port}", "--rpc-listen-all=false",
            f"--rpc-secret={self.secret}", f"--dir={self.save_dir}",
            f"--input-file={session}", f"--save-session={session}", "--save-session-interval=20",
            "--force-save=false", "--continue=true", "--max-concurrent-downloads=3",
            "--enable-dht=true", "--enable-dht6=false", f"--dht-file-path={os.path.join(self.data, 'dht.dat')}",
            "--dht-entry-point=dht.transmissionbt.com:6881", "--dht-entry-point6=dht.transmissionbt.com:6881",
            "--bt-enable-lpd=true", "--enable-peer-exchange=true", "--bt-max-peers=80",
            "--listen-port=51413-51420", "--dht-listen-port=51413-51420",
            "--seed-time=0", "--seed-ratio=0.0", "--bt-save-metadata=true", "--bt-load-saved-metadata=true",
            "--follow-torrent=mem", "--bt-remove-unselected-file=true",
            "--file-allocation=none", "--disk-cache=16M", "--async-dns=false",
            "--max-connection-per-server=16", "--split=16", "--min-split-size=4M",
            "--user-agent=Transmission/3.00", "--peer-agent=Transmission/3.00", "--peer-id-prefix=-TR3000-",
            "--bt-tracker=" + ",".join(trackers), "--summary-interval=0", "--console-log-level=warn",
            f"--log={os.path.join(self.data, 'aria2.log')}", "--log-level=notice",
        ]
        if self.ca and os.path.exists(self.ca):
            args.append(f"--ca-certificate={self.ca}")
        else:
            args.append("--check-certificate=false")
        logf = open(os.path.join(self.data, "aria2.out"), "w")
        self.proc = subprocess.Popen(args, stdout=logf, stderr=subprocess.STDOUT, cwd=self.data)
        for _ in range(40):
            time.sleep(0.25)
            if self.proc.poll() is not None:
                logf.flush()
                with open(os.path.join(self.data, "aria2.out"), encoding="utf-8", errors="ignore") as f:
                    raise RuntimeError("aria2 启动失败: " + f.read()[-400:])
            try:
                self.call("aria2.getVersion")
                return True
            except Exception:
                continue
        raise RuntimeError("aria2 启动超时")

    def connect(self, port, secret):
        self.port, self.secret = port, secret
        self.call("aria2.getVersion")
        return True

    def call(self, method, *params):
        body = {"jsonrpc": "2.0", "id": "1", "method": method, "params": [f"token:{self.secret}", *params]}
        r = self.sess.post(f"http://127.0.0.1:{self.port}/jsonrpc", data=json.dumps(body), timeout=8)
        j = r.json()
        if "error" in j:
            raise RuntimeError(j["error"].get("message", str(j["error"])))
        return j["result"]

    def add(self, uri, opts=None):
        return self.call("aria2.addUri", [uri], opts or {})

    def set_global(self, opts):
        return self.call("aria2.changeGlobalOption", opts)

    KEYS = ["gid", "status", "totalLength", "completedLength", "downloadSpeed", "uploadSpeed",
            "connections", "numSeeders", "errorMessage", "errorCode", "dir", "files", "bittorrent",
            "followedBy", "infoHash"]

    def tasks(self):
        out = []
        out += self.call("aria2.tellActive", self.KEYS)
        out += self.call("aria2.tellWaiting", 0, 100, self.KEYS)
        out += self.call("aria2.tellStopped", 0, 100, self.KEYS)
        return out

    def stats(self):
        return self.call("aria2.getGlobalStat")

    def stop(self):
        try:
            self.call("aria2.saveSession")
            self.call("aria2.shutdown")
        except Exception:
            pass
        try:
            if self.proc:
                self.proc.wait(timeout=3)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


def task_name(t):
    bt = t.get("bittorrent") or {}
    name = (bt.get("info") or {}).get("name")
    if name:
        return name
    files = t.get("files") or []
    if files:
        p = files[0].get("path") or ""
        if p.startswith("[METADATA]"):
            return "正在获取种子信息… " + p[10:]
        if p:
            return os.path.basename(p)
        uris = files[0].get("uris") or []
        if uris:
            return uris[0].get("uri", "")[:80]
    return t.get("gid", "")


def human(n):
    n = float(n or 0)
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"


def eta(left, speed):
    if speed <= 0:
        return "--"
    s = int(left / speed)
    if s >= 86400:
        return f"{s // 86400}天{s % 86400 // 3600}时"
    if s >= 3600:
        return f"{s // 3600}时{s % 3600 // 60}分"
    if s >= 60:
        return f"{s // 60}分{s % 60}秒"
    return f"{s}秒"
