# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""The keyboard and mouse layout of the game: games\\gdf\\keys.ini of ps2-native-recomp (host/keymap.cpp).

A line is   name = key, key   ('none' = no key). Key names are SDL's scancode names (the key's place on the keyboard) plus the
mouse names below. The game reads the file again when its window gets the focus back, so changes work at once.
"""

import os
import re

# (keys.ini name, label shown, group); labels are (Indonesian, English), gdf_i18n.tr picks one
_BTN, _SH, _SYS, _DP = ("Tombol", "Buttons"), ("Bahu", "Shoulders"), ("Start / Select", "Start / Select"), ("D-pad", "D-pad")
_LS, _RS = ("Stik kiri", "Left stick"), ("Stik kanan", "Right stick")
ACTIONS = [
    ("cross", ("Silang ✕", "Cross ✕"), _BTN), ("circle", ("Bulat ○", "Circle ○"), _BTN),
    ("square", ("Kotak □", "Square □"), _BTN), ("triangle", ("Segitiga △", "Triangle △"), _BTN),
    ("l1", "L1", _SH), ("r1", "R1", _SH), ("l2", "L2", _SH), ("r2", "R2", _SH),
    ("l3", ("L3 (stik kiri ditekan)", "L3 (left stick press)"), _SH),
    ("r3", ("R3 (stik kanan ditekan)", "R3 (right stick press)"), _SH),
    ("start", "Start", _SYS), ("select", "Select", _SYS),
    ("dpad_up", ("D-pad atas", "D-pad up"), _DP), ("dpad_down", ("D-pad bawah", "D-pad down"), _DP),
    ("dpad_left", ("D-pad kiri", "D-pad left"), _DP), ("dpad_right", ("D-pad kanan", "D-pad right"), _DP),
    ("left_up", ("Stik kiri atas (jalan)", "Left stick up (walk)"), _LS),
    ("left_down", ("Stik kiri bawah", "Left stick down"), _LS),
    ("left_left", ("Stik kiri kiri", "Left stick left"), _LS),
    ("left_right", ("Stik kiri kanan", "Left stick right"), _LS),
    ("right_up", ("Stik kanan atas (kamera)", "Right stick up (camera)"), _RS),
    ("right_down", ("Stik kanan bawah", "Right stick down"), _RS),
    ("right_left", ("Stik kanan kiri", "Right stick left"), _RS),
    ("right_right", ("Stik kanan kanan", "Right stick right"), _RS),
]
NAMES = [a[0] for a in ACTIONS]

DEFAULTS = {
    "dpad_up": ["Up"], "dpad_down": ["Down"], "dpad_left": ["Left"], "dpad_right": ["Right"],
    "left_up": ["W"], "left_down": ["S"], "left_left": ["A"], "left_right": ["D"],
    "right_up": ["I"], "right_down": ["K"], "right_left": ["J"], "right_right": ["L"],
    "cross": ["Space", "Enter", "Keypad Enter"], "circle": ["E", "Middle Mouse"], "square": ["Left Mouse"],
    "triangle": ["Right Mouse"], "l1": ["Left Shift", "Mouse X2"], "r1": ["F"], "l2": ["Q"], "r2": ["R"],
    "l3": ["X"], "r3": ["C"], "start": ["Esc"], "select": ["Tab", "Backspace"],
}

# Ready-made layouts. With mouse_stick = right the mouse moves the right stick (the camera); every key can still be changed.
PRESETS = {
    "default": (("Bawaan engine", "Engine defaults"), dict(DEFAULTS), {"mouse_stick": "off"}),
    "gdf_mouse": (("Keyboard + mouse (mouse = kamera, klik kiri = R1)", "Keyboard + mouse (mouse = camera, left click = R1)"), {
        "dpad_up": ["Up"], "dpad_down": ["Down"], "dpad_left": ["Left"], "dpad_right": ["Right"],
        "left_up": ["W"], "left_down": ["S"], "left_left": ["A"], "left_right": ["D"],
        "right_up": ["I"], "right_down": ["K"], "right_left": ["J"], "right_right": ["L"],
        "cross": ["Space", "Enter"], "circle": ["E"], "square": ["Left Ctrl", "C"], "triangle": ["Q", "Wheel Up"],
        "l1": ["Right Mouse"], "r1": ["Left Mouse"], "l2": ["Z"], "r2": ["R"],
        "l3": ["Left Shift"], "r3": ["Middle Mouse"], "start": ["Esc"], "select": ["Tab", "Backspace"],
    }, {"mouse_stick": "right", "mouse_speed": "1"}),
    "keyboard_only": (("Keyboard saja (tanpa mouse)", "Keyboard only (no mouse)"), {
        "dpad_up": ["Up"], "dpad_down": ["Down"], "dpad_left": ["Left"], "dpad_right": ["Right"],
        "left_up": ["W"], "left_down": ["S"], "left_left": ["A"], "left_right": ["D"],
        "right_up": ["I"], "right_down": ["K"], "right_left": ["J"], "right_right": ["L"],
        "cross": ["Space", "Enter"], "circle": ["E"], "square": ["Q"], "triangle": ["Y"],
        "l1": ["Left Shift"], "r1": ["F", "Right Ctrl"], "l2": ["1"], "r2": ["2"],
        "l3": ["X"], "r3": ["C"], "start": ["Esc"], "select": ["Tab", "Backspace"],
    }, {"mouse_stick": "off"}),
}

RESERVED = {"F1", "F2", "F5", "F8", "F9", "F11"}
MOUSE = ["Left Mouse", "Right Mouse", "Middle Mouse", "Mouse X1", "Mouse X2", "Wheel Up", "Wheel Down"]
MOUSE_STICK = ["off", "left", "right"]

# Windows virtual-key codes (Tk's event.keycode on Windows) -> SDL scancode names
_VK = {0x08: "Backspace", 0x09: "Tab", 0x0D: "Return", 0x13: "Pause", 0x14: "CapsLock", 0x1B: "Escape", 0x20: "Space",
       0x21: "PageUp", 0x22: "PageDown", 0x23: "End", 0x24: "Home", 0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down",
       0x2D: "Insert", 0x2E: "Delete", 0x6A: "Keypad *", 0x6B: "Keypad +", 0x6D: "Keypad -", 0x6E: "Keypad .",
       0x6F: "Keypad /", 0x90: "Numlock", 0x91: "ScrollLock", 0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".",
       0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'"}
for _c in range(0x41, 0x5B):
    _VK[_c] = chr(_c)
for _c in range(0x30, 0x3A):
    _VK[_c] = chr(_c)
for _c in range(10):
    _VK[0x60 + _c] = "Keypad %d" % _c
for _c in range(1, 13):
    _VK[0x6F + _c] = "F%d" % _c

# Tk keysyms that say more than the virtual key (left or right modifier, keypad Enter)
_KEYSYM = {"Shift_L": "Left Shift", "Shift_R": "Right Shift", "Control_L": "Left Ctrl", "Control_R": "Right Ctrl",
           "Alt_L": "Left Alt", "Alt_R": "Right Alt", "Win_L": "Left GUI", "Win_R": "Right GUI", "KP_Enter": "Keypad Enter",
           "Return": "Return", "Escape": "Escape", "space": "Space", "BackSpace": "Backspace", "Tab": "Tab",
           "Up": "Up", "Down": "Down", "Left": "Left", "Right": "Right", "Prior": "PageUp", "Next": "PageDown",
           "Home": "Home", "End": "End", "Insert": "Insert", "Delete": "Delete", "Caps_Lock": "CapsLock",
           "minus": "-", "equal": "=", "bracketleft": "[", "bracketright": "]", "backslash": "\\", "semicolon": ";",
           "apostrophe": "'", "quoteright": "'", "grave": "`", "quoteleft": "`", "comma": ",", "period": ".", "slash": "/"}
for _i in range(10):
    _KEYSYM["KP_%d" % _i] = "Keypad %d" % _i


def key_from_event(event, windows=None):
    """The keys.ini name of a Tk key press, or "" when it is not a key the game can use."""
    if windows is None:
        windows = os.name == "nt"
    sym = getattr(event, "keysym", "") or ""
    if sym in _KEYSYM and (sym in ("Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Win_L", "Win_R",
                                   "KP_Enter") or not windows):
        return _KEYSYM[sym]
    if windows:
        name = _VK.get(getattr(event, "keycode", 0), "")
        if name:
            return name
    if sym in _KEYSYM:
        return _KEYSYM[sym]
    if len(sym) == 1 and sym.isalnum():
        return sym.upper()
    if re.fullmatch(r"F\d{1,2}", sym):
        return sym
    return ""


MOUSE_BUTTONS = {1: "Left Mouse", 2: "Middle Mouse", 3: "Right Mouse", 4: "Mouse X1", 5: "Mouse X2"}


def _squash(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def read(path):
    """{name: [keys]} for every button line in the file, plus the mouse lines (as strings)."""
    out = {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        return out
    for line in lines:
        t = line.strip()
        if not t or t[0] in "#;" or "=" not in t:
            continue
        name, value = t.split("=", 1)
        name = _squash(name)
        for real in NAMES + ["mouse_stick", "mouse_speed", "mouse_invert", "mouse_deadzone", "pace", "scale", "look"]:
            if _squash(real) == name:
                if real in NAMES:
                    keys = [k.strip() for k in value.split(",") if k.strip()]
                    out[real] = [] if [k.lower() for k in keys] == ["none"] else keys
                else:
                    out[real] = value.strip()
    return out


def current(path):
    """The layout in force: the file's lines over the defaults."""
    data = {name: list(DEFAULTS.get(name, [])) for name in NAMES}
    data["mouse_stick"] = "off"
    data["mouse_speed"] = "1"
    data.update(read(path))
    return data


