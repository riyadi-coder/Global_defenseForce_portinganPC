# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Constants and where things live for the GDF Native Launcher (v0.3, ps2-native-recomp, no BIOS).

Layout (the project folder is the LAUNCHER folder's parent, or the nearest parent holding "GAME PS2"):

    <project>\\GAME PS2\\global defense force file\\   extracted disc files (optional source for the ISO)
    <project>\\ISO\\                                  the dumped or rebuilt disc image
    <project>\\GDFN\\                                 ps2-native-recomp 0.0.5 (copied or downloaded by the launcher)
    <project>\\GDFN\\games\\gdf\\                      the native game it builds, its memory card and logs
    <project>\\LAUNCHER\\                             this launcher (user\\ holds config, logs, save backups)
"""

import os
import sys

APP_NAME = "GDF Native Launcher"
APP_VERSION = "0.5.0"
AUTHOR = "ry.riyadi"
AUTHOR_URL = "https://www.tiktok.com/@ry.riyadi"
AUTHOR_LINK_TEXT = "tiktok.com/@ry.riyadi"

GAME_TITLE = "Global Defence Force"
GAME_SERIAL = "SLES-54464"          # PAL-E, disc version 1.02 (PCSX2 GameIndex / Redump)
GAME_BOOT = "SLES_544.64"


def launcher_root():
    """The LAUNCHER folder: beside the .exe when built, else the parent of launcher\\."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def project_root():
    """The project folder: the nearest parent that holds "GAME PS2"; else LAUNCHER's parent."""
    here = launcher_root()
    probe = here
    for _ in range(6):
        if os.path.isdir(os.path.join(probe, "GAME PS2")):
            return probe
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    return os.path.dirname(here)


def user_dir():
    path = os.path.join(launcher_root(), "user")
    os.makedirs(path, exist_ok=True)
    return path


def user_file(*parts):
    path = os.path.join(user_dir(), *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def has_project_layout():
    root = project_root()
    return any(os.path.isdir(os.path.join(root, d)) for d in ("GAME PS2", "GDFN", "ISO"))


def base_dir():
    """Where the launcher keeps the game image and the engine: the project folder when the launcher sits in
    one (with "GAME PS2", "GDFN" or "ISO"), else the launcher's own folder."""
    return project_root() if has_project_layout() else launcher_root()


def asset(name):
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets", name)


def default_paths():
    p = base_dir()
    return {
        "files_dir": os.path.join(p, "GAME PS2", "global defense force file") if has_project_layout()
        else os.path.join(p, "GAME"),
        "iso": os.path.join(p, "ISO", "%s (%s).iso" % (GAME_TITLE, GAME_SERIAL)),
        "engine_dir": "",
    }
