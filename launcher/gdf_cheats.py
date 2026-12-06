# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Cheats for Global Defence Force PAL (SLES-54464), as PCSX2 patch lines.

ps2-native-recomp translates the game's code once, so a cheat that changes an instruction has to be in the program before it
is translated: the launcher writes the cheats that are on into user\\cheats.pnach and builds the game again with
port.sh --pnach (a minute or so). port.sh puts code changes into a patched copy of the program and writes changes to data
(values in RAM that PCSX2 writes every frame) to games\\gdf\\patches.txt, which the game applies while it runs.

Built-in cheats come from gamehacking.org (game 110910, CodeBreaker v7+ raw codes by nolberto82); every one was checked
against the instruction it replaces in SLES_544.64 (ORIGINAL below), so a different disc version is refused.
"""

import hashlib
import json
import os
import re

import gdf_paths

# id -> (name (id, en), description (id, en), credit, [(address, new word, original word)])
BUILTIN = {
    "invincible": (("Kebal (Invincibility)", "Invincibility"),
                   ("Pemain tidak berkurang darah.", "The player takes no damage."),
                   "nolberto82 (gamehacking.org)",
                   [(0x1F3BC4, 0x00000000, 0x45010014), (0x1F3C08, 0x100001E8, 0x45010127)]),
    "no_reload": (("Tanpa reload (No Reload)", "No Reload"),
                  ("Amunisi tidak berkurang, senjata tidak perlu reload.", "Ammo never runs down, no reloading."),
                  "nolberto82 (gamehacking.org)",
                  [(0x1A6B98, 0x8EA200C4, 0xAEA200C4)]),
}


def store_path():
    return gdf_paths.user_file("cheats.json")


def pnach_path():
    return gdf_paths.user_file("cheats.pnach")


def load():
    try:
        with open(store_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    data.setdefault("on", [])
    data.setdefault("custom", [])
    return data


def save(data):
    tmp = store_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, store_path())


class CodeError(ValueError):
    pass


SIZES = {0: "byte", 1: "short", 2: "word"}


def parse_codes(text):
    """Patch lines from what a player pastes: PCSX2 lines (patch=1,EE,0012ABCD,word,00000000) or raw (unencrypted)
    CodeBreaker / Action Replay lines 'TAAAAAAA VVVVVVVV' with T = 0 (8-bit), 1 (16-bit) or 2 (32-bit write)."""
    out = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("//", "#", ";")):
            continue
        if line.lower().startswith("patch="):
            parts = [p.strip() for p in line.split("=", 1)[1].split(",")]
            if len(parts) < 5 or parts[1].upper() != "EE":
                raise CodeError("Baris %d: format pnach harus patch=1,EE,ALAMAT,word,NILAI" % n)
            out.append("patch=%s" % ",".join(parts[:5]))
            continue
        m = re.fullmatch(r"([0-9A-Fa-f]{8})[\s:]+([0-9A-Fa-f]{8})", line)
        if not m:
            raise CodeError("Baris %d tidak dikenali: %s" % (n, line))
        code, value = int(m.group(1), 16), int(m.group(2), 16)
        kind, address = code >> 28, code & 0x0FFFFFFF
        if kind not in SIZES:
            raise CodeError("Baris %d: tipe kode %X belum didukung (cuma 0, 1, 2 = tulis 8/16/32-bit). Kode yang "
                            "terenkripsi (CodeBreaker/GameShark biasa) harus didekripsi dulu ke format raw." % (n, kind))
        mask = {0: 0xFF, 1: 0xFFFF, 2: 0xFFFFFFFF}[kind]
        out.append("patch=1,EE,%08X,%s,%08X" % (address, SIZES[kind], value & mask))
    if not out:
        raise CodeError("Belum ada kode.")
    return out


def builtin_lines(key):
    return ["patch=1,EE,%08X,word,%08X" % (address, new) for address, new, _ in BUILTIN[key][3]]


def check_builtin(elf_path):
    """Built-in cheats whose original instructions are not in this program (another disc version): {id: reason}."""
    import struct
    bad = {}
    try:
        with open(elf_path, "rb") as f:
            elf = f.read()
        phoff, = struct.unpack_from("<I", elf, 28)
        phnum, = struct.unpack_from("<H", elf, 44)
        segs = [struct.unpack_from("<6I", elf, phoff + i * 32) for i in range(phnum)]
    except (OSError, struct.error) as e:
        return {k: str(e) for k in BUILTIN}

    def word(address):
        for kind, offset, vaddr, _, filesz, _ in segs:
            if kind == 1 and vaddr <= address < vaddr + filesz:
                return struct.unpack_from("<I", elf, offset + address - vaddr)[0]
        return None
    for key, (_, _, _, codes) in BUILTIN.items():
        for address, _, original in codes:
            if word(address) != original:
                bad[key] = "%08X: %s" % (address, "?" if word(address) is None else "%08X" % word(address))
    return bad


def enabled(data=None):
    """[(title, lines)] of the cheats that are on."""
    data = data or load()
    out = []
    for key in BUILTIN:
        if key in data["on"]:
            out.append((BUILTIN[key][0][0], builtin_lines(key)))
    for c in data["custom"]:
        if c.get("on"):
            try:
                out.append((c.get("name") or "Custom", parse_codes(c.get("codes", ""))))
            except CodeError:
                pass
    return out


def signature(data=None):
    """A short fingerprint of the cheats that are on (what app.json records after a build)."""
    lines = [line for _, ls in enabled(data) for line in ls]
    return hashlib.sha1("\n".join(lines).encode()).hexdigest()[:12] if lines else ""


# Widescreen 16:9 from PCSX2's patch file SLES-54464_DD35AC9F.pnach (pcsx2_patches): the X field of view of the 3D
# camera, the immediate of "lui v1, 0x3F80" at 0x136434 (1.0) becomes 0x3F40 (0.75). The engine then shows the picture 16:9
# (port.sh sees gsaspectratio=16:9 and plays with --widescreen).
WIDESCREEN_SECTION = "Widescreen 16:9"
WIDESCREEN = (0x136434, 0x3F40, 0x3C033F80)
WIDESCREEN_CREDIT = "Yourgrandma, Aced14 (PCSX2 patches)"


def widescreen_ok(elf_path):
    """Whether the widescreen patch fits this program (the instruction it changes is there)."""
    import struct
    try:
        with open(elf_path, "rb") as f:
            elf = f.read()
        phoff, = struct.unpack_from("<I", elf, 28)
        phnum, = struct.unpack_from("<H", elf, 44)
        for i in range(phnum):
            kind, offset, vaddr, _, filesz, _ = struct.unpack_from("<6I", elf, phoff + i * 32)
            if kind == 1 and vaddr <= WIDESCREEN[0] < vaddr + filesz:
                return struct.unpack_from("<I", elf, offset + WIDESCREEN[0] - vaddr)[0] == WIDESCREEN[2]
    except (OSError, struct.error):
        pass
    return False


def write_pnach(data=None, widescreen=False):
    """Writes user\\cheats.pnach for the cheats that are on (and the widescreen patch under its own section) and returns its
    path, or "" when there is nothing to patch."""
    items = enabled(data)
    if not items and not widescreen:
        return ""
    text = ["gametitle=%s (PAL) [%s] - GDF Native Launcher cheats" % (gdf_paths.GAME_TITLE, gdf_paths.GAME_SERIAL), ""]
    for title, lines in items:
        text.append("comment=%s" % title)
        text += lines
        text.append("")
    if widescreen:
        text += ["[%s]" % WIDESCREEN_SECTION, "gsaspectratio=16:9", "description=Widescreen hack by %s" % WIDESCREEN_CREDIT,
                 "patch=1,EE,1%07X,extended,%08X" % (WIDESCREEN[0], WIDESCREEN[1]), ""]
    with open(pnach_path(), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(text))
    return pnach_path()
