# Reconstructed from Python 3.11 bytecode disassembly.  # reconstructed approx: original header/comment lines unknown


import json, os, re, threading, time, traceback

from jnius import autoclass, PythonJavaClass, java_method

import relay

PS = autoclass('org.kivy.android.PythonService')
Looper = autoclass('android.os.Looper')
Handler = autoclass('android.os.Handler')
Context = autoclass('android.content.Context')
WifiManager = autoclass('android.net.wifi.WifiManager')
MediaPlayer = autoclass('android.media.MediaPlayer')
PowerManager = autoclass('android.os.PowerManager')
Build = autoclass('android.os.Build$VERSION')
try:
    AAB = autoclass('android.media.AudioAttributes$Builder')
    AA = autoclass('android.media.AudioAttributes')
except Exception:
    AAB = None

ctx = PS.mService
files = ctx.getFilesDir().getAbsolutePath()
CMD = os.path.join(files, 'radio_cmd.json')
STATE = os.path.join(files, 'radio_state.json')
main = Handler(Looper.getMainLooper())

try:
    wifi = ctx.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
    wlock = wifi.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, 'radio:wifi')
    wlock.acquire()
except Exception:
    wlock = None


class Job(PythonJavaClass):
    __javainterfaces__ = ['java/lang/Runnable']
    __javacontext__ = 'app'

    def __init__(self, fn):
        super().__init__()
        self.fn = fn

    @java_method('()V')
    def run(self):
        try:
            self.fn()
        except Exception:
            traceback.print_exc()


_keep = []


_main_looper = Looper.getMainLooper()


def _is_main():
    try:
        me = Looper.myLooper()
        return me is not None and me.equals(_main_looper)
    except Exception:
        return False


def on_main(fn, wait=False):
    if _is_main():
        try:
            return fn()
        except Exception:
            traceback.print_exc()
            return None
    done = threading.Event()
    box = {}

    def wrap():
        try:
            box['r'] = fn()
        finally:
            done.set()
    j = Job(wrap)
    _keep.append(j)
    del _keep[:-80]
    main.post(j)
    if wait:
        done.wait(6)
    return box.get('r')


cur = {'state': 'stopped', 'name': '', 'url': '', 'err': '', 'kind': '', 'seq': -1}
player = None
_lock = threading.Lock()


def write_state(**kw):
    cur.update(kw)
    cur['t'] = time.time()
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(cur, f, ensure_ascii=False)
    os.replace(tmp, STATE)


class OnPrepared(PythonJavaClass):
    __javainterfaces__ = ['android/media/MediaPlayer$OnPreparedListener']
    __javacontext__ = 'app'

    def __init__(self, seq):
        super().__init__()
        self.seq = seq

    @java_method('(Landroid/media/MediaPlayer;)V')
    def onPrepared(self, mp):
        if cur.get('seq') != self.seq:
            return
        try:
            mp.start()
            write_state(state='playing', retries=0, was_playing=True, kind='', err='')
        except Exception as e:
            fail('network', str(e))


class OnError(PythonJavaClass):
    __javainterfaces__ = ['android/media/MediaPlayer$OnErrorListener']
    __javacontext__ = 'app'

    def __init__(self, seq):
        super().__init__()
        self.seq = seq

    @java_method('(Landroid/media/MediaPlayer;II)Z')
    def onError(self, mp, what, extra):
        if cur.get('seq') == self.seq:
            # reconstructed approx: original blank/comment line
            kind = 'dead' if extra in (-1007, -1010, -1013) else 'network'
            fail(kind, 'MediaPlayer error what=%d extra=%d' % (what, extra))
        return True


class OnComplete(PythonJavaClass):
    __javainterfaces__ = ['android/media/MediaPlayer$OnCompletionListener']
    __javacontext__ = 'app'

    def __init__(self, seq):
        super().__init__()
        self.seq = seq

    @java_method('(Landroid/media/MediaPlayer;)V')
    def onCompletion(self, mp):
        if cur.get('seq') == self.seq and cur.get('state') == 'playing':
            # reconstructed approx: original blank/comment line
            fail('network', 'stream ended')


class OnInfo(PythonJavaClass):
    __javainterfaces__ = ['android/media/MediaPlayer$OnInfoListener']
    __javacontext__ = 'app'

    def __init__(self, seq):
        super().__init__()
        self.seq = seq

    @java_method('(Landroid/media/MediaPlayer;II)Z')
    def onInfo(self, mp, what, extra):
        if cur.get('seq') != self.seq:
            return False
        if what == 701:
            write_state(state='buffering', since=time.time())
        elif what == 702:
            write_state(state='playing')
        return False


_listeners = []


def _release(p):
    try:
        p.reset()
    except Exception:
        pass
    try:
        p.release()
    except Exception:
        pass


cur_stream = None


def stop():
    global player, cur_stream
    relay.close_all()
    cur_stream = None
    with _lock:
        p, player = player, None
    if p is not None:
        threading.Thread(target=_release, args=(p,), daemon=True).start()


def resolve(url):
    low = url.lower().split('?')[0]
    if not (low.endswith('.pls') or low.endswith('.m3u') or low.endswith('.asx')):
        return url
    try:
        import requests
        r = requests.get(url, timeout=8, headers={'User-Agent': 'WorldRadio/1.0'}, stream=True)
        text = r.raw.read(65536, decode_content=True).decode('utf-8', 'ignore')
        for line in text.splitlines():
            line = line.strip()
            m = re.match(r'(?i)file\d*=(.+)', line)
            if m:
                return m.group(1).strip()
            if line.startswith('http'):
                return line
            m = re.search(r'(?i)(https?://[^\s"<>]+)', line)
            if m:
                return m.group(1)
    except Exception:
        pass
    return url


