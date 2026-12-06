# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""One-click setup: the player gives the game (an ISO, or a folder of the disc's files); the launcher does the rest
with the ps2-native-recomp engine - no BIOS: the disc image, the engine, its build tools and the game program."""

import glob
import os
import re

import gdf_config
import gdf_iso
import gdf_paths
import gdf_engine

STAGES = ["stg_check_game", "stg_iso", "stg_engine", "stg_tools", "stg_libs", "stg_port"]


class SetupError(Exception):
    pass


def inspect_source(path):
    """("iso" | "folder", path, info) for a game source, or raise SetupError with a friendly reason."""
    if not path:
        raise SetupError("Pilih file ISO game atau folder berisi file game dulu.")
    if os.path.isfile(path):
        try:
            info = gdf_iso.iso_info(path)
        except (OSError, gdf_iso.IsoError) as e:
            raise SetupError("File ini bukan ISO PS2 yang bisa dibaca (%s)." % e)
        kind = "iso"
    elif os.path.isdir(path):
        if not os.path.isfile(os.path.join(path, "SYSTEM.CNF")):
            isos = glob.glob(os.path.join(path, "*.iso"))
            if len(isos) == 1:
                return inspect_source(isos[0])
            raise SetupError("Di folder ini tidak ada SYSTEM.CNF (file game) maupun satu file .iso.")
        info = gdf_iso.folder_info(path)
        kind = "folder"
    else:
        raise SetupError("Path tidak ditemukan: %s" % path)
    if info.get("serial") != gdf_paths.GAME_SERIAL:
        raise SetupError("Ini bukan Global Defence Force PAL (%s). Serial yang terbaca: %s."
                         % (gdf_paths.GAME_SERIAL, info.get("serial") or "?"))
    return kind, path, info


def guess_source(cfg):
    """A game source already on this PC, if there is one."""
    for p in (cfg.get("source"), cfg.get("iso"), cfg.get("files_dir")):
        if p and os.path.exists(p):
            try:
                return inspect_source(p)
            except SetupError:
                continue
    base = gdf_paths.base_dir()
    for pattern in ("GAME PS2/*", "GAME/*", "GAME", "ISO/*.iso", "*.iso"):
        for p in glob.glob(os.path.join(base, pattern)):
            try:
                return inspect_source(p)
            except SetupError:
                continue
    return None


def ready(cfg):
    """True when the game program is built: the player can press Play."""
    return gdf_engine.built(cfg)


def port_matches(cfg):
    src = gdf_engine.read_app(cfg).get("source", "")
    return bool(src) and gdf_engine.built(cfg) and \
        os.path.normcase(os.path.abspath(src)) == os.path.normcase(os.path.abspath(cfg.get("iso", "")))


def run(cfg, source, stage=print, line=print, progress=None, force_port=False):
    """Everything from a game source to a playable program. Updates and saves cfg."""
    def say(i):
        stage(i, STAGES[i])

    say(0)
    kind, path, info = inspect_source(source)
    line("Game: %s (%s, %s, versi %s)" % (path, info["serial"], info.get("vmode", ""), info.get("ver", "")))
    cfg["source"] = path
    problem = gdf_engine.path_problem(cfg)
    if problem:
        raise SetupError(problem)

    say(1)
    if kind == "iso":
        cfg["iso"] = path
        line("ISO dipakai langsung.")
    else:
        cfg["files_dir"] = path
        iso = cfg.get("iso") or gdf_paths.default_paths()["iso"]
        if not (os.path.isfile(iso) and not gdf_iso.verify_iso(path, iso)):
            iso = gdf_paths.default_paths()["iso"] if not cfg.get("iso") else iso
            line("Bikin ISO dari folder game -> %s" % iso)
            gdf_iso.build_iso(path, iso, volume_id=gdf_paths.GAME_SERIAL.replace("-", "_"),
                              progress=(lambda d, t, w: progress(d, t, "ISO " + w)) if progress else None)
            problems = gdf_iso.verify_iso(path, iso)
            if problems:
                raise SetupError("ISO gagal diverifikasi: %s" % "; ".join(problems))
        else:
            line("ISO sudah ada dan cocok dengan file game.")
        cfg["iso"] = iso
    gdf_config.save(cfg)

    say(2)
    gdf_engine.install_engine(cfg, line=line, progress=progress)
    cfg["engine_dir"] = gdf_engine.root(cfg)
    gdf_config.save(cfg)

    say(3)
    code = gdf_engine.run_tools(cfg, on_line=lambda s: _tools_line(s, line, progress))
    if code != 0 or not gdf_engine.tools_ready(cfg):
        raise SetupError("Download tool build gagal (exit %s). Cek internet, lalu coba lagi. Log: user\\logs\\engine-tools.log" % code)

    say(4)
    if gdf_engine.libs_ready(cfg):
        line("Library dan translator sudah ada.")
    else:
        code = gdf_engine.run_setup(cfg, on_line=line)
        if code != 0 or not gdf_engine.libs_ready(cfg):
            raise SetupError("Persiapan translator gagal (exit %s). Log: user\\logs\\engine-setup.log" % code)

    say(5)
    if port_matches(cfg) and not force_port:
        line("Game sudah dibangun dari ISO ini; dilewati.")
    else:
        code = gdf_engine.run_port(cfg, cfg["iso"], on_line=line)
        if code != 0:
            raise SetupError("Build game gagal (exit %d). Log: user\\logs\\engine-port.log" % code)
    if not ready(cfg):
        raise SetupError("Build selesai tapi ps2run.exe tidak ada. Lihat Lanjutan > Log.")
    return cfg


def _tools_line(text, line, progress):
    m = re.match(r"^@app download (\d+) (\d+)$", text)
    if m:
        if progress:
            progress(int(m.group(1)), int(m.group(2)) or 1, "Tool build")
        return
    line(text)
