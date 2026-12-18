# -*- coding: utf-8 -*-
"""磁力搜索 APP（Kivy）"""
import os, threading

from kivy.app import App
from kivy.clock import mainthread
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, StringProperty, ListProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.utils import platform

import sources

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

SORTS = ["做种最多", "体积最大", "最新"]
PAGE = 40

KV = r'''
#:set ACCENT (0.2, 0.62, 1, 1)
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
    font_size: sp(15)
    padding: [dp(12), dp(13)]
    background_normal: ""
    background_active: ""
    background_color: FIELD
    foreground_color: 1, 1, 1, 1
    hint_text_color: 0.5, 0.52, 0.6, 1
    cursor_color: ACCENT

<Pill@ToggleButton>:
    size_hint_y: None
    height: dp(36)
    font_size: sp(12)
    background_normal: ""
    background_down: ""
    background_color: (0, 0, 0, 0)
    color: (1, 1, 1, 1) if self.state == "down" else MUTED
    canvas.before:
        Color:
            rgba: ACCENT if self.state == "down" else FIELD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(18)]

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

<ResultCard@Card>:
    name: ""
    meta: ""
    magnet: ""
    Label:
        text: root.name
        size_hint_y: None
        text_size: self.width, None
        height: self.texture_size[1]
        font_size: sp(14)
        color: 1, 1, 1, 1
        halign: "left"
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
        height: dp(38)
        spacing: dp(8)
        Flat:
            height: dp(38)
            font_size: sp(13)
            text: "复制磁力"
            bg: ACCENT
            on_release: app.root.copy(root.magnet)
        Flat:
            height: dp(38)
            font_size: sp(13)
            text: "用下载器打开"
            bg: 0.2, 0.7, 0.45, 1
            on_release: app.root.open_magnet(root.magnet)

<Root>:
    orientation: "vertical"
    ScrollView:
        id: sv
        do_scroll_x: False
        BoxLayout:
            orientation: "vertical"
            size_hint_y: None
            height: self.minimum_height
            padding: dp(12), dp(16), dp(12), dp(14)
            spacing: dp(10)

            Label:
                text: "磁力搜索"
                size_hint_y: None
                height: dp(34)
                font_size: sp(22)
                bold: True
                color: 1, 1, 1, 1
                text_size: self.size
                halign: "left"

            Card:
                BoxLayout:
                    size_hint_y: None
                    height: dp(46)
                    spacing: dp(8)
                    Field:
                        id: q
                        hint_text: "输入关键词，如 ubuntu、电影英文名"
                        on_text_validate: root.do_search()
                    Flat:
                        size_hint_x: None
                        width: dp(80)
                        text: "搜索中" if root.busy else "搜索"
                        disabled: root.busy
                        bg: ACCENT
                        on_release: root.do_search()
                GridLayout:
                    id: srcs
                    cols: 2
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: dp(6)
                GridLayout:
                    id: sorts
                    cols: 4
                    size_hint_y: None
                    height: self.minimum_height
                    spacing: dp(6)
                BoxLayout:
                    size_hint_y: None
                    height: dp(46)
                    spacing: dp(8)
                    Field:
                        id: proxy
                        hint_text: "代理，如 7890 或 http://127.0.0.1:7890；留空直连"
                        font_size: sp(13)
                    Flat:
                        size_hint_x: None
                        width: dp(70)
                        text: "扫描"
                        on_release: root.scan_proxy()
                Label:
                    text: root.status
                    size_hint_y: None
                    text_size: self.width, None
                    height: self.texture_size[1]
                    font_size: sp(12)
                    color: MUTED
                    halign: "left"

            BoxLayout:
                id: results
                orientation: "vertical"
                size_hint_y: None
                height: self.minimum_height
                spacing: dp(8)

            Flat:
                id: more
                text: "加载更多"
                opacity: 1 if root.has_more else 0
                disabled: not root.has_more
                on_release: root.show_more()

            Label:
                text: "国内多数源要开代理。BTDigg 提示验证就换个节点。"
                size_hint_y: None
                height: dp(30)
                font_size: sp(11)
                color: MUTED
'''


class Flat(Button):
    bg = ListProperty([0.17, 0.18, 0.24, 1])


