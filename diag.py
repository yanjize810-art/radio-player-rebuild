# Reconstructed from Python 3.11 bytecode disassembly.

import json, math, os, struct, threading, time, traceback

import requests


def make_tone(path):
    rate = 22050
    frames = b"".join(struct.pack("<h", int(12000 * math.sin(2 * math.pi * 660 * i / rate)))
                      for i in range(int(rate * 1.2)))
    hdr = (b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVEfmt " +
           struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(frames)))
    with open(path, "wb") as f:
        f.write(hdr + frames)


def run(url, files_dir, data_dir, report):
    lines = []

    def out(s):
        lines.append(s)
        report("\n".join(lines))


    out("① 网络读取电台流…")
    try:
        t = time.time()
        r = requests.get(url, stream=True, timeout=(8, 10), headers={"User-Agent": "Mozilla/5.0 WorldRadio"})
        n = 0
        for c in r.iter_content(8192):
            n += len(c)
            if time.time() - t > 4 or n > 200000:
                break
        r.close()
        lines[-1] = f"① 网络：HTTP {r.status_code}，{(r.headers.get('Content-Type') or '?')[:30]}，4 秒收到 {n // 1024} KB " + (
            "【正常】" if r.status_code == 200 and n > 8000 else "【失败】")
        report("\n".join(lines))
    except Exception as e:
        lines[-1] = f"① 网络：【失败】 {type(e).__name__} {str(e)[:80]}"
        report("\n".join(lines))

    from jnius import autoclass
    MP = autoclass("android.media.MediaPlayer")


    out("② 本地提示音（应听到 1 秒“嘀”声）…")
    try:
        p = os.path.join(data_dir, "tone.wav")
        make_tone(p)
        mp = MP()
        mp.setAudioStreamType(3)
        mp.setDataSource(p)
        mp.prepare()
        mp.start()
        time.sleep(1.5)
        ok = True
        mp.release()
        lines[-1] = "② 本地提示音：已播放 【正常】（没听到就是手机媒体音量为 0 或被静音）"
    except Exception as e:
        lines[-1] = f"② 本地提示音：【失败】 {type(e).__name__} {str(e)[:100]}"
    report("\n".join(lines))


    out("③ 播放器直连电台（最多等 15 秒）…")
    box = {}

    def prep():
        try:
            mp = MP()
            mp.setAudioStreamType(3)
            mp.setDataSource(url)
            mp.prepare()
            mp.start()
            box["mp"] = mp
        except Exception as e:
            box["err"] = f"{type(e).__name__} {str(e)[:100]}"
    th = threading.Thread(target=prep, daemon=True)
    t = time.time()
    th.start()
    th.join(15)
    if "mp" in box:
        time.sleep(3)
        playing = False
        try:
            playing = box["mp"].isPlaying()
            box["mp"].release()
        except Exception:
            pass
        lines[-1] = f"③ 直连播放：{time.time() - t:.1f} 秒准备好，播放中={playing} " + ("【正常】" if playing else "【失败】")
    elif "err" in box:
        lines[-1] = "③ 直连播放：【失败】 " + box["err"]
    else:
        lines[-1] = "③ 直连播放：【失败】 15 秒还没准备好（连接或解码卡住）"
    report("\n".join(lines))


    try:
        with open(os.path.join(files_dir, "radio_state.json"), encoding="utf-8") as f:
            st = json.load(f)
        age = time.time() - st.get("t", 0)
        lines.append(f"④ 后台服务：{'在运行' if age < 6 else '%d 秒前停止' % age}，状态 {st.get('state')} "
                     f"{st.get('kind') or ''} {(st.get('err') or '')[:120]} {(st.get('lasterr') or '')[-160:]}")
    except FileNotFoundError:
        lines.append("④ 后台服务：【失败】 从没启动过（没有状态文件）")
    except Exception as e:
        lines.append(f"④ 后台服务：读取失败 {e}")
    report("\n".join(lines))
