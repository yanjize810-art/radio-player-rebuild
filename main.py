# -*- coding: utf-8 -*-
"""BT 下载器 APP（Kivy + aria2c）"""
import os, threading, traceback

from kivy.app import App
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock, mainthread
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.utils import platform

import aria

for f in ["/system/fonts/NotoSansCJK-Regular.ttc", "/system/fonts/NotoSansSC-Regular.otf",
          "/system/fonts/NotoSansHans-Regular.otf", "/system/fonts/DroidSansFallback.ttf",
          "/system/fonts/DroidSansFallbackFull.ttf", "/system/fonts/MiSansVF.ttf",
          "/system/fonts/HarmonyOS_Sans_SC.ttf", "/system/fonts/SysSans-Hans-Regular.ttf"]:
    if os.path.exists(f):
        try:
            LabelBase.register("Roboto", f, f, f, f)
            break
        except Exception:
            pass

Window.clearcolor = (0.07, 0.08, 0.11, 1)
Window.softinput_mode = "below_target"

STATUS = {"active": "下载中", "waiting": "排队中", "paused": "已暂停", "error": "出错",
          "complete": "已完成", "removed": "已删除"}

KV = r'''
#:set ACCENT (0.2, 0.75, 0.5, 1)
#:set CARD (0.12, 0.13, 0.18, 1)
#:set FIELD (0.17, 0.18, 0.24, 1)
#:set MUTED (0.62, 0.65, 0.74, 1)

<Card@BoxLayout>:
    orientation: "vertical"
    size_hint_y: None
    height: self.minimum_height
    padding: dp(12)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: CARD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<Field@TextInput>:
    size_hint_y: None
    height: dp(46)
    multiline: False
    font_size: sp(14)
    padding: [dp(12), dp(13)]
    background_normal: ""
    background_active: ""
    background_color: FIELD
    foreground_color: 1, 1, 1, 1
    hint_text_color: 0.5, 0.52, 0.6, 1
    cursor_color: ACCENT

<Flat>:
    size_hint_y: None
    height: dp(44)
    font_size: sp(14)
    bold: True
    background_normal: ""
    background_down: ""
    background_color: (0, 0, 0, 0)
    color: 1, 1, 1, 1
    canvas.before:
        Color:
            rgba: (self.bg[0]*0.75, self.bg[1]*0.75, self.bg[2]*0.75, 1) if self.state == "down" else ((0.25,0.26,0.3,1) if self.disabled else self.bg)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<TaskCard>:
    orientation: "vertical"
    size_hint_y: None
    height: self.minimum_height
    padding: dp(12)
    spacing: dp(6)
    canvas.before:
        Color:
            rgba: CARD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Label:
        text: root.title
        size_hint_y: None
        text_size: self.width, None
        height: self.texture_size[1]
        font_size: sp(14)
        color: 1, 1, 1, 1
        halign: "left"
    Widget:
        size_hint_y: None
        height: dp(6)
        canvas:
            Color:
                rgba: FIELD
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(3)]
            Color:
                rgba: (0.95, 0.35, 0.35, 1) if root.status == "error" else ACCENT
            RoundedRectangle:
                pos: self.pos
                size: self.width * root.pct, self.height
                radius: [dp(3)]
    Label:
        text: root.meta
        size_hint_y: None
        text_size: self.width, None
        height: self.texture_size[1]
        font_size: sp(12)
        color: MUTED
        halign: "left"
    BoxLayout:
        size_hint_y: None
        height: dp(36)
        spacing: dp(8)
        Flat:
            height: dp(36)
            font_size: sp(13)
            text: "继续" if root.status in ("paused",) else ("重试" if root.status == "error" else "暂停")
            disabled: root.status in ("complete", "removed")
            bg: 0.2, 0.5, 0.9, 1
            on_release: app.root.toggle(root)
        Flat:
            height: dp(36)
            font_size: sp(13)
            text: "移除记录" if root.status in ("complete", "error", "removed") else "取消"
            bg: 0.45, 0.2, 0.25, 1
            on_release: app.root.remove(root)

<Root>:
    orientation: "vertical"
    ScrollView:
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: dp(12), dp(16), dp(12), dp(14)
            spacing: dp(10)

            BoxLayout:
                size_hint_y: None
                height: dp(34)
                Label:
                    text: "BT 下载器"
                    font_size: sp(22)
                    bold: True
                    color: 1, 1, 1, 1
                    text_size: self.size
                    halign: "left"
                    valign: "middle"
                Label:
                    text: root.speed
                    font_size: sp(13)
                    color: ACCENT
                    text_size: self.size
                    halign: "right"
                    valign: "middle"

            Card:
                Field:
                    id: uri
                    hint_text: "粘贴磁力链接 magnet:?… 或 http 下载地址"
                    on_text_validate: root.add()
                BoxLayout:
                    size_hint_y: None
                    height: dp(44)
                    spacing: dp(8)
                    Flat:
                        text: "粘贴"
                        on_release: root.paste()
                    Flat:
                        text: "开始下载"
                        bg: ACCENT
                        disabled: not root.ready
                        on_release: root.add()
                Label:
                    text: "保存到：" + root.save_dir
                    size_hint_y: None
                    text_size: self.width, None
                    height: self.texture_size[1]
                    font_size: sp(12)
                    color: MUTED
                    halign: "left"
                Label:
                    text: root.status
                    size_hint_y: None
                    text_size: self.width, None
                    height: self.texture_size[1]
                    font_size: sp(12)
                    color: MUTED
                    halign: "left"

            BoxLayout:
                id: tasks
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(8)

            Flat:
                text: "退出并停止所有下载"
                bg: 0.45, 0.2, 0.25, 1
                on_release: root.quit_all()

            Label:
                text: "下载在后台服务里进行，锁屏、划掉界面都会继续，通知栏会常驻一条提示。小米/华为等手机请在 设置→应用→BT下载器 里把省电策略设为“无限制”并允许自启动。磁力要先找到种子信息，冷门资源可能很慢或找不到。仅下载可合法获取的内容。"
                size_hint_y: None
                text_size: self.width, None
                height: self.texture_size[1] + dp(10)
                font_size: sp(11)
                color: MUTED
'''


