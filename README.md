# 全球电台 (World Radio) — rebuilt

Android Kivy app reconstructed from the Python 3.11 bytecode inside the
original APK (`org.yanjize.worldradio`, version 1.0). The APK contained only
`.pyc` files; sources were recovered with pycdc + xdis disassembly and
manual reconstruction against the bytecode. Line numbers were aligned with
the original files where possible; any approximate spots are marked
`# reconstructed approx` in the code.

## Modules

- `main.py` — Kivy UI
- `radio.py` — station data / fetching
- `player_core.py` — Android MediaPlayer playback core (runs in service)
- `relay.py` — local HTTP relay for streams
- `service.py` — foreground service entry (`Player`)
- `diag.py` — diagnostics helpers
- `local_stations.py` — 全球地方台：按国家/地区浏览（默认中国，含各省市台；
  国外任意国家），数据来自 radio-browser.info 公开 API，播放前检测流地址、
  失效自动换备用地址，内置各省代表台兜底

## Build

GitHub Actions (`.github/workflows/build.yml`) builds a debug APK with
Buildozer on every push to `main` and uploads it as the
`worldradio-debug-apk` artifact.

Locally:

```sh
pip install buildozer cython==0.29.37
buildozer android debug
```

Package: `org.yanjize.worldradio`, min API 24, target API 33, arm64-v8a.
