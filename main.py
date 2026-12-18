# Reconstructed from Python 3.11 bytecode disassembly (main.dis.txt).
import json, os, threading, time, traceback

from kivy.app import App
from kivy.base import ExceptionHandler, ExceptionManager
from kivy.clock import Clock, mainthread
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.properties import BooleanProperty, ListProperty, ObjectProperty, StringProperty
from kivy.metrics import dp, sp
from kivy.uix.recycleview.views import RecycleDataViewBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.utils import platform

import radio
import local_stations

for f in ('/system/fonts/NotoSansCJK-Regular.ttc', '/system/fonts/NotoSansSC-Regular.otf',
          '/system/fonts/NotoSansHans-Regular.otf', '/system/fonts/DroidSansFallback.ttf',
          '/system/fonts/DroidSansFallbackFull.ttf', '/system/fonts/MiSansVF.ttf',
          '/system/fonts/HarmonyOS_Sans_SC.ttf', '/system/fonts/SysSans-Hans-Regular.ttf'):
    if os.path.exists(f):
        try:
            LabelBase.register('Roboto', f, f, f, f)
            break
        except Exception:
            continue


def system_dark():
    if platform != 'android':
        return True
    try:
        from jnius import autoclass
        PA = autoclass('org.kivy.android.PythonActivity')
        Cfg = autoclass('android.content.res.Configuration')
        mode = PA.mActivity.getResources().getConfiguration().uiMode & Cfg.UI_MODE_NIGHT_MASK
        return mode == Cfg.UI_MODE_NIGHT_YES
    except Exception:
        return False


DARK = system_dark()
if DARK:
    P = dict(BG=(0.07, 0.08, 0.11, 1), CARD=(0.12, 0.13, 0.18, 1),
             FIELD=(0.17, 0.18, 0.24, 1), TEXT=(1, 1, 1, 1),
             MUTED=(0.62, 0.65, 0.74, 1), BTN_TEXT=(1, 1, 1, 1))
else:
    P = dict(BG=(0.95, 0.96, 0.98, 1), CARD=(1, 1, 1, 1),
             FIELD=(0.91, 0.92, 0.95, 1), TEXT=(0.1, 0.11, 0.14, 1),
             MUTED=(0.42, 0.45, 0.52, 1), BTN_TEXT=(0.15, 0.16, 0.2, 1))
P['ACCENT'] = (0.98, 0.45, 0.2, 1)

Window.clearcolor = P['BG']
Window.softinput_mode = 'below_target'

P['DIV'] = tuple(list(P['MUTED'][:3]) + [0.18])
P['OPT'] = P['CARD']

TABS = [('热门', {}), ('收藏', None), ('地方台', 'local'),
        ('新闻', {'tag': 'news'}),
        ('音乐', {'tag': 'music'}), ('短波', {'tag': 'shortwave'}),
        ('中国', {'countrycode': 'CN'})]