class Flat(Button):
    bg = ListProperty([0.17, 0.18, 0.24, 1])


class TaskCard(BoxLayout):
    gid = StringProperty("")
    title = StringProperty("")
    meta = StringProperty("")
    status = StringProperty("")
    pct = NumericProperty(0)


class Root(BoxLayout):
    ready = BooleanProperty(False)
    status = StringProperty("正在启动下载引擎…")
    speed = StringProperty("")
    save_dir = StringProperty("")

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.cards = {}
        self.save_dir = default_dir(app)
        self.engine = None
        self.pending = []
        self._busy = False
        threading.Thread(target=self.boot, daemon=True).start()

    # ---------- engine ----------
    def boot(self):
        try:
            if platform == "android":
                return self.boot_service()
            binary = native_bin("libaria2c.so")
            if not binary:
                return self.set_status("没找到内置 aria2 引擎")
            eng = aria.Aria2(binary, os.path.join(self.app.user_data_dir, "aria2"), self.save_dir, None)
            eng.start(aria.fetch_trackers(log=lambda m: None))
            self.engine_ready(eng, "引擎已就绪")
        except Exception as e:
            self.set_status(f"引擎启动失败：{e}")

    def boot_service(self):
        import json, time
        files = files_dir()
        state = os.path.join(files, "aria2_state.json")
        eng = aria.Aria2(None, None, self.save_dir)

        def try_connect():
            try:
                with open(state) as f:
                    st = json.load(f)
                return eng.connect(st["port"], st["secret"])
            except Exception:
                return False

        if not try_connect():
            binary = native_bin("libaria2c.so")
            if not binary:
                return self.set_status("没找到内置 aria2 引擎")
            ver = aria.Aria2(binary, None, None).version()
            if ver.startswith("无法运行"):
                return self.set_status("下载引擎" + ver)
            try:
                os.remove(state)
            except Exception:
                pass
            start_service()
            self.set_status("正在启动后台下载服务…")
            for _ in range(120):
                time.sleep(0.5)
                if try_connect():
                    break
            else:
                log = os.path.join(files, "aria2", "service.log")
                tail = open(log, encoding="utf-8").read()[-300:] if os.path.exists(log) else ""
                return self.set_status("后台服务启动失败 " + tail)
        self.engine_ready(eng, "后台下载服务已运行，锁屏、切到别的 app 都会继续下载")

    def engine_ready(self, eng, msg):
        self.engine = eng
        self.set_ready(msg)
        for u in self.pending:
            self.add(u)
        self.pending = []

    def quit_all(self):
        def job():
            try:
                open(os.path.join(files_dir(), "aria2_quit"), "w").close()
                if self.engine:
                    self.engine.call("aria2.saveSession")
                    self.engine.call("aria2.shutdown")
            except Exception:
                pass
            stop_service()
            self.app_stop()
        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def app_stop(self):
        self.app.stop()

    @mainthread
    def set_ready(self, msg):
        self.ready = True
        self.status = msg
        Clock.schedule_interval(self.refresh, 1)

    @mainthread
    def set_status(self, msg):
        self.status = msg

    # ---------- actions ----------
    def paste(self):
        from kivy.core.clipboard import Clipboard
        self.ids.uri.text = (Clipboard.paste() or "").strip()

    def add(self, uri=None):
        uri = (uri or self.ids.uri.text).strip()
        if not uri:
            return
        if not (uri.startswith("magnet:") or uri.startswith("http") or uri.startswith("ftp")):
            if len(uri) in (32, 40) and uri.isalnum():
                uri = "magnet:?xt=urn:btih:" + uri
            else:
                self.status = "这不是磁力链接或下载地址"
                return
        if not self.engine:
            self.pending.append(uri)
            self.status = "引擎还在启动，启动后自动开始"
            return

        def job():
            try:
                self.engine.add(uri)
                self.set_status("已加入下载")
                self.clear_input()
            except Exception as e:
                self.set_status(f"添加失败：{e}")
        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def clear_input(self):
        self.ids.uri.text = ""

    def toggle(self, card):
        st = card.status

        def job():
            try:
                if st == "paused":
                    self.engine.call("aria2.unpause", card.gid)
                elif st == "error":
                    t = self.engine.call("aria2.tellStatus", card.gid, ["files", "infoHash"])
                    uri = None
                    if t.get("infoHash"):
                        uri = "magnet:?xt=urn:btih:" + t["infoHash"]
                    else:
                        us = (t.get("files") or [{}])[0].get("uris") or []
                        uri = us[0]["uri"] if us else None
                    if uri:
                        self.engine.call("aria2.removeDownloadResult", card.gid)
                        self.engine.add(uri)
                else:
                    self.engine.call("aria2.pause", card.gid)
            except Exception as e:
                self.set_status(f"操作失败：{e}")
        threading.Thread(target=job, daemon=True).start()

    def remove(self, card):
        st, gid = card.status, card.gid

        def job():
            try:
                if st in ("active", "waiting", "paused"):
                    self.engine.call("aria2.forceRemove", gid)
                    import time
                    time.sleep(0.5)
                self.engine.call("aria2.removeDownloadResult", gid)
            except Exception as e:
                self.set_status(f"操作失败：{e}")
        threading.Thread(target=job, daemon=True).start()

    # ---------- refresh ----------
    def refresh(self, dt):
        if self._busy or not self.engine:
            return
        self._busy = True

        def job():
            try:
                ts = self.engine.tasks()
                st = self.engine.stats()
                self.apply(ts, st)
            except Exception as e:
                self.set_status(f"引擎无响应：{e}")
                self._busy = False
        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def apply(self, ts, st):
        self._busy = False
        self.speed = f"↓ {aria.human(st.get('downloadSpeed'))}/s   ↑ {aria.human(st.get('uploadSpeed'))}/s"
        seen = set()
        box = self.ids.tasks
        for t in ts:
            name = aria.task_name(t)
            # 磁力元数据任务完成后由真正的下载任务接替，隐藏它
            if t.get("followedBy") and t["status"] == "complete":
                continue
            gid = t["gid"]
            seen.add(gid)
            card = self.cards.get(gid)
            if card is None:
                card = TaskCard()
                card.gid = gid
                self.cards[gid] = card
                box.add_widget(card, index=len(box.children))
            total = int(t.get("totalLength") or 0)
            done = int(t.get("completedLength") or 0)
            spd = int(t.get("downloadSpeed") or 0)
            card.title = name
            card.status = t["status"]
            card.pct = (done / total) if total else 0
            parts = [STATUS.get(t["status"], t["status"])]
            if total:
                parts.append(f"{aria.human(done)} / {aria.human(total)}  {card.pct * 100:.1f}%")
            if t["status"] == "active":
                parts.append(f"↓ {aria.human(spd)}/s")
                parts.append(f"连接 {t.get('connections', 0)}" + (f"，种子 {t['numSeeders']}" if t.get("numSeeders") else ""))
                if total:
                    parts.append("剩余 " + aria.eta(total - done, spd))
            if t["status"] == "error":
                parts.append(t.get("errorMessage") or f"错误码 {t.get('errorCode')}")
            if t["status"] == "complete":
                parts.append("已存到 " + (t.get("dir") or self.save_dir))
            card.meta = "  ·  ".join(parts)
        for gid in list(self.cards):
            if gid not in seen:
                box.remove_widget(self.cards.pop(gid))