def fail(kind, err):
    stop()
    n = cur.get('retries', 0) + 1
    limit = 1000 if cur.get('was_playing') else 2
    if kind == 'network' and n <= limit:
        wait = min(30, 2 ** min(n, 5))
        write_state(state='waiting_retry', retries=n, retry_at=time.time() + wait, kind=kind, err=str(err)[:160])
        return
    write_state(state='error', kind=kind, err=str(err)[:160])


def play(name, url, seq, keep=False, proxy=None):
    # reconstructed approx: original blank/comment line
    if proxy is None:
        proxy = cur.get('proxy') or None
    if keep:
        write_state(since=time.time())
    else:
        write_state(state='buffering', name=name, url=url, err='', kind='', seq=seq, since=time.time(),
                    retries=0, was_playing=False, proxy=proxy or '', note='')

    def job():
        global player, cur_stream
        real = resolve(url)
        if cur.get('seq') != seq:
            return
        if '.m3u8' in real.lower() or not proxy:
            src = real
            cur_stream = None
        else:
            src, cur_stream = relay.open_stream('s%d_%d' % (seq, int(time.time())), real, proxy)


        try:
            mp = MediaPlayer()
            mp.setAudioStreamType(3)
            mp.setWakeMode(ctx, PowerManager.PARTIAL_WAKE_LOCK)
            try:
                HashMap = autoclass('java.util.HashMap')
                hdrs = HashMap()
                hdrs.put('User-Agent', 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36')
                hdrs.put('Referer', 'https://www.qingting.fm/')
                Uri = autoclass('android.net.Uri')
                mp.setDataSource(ctx, Uri.parse(src), hdrs)
            except Exception:
                mp.setDataSource(src)
            with _lock:
                player = mp
            mp.prepare()
            if cur.get('seq') != seq or player is not mp:
                _release(mp)
                return
            mp.start()
            write_state(state='playing', retries=0, was_playing=True, kind='', err='', quiet_since=0)
        except Exception as e:
            if cur.get('seq') != seq:
                return
            msg = f'{type(e).__name__}: {str(e)[:120]}'
            dead = 'IllegalArgument' in msg or 'FileNotFound' in msg or '0x64' in msg
            fail('dead' if dead else 'network', msg)
    threading.Thread(target=job, daemon=True).start()


write_state(state='stopped')
last_seq = -1
idle_since = time.time()
while True:
    try:
        if os.path.exists(CMD):
            with open(CMD, encoding='utf-8') as f:
                c = json.load(f)
            if c.get('seq', -1) != last_seq:
                last_seq = c.get('seq', -1)
                a = c.get('action') if time.time() - c.get('t', 0) < 60 else None
                if a == 'play':
                    stop()
                    play(c.get('name', ''), c.get('url', ''), last_seq, proxy=c.get('proxy') or '')
                elif a == 'stop':
                    stop()
                    write_state(state='stopped', seq=last_seq)
                elif a == 'sleep':
                    m = float(c.get('minutes', 0))
                    write_state(sleep_at=time.time() + m * 60 if m > 0 else 0)
                elif a == 'quit':
                    stop()
                    write_state(state='stopped')
                    break
        st = cur_stream
        if st is not None and st.fatal and cur['state'] in ('buffering', 'reconnecting'):
            fail(st.fatal[0], st.fatal[1])
        elif st is not None and cur['state'] in ('playing', 'buffering'):
            note = st.note if st.connected else ''
            if note != cur.get('note', ''):
                write_state(note=note)
        if cur['state'] == 'playing' and player is not None:
            try:
                ok = player.isPlaying()
            except Exception:
                ok = True
            if ok:
                if cur.get('quiet_since'):
                    write_state(quiet_since=0)
            elif not cur.get('quiet_since'):
                write_state(quiet_since=time.time())
            elif time.time() - cur['quiet_since'] > 10:
                fail('network', 'stream stalled')
        # reconstructed approx: original blank/comment line
        if cur['state'] in ('buffering',):
            limit = 45 if cur.get('was_playing') else 30
            if time.time() - cur.get('since', time.time()) > limit:
                fail('network', 'connect timeout')
        if cur['state'] == 'waiting_retry' and time.time() >= cur.get('retry_at', 0):
            write_state(state='reconnecting', since=time.time())
            play(cur['name'], cur['url'], cur['seq'], keep=True)
        if cur['state'] == 'reconnecting' and time.time() - cur.get('since', time.time()) > 35:
            fail('network', 'reconnect timeout')
        if cur.get('sleep_at') and time.time() >= cur['sleep_at']:
            stop()
            write_state(state='stopped', sleep_at=0, err='sleep')
        if time.time() - cur.get('t', 0) > 2:
            write_state()
        if cur['state'] in ('stopped', 'error'):
            if time.time() - idle_since > 600:
                break
        else:
            idle_since = time.time()
    except Exception:
        traceback.print_exc()
        try:
            write_state(lasterr=traceback.format_exc()[-300:])
        except Exception:
            pass
    time.sleep(0.4)

stop()
try:
    if wlock:
        wlock.release()
except Exception:
    pass
ctx.stopSelf()
