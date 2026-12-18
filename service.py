# -*- coding: utf-8 -*-
"""前台服务：常驻运行 aria2，锁屏、切后台都不停"""
import json, os, time, traceback

from jnius import autoclass

import aria

PS = autoclass("org.kivy.android.PythonService")
ctx = PS.mService
Context = autoclass("android.content.Context")
PowerManager = autoclass("android.os.PowerManager")
WifiManager = autoclass("android.net.wifi.WifiManager")

files = ctx.getFilesDir().getAbsolutePath()
data = os.path.join(files, "aria2")
state = os.path.join(files, "aria2_state.json")
binary = os.path.join(ctx.getApplicationInfo().nativeLibraryDir, "libaria2c.so")
os.makedirs(data, exist_ok=True)


def save_dir():
    for d in ["/storage/emulated/0/Download", "/sdcard/Download"]:
        if os.path.isdir(d):
            return os.path.join(d, "BT下载")
    return os.path.join(files, "BT下载")


def log(m):
    with open(os.path.join(data, "service.log"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + m + "\n")


try:
    ctx.setAutoRestartService(True)
except Exception:
    pass

wl = ctx.getSystemService(Context.POWER_SERVICE).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "bt:service")
wl.acquire()
try:
    wifi = ctx.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
    wlock = wifi.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "bt:wifi")
    wlock.acquire()
except Exception as e:
    log(f"wifilock {e}")

try:
    import certifi
    ca = certifi.where()
except Exception:
    ca = None

trackers = aria.fetch_trackers(log=log)
while True:
    try:
        eng = aria.Aria2(binary, data, save_dir(), ca)
        eng.start(trackers)
        with open(state, "w") as f:
            json.dump({"port": eng.port, "secret": eng.secret, "pid": eng.proc.pid}, f)
        log(f"aria2 started on {eng.port}")
        code = eng.proc.wait()
        log(f"aria2 exited {code}")
        if os.path.exists(os.path.join(files, "aria2_quit")):
            os.remove(os.path.join(files, "aria2_quit"))
            break
    except Exception:
        log(traceback.format_exc())
        time.sleep(5)

try:
    os.remove(state)
except Exception:
    pass
try:
    ctx.setAutoRestartService(False)
except Exception:
    pass
wl.release()
ctx.stopSelf()