def native_bin(name):
    if platform == "android":
        try:
            from jnius import autoclass
            PA = autoclass("org.kivy.android.PythonActivity")
            p = os.path.join(PA.mActivity.getApplicationInfo().nativeLibraryDir, name)
            return p if os.path.exists(p) else None
        except Exception:
            return None
    import shutil
    return shutil.which("aria2c")


def files_dir():
    try:
        from jnius import autoclass
        PA = autoclass("org.kivy.android.PythonActivity")
        return PA.mActivity.getFilesDir().getAbsolutePath()
    except Exception:
        return os.path.expanduser("~/.btdl")


def start_service():
    from jnius import autoclass
    PA = autoclass("org.kivy.android.PythonActivity")
    S = autoclass("org.yanjize.btdownloader.ServiceAria2")
    S.start(PA.mActivity, "", "BT 下载器", "后台下载中，点开查看进度", "")


def stop_service():
    try:
        from jnius import autoclass
        PA = autoclass("org.kivy.android.PythonActivity")
        S = autoclass("org.yanjize.btdownloader.ServiceAria2")
        S.stop(PA.mActivity)
    except Exception as e:
        print("stop service", e)


def ask_battery_whitelist():
    try:
        from jnius import autoclass
        PA = autoclass("org.kivy.android.PythonActivity")
        Ctx = autoclass("android.content.Context")
        act = PA.mActivity
        pm = act.getSystemService(Ctx.POWER_SERVICE)
        pkg = act.getPackageName()
        if not pm.isIgnoringBatteryOptimizations(pkg):
            Intent = autoclass("android.content.Intent")
            Settings = autoclass("android.provider.Settings")
            Uri = autoclass("android.net.Uri")
            it = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
            it.setData(Uri.parse("package:" + pkg))
            act.startActivity(it)
    except Exception as e:
        print("battery", e)


