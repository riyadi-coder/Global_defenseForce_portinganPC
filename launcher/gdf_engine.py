# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""The game engine: ps2-native-recomp (exoteric33, MIT licence), which turns the player's own disc image into a
Windows program without a BIOS. The launcher drives the engine's own scripts, the same way its app (app\\app.ps1) does:

    1. scripts\\portable.ps1 -ForApp      build tools into tools\\portable (downloaded once, about 300 MB)
    2. scripts\\setup.sh --native-only    graphics and window libraries, the translator tools
    3. scripts\\port.sh gdf <iso> --native-only    the game: build\\native-gdf\\ps2run.exe

The bash steps run inside the portable tools' environment (tools\\portable\\env.ps1). Everything stays in the engine
folder (default <project>\\GDFN). The engine needs a short path: at most 90 characters.

The game lives in <engine>\\games\\gdf: disc.iso (a copy of the image), the memory card gdf.ps2, keys.ini, logs\\,
entries.txt (GDF's code island 0x268E00-0x2699D4 and other entry points the exploring run does not find by itself) and
app.json, which the engine's own app reads, so both can be used side by side.
"""

import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

import gdf_config
import gdf_paths

GAME = "gdf"
ENGINE_NAME = "ps2-native-recomp"
ENGINE_VERSION = "0.0.5"
ENGINE_URL = "https://github.com/exoteric33/ps2-native-recomp/archive/refs/tags/v0.0.5.zip"
ENGINE_SITE = "https://github.com/exoteric33/ps2-native-recomp"
MAX_ROOT = 90
SETUP_FILES = ("build\\tools\\eerecomp.exe", "build\\tools\\vurecomp.exe",
               "third_party\\wgpu-native\\lib\\libwgpu_native.a", "third_party\\sdl2\\lib\\libSDL2.dll.a")
CREATE_NO_WINDOW = 0x08000000
GRAPHICS_ENV = {"scale": "PS2_SCALE", "backend": "PS2_GPU_BACKEND", "sharp_2d": "PS2_SHARP_2D"}


class EngineError(Exception):
    pass


# ---- where things are ----------------------------------------------------------------------------------
def root(cfg):
    path = (cfg.get("engine_dir") or "").strip()
    return os.path.normpath(path) if path else os.path.join(gdf_paths.base_dir(), "GDFN")


def game_dir(cfg):
    return os.path.join(root(cfg), "games", GAME)


def exe(cfg):
    return os.path.join(root(cfg), "build", "native-%s" % GAME, "ps2run.exe")


def card(cfg):
    return os.path.join(game_dir(cfg), "%s.ps2" % GAME)


def keys_ini(cfg):
    return os.path.join(game_dir(cfg), "keys.ini")


def tools_dir(cfg):
    return os.path.join(root(cfg), "tools", "portable")


def bash(cfg):
    return os.path.join(tools_dir(cfg), "mingit", "usr", "bin", "bash.exe")


def posix(path):
    """C:\\a b\\c -> C:/a b/c (what the engine's bash takes)."""
    return os.path.abspath(path).replace("\\", "/")


def has_engine(cfg):
    r = root(cfg)
    return all(os.path.isfile(os.path.join(r, f)) for f in ("Start.cmd", os.path.join("scripts", "port.sh"),
                                                              os.path.join("scripts", "portable.ps1")))


def path_problem(cfg):
    r = os.path.abspath(root(cfg))
    if len(r) > MAX_ROOT:
        return ("Folder engine terlalu panjang (%d karakter, maksimal %d): %s. Pindahkan launcher ke folder yang "
                "lebih pendek, atau isi folder engine lain di Lanjutan > Engine." % (len(r), MAX_ROOT, r))
    return ""


def tools_ready(cfg):
    return os.path.isfile(os.path.join(tools_dir(cfg), "env.ps1")) and os.path.isfile(bash(cfg))


def libs_ready(cfg):
    return all(os.path.isfile(os.path.join(root(cfg), f)) for f in SETUP_FILES)


def read_app(cfg):
    try:
        with open(os.path.join(game_dir(cfg), "app.json"), "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_app(cfg, **changes):
    """games\\gdf\\app.json in the engine app's own format (Write-Game in app\\app.ps1)."""
    data = {"name": GAME, "source": "", "built": "", "took": "", "elf": "", "iso": "", "pnach": "", "sections": [],
            "patches": "", "widescreen": ""}
    data.update(read_app(cfg))
    data.update(changes)
    os.makedirs(game_dir(cfg), exist_ok=True)
    with open(os.path.join(game_dir(cfg), "app.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def built(cfg):
    return os.path.isfile(exe(cfg)) and os.path.isfile(os.path.join(game_dir(cfg), "disc.iso"))


def built_time(cfg):
    """When the game was built: app.json "built", else the program's file time."""
    stamp = (read_app(cfg).get("built") or "").replace("T", " ")
    if stamp or not os.path.isfile(exe(cfg)):
        return stamp
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(exe(cfg))))


def elf_path(cfg):
    rel = read_app(cfg).get("elf") or os.path.join("games", GAME, "disc", gdf_paths.GAME_BOOT)
    return rel if os.path.isabs(rel) else os.path.join(root(cfg), rel)


# ---- the engine's files -------------------------------------------------------------------------------
def local_engine_sources():
    """Copies of the engine already on this PC: shipped beside the launcher, or RIYADI's reference copy."""
    out = []
    for p in (os.path.join(gdf_paths.launcher_root(), "engine"),
              os.path.join(gdf_paths.project_root(), "REPO MEMBANTU PORTINGAN", "ps2-native-recomp-0.0.5")):
        if os.path.isfile(os.path.join(p, "Start.cmd")) and os.path.isfile(os.path.join(p, "scripts", "port.sh")):
            out.append(p)
    return out


def install_engine(cfg, line=print, progress=None):
    """Put the engine's files into the engine folder: from a copy on this PC, else from GitHub (tag v0.0.5)."""
    if has_engine(cfg):
        line("Engine sudah ada: %s" % root(cfg))
        return root(cfg)
    problem = path_problem(cfg)
    if problem:
        raise EngineError(problem)
    target = root(cfg)
    for src in local_engine_sources():
        line("Menyalin engine dari %s" % src)
        _copy_tree(src, target)
        return target
    downloads = gdf_paths.user_file("downloads", "ps2-native-recomp-%s.zip" % ENGINE_VERSION)
    if not os.path.isfile(downloads):
        line("Download engine %s" % ENGINE_URL)
        _download(ENGINE_URL, downloads, progress)
    sha = hashlib.sha256(open(downloads, "rb").read()).hexdigest()
    line("SHA-256 %s" % sha)
    with zipfile.ZipFile(downloads) as z:
        names = z.namelist()
        top = names[0].split("/")[0] + "/" if names and "/" in names[0] else ""
        os.makedirs(target, exist_ok=True)
        for info in z.infolist():
            name = info.filename[len(top):] if top and info.filename.startswith(top) else info.filename
            if not name or name.endswith("/"):
                continue
            dest = os.path.normpath(os.path.join(target, name))
            if not dest.startswith(os.path.normpath(target) + os.sep):
                raise EngineError("Isi zip engine tidak aman: %s" % info.filename)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(info) as s, open(dest, "wb") as d:
                shutil.copyfileobj(s, d)
    if not has_engine(cfg):
        raise EngineError("Zip engine tidak berisi Start.cmd / scripts\\port.sh.")
    return target


def _copy_tree(src, dst):
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in (".git",)]
        rel = os.path.relpath(base, src)
        out = os.path.join(dst, rel) if rel != "." else dst
        os.makedirs(out, exist_ok=True)
        for f in files:
            target = os.path.join(out, f)
            if not os.path.exists(target):
                shutil.copy2(os.path.join(base, f), target)


def _download(url, dest, progress=None):
    tmp = dest + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "GDF-Native-Launcher"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total, os.path.basename(dest))
    os.replace(tmp, dest)


# ---- running the engine's scripts ---------------------------------------------------------------------
# The bash steps go through a small PowerShell script: it loads the portable tools' environment (env.ps1) into its
# own process and starts bash with the arguments from a JSON file (no PowerShell parsing of '--native-only' and the like).
_RUNNER = r"""param([string]$Job)
$j = Get-Content -LiteralPath $Job -Raw -Encoding UTF8 | ConvertFrom-Json
. $j.env -Quiet -Keep 'PS2_JOBS', 'PS2_SCALE'
$list = @($j.args)
& $j.bash @list
exit $LASTEXITCODE
"""


def _powershell():
    system = os.environ.get("SystemRoot", r"C:\Windows")
    return os.path.join(system, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")


def _stream(cmd, cwd, on_line, log_path=None, env=None):
    flags = CREATE_NO_WINDOW if sys.platform == "win32" else 0
    log = open(log_path, "a", encoding="utf-8") if log_path else None
    try:
        if log:
            log.write("\n==== %s  %s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), " ".join(cmd)))
        proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                creationflags=flags, env=env)
        for raw in proc.stdout:
            text = raw.decode("utf-8", errors="replace").rstrip()
            if log:
                log.write(text + "\n")
            if text:
                on_line(text)
        return proc.wait()
    finally:
        if log:
            log.close()


def run_tools(cfg, on_line):
    """scripts\\portable.ps1 -ForApp: downloads only what is missing. Its '@app download cur total' lines are progress."""
    script = os.path.join(root(cfg), "scripts", "portable.ps1")
    cmd = [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, "-ForApp"]
    return _stream(cmd, root(cfg), on_line, gdf_paths.user_file("logs", "engine-tools.log"))


def run_bash(cfg, script, args, on_line, log_name):
    runner = gdf_paths.user_file("run_bash.ps1")
    with open(runner, "w", encoding="utf-8-sig") as f:
        f.write(_RUNNER)
    job = gdf_paths.user_file("run_bash.json")
    with open(job, "w", encoding="utf-8") as f:
        json.dump({"env": os.path.join(tools_dir(cfg), "env.ps1"), "bash": bash(cfg),
                   "args": [posix(os.path.join(root(cfg), "scripts", script))] + list(args)}, f, ensure_ascii=False)
    cmd = [_powershell(), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", runner, "-Job", job]
    return _stream(cmd, root(cfg), on_line, gdf_paths.user_file("logs", log_name))


def run_setup(cfg, on_line):
    return run_bash(cfg, "setup.sh", ["--native-only"], on_line, "engine-setup.log")


def prepare_game_folder(cfg, source_iso):
    """entries.txt and app.json before the build (the app refuses a name whose folder it did not make)."""
    os.makedirs(game_dir(cfg), exist_ok=True)
    shipped = gdf_paths.asset("gdf_entries.txt")
    target = os.path.join(game_dir(cfg), "entries.txt")
    have = set()
    if os.path.isfile(target):
        have = {l.strip().lower() for l in open(target, encoding="utf-8", errors="replace") if l.strip()}
    if os.path.isfile(shipped):
        add = [l.strip().lower() for l in open(shipped, encoding="utf-8") if l.strip()]
        merged = sorted(have | set(add), key=lambda x: int(x, 16) if re.fullmatch(r"[0-9a-f]+", x) else 0)
        with open(target, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(merged) + "\n")
    write_app(cfg, source=os.path.abspath(source_iso))


# ---- 60 Hz -------------------------------------------------------------------------------------------
# GDF PAL runs at 50 Hz. ps2run --ntsc runs the console's refresh at 60 Hz instead (the game's world then moves at the speed
# of the Japanese 60 Hz original), but the engine also cuts the picture to an NTSC TV's lines (runtime/src/gs/gs.cpp
# shown_lines: 448 instead of 512, about 12% lost at the bottom) because it takes the TV standard from --ntsc, not from the
# mode the game set (PAL, SetGsCrt mode 3). This small change makes shown_lines follow the game's own mode, so a PAL game run
# at 60 Hz keeps its whole picture. Applied to the engine's source before a build; harmless for every other case (when no
# rate is forced the two agree). Tested in the sandbox: --ntsc pictures 640x447 like 50 Hz (394 without it).
HZ60_OLD = """    const std::uint32_t lines = (ps2::g_options.pal ? 288u : 240u) * scale;
    const std::uint32_t top = (ps2::g_options.pal ? 36u : 25u) * scale, span = (ps2::g_options.pal ? 256u : 224u) * scale;"""
HZ60_NEW = """    const bool pal = mode == 3u || (mode == 0u && ps2::g_options.pal);  // the game's TV mode, also when --ntsc runs a PAL game at 60 Hz (GDF launcher)
    const std::uint32_t lines = (pal ? 288u : 240u) * scale;
    const std::uint32_t top = (pal ? 36u : 25u) * scale, span = (pal ? 256u : 224u) * scale;"""


def gs_source(cfg):
    return os.path.join(root(cfg), "runtime", "src", "gs", "gs.cpp")


def hz60_patched(cfg):
    try:
        with open(gs_source(cfg), "r", encoding="utf-8") as f:
            return HZ60_NEW in f.read()
    except OSError:
        return False


def patch_hz60(cfg):
    """Puts the 60 Hz picture fix into the engine's source. True when it is there (now or already), False when this engine
    version's code is different (then 60 Hz is not offered)."""
    path = gs_source(cfg)
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError:
        return False
    if HZ60_NEW in text:
        return True
    crlf = "\r\n" in text
    old = HZ60_OLD.replace("\n", "\r\n") if crlf else HZ60_OLD
    if old not in text:
        return False
    new = HZ60_NEW.replace("\n", "\r\n") if crlf else HZ60_NEW
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, new, 1))
    return True


def hz60_ready(cfg):
    """The built game has the 60 Hz picture fix."""
    return read_app(cfg).get("hz60_fix") == "1"


def run_port(cfg, source_iso, on_line, faster=False, pnach=None, sections=()):
    """port.sh for the game. pnach None = the cheats that are on (gdf_cheats), so every build (ISO change, Compile now)
    keeps them; "" = none."""
    import gdf_cheats
    sig = ""
    if pnach is None:
        wide = bool(cfg.get("widescreen"))
        pnach = gdf_cheats.write_pnach(widescreen=wide)
        sig = gdf_cheats.signature()
        sections = (gdf_cheats.WIDESCREEN_SECTION,) if wide else ()
    if cfg.get("hz60"):
        patch_hz60(cfg)
    prepare_game_folder(cfg, source_iso)
    args = [GAME, posix(source_iso), "--native-only"]
    if pnach:
        args += ["--pnach", posix(pnach)]
        for s in sections:
            args += ["--pnach-section", s]
    if faster:
        args.append("--no-explore")
    start = time.time()
    play_line = []

    def line(text):
        if text.startswith("Play it natively:"):
            play_line.append(text)
        on_line(text)
    code = run_bash(cfg, "port.sh", args, line, "engine-port.log")
    if code == 0 and os.path.isfile(exe(cfg)):
        elf = os.path.join("games", GAME, "disc", gdf_paths.GAME_BOOT)
        patches = ""
        if pnach:
            # port.sh translated a patched copy of the program and wrote the data patches the runner applies while playing
            # (app.ps1: the "Play it natively" line); the game must be started with both
            patched = os.path.join("games", GAME, "patched", gdf_paths.GAME_BOOT)
            if not os.path.isfile(os.path.join(root(cfg), patched)):
                on_line("ERROR: program dengan cheat tidak ditemukan (%s)" % patched)
                return 98
            elf = patched
            if os.path.isfile(os.path.join(game_dir(cfg), "patches.txt")):
                patches = os.path.join("games", GAME, "patches.txt")
        wide = "1" if play_line and re.search(r" --widescreen( |$)", play_line[-1]) else ""
        write_app(cfg, built=datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), took=str(int(time.time() - start)),
                  elf=elf, iso=os.path.join("games", GAME, "disc.iso"), pnach=pnach or "", sections=list(sections),
                  patches=patches, widescreen=wide, cheats=sig, hz60_fix="1" if hz60_patched(cfg) else "")
    return code


