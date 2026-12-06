# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Game controllers for the GDF launcher: list them, learn a button layout, test it.

The game (ps2-native-recomp) reads controllers through SDL2's game controller layer with a fixed PS2 layout
(host/window.cpp: A = Cross, B = Circle, X = Square, Y = Triangle, shoulders L1/R1, triggers L2/R2, Back = Select ...).
Which physical button is "A" comes from SDL's button layouts, and SDL takes extra layouts from the environment variable
SDL_GAMECONTROLLERCONFIG (the engine says so next to its gamecontrollerdb.txt). So the launcher changes a controller's
layout without touching the engine: it learns which physical control the player presses for each PS2 button (through the
same SDL2.dll the game uses, so the controller's GUID is the one the game sees), writes an SDL layout line for that
controller's GUID, and gives it to the game in SDL_GAMECONTROLLERCONFIG when it starts (gdf_engine.play_env).
This also makes a generic USB pad that SDL does not know (DragonRise and similar) work in the game.
"""

import ctypes
import json
import os
import time

import gdf_paths

SDL_INIT_JOYSTICK = 0x00000200
SDL_INIT_GAMECONTROLLER = 0x00002000

# (SDL layout name, label, kind): the PS2 controller in the order the player is asked for it
STEPS = [
    ("a", ("Silang ✕", "Cross ✕"), "button"), ("b", ("Bulat ○", "Circle ○"), "button"),
    ("x", ("Kotak □", "Square □"), "button"), ("y", ("Segitiga △", "Triangle △"), "button"),
    ("leftshoulder", "L1", "button"), ("rightshoulder", "R1", "button"),
    ("lefttrigger", "L2", "button"), ("righttrigger", "R2", "button"),
    ("back", "Select", "button"), ("start", "Start", "button"),
    ("leftstick", ("L3 (tekan stik kiri)", "L3 (press the left stick)"), "button"),
    ("rightstick", ("R3 (tekan stik kanan)", "R3 (press the right stick)"), "button"),
    ("dpup", ("D-pad ATAS", "D-pad UP"), "button"), ("dpdown", ("D-pad BAWAH", "D-pad DOWN"), "button"),
    ("dpleft", ("D-pad KIRI", "D-pad LEFT"), "button"), ("dpright", ("D-pad KANAN", "D-pad RIGHT"), "button"),
    ("leftx", ("Stik KIRI: dorong ke KANAN", "LEFT stick: push RIGHT"), "axis"),
    ("lefty", ("Stik KIRI: dorong ke BAWAH", "LEFT stick: push DOWN"), "axis"),
    ("rightx", ("Stik KANAN: dorong ke KANAN", "RIGHT stick: push RIGHT"), "axis"),
    ("righty", ("Stik KANAN: dorong ke BAWAH", "RIGHT stick: push DOWN"), "axis"),
]
_LABELS = {k: lab for k, lab, _ in STEPS}


def label(key):
    """The name of a PS2 control in the language in use."""
    from gdf_i18n import tr
    return tr(_LABELS.get(key, key))


# SDL_GameControllerButton / SDL_GameControllerAxis numbers -> PS2 names, for the test view
GC_BUTTONS = [(0, "✕"), (1, "○"), (2, "□"), (3, "△"), (4, "Select"), (6, "Start"), (7, "L3"), (8, "R3"), (9, "L1"),
              (10, "R1"), (11, "↑"), (12, "↓"), (13, "←"), (14, "→")]
GC_AXES = [(0, "LX"), (1, "LY"), (2, "RX"), (3, "RY"), (4, "L2"), (5, "R2")]

PRESS = 16000       # how far an axis must move from rest to count
REST = 8000         # back within this of its rest = released


def store_path():
    return gdf_paths.user_file("pad_mappings.json")


def load_store():
    try:
        with open(store_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_store(data):
    path = store_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def env_mappings():
    """The layout lines for SDL_GAMECONTROLLERCONFIG, one per controller the player set up."""
    lines = [v.get("mapping", "") for v in load_store().values() if isinstance(v, dict) and v.get("enabled", True)]
    return "\n".join(line for line in lines if line)


def make_mapping(guid, name, assign):
    name = "".join(c for c in name if c not in ",\r\n").strip() or "Controller"
    parts = ["%s:%s" % (k, assign[k]) for k, _, _ in STEPS if assign.get(k)]
    return "%s,%s,%s," % (guid, name, ",".join(parts))


def parse_mapping(mapping):
    """{layout name: element} of an SDL layout line."""
    out = {}
    for part in mapping.split(",")[2:]:
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip()] = v.strip()
    return out


# ---- learning (pure: works on snapshots, tested without SDL) ------------------------------------------------------
def snapshot_released(state, rest):
    buttons, axes, hats = state
    return (not any(buttons) and not any(hats)
            and all(abs(a - r) < REST for a, r in zip(axes, rest[1])))


def detect(state, rest, kind, used=()):
    """The SDL layout element the player is pressing now, compared with the controller at rest, or None.
    kind 'button': a button (bN), a hat direction (hN.M) or an axis moved away from rest (+aN / -aN, or aN for a trigger that
    rests at one end); kind 'axis': an axis pushed far (aN, or aN~ when pushing right/down makes it smaller)."""
    buttons, axes, hats = state
    _, rest_axes, _ = rest
    found = []
    if kind == "button":
        for i, b in enumerate(buttons):
            if b:
                found.append("b%d" % i)
        for i, h in enumerate(hats):
            if h in (1, 2, 4, 8):
                found.append("h%d.%d" % (i, h))
    for i, (v, r) in enumerate(zip(axes, rest_axes)):
        if abs(v - r) < PRESS:
            continue
        if kind == "axis":
            if r <= -24000 or r >= 24000:
                continue  # a trigger, not a stick
            found.append("a%d" % i if v > r else "a%d~" % i)
        elif r <= -24000:
            found.append("a%d" % i)          # a trigger resting at its minimum: the whole axis
        else:
            found.append("+a%d" % i if v > r else "-a%d" % i)
    for f in found:
        if not any(_clash(f, u) for u in used):
            return f
    return None


def _clash(a, b):
    """Two layout elements that use the same control: equal, or a whole axis and a half of it."""
    if a == b:
        return True
    if "a" in a and "a" in b and not a.startswith(("b", "h")) and not b.startswith(("b", "h")):
        na, nb = a.strip("+-~"), b.strip("+-~")
        whole_a, whole_b = a[0] not in "+-", b[0] not in "+-"
        return na == nb and (whole_a or whole_b)
    return False


# ---- SDL ------------------------------------------------------------------------------------------------------------
class GUID(ctypes.Structure):
    _fields_ = [("data", ctypes.c_uint8 * 16)]


class SDL:
    """SDL2's joystick and game controller functions, from the game's own SDL2.dll."""

    def __init__(self, dll):
        if os.name == "nt" and hasattr(os, "add_dll_directory") and os.path.dirname(dll):
            self._dirs = os.add_dll_directory(os.path.dirname(dll))
        self.lib = lib = ctypes.CDLL(dll)
        lib.SDL_Init.argtypes = [ctypes.c_uint32]
        lib.SDL_InitSubSystem.argtypes = [ctypes.c_uint32]
        lib.SDL_QuitSubSystem.argtypes = [ctypes.c_uint32]
        lib.SDL_SetHint.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        lib.SDL_GetError.restype = ctypes.c_char_p
        lib.SDL_JoystickNameForIndex.restype = ctypes.c_char_p
        lib.SDL_JoystickNameForIndex.argtypes = [ctypes.c_int]
        lib.SDL_JoystickGetDeviceGUID.restype = GUID
        lib.SDL_JoystickGetDeviceGUID.argtypes = [ctypes.c_int]
        lib.SDL_JoystickGetGUIDString.argtypes = [GUID, ctypes.c_char_p, ctypes.c_int]
        lib.SDL_IsGameController.argtypes = [ctypes.c_int]
        lib.SDL_GameControllerMappingForGUID.restype = ctypes.c_void_p
        lib.SDL_GameControllerMappingForGUID.argtypes = [GUID]
        lib.SDL_free.argtypes = [ctypes.c_void_p]
        lib.SDL_JoystickOpen.restype = ctypes.c_void_p
        lib.SDL_JoystickOpen.argtypes = [ctypes.c_int]
        lib.SDL_JoystickClose.argtypes = [ctypes.c_void_p]
        for fn in ("SDL_JoystickNumButtons", "SDL_JoystickNumAxes", "SDL_JoystickNumHats"):
            getattr(lib, fn).argtypes = [ctypes.c_void_p]
        lib.SDL_JoystickGetButton.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.SDL_JoystickGetButton.restype = ctypes.c_uint8
        lib.SDL_JoystickGetAxis.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.SDL_JoystickGetAxis.restype = ctypes.c_int16
        lib.SDL_JoystickGetHat.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.SDL_JoystickGetHat.restype = ctypes.c_uint8
        lib.SDL_GameControllerAddMapping.argtypes = [ctypes.c_char_p]
        lib.SDL_GameControllerOpen.restype = ctypes.c_void_p
        lib.SDL_GameControllerOpen.argtypes = [ctypes.c_int]
        lib.SDL_GameControllerClose.argtypes = [ctypes.c_void_p]
        lib.SDL_GameControllerGetButton.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.SDL_GameControllerGetButton.restype = ctypes.c_uint8
        lib.SDL_GameControllerGetAxis.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.SDL_GameControllerGetAxis.restype = ctypes.c_int16
        lib.SDL_SetHint(b"SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS", b"1")
        if lib.SDL_Init(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER) != 0:
            raise OSError("SDL: %s" % lib.SDL_GetError().decode("utf-8", "replace"))
        self.open_joys = {}

    def pump(self):
        self.lib.SDL_PumpEvents()
        self.lib.SDL_JoystickUpdate()
        self.lib.SDL_GameControllerUpdate()

    def devices(self):
        """[(index, name, guid, mapping or "")] of the controllers plugged in now."""
        self.pump()
        out = []
        for i in range(self.lib.SDL_NumJoysticks()):
            name = (self.lib.SDL_JoystickNameForIndex(i) or b"").decode("utf-8", "replace")
            guid = self.lib.SDL_JoystickGetDeviceGUID(i)
            buf = ctypes.create_string_buffer(64)
            self.lib.SDL_JoystickGetGUIDString(guid, buf, 64)
            mapping = ""
            ptr = self.lib.SDL_GameControllerMappingForGUID(guid)
            if ptr:
                mapping = ctypes.string_at(ptr).decode("utf-8", "replace")
                self.lib.SDL_free(ptr)
            out.append((i, name, buf.value.decode(), mapping))
        return out

    def open(self, index):
        joy = self.lib.SDL_JoystickOpen(index)
        if not joy:
            raise OSError("SDL: %s" % self.lib.SDL_GetError().decode("utf-8", "replace"))
        return joy

    def state(self, joy):
        lib = self.lib
        return ([lib.SDL_JoystickGetButton(joy, i) for i in range(max(0, lib.SDL_JoystickNumButtons(joy)))],
                [lib.SDL_JoystickGetAxis(joy, i) for i in range(max(0, lib.SDL_JoystickNumAxes(joy)))],
                [lib.SDL_JoystickGetHat(joy, i) for i in range(max(0, lib.SDL_JoystickNumHats(joy)))])

    def close(self, joy):
        if joy:
            self.lib.SDL_JoystickClose(joy)

    def add_mapping(self, mapping):
        return self.lib.SDL_GameControllerAddMapping(mapping.encode("utf-8"))

    def open_controller(self, index):
        return self.lib.SDL_GameControllerOpen(index)

    def controller_pressed(self, gc):
        """PS2 names of what the game would see pressed on this controller now."""
        lib = self.lib
        out = [name for b, name in GC_BUTTONS if lib.SDL_GameControllerGetButton(gc, b)]
        for a, name in GC_AXES:
            v = lib.SDL_GameControllerGetAxis(gc, a)
            if a >= 4:
                if v > PRESS:
                    out.append(name)
            elif abs(v) > PRESS:
                out.append(name + ("+" if v > 0 else "-"))
        return out

    def close_controller(self, gc):
        if gc:
            self.lib.SDL_GameControllerClose(gc)

    def quit(self):
        self.lib.SDL_QuitSubSystem(SDL_INIT_JOYSTICK | SDL_INIT_GAMECONTROLLER)


_sdl = None


def sdl(dll):
    """One SDL for the launcher (SDL_Init once per process)."""
    global _sdl
    if _sdl is None:
        if not os.path.isfile(dll):
            raise OSError("SDL2.dll belum ada (%s). Siapkan game dulu." % dll)
        _sdl = SDL(dll)
    return _sdl


def release():
    """Lets go of every controller (before the game starts, so it can open them all)."""
    global _sdl
    if _sdl is not None:
        try:
            _sdl.quit()
        except Exception:
            pass
        _sdl = None


def remember(guid, name, assign):
    data = load_store()
    data[guid] = {"name": name, "mapping": make_mapping(guid, name, assign), "assign": assign,
                  "when": time.strftime("%Y-%m-%d %H:%M"), "enabled": True}
    save_store(data)
    return data[guid]["mapping"]


def forget(guid):
    data = load_store()
    if data.pop(guid, None) is not None:
        save_store(data)
        return True
    return False


# ---- reading layout elements (the manual editor) ------------------------------------------------------------------
HAT_ARROWS = {1: "↑", 2: "→", 4: "↓", 8: "←"}


def describe(element):
    """'b3' -> 'Tombol 3', 'h0.1' -> 'Hat 0 ↑', '+a2' -> 'Axis 2 +', 'a0~' -> 'Axis 0 (balik)'."""
    from gdf_i18n import tr
    if not element:
        return "-"
    if element.startswith("b"):
        return tr(("Tombol %s", "Button %s")) % element[1:]
    if element.startswith("h") and "." in element:
        hat, value = element[1:].split(".", 1)
        return "Hat %s %s" % (hat, HAT_ARROWS.get(int(value) if value.isdigit() else 0, value))
    if element[0] in "+-":
        return "Axis %s %s" % (element[2:].rstrip("~"), "+" if element[0] == "+" else "−")
    if element.startswith("a"):
        return "Axis %s%s" % (element[1:].rstrip("~"), tr((" (balik)", " (inverted)")) if element.endswith("~") else "")
    return element


def axis_value(element, state):
    """-1..1 for a stick element ('a0', 'a0~') in a raw state, 0 when it is not an axis."""
    if not element or not element.startswith("a"):
        return 0.0
    try:
        n = int(element[1:].rstrip("~"))
        v = state[1][n] / 32767.0
    except (ValueError, IndexError):
        return 0.0
    return -v if element.endswith("~") else v


def active(element, state, rest):
    """Whether the physical control of a layout element is pressed in a raw state."""
    if not element:
        return False
    buttons, axes, hats = state
    try:
        if element.startswith("b"):
            return bool(buttons[int(element[1:])])
        if element.startswith("h"):
            hat, value = element[1:].split(".", 1)
            return bool(hats[int(hat)] & int(value))
        sign = element[0] if element[0] in "+-" else ""
        n = int(element.lstrip("+-a").rstrip("~"))
        v, r = axes[n], rest[1][n]
        if sign == "+":
            return v - r > PRESS
        if sign == "-":
            return r - v > PRESS
        return abs(v - r) > PRESS
    except (ValueError, IndexError):
        return False


def assign_from_mapping(mapping):
    """The editor's {layout name: element} from an SDL layout line, only the PS2 controls."""
    parsed = parse_mapping(mapping) if mapping else {}
    return {k: parsed[k] for k, _, _ in STEPS if parsed.get(k)}
