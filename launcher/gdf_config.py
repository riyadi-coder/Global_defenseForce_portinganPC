# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""launcher.json (user\\) and the launcher's own log (user\\launcher.log)."""

import datetime
import json
import os
import threading

import gdf_paths

DEFAULTS = {
    "lang": "id",
    "engine_dir": "",           # "" = <project>\\GDFN
    "gfx_scale": "",            # PS2_SCALE: "" (engine default), 1..4
    "gfx_backend": "",          # PS2_GPU_BACKEND: "" (Direct3D 12), dx12, vulkan
    "gfx_sharp_2d": "",         # PS2_SHARP_2D: "", 0 soft, 1 sharp, 2 sharpest
    "gfx_look": "",             # keys.ini look= (F2 in game)
    "fullscreen": False,
    "hz60": False,              # 60 Hz (ps2run --ntsc) with the engine's picture fix, see gdf_engine.patch_hz60
    "widescreen": False,        # 16:9 patch (PCSX2's), built into the game: port.sh --pnach-section "Widescreen 16:9"
    "fps_cap": "",              # "" free (up to 50), 25, 17 -> PS2_PACE
    "vsync": "",                # "" Mailbox, on (fifo), off (immediate) -> PS2_PRESENT_MODE
    "ee_speed": "",             # "" 100 %, 130, 160, 200 -> PS2_EE_SPEED
    "mipmap_off": False,        # PS2_MIPMAP=0
    "high_priority": True,      # HIGH_PRIORITY_CLASS + PS2_QOS=1
    "hitch_log": False,         # PS2_HITCH_LOG=50
    "backup_before_play": True,
    "backups_kept": 15,
}

# settings of the old PS2Native / BIOS launcher (v0.2): dropped when the file is read, so the next save forgets them
OBSOLETE = {"bios", "bios_dir", "ps2n_parent", "ps2n_root", "patch_archive", "window_size", "mute", "vu_thread",
            "extra_args", "upscale", "renderer", "patches", "aspect"}

_lock = threading.Lock()


def config_path():
    return gdf_paths.user_file("launcher.json")


def load():
    cfg = dict(DEFAULTS)
    cfg.update(gdf_paths.default_paths())
    try:
        with open(config_path(), "r", encoding="utf-8") as f:
            saved = json.load(f)
        if isinstance(saved, dict):
            cfg.update({k: v for k, v in saved.items() if v is not None and k not in OBSOLETE})
    except (OSError, ValueError):
        pass
    return cfg


def save(cfg):
    path = config_path()
    tmp = path + ".tmp"
    with _lock:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)


def log(message):
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = "[%s] %s\n" % (stamp, message)
    with _lock:
        try:
            with open(gdf_paths.user_file("launcher.log"), "a", encoding="utf-8") as f:
                f.write(line)
        except OSError:
            pass
    return line