KV = """
#:import Window kivy.core.window.Window
#:set ACCENT {ACCENT}
#:set CARD {CARD}
#:set FIELD {FIELD}
#:set TEXT {TEXT}
#:set MUTED {MUTED}
#:set BTN_TEXT {BTN_TEXT}
#:set DIV {DIV}
#:set BG {BG}

<Field@TextInput>:
    size_hint_y: None
    height: dp(44)
    multiline: False
    font_size: sp(14)
    padding: [dp(14), dp(12)]
    background_normal: ""
    background_active: ""
    background_color: FIELD
    foreground_color: TEXT
    hint_text_color: MUTED
    cursor_color: ACCENT

<Tab@ToggleButton>:
    size_hint: None, None
    width: max(dp(60), self.texture_size[0] + dp(28))
    height: dp(34)
    font_size: sp(13)
    background_normal: ""
    background_down: ""
    background_color: (0, 0, 0, 0)
    color: (1, 1, 1, 1) if self.state == "down" else TEXT
    canvas.before:
        Color:
            rgba: ACCENT if self.state == "down" else FIELD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(17)]

<Pill@ToggleButton>:
    size_hint_y: None
    height: dp(36)
    font_size: sp(13)
    background_normal: ""
    background_down: ""
    background_color: (0, 0, 0, 0)
    color: (1, 1, 1, 1) if self.state == "down" else TEXT
    canvas.before:
        Color:
            rgba: ACCENT if self.state == "down" else FIELD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(18)]

<Flat>:
    size_hint_y: None
    height: dp(42)
    font_size: sp(14)
    bold: True
    background_normal: ""
    background_down: ""
    background_color: (0, 0, 0, 0)
    color: (1, 1, 1, 1) if self.primary else TEXT
    canvas.before:
        Color:
            rgba: (ACCENT if self.primary else FIELD) if self.state == "normal" else DIV
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<WideDrop@DropDown>:
    auto_width: False
    width: dp(230)
    max_height: Window.height * 0.6 if Window else dp(400)

<ThemedOption@SpinnerOption>:
    text_size: self.width - dp(24), None
    halign: "left"
    shorten: True
    background_normal: ""
    background_color: CARD
    color: TEXT
    font_size: sp(14)
    height: dp(42)

<Logo>:
    size_hint: None, None
    size: dp(42), dp(42)
    canvas.before:
        Color:
            rgba: FIELD
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]
    Label:
        pos: root.pos
        size: root.size
        text: root.letter
        font_size: sp(18)
        bold: True
        color: ACCENT
        opacity: 0 if root.loaded else 1
    Image:
        id: img
        pos: root.pos
        size: root.size
        fit_mode: "contain"
        opacity: 1 if root.loaded else 0

<StationRow>:
    size_hint_y: None
    height: dp(64) + (dp(46) if root.failed else 0)
    orientation: "vertical"
    canvas.before:
        Color:
            rgba: (ACCENT[0], ACCENT[1], ACCENT[2], 0.14) if root.active else (0, 0, 0, 0)
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: DIV
        Rectangle:
            pos: self.x + dp(66), self.y
            size: self.width - dp(66), dp(1)
    BoxLayout:
        size_hint_y: None
        height: dp(64)
        padding: dp(12), dp(11)
        spacing: dp(12)
        Logo:
            src: root.favicon
            letter: root.title[:1].upper()
        BoxLayout:
            orientation: "vertical"
            Label:
                text: root.title
                font_size: sp(15)
                color: ACCENT if root.active else TEXT
                text_size: self.size
                halign: "left"
                valign: "middle"
                shorten: True
                shorten_from: "right"
            Label:
                text: root.sub
                font_size: sp(12)
                color: (0.9, 0.3, 0.3, 1) if root.failed else MUTED
                text_size: self.size
                halign: "left"
                valign: "middle"
                shorten: True
        Button:
            size_hint: None, None
            size: dp(40), dp(40)
            pos_hint: {"center_y": .5}
            text: "★" if root.fav else "☆"
            font_size: sp(22)
            background_normal: ""
            background_color: (0, 0, 0, 0)
            color: ACCENT if root.fav else MUTED
            on_release: app.root.toggle_fav(root.data)
    BoxLayout:
        size_hint_y: None
        height: dp(46) if root.failed else 0
        opacity: 1 if root.failed else 0
        disabled: not root.failed
        padding: dp(66), 0, dp(12), dp(8)
        spacing: dp(8)
        Flat:
            height: dp(36)
            font_size: sp(13)
            text: "重试"
            primary: True
            on_release: app.root.retry()
        Flat:
            height: dp(36)
            font_size: sp(13)
            text: "换一台"
            on_release: app.root.next_station()

<Root>:
    orientation: "vertical"
    canvas.before:
        Color:
            rgba: BG
        Rectangle:
            pos: self.pos
            size: self.size

    BoxLayout:
        orientation: "vertical"
        size_hint_y: None
        height: self.minimum_height
        padding: dp(12), dp(10), dp(12), dp(6)
        spacing: dp(8)
        canvas.before:
            Color:
                rgba: BG
            Rectangle:
                pos: self.pos
                size: self.size
        BoxLayout:
            size_hint_y: None
            height: dp(44)
            spacing: dp(8)
            Field:
                id: q
                hint_text: "搜索 6 万个电台：BBC、中国之声、Jazz…"
                on_text_validate: root.do_search()
            Flat:
                size_hint_x: None
                width: dp(64)
                height: dp(44)
                text: "搜索"
                primary: True
                on_release: root.do_search()
        ScrollView:
            size_hint_y: None
            height: dp(36)
            do_scroll_y: False
            bar_width: 0
            BoxLayout:
                id: tabs
                size_hint_x: None
                width: self.minimum_width
                spacing: dp(6)
        Label:
            text: root.status
            size_hint_y: None
            height: dp(18)
            font_size: sp(12)
            color: MUTED
            text_size: self.size
            halign: "left"
            valign: "middle"
            shorten: True

    RecycleView:
        id: rv
        viewclass: "StationRow"
        do_scroll_x: False
        RecycleBoxLayout:
            default_size: None, None
            default_size_hint: 1, None
            size_hint_y: None
            height: self.minimum_height
            orientation: "vertical"

    BoxLayout:
        size_hint_y: None
        height: dp(72)
        padding: dp(12), dp(10), dp(10), dp(10)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: CARD
            Rectangle:
                pos: self.pos
                size: self.size
            Color:
                rgba: DIV
            Rectangle:
                pos: self.x, self.top - dp(1)
                size: self.width, dp(1)
        Logo:
            pos_hint: {"center_y": .5}
            src: root.now_icon
            letter: (root.now_name or "电")[:1].upper()
        Button:
            background_normal: ""
            background_color: (0, 0, 0, 0)
            on_release: root.open_detail()
            BoxLayout:
                orientation: "vertical"
                pos: self.parent.pos
                size: self.parent.size
                Label:
                    text: root.now_name or "未在播放"
                    font_size: sp(15)
                    bold: True
                    color: TEXT
                    text_size: self.size
                    halign: "left"
                    valign: "middle"
                    shorten: True
                Label:
                    text: root.now_state
                    font_size: sp(12)
                    color: (0.9, 0.3, 0.3, 1) if root.failed else MUTED
                    text_size: self.size
                    halign: "left"
                    valign: "middle"
                    shorten: True
        Button:
            size_hint_x: None
            width: dp(42)
            text: "★" if root.now_fav else "☆"
            font_size: sp(24)
            background_normal: ""
            background_color: (0, 0, 0, 0)
            color: ACCENT if root.now_fav else MUTED
            on_release: root.toggle_fav(root.last_data)
        Flat:
            size_hint: None, None
            size: dp(52), dp(52)
            pos_hint: {"center_y": .5}
            primary: True
            font_size: sp(20)
            text: "■" if root.playing else "▶"
            on_release: root.toggle_play()

<Detail@ModalView>:
    size_hint: .92, None
    height: box.minimum_height
    background: ""
    background_color: (0, 0, 0, 0)
    overlay_color: (0, 0, 0, .5)
    BoxLayout:
        id: box
        orientation: "vertical"
        size_hint_y: None
        height: self.minimum_height
        padding: dp(16)
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: CARD
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(18)]
        Label:
            text: app.root.now_name or "未在播放"
            font_size: sp(18)
            bold: True
            color: TEXT
            size_hint_y: None
            text_size: self.width, None
            height: self.texture_size[1]
            halign: "left"
        Label:
            text: app.root.now_meta
            font_size: sp(12)
            color: MUTED
            size_hint_y: None
            text_size: self.width, None
            height: self.texture_size[1]
            halign: "left"
        Label:
            text: app.root.now_state
            font_size: sp(13)
            color: (0.9, 0.3, 0.3, 1) if app.root.failed else TEXT
            size_hint_y: None
            text_size: self.width, None
            height: self.texture_size[1]
            halign: "left"
        BoxLayout:
            size_hint_y: None
            height: dp(42)
            spacing: dp(8)
            Flat:
                text: "重试"
                on_release: app.root.retry()
            Flat:
                text: "换一台"
                on_release: app.root.next_station()
            Flat:
                text: "停止" if app.root.playing else "播放"
                primary: True
                on_release: app.root.toggle_play()
        Flat:
            text: "播放诊断（不响时点这个，截图发我）"
            on_release: app.root.run_diag()
        Label:
            text: app.root.diag_text
            font_size: sp(12)
            color: TEXT
            size_hint_y: None
            text_size: self.width, None
            height: self.texture_size[1] if self.text else 0
            halign: "left"
        Label:
            text: "睡眠定时  " + app.root.sleep_text
            font_size: sp(13)
            color: TEXT
            size_hint_y: None
            height: dp(22)
            text_size: self.size
            halign: "left"
        GridLayout:
            cols: 5
            size_hint_y: None
            height: dp(36)
            spacing: dp(6)
            Pill:
                text: "关"
                group: "sleep"
                on_release: app.root.set_sleep(0)
            Pill:
                text: "15分"
                group: "sleep"
                on_release: app.root.set_sleep(15)
            Pill:
                text: "30分"
                group: "sleep"
                on_release: app.root.set_sleep(30)
            Pill:
                text: "60分"
                group: "sleep"
                on_release: app.root.set_sleep(60)
            Pill:
                text: "90分"
                group: "sleep"
                on_release: app.root.set_sleep(90)
        Label:
            text: "代理（电台库或海外台连不上时填，如 7890；留空直连）"
            font_size: sp(12)
            color: MUTED
            size_hint_y: None
            height: dp(20)
            text_size: self.size
            halign: "left"
        Field:
            text: app.root.proxy_text
            hint_text: "http://127.0.0.1:7890"
            font_size: sp(13)
            on_text: app.root.proxy_text = self.text
"""