PORT_STEPS = {1: "disc", 2: "executable", 3: "C++", 4: "exploring", 5: "VU", 6: "builds"}


def port_step(line):
    m = re.match(r"^== \[(\d)/6\]", line)
    return int(m.group(1)) if m else 0


# ---- playing ------------------------------------------------------------------------------------------
def play_command(cfg):
    if not built(cfg):
        raise EngineError("Game belum dibangun. Klik SIAPKAN GAME dulu.")
    app = read_app(cfg)
    args = [exe(cfg), elf_path(cfg), "--disc", os.path.join(game_dir(cfg), "disc.iso"), "--window"]
    if app.get("widescreen"):
        args.append("--widescreen")
    if app.get("patches"):
        p = app["patches"]
        args += ["--patches", p if os.path.isabs(p) else os.path.join(root(cfg), p)]
    if cfg.get("fullscreen"):
        args.append("--fullscreen")
    if cfg.get("hz60") and hz60_ready(cfg):
        args.append("--ntsc")  # 60 Hz refresh; the picture stays whole thanks to the engine fix (patch_hz60)
    args += ["--memcard", card(cfg)]
    return args


# Performance and frame settings (Grafis page) -> the engine's environment variables (host/window.cpp, runtime/src/system.cpp,
# runtime/include/ps2/pace.hpp, runtime/src/gs/gpu/gpu.cpp of the engine the player has).
FPS_CAPS = {"": "", "25": "30", "17": "20"}          # launcher choice -> PS2_PACE (refreshes per picture: 30 = every 2nd = 25 fps PAL)
VSYNC = {"": "", "on": "fifo", "off": "immediate"}   # "" = engine default (Mailbox)