def default_dir(app):
    if platform == "android":
        for d in ["/storage/emulated/0/Download", "/sdcard/Download"]:
            if os.path.isdir(d):
                return os.path.join(d, "BT下载")
        return os.path.join(app.user_data_dir, "BT下载")
    return os.path.join(os.path.expanduser("~"), "downloads", "bt")


class _Guard(ExceptionHandler):
    def handle_exception(self, inst):
        msg = "".join(traceback.format_exception(type(inst), inst, inst.__traceback__))[-600:]
        print(msg)
        try:
            App.get_running_app().root.status = "出错了（已拦截）：\n" + msg
        except Exception:
            pass
        return ExceptionManager.PASS


ExceptionManager.add_handler(_Guard())


def intent_uri(intent):
    try:
        if intent is None:
            return None
        s = intent.getDataString()
        if s and s.startswith("magnet:"):
            return s
        extra = intent.getStringExtra("android.intent.extra.TEXT")
        if extra and "magnet:" in extra:
            return extra[extra.index("magnet:"):].split()[0]
    except Exception:
        pass
    return None


class BtApp(App):
    title = "BT 下载器"

    def build(self):
        self._wl = None
        Builder.load_string(KV)
        if platform == "android":
            try:
                from android.permissions import request_permissions, Permission
                perms = [Permission.WRITE_EXTERNAL_STORAGE, Permission.READ_EXTERNAL_STORAGE]
                try:
                    perms.append(Permission.POST_NOTIFICATIONS)
                except Exception:
                    pass
                request_permissions(perms)
            except Exception:
                pass
        if platform == "android":
            try:
                # 必须在主线程里加载 app 自己的 Java 类，子线程的类加载器找不到它
                from jnius import autoclass
                autoclass("org.yanjize.btdownloader.ServiceAria2")
            except Exception as e:
                print("preload service class", e)
        r = Root(self)
        if platform == "android":
            try:
                from jnius import autoclass
                from android import activity
                PA = autoclass("org.kivy.android.PythonActivity")
                u = intent_uri(PA.mActivity.getIntent())
                if u:
                    r.add(u)
                activity.bind(on_new_intent=self.on_new_intent)
            except Exception as e:
                print("intent", e)
            Clock.schedule_once(lambda dt: ask_battery_whitelist(), 3)
        return r

    @mainthread
    def on_new_intent(self, intent):
        u = intent_uri(intent)
        if u:
            self.root.add(u)

    def wakelock(self, on):
        try:
            from jnius import autoclass
            if on and self._wl is None:
                PA = autoclass("org.kivy.android.PythonActivity")
                Ctx = autoclass("android.content.Context")
                PM = autoclass("android.os.PowerManager")
                pm = PA.mActivity.getSystemService(Ctx.POWER_SERVICE)
                self._wl = pm.newWakeLock(PM.PARTIAL_WAKE_LOCK, "bt:dl")
                self._wl.acquire()
            elif not on and self._wl is not None:
                self._wl.release()
                self._wl = None
        except Exception as e:
            print("wakelock", e)

    def on_pause(self):
        return True

    def on_stop(self):
        if platform != "android" and self.root and self.root.engine:
            self.root.engine.stop()


if __name__ == "__main__":
    BtApp().run()