class Flat(Button):
    primary = BooleanProperty(False)


_icon_sem = threading.BoundedSemaphore(4)
_icon_bad = set()


def icon_cache(url):
    import hashlib
    d = os.path.join(App.get_running_app().user_data_dir, 'icons')
    os.makedirs(d, exist_ok=True)
    base = os.path.join(d, hashlib.md5(url.encode()).hexdigest())
    for ext in ('.png', '.jpg', '.gif', '.webp'):
        if os.path.exists(base + ext):
            return base + ext
    return base


class Logo(BoxLayout):
    src = StringProperty('')
    letter = StringProperty('')
    loaded = BooleanProperty(False)

    def on_src(self, *a):
        self.loaded = False
        try:
            self.ids.img.source = ''
        except Exception:
            pass
        url = self.src
        if not url or url in _icon_bad or not url.startswith('http'):
            return
        path = icon_cache(url)
        if os.path.splitext(path)[1]:
            self.show(url, path)
            return
        threading.Thread(target=self.fetch, args=(url, path), daemon=True).start()

    def fetch(self, url, path):
        with _icon_sem:
            try:
                import requests
                r = requests.get(url, timeout=6, headers=radio.UA, stream=True)
                data = r.raw.read(300000, decode_content=True)
                ok = (r.status_code == 200 and
                      (data[:4] == b'\x89PNG' or data[:3] == b'\xff\xd8\xff' or
                       data[:4] == b'GIF8' or data[8:12] == b'WEBP'))
                if not ok:
                    _icon_bad.add(url)
                    return
                ext = ('.png' if data[:4] == b'\x89PNG' else
                       '.jpg' if data[:3] == b'\xff\xd8\xff' else
                       '.gif' if data[:4] == b'GIF8' else '.webp')
                with open(path + '.tmp', 'wb') as f:
                    f.write(data)
                path = path + ext
                os.replace(path[:-len(ext)] + '.tmp', path)
            except Exception:
                _icon_bad.add(url)
                return
        self.show(url, path)

    @mainthread
    def show(self, url, path):
        if url != self.src:
            return
        try:
            img = self.ids.img
            img.source = path
            if img.texture is not None:
                self.loaded = True
                return
            _icon_bad.add(url)
        except Exception:
            _icon_bad.add(url)