class Root(BoxLayout):
    busy = BooleanProperty(False)
    has_more = BooleanProperty(False)
    status = StringProperty("选好搜索源，输入关键词")

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.items, self.shown, self.logs = [], 0, []
        self.src_btns = []
        for name, _ in sources.SOURCES:
            b = Factory.Pill(text=name)
            b.state = "down"
            self.src_btns.append(b)
            self.ids.srcs.add_widget(b)
        self.sort_btns = []
        for i, s in enumerate(SORTS):
            b = Factory.Pill(text=s, group="sort", allow_no_selection=False)
            b.state = "down" if i == 0 else "normal"
            b.bind(on_release=lambda w: self.resort())
            self.sort_btns.append(b)
            self.ids.sorts.add_widget(b)
        self.alive_btn = Factory.Pill(text="隐藏死种")
        self.alive_btn.state = "down"
        self.alive_btn.bind(on_release=lambda w: self.resort())
        self.ids.sorts.add_widget(self.alive_btn)
        self.ids.proxy.text = self.load_cfg()

    # ---------- config ----------
    def cfg_path(self):
        return os.path.join(self.app.user_data_dir, "proxy.txt")

    def load_cfg(self):
        try:
            with open(self.cfg_path(), encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return ""

    def save_cfg(self, px):
        try:
            with open(self.cfg_path(), "w", encoding="utf-8") as f:
                f.write(px)
        except Exception:
            pass

    def proxy(self):
        px = self.ids.proxy.text.strip()
        self.save_cfg(px)
        if px.isdigit():
            px = f"http://127.0.0.1:{px}"
        return px or None

    # ---------- actions ----------
    def scan_proxy(self):
        def job():
            found = [(p, pr, d) for p, pr, d in sources.COMMON_PROXIES if sources.is_port_open(p)]
            if found:
                p, pr, d = found[0]
                self.set_proxy(f"{pr}://127.0.0.1:{p}", f"检测到 {d}，已填入")
            else:
                self.set_status("没扫到常见代理端口，请手动填写或留空直连")
        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def set_proxy(self, url, msg):
        self.ids.proxy.text = url
        self.status = msg

    @mainthread
    def set_status(self, s):
        self.status = s

    def do_search(self):
        q = self.ids.q.text.strip()
        if not q or self.busy:
            return
        enabled = [b.text for b in self.src_btns if b.state == "down"]
        if not enabled:
            self.status = "至少选一个搜索源"
            return
        px = self.proxy()
        self.busy = True
        self.status = f"正在搜索「{q}」…（{'代理 ' + px if px else '直连'}）"
        self.ids.results.clear_widgets()
        self.has_more = False
        self.logs = []

        def log(m):
            self.logs.append(m)

        def job():
            try:
                res = sources.search(q, enabled, proxy=px, log=log)
            except Exception as e:
                res = []
                self.logs.append(f"[!] {e}")
            self.done(q, res)
        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def done(self, q, res):
        self.busy = False
        self.items = res
        detail = "；".join(x.lstrip("[+!] ") for x in self.logs)
        if res:
            alive = sum(1 for x in res if x["seeders"] > 0)
            self.status = f"「{q}」共 {len(res)} 条，有人做种的 {alive} 条。{detail}"
        else:
            hint = "，多半是没开代理" if all("失败" in x for x in self.logs) else "，这些源里没有，试试英文片名或换个关键词"
            self.status = f"没搜到结果{hint}。{detail}"
        self.resort()

    def resort(self):
        idx = next((i for i, b in enumerate(self.sort_btns) if b.state == "down"), 0)
        key = [lambda x: (x["seeders"], x["size"]), lambda x: x["size"], lambda x: x["date"]][idx]
        self.items.sort(key=key, reverse=True)
        self.ids.results.clear_widgets()
        self.shown = 0
        self.show_more()

    def show_more(self):
        view = self.view()
        for x in view[self.shown:self.shown + PAGE]:
            meta = (f"{sources.human_size(x['size'])}  ·  做种 {x['seeders']}{'（实时）' if x.get('live') else ''}  ·  下载 {x['leechers']}"
                    f"  ·  {x['date'] or '日期未知'}  ·  {x['source']}")
            c = Factory.ResultCard()
            c.name, c.meta, c.magnet = x["name"], meta, x["magnet"]
            self.ids.results.add_widget(c)
        self.shown += PAGE
        self.has_more = self.shown < len(view)

    def view(self):
        if self.alive_btn.state == "down":
            return [x for x in self.items if x["seeders"] > 0]
        return self.items

    def copy(self, magnet):
        from kivy.core.clipboard import Clipboard
        Clipboard.copy(magnet)
        toast("磁力链接已复制")

    def open_magnet(self, magnet):
        if platform != "android":
            self.copy(magnet)
            return
        try:
            from jnius import autoclass, cast
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            String = autoclass("java.lang.String")
            PA = autoclass("org.kivy.android.PythonActivity")
            it = Intent(Intent.ACTION_VIEW, Uri.parse(magnet))
            ch = Intent.createChooser(it, cast("java.lang.CharSequence", String("用哪个下载器打开")))
            PA.mActivity.startActivity(ch)
        except Exception:
            self.copy(magnet)
            self.status = "没找到能打开磁力的下载器（如迅雷、LibreTorrent、BiglyBT），已复制链接"


def toast(msg):
    if platform == "android":
        try:
            from jnius import autoclass, cast
            from android.runnable import run_on_ui_thread

            @run_on_ui_thread
            def show():
                T = autoclass("android.widget.Toast")
                S = autoclass("java.lang.String")
                PA = autoclass("org.kivy.android.PythonActivity")
                T.makeText(PA.mActivity, cast("java.lang.CharSequence", S(msg)), T.LENGTH_SHORT).show()
            show()
            return
        except Exception:
            pass
    print(msg)


from kivy.base import ExceptionHandler, ExceptionManager


class _Guard(ExceptionHandler):
    def handle_exception(self, inst):
        import traceback
        msg = "".join(traceback.format_exception(type(inst), inst, inst.__traceback__))[-600:]
        print(msg)
        try:
            app = App.get_running_app()
            app.root.busy = False
            app.root.status = "出错了（已拦截，没闪退）：\n" + msg
        except Exception:
            pass
        return ExceptionManager.PASS


ExceptionManager.add_handler(_Guard())


class MagnetApp(App):
    title = "磁力搜索"

    def build(self):
        Builder.load_string(KV)
        return Root(self)


if __name__ == "__main__":
    MagnetApp().run()