def play_env(cfg):
    env = dict(os.environ)
    for key, var in GRAPHICS_ENV.items():
        value = str(cfg.get("gfx_" + key) or "").strip()
        if value:
            env[var] = value
        else:
            env.pop(var, None)
    extra = {
        "PS2_PACE": FPS_CAPS.get(str(cfg.get("fps_cap") or ""), ""),
        "PS2_PRESENT_MODE": VSYNC.get(str(cfg.get("vsync") or ""), ""),
        "PS2_EE_SPEED": str(cfg.get("ee_speed") or "").strip() if str(cfg.get("ee_speed") or "") not in ("", "100") else "",
        "PS2_MIPMAP": "0" if cfg.get("mipmap_off") else "",
        "PS2_QOS": "1" if cfg.get("high_priority", True) else "",
        "PS2_HITCH_LOG": "50" if cfg.get("hitch_log") else "",
        "PS2_WINDOW_TITLE": gdf_paths.GAME_TITLE,
    }
    for var, value in extra.items():
        if value:
            env[var] = value
        else:
            env.pop(var, None)
    try:
        import gdf_pad
        mappings = gdf_pad.env_mappings()
    except Exception:
        mappings = ""
    if mappings:
        env["SDL_GAMECONTROLLERCONFIG"] = mappings
    else:
        env.pop("SDL_GAMECONTROLLERCONFIG", None)
    return env