class StationRow(RecycleDataViewBehavior, BoxLayout):
    title = StringProperty('')
    sub = StringProperty('')
    favicon = StringProperty('')
    active = BooleanProperty(False)
    fav = BooleanProperty(False)
    failed = BooleanProperty(False)
    data = ObjectProperty(None, allownone=True)

    def refresh_view_attrs(self, rv, index, d):
        self.index = index
        return super().refresh_view_attrs(rv, index, d)

    def on_touch_up(self, touch):
        if (self.collide_point(*touch.pos) and not touch.is_mouse_scrolling
                and abs(touch.oy - touch.y) < dp(10)
                and touch.x < self.right - dp(52)
                and touch.y > self.top - dp(64)
                and touch.grab_current is None):
            App.get_running_app().root.play(self.data)
            return True
        return super().on_touch_up(touch)


def sub_line(s):
    parts = [s.get('country') or '', (s.get('lang') or '').capitalize()]
    q = s.get('codec') or ''
    if s.get('bitrate'):
        q += f" {s['bitrate']}k"
    parts.append(q.strip())
    return '  ·  '.join(p for p in parts if p)


class Root(BoxLayout):
    status = StringProperty('正在加载…')
    now_name = StringProperty('')
    now_icon = StringProperty('')
    now_meta = StringProperty('')
    now_state = StringProperty('点任意电台开始收听')
    now_fav = BooleanProperty(False)
    playing = BooleanProperty(False)
    failed = BooleanProperty(False)
    sleep_text = StringProperty('')
    diag_text = StringProperty('')
    proxy_text = StringProperty('')
    last_data = ObjectProperty(None, allownone=True)

    def __init__(self, app, **kw):
        super().__init__(**kw)
        self.app = app
        self.stations = []
        self.countries = {}
        self.filter = {}
        self.seq = int(time.time())
        self.favs = self.load_json('favs.json', [])
        self.last = self.load_json('last.json', None)
        self.proxy_text = self.load_json('proxy.json', '')
        self.detail = None
        self.tab_btns = []
        for i, (name, flt) in enumerate(TABS):
            b = Factory.Tab(text=name, group='tab', allow_no_selection=False)
            b.state = 'down' if i == 0 else 'normal'
            b.bind(on_release=lambda w, flt=flt: self.on_tab(flt))
            self.tab_btns.append(b)
            self.ids.tabs.add_widget(b)
        self.country_sp = Factory.Spinner(
            text='国家', values=[], size_hint=(None, None),
            height=dp(34), width=dp(120), font_size=sp(13),
            dropdown_cls=Factory.WideDrop, shorten=True,
            background_normal='', background_color=P['FIELD'],
            color=P['TEXT'], option_cls=Factory.ThemedOption)
        self.country_sp.bind(text=lambda w, t: self.on_country(t))
        self.ids.tabs.add_widget(self.country_sp)
        self.local_mode = False
        self.province = None
        self.province_sp = Factory.Spinner(
            text='省份', values=['全部地方台'] + [c for c, _ in local_stations.PROVINCES],
            size_hint=(None, None), height=dp(34), width=dp(110),
            font_size=sp(13), dropdown_cls=Factory.WideDrop, shorten=True,
            background_normal='', background_color=P['FIELD'],
            color=P['TEXT'], option_cls=Factory.ThemedOption)
        self.province_sp.bind(text=lambda w, t: self.on_province(t))
        self.ids.tabs.add_widget(self.province_sp)
        # 全球国家/地区浏览（地方台）：默认中国，列表由电台库全量国家填充
        self.local_country = 'CN'
        self.local_country_sp = Factory.Spinner(
            text='中国', values=[c for c, _ in local_stations.COUNTRIES],
            size_hint=(None, None), height=dp(34), width=dp(110),
            font_size=sp(13), dropdown_cls=Factory.WideDrop, shorten=True,
            background_normal='', background_color=P['FIELD'],
            color=P['TEXT'], option_cls=Factory.ThemedOption)
        self.local_country_sp.bind(text=lambda w, t: self.on_local_country(t))
        self.ids.tabs.add_widget(self.local_country_sp)
        if self.last:
            self.set_now(self.last)
        threading.Thread(target=self.load_countries, daemon=True).start()
        self.run_query({})
        Clock.schedule_interval(self.poll, 0.5)

    def path(self, n):
        return os.path.join(self.app.user_data_dir, n)

    def load_json(self, n, default):
        try:
            with open(self.path(n), encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return default

    def save_json(self, n, v):
        try:
            with open(self.path(n), 'w', encoding='utf-8') as f:
                json.dump(v, f, ensure_ascii=False)
        except Exception:
            pass

    def api(self):
        px = self.proxy_text.strip()
        self.save_json('proxy.json', px)
        if px.isdigit():
            px = f'http://127.0.0.1:{px}'
        return radio.Api(px or None)

    def load_countries(self):
        try:
            self.set_countries(self.api().countries())
        except Exception:
            pass

    @mainthread
    def set_countries(self, cs):
        self.countries = {f'{n}（{c}）': code for code, n, c in cs}
        self.country_sp.values = list(self.countries)
        # 地方台的全球国家列表同步为全量国家（中国置顶）
        names = [f'{n}（{c}）' for code, n, c in cs]
        names.sort(key=lambda x: 0 if x.startswith('中国') else 1)
        self.local_country_sp.values = names

    def on_country(self, text):
        code = self.countries.get(text, '')
        if not code:
            return
        self.local_mode = False
        self.filter = {'countrycode': code}
        for b in self.tab_btns:
            b.state = 'normal'
        self.country_sp.text = '国家：' + text.split('（')[0]
        self.run_query(dict(self.filter))

    def on_tab(self, flt):
        self.country_sp.text = '国家'
        self.filter = {}
        if flt is None:
            self.local_mode = False
            return self.show(self.favs, f'收藏 {len(self.favs)} 个')
        if flt == 'local':
            self.local_mode = True
            return self.run_local()
        self.local_mode = False
        self.run_query(dict(flt))

    def on_province(self, text):
        self.local_country = 'CN'
        self.province = None if text in ('省份', '全部地方台') else text
        self.province_sp.text = '省份：' + text if self.province else '省份'
        if not self.local_mode:
            # 直接选省份也进入地方台模式
            self.local_mode = True
            for b in self.tab_btns:
                b.state = 'down' if b.text == '地方台' else 'normal'
        self.run_local()

    def on_local_country(self, text):
        code = (self.countries.get(text)
                or local_stations.CN_TO_CODE.get(text.split('（')[0]))
        if not code:
            return
        self.local_country = code
        self.local_mode = True
        for b in self.tab_btns:
            b.state = 'down' if b.text == '地方台' else 'normal'
        self.run_local()

    def run_local(self):
        self.status = '加载地方台…'
        api = self.api()
        province = self.province
        code = getattr(self, 'local_country', 'CN')

        def job():
            try:
                if code == 'CN':
                    res = local_stations.fetch(api, province)
                    where = province or '全国'
                else:
                    res = local_stations.fetch_country(api, code)
                    where = local_stations.COUNTRY_CN.get(code, code)
                self.show(res, f'{where}地方台 {len(res)} 个，点一下就播放')
            except Exception:
                res = local_stations.fetch(api, province)
                self.show(res, f'地方台 {len(res)} 个（内置列表），点一下就播放')

        threading.Thread(target=job, daemon=True).start()

    def do_search(self):
        name = self.ids.q.text.strip()
        if self.local_mode and name:
            # 地方台模式下在已加载列表里按名称过滤，无结果再全网搜中国台
            hit = [s for s in self.stations
                   if name.lower() in s['name'].lower()]
            if hit:
                return self.show(hit, f'地方台中找到 {len(hit)} 个')
            # 本地列表没有就全球按电台名搜索
            return self.run_query({'name': name})
        q = {'name': name} if name else {}
        if self.filter.get('countrycode'):
            q['countrycode'] = self.filter['countrycode']
        self.run_query(q)

    def run_query(self, q):
        self.status = '加载中…'
        api = self.api()

        def job():
            try:
                res = api.search(**q)
                self.show(res, f'{len(res)} 个电台，点一下就播放')
            except Exception as e:
                import requests
                if isinstance(e, (requests.exceptions.ConnectionError,
                                  requests.exceptions.Timeout)):
                    msg = '网络连接超时：电台库在国内可能直连不通，点底部播放条在里面填代理'
                elif isinstance(e, requests.exceptions.HTTPError):
                    msg = '电台库服务器出错，稍后再试'
                else:
                    msg = f'加载失败：{type(e).__name__}'
                self.show([], msg)

        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def show(self, stations, msg):
        self.status = msg
        self.stations = list(stations)
        self.refresh_rows()

    def refresh_rows(self):
        fav_ids = {s['uuid'] for s in self.favs}
        cur = self.last.get('uuid') if self.last else None
        rows = []
        for s in self.stations[:200]:
            act = s['uuid'] == cur and (self.playing or self.failed)
            rows.append(dict(
                title=s['name'],
                favicon=s.get('favicon') or '',
                data=s,
                fav=s['uuid'] in fav_ids,
                active=act,
                failed=bool(act and self.failed),
                sub=self.now_state if act else sub_line(s),
                height=dp(110) if act and self.failed else dp(64)))
        self.ids.rv.data = rows
        self.now_fav = bool(self.last and self.last.get('uuid') in fav_ids)

    def toggle_fav(self, s):
        if not s:
            return
        if any(x['uuid'] == s['uuid'] for x in self.favs):
            self.favs = [x for x in self.favs if x['uuid'] != s['uuid']]
        else:
            self.favs.insert(0, s)
        self.save_json('favs.json', self.favs)
        self.refresh_rows()

    def send(self, action, **kw):
        self.seq += 1
        kw.update(action=action, seq=self.seq, t=time.time())
        self._sent_at = time.time()
        if platform == 'android':
            tmp = os.path.join(files_dir(), 'radio_cmd.json.tmp')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(kw, f, ensure_ascii=False)
            os.replace(tmp, os.path.join(files_dir(), 'radio_cmd.json'))
            if action != 'quit':
                start_service()
        else:
            print('CMD', kw)

    def set_now(self, s):
        self.last = s
        self.last_data = s
        self.now_name = s['name']
        self.now_icon = s.get('favicon') or ''
        self.now_meta = sub_line(s) + (f"  ·  {s['tags']}" if s.get('tags') else '')

    def play(self, s):
        if not s or not s.get('url'):
            return
        self.local_stop()
        self.set_now(s)
        self.save_json('last.json', s)
        self.failed = False
        self.playing = True
        self.now_state = '连接中…（网络电台通常要等 5–10 秒）'
        px = self.proxy_text.strip()
        if px.isdigit():
            px = f'http://127.0.0.1:{px}'
        self._play_token = getattr(self, '_play_token', 0) + 1
        token = self._play_token

        def job():
            # 播放前检测流地址，失效自动换备用地址；全失效仍交播放器重连
            url = local_stations.pick_working_url(s) if not px else s['url']
            if token != self._play_token:
                return
            self.send('play', name=s['name'], url=url, proxy=px)

        threading.Thread(target=job, daemon=True).start()
        threading.Thread(target=lambda: self.api().click(s['uuid']),
                         daemon=True).start()
        self.refresh_rows()

    def retry(self):
        if self.last:
            self.play(self.last)

    def next_station(self):
        if not self.stations:
            return
        ids = [x['uuid'] for x in self.stations]
        i = ids.index(self.last['uuid']) if self.last and self.last['uuid'] in ids else -1
        self.play(self.stations[(i + 1) % len(self.stations)])

    def toggle_play(self):
        if self.playing:
            self.local_stop()
            self.send('stop')
            self.playing = False
            self.failed = False
            self.now_state = '已停止'
            self.refresh_rows()
        elif self.last:
            self.play(self.last)

    def local_stop(self):
        p, self._local = getattr(self, '_local', None), None
        if p is not None and p != 'starting':
            try:
                p.reset(); p.release()  # reconstructed approx: one line in bytecode
            except Exception:
                pass

    def local_play(self, s):
        self.local_stop()
        self._local = 'starting'
        self._local_since = time.time()
        self._local_started = False
        self.now_state = '后台服务没启动，改用前台播放（请保持 app 打开）…'

        def job():
            try:
                from jnius import autoclass
                MP = autoclass('android.media.MediaPlayer')
                mp = MP()
                mp.setAudioStreamType(3)
                mp.setDataSource(s['url'])
                mp.prepare()
                if self._local != 'starting':
                    mp.release()
                    return
                mp.start()
                self._local = mp
            except Exception as e:
                if self._local == 'starting':
                    self._local = None
                    self.local_failed(f'{type(e).__name__} {str(e)[:60]}')

        threading.Thread(target=job, daemon=True).start()

    @mainthread
    def local_failed(self, why):
        self.failed = True
        self.playing = False
        self.now_state = '播放失败（前台模式）：' + why
        self.refresh_rows()

    def poll_local(self):
        mp = self._local
        if mp == 'starting':
            if time.time() - self._local_since > 20:
                self._local = None
                self.local_failed('连接超时，这个台在你的网络下连不上')
                return
        try:
            ok = mp.isPlaying()
        except Exception:
            ok = False
        if ok and not self._local_started:
            self._local_started = True
            self.failed = False
            self.now_state = '正在播放（前台模式：后台服务未启动）'
            self.refresh_rows()

    def run_diag(self):
        if getattr(self, '_diag_running', False):
            return
        url = (self.last or {}).get('url') or 'https://lhttp.qtfm.cn/live/15318317/64k.mp3'
        if self.playing:
            self.toggle_play()
        self._diag_running = True
        self.diag_text = '诊断中，约 30 秒…'
        import diag

        @mainthread
        def report(t):
            self.diag_text = ('测试台：' + ((self.last or {}).get('name') or '中国之声')
                              + '\n' + t)

        def job():
            try:
                diag.run(url, files_dir(), self.app.user_data_dir, report)
            except Exception as e:
                report('诊断本身出错：' + traceback.format_exc()[-300:])
            finally:
                self._diag_running = False

        threading.Thread(target=job, daemon=True).start()

    def open_detail(self):
        if self.detail is None:
            self.detail = Factory.Detail()
        self.detail.open()

    def set_sleep(self, minutes):
        self.send('sleep', minutes=minutes)
        self.sleep_text = (time.strftime('将在 %H:%M 自动停止',
                                         time.localtime(time.time() + minutes * 60))
                           if minutes else '')

    def poll(self, dt):
        if platform != 'android':
            return
        try:
            with open(os.path.join(files_dir(), 'radio_state.json'),
                      encoding='utf-8') as f:
                st = json.load(f)
        except Exception:
            st = {}
        if not getattr(self, '_adopted', False):
            self._adopted = True
            if (st.get('state') not in ('stopped', 'error')
                    and time.time() - st.get('t', 0) < 5):
                self.seq = st.get('seq', self.seq)
                sa = st.get('sleep_at') or 0
                self.sleep_text = (time.strftime('将在 %H:%M 自动停止',
                                                 time.localtime(sa)) if sa else '')
        if (st.get('seq') != self.seq and self.playing
                and not getattr(self, '_local', None)):
            if (time.time() - getattr(self, '_sent_at', time.time()) > 6
                    and self.last):
                self.local_play(self.last)
                return
        if getattr(self, '_local', None):
            return self.poll_local()
        if st.get('seq') != self.seq:
            if (self.playing
                    and time.time() - getattr(self, '_sent_at', time.time()) > 15):
                self.playing = False
                self.failed = True
                self.now_state = '播放服务没有响应：请在系统设置里允许全球电台后台运行/自启动后重试'
                self.refresh_rows()
                return
        s, kind = st.get('state'), st.get('kind')
        old = (self.now_state, self.playing, self.failed)
        self.failed = s == 'error'
        self.playing = s in ('playing', 'buffering', 'reconnecting', 'waiting_retry')
        if s == 'playing':
            self.now_state = '正在播放' + ('（网络波动，正在后台补流）'
                                            if st.get('note') else '')
        elif s == 'buffering':
            self.now_state = ('缓冲中…' if st.get('was_playing')
                              else '连接中…（网络电台通常要等 5–10 秒）')
        elif s == 'reconnecting':
            self.now_state = f"网络中断，正在自动重连（第 {st.get('retries', 1)} 次）…"
        elif s == 'waiting_retry':
            left = max(0, int(st.get('retry_at', 0) - time.time()))
            self.now_state = f"网络连接超时，{left} 秒后第 {st.get('retries', 1)} 次重连"
        elif s == 'error':
            if kind == 'crash':
                self.now_state = ('播放服务出错：'
                                  + (st.get('err') or '').strip().splitlines()[-1][:80])
            elif kind == 'dead':
                self.now_state = '电台失效：地址已失效或格式不支持'
            else:
                self.now_state = '网络连接超时：海外台在国内可能要开全局代理'
        elif s == 'stopped':
            self.now_state = ('睡眠定时到，已停止' if st.get('err') == 'sleep'
                              else '已停止')
        if (self.now_state, self.playing, self.failed) != old:
            self.refresh_rows()


_SVC = None


def files_dir():
    from jnius import autoclass
    return (autoclass('org.kivy.android.PythonActivity')
            .mActivity.getFilesDir().getAbsolutePath())


def start_service():
    from jnius import autoclass
    PA = autoclass('org.kivy.android.PythonActivity')
    _SVC.start(PA.mActivity, '', '全球电台', '正在播放', '')


class _Guard(ExceptionHandler):
    def handle_exception(self, inst):
        msg = ''.join(traceback.format_exception(type(inst), inst,
                                                 inst.__traceback__))[-500:]
        print(msg)
        try:
            App.get_running_app().root.status = '出错了（已拦截）：' + msg
        except Exception:
            pass
        return ExceptionManager.PASS


ExceptionManager.add_handler(_Guard())


class RadioApp(App):
    title = '全球电台'

    def build(self):
        global _SVC
        kv = KV
        for k, v in P.items():
            kv = kv.replace('{' + k + '}', repr(tuple(v)))
        Builder.load_string(kv)
        if platform == 'android':
            try:
                from jnius import autoclass
                _SVC = autoclass('org.yanjize.worldradio.ServicePlayer')
                from android.permissions import request_permissions, Permission
                request_permissions([Permission.POST_NOTIFICATIONS])
            except Exception as e:
                print('init', e)
            set_bars()
            Clock.schedule_once(lambda dt: ask_battery_whitelist(), 3)
        return Root(self)

    def on_pause(self):
        return True

    def on_stop(self):
        try:
            if platform == 'android' and not self.root.playing:
                self.root.send('quit')
        except Exception:
            pass


def ask_battery_whitelist():
    try:
        from jnius import autoclass
        PA = autoclass('org.kivy.android.PythonActivity')
        Ctx = autoclass('android.content.Context')
        act = PA.mActivity
        if not act.getSystemService(Ctx.POWER_SERVICE) \
                .isIgnoringBatteryOptimizations(act.getPackageName()):
            Intent = autoclass('android.content.Intent')
            Settings = autoclass('android.provider.Settings')
            Uri = autoclass('android.net.Uri')
            it = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
            it.setData(Uri.parse('package:' + act.getPackageName()))
            act.startActivity(it)
    except Exception as e:
        print('battery', e)


def set_bars():
    # reconstructed approx: bytecode has an extra NOP-only line before the try body
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        PA = autoclass('org.kivy.android.PythonActivity')
        Color = autoclass('android.graphics.Color')
        View = autoclass('android.view.View')

        @run_on_ui_thread
        def go():
            w = PA.mActivity.getWindow()
            c = Color.rgb(*[int(x * 255) for x in P['BG'][:3]])
            w.setStatusBarColor(c)
            w.setNavigationBarColor(c)
            if not DARK:
                w.getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR
                    | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR)

        go()
    except Exception as e:
        print('bars', e)


if __name__ == '__main__':
    RadioApp().run()