def _set_line(lines, name, text):
    for i, line in enumerate(lines):
        t = line.strip()
        if t and t[0] not in "#;" and "=" in t and _squash(t.split("=", 1)[0]) == _squash(name):
            lines[i] = text
            return
    lines.append(text)


def write(path, values):
    """Writes the given names (buttons: list of keys; mouse lines: strings) into keys.ini, keeping every other line and comment.
    Returns False when the file does not exist yet (the game writes it on its first start)."""
    if not os.path.isfile(path):
        return False
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    for name, value in values.items():
        if name in NAMES:
            keys = ", ".join(value) if value else "none"
            _set_line(lines, name, "%-11s = %s" % (name, keys))
        else:
            _set_line(lines, name, "%s = %s" % (name, value))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(newline.join(lines) + newline)
    os.replace(tmp, path)
    return True


def backup(path):
    if os.path.isfile(path) and not os.path.isfile(path + ".bak"):
        with open(path, "rb") as a, open(path + ".bak", "wb") as b:
            b.write(a.read())


def owner(values, key, skip=None):
    """The button that already has `key` (other than `skip`), or None."""
    for name in NAMES:
        if name != skip and any(_squash(k) == _squash(key) for k in values.get(name, [])):
            return name
    return None


def label(name):
    from gdf_i18n import tr
    for n, lab, _ in ACTIONS:
        if n == name:
            return tr(lab)
    return name


def create(path, values):
    """A keys.ini before the game wrote its own: only our lines (the game fills in the rest from its defaults)."""
    lines = ["# keys.ini: which key or mouse button works which button of the game's controller.",
             "# Written by the GDF Native Launcher; the game adds nothing to an existing file. Delete it for the engine's defaults."]
    for name in NAMES:
        keys = values.get(name, DEFAULTS.get(name, []))
        lines.append("%-11s = %s" % (name, ", ".join(keys) if keys else "none"))
    for name, value in values.items():
        if name not in NAMES:
            lines.append("%s = %s" % (name, value))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