HIGH_PRIORITY_CLASS = 0x00000080
ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000


def play(cfg):
    args = play_command(cfg)
    flags = 0
    if sys.platform == "win32":
        flags = CREATE_NO_WINDOW | (HIGH_PRIORITY_CLASS if cfg.get("high_priority", True) else 0)
    env = play_env(cfg)
    gdf_config.log("play: %s" % subprocess.list2cmdline(args))
    gdf_config.log("env: " + " ".join("%s=%s" % (k, env[k]) for k in sorted(env)
                                       if k.startswith("PS2_") or k == "SDL_GAMECONTROLLERCONFIG" and env[k]))
    return subprocess.Popen(args, cwd=game_dir(cfg), env=env, creationflags=flags,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _close_windows(pid):
    """Ask every top-level window of `pid` to close (WM_CLOSE), as the window's X button does. Windows only."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []
    proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def each(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True
    user32.EnumWindows(proc_type(each), 0)
    for hwnd in found:
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    return len(found)


def stop(proc, wait=10.0):
    """Stops a running game the gentle way first (close its window, so it writes the memory card and its log), then for sure."""
    if proc is None or proc.poll() is not None:
        return "done"
    asked = 0
    if sys.platform == "win32":
        try:
            asked = _close_windows(proc.pid)
        except Exception as e:
            gdf_config.log("stop: close window failed: %s" % e)
    else:
        proc.terminate()
        asked = 1
    if asked:
        try:
            proc.wait(wait)
            return "closed"
        except subprocess.TimeoutExpired:
            pass
    proc.kill()
    try:
        proc.wait(5)
    except subprocess.TimeoutExpired:
        pass
    return "killed"


def recorded_count(cfg):
    """Vector programs the game recorded since the last build: what "Make it faster" would compile (app.ps1 Get-RecordedCount)."""
    since = os.path.getmtime(exe(cfg)) if os.path.isfile(exe(cfg)) else 0
    count = 0
    for sub in ("vu1", "vu0"):
        for f in glob.glob(os.path.join(game_dir(cfg), sub, "*.bin")):
            if os.path.getmtime(f) > since:
                count += 1
    return count


def sdl_dll(cfg):
    """The SDL2.dll the game program uses (next to ps2run.exe), for the controller page."""
    return os.path.join(os.path.dirname(exe(cfg)), "SDL2.dll")


# ---- logs and the last session ------------------------------------------------------------------------
def game_logs(cfg):
    out = []
    for folder in (os.path.join(game_dir(cfg), "logs"), os.path.join(tempfile.gettempdir(), "ps2run-logs")):
        out += glob.glob(os.path.join(folder, "ps2run_*.log"))
    return sorted(out, key=os.path.getmtime, reverse=True)


def logs(cfg):
    found = {}
    runs = game_logs(cfg)
    if runs:
        found["game (terakhir)"] = runs[0]
    for name in ("engine-port.log", "engine-setup.log", "engine-tools.log"):
        found[name] = os.path.join(gdf_paths.user_dir(), "logs", name)
    found["build.log (app engine)"] = os.path.join(game_dir(cfg), "build.log")
    found["launcher.log"] = gdf_paths.user_file("launcher.log")
    for run in runs[1:6]:
        found[os.path.basename(run)] = run
    return found


def tail(path, lines=400):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-lines:])
    except OSError:
        return ""


def last_session(cfg):
    """What the newest ps2run log says: frames, seconds, pictures per refresh, sound, why it stopped, the GPU."""
    runs = game_logs(cfg)
    if not runs:
        return {}
    text = tail(runs[0], 4000)
    out = {"log": runs[0]}
    m = re.findall(r"\[ee\] stopped after (\d+) frames, \d+ cycles: (.+)", text)
    if m:
        out["frames"], out["reason"] = int(m[-1][0]), m[-1][1].strip()
    m = re.search(r"\[audio\] the device got ([\d.]+) s of sound in ([\d.]+) s; the queue ran dry (\d+) times", text)
    if m:
        out["seconds"], out["dry"] = float(m.group(2)), int(m.group(3))
    m = re.search(r"\[pace\] (\d+) new pictures in (\d+) refreshes", text)
    if m:
        out["pictures"], out["refreshes"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"\[gpu\] (.+?) \(\) on (.+)", text) or re.search(r"\[gpu\] (.+?) on (Direct3D 12|Vulkan|Metal)", text)
    if m:
        out["gpu"] = "%s, %s" % (m.group(1).strip(), m.group(2).strip())
    if "seconds" in out and out.get("pictures"):
        out["fps"] = out["pictures"] / out["seconds"] if out["seconds"] else 0.0
    if "seconds" in out and out.get("refreshes"):
        out["hz"] = out["refreshes"] / out["seconds"] if out["seconds"] else 0.0
    return out


# ---- keys.ini settings the launcher shows ---------------------------------------------------------------
LOOKS = ["sharp_edges", "sharp", "crisp", "crisp_edges", "soft", "soft_edges"]


def read_key_setting(cfg, name):
    try:
        for line in open(keys_ini(cfg), encoding="utf-8", errors="replace"):
            m = re.match(r"^\s*%s\s*=\s*(\S+)" % re.escape(name), line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return ""


def write_key_setting(cfg, name, value):
    """Change 'name = value' in keys.ini (uncommenting '# name = ...'). The file is written by the game on its first
    start; before that there is nothing to change and the setting waits in launcher.json."""
    path = keys_ini(cfg)
    if not os.path.isfile(path):
        return False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    pat = re.compile(r"^\s*#?\s*%s\s*=" % re.escape(name))
    for i, line in enumerate(lines):
        if pat.match(line):
            lines[i] = "%s = %s\n" % (name, value)
            break
    else:
        lines.append("%s = %s\n" % (name, value))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.writelines(lines)
    return True


def open_in_explorer(path):
    if path and os.path.exists(path) and sys.platform == "win32":
        os.startfile(path)
