# Reconstructed from Python 3.11 bytecode disassembly.

import json, os, time, traceback


def files_dir():
    try:
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonService").mService.getFilesDir().getAbsolutePath()
    except Exception:
        return os.environ.get("ANDROID_PRIVATE", ".")


try:
    import player_core
except Exception:
    tb = traceback.format_exc()
    print(tb)
    try:
        d = files_dir()
        seq = -1
        try:
            with open(os.path.join(d, "radio_cmd.json"), encoding="utf-8") as f:
                seq = json.load(f).get("seq", -1)
        except Exception:
            pass
        with open(os.path.join(d, "radio_state.json"), "w", encoding="utf-8") as f:
            json.dump({"state": "error", "kind": "crash", "err": tb[-400:], "seq": seq, "t": time.time()},
                      f, ensure_ascii=False)
    except Exception:
        pass
