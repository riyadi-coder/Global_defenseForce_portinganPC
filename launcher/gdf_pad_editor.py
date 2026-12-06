# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Manual gamepad layout editor (in the spirit of RPCS3's and Dolphin's pad settings): every PS2 control in a group box
around a drawn controller; click a binding and press the control within 5 seconds, right-click to clear it. The drawing and
the bindings light up live while the player presses things, so a wrong binding shows at once."""

import tkinter as tk
from tkinter import ttk

import gdf_pad
from gdf_i18n import t, tr
from gdf_theme import ACCENT, BAD, BG, MUTED, PANEL, PANEL2, TEXT, WARN

FONT = "Segoe UI"
CAPTURE_SECONDS = 5

# group title, side, [(layout name, short label)]
_X, _Y = ("X (kanan +)", "X (right +)"), ("Y (bawah +)", "Y (down +)")
GROUPS = [
    ("D-PAD", "left", [("dpup", ("Atas", "Up")), ("dpdown", ("Bawah", "Down")), ("dpleft", ("Kiri", "Left")),
                       ("dpright", ("Kanan", "Right"))]),
    (("STIK KIRI", "LEFT STICK"), "left", [("leftx", _X), ("lefty", _Y)]),
    (("BAHU KIRI", "LEFT SHOULDER"), "left", [("leftshoulder", "L1"), ("lefttrigger", "L2"), ("leftstick", "L3")]),
    (("TOMBOL", "BUTTONS"), "right", [("a", ("✕ Silang", "✕ Cross")), ("b", ("○ Bulat", "○ Circle")),
                                     ("x", ("□ Kotak", "□ Square")), ("y", ("△ Segitiga", "△ Triangle"))]),
    (("STIK KANAN", "RIGHT STICK"), "right", [("rightx", _X), ("righty", _Y)]),
    (("BAHU KANAN", "RIGHT SHOULDER"), "right", [("rightshoulder", "R1"), ("righttrigger", "R2"), ("rightstick", "R3")]),
]
SYSTEM = [("back", "Select"), ("start", "Start")]
KIND = {k: kind for k, _, kind in gdf_pad.STEPS}

BODY = "#2a2340"
BODY_EDGE = "#4d4170"
PART = "#3a3058"


class PadEditor(tk.Toplevel):
    def __init__(self, parent, sdl, dev, assign, on_saved=None, on_wizard=None):
        super().__init__(parent)
        self.sdl = sdl
        self.dev = dev
        self.index, self.name, self.guid, _ = dev
        self.assign = dict(assign)
        self.start_assign = dict(assign)
        self.on_saved = on_saved
        self.on_wizard = on_wizard
        self.capture_key = None
        self.capture_until = 0.0
        self.wait_release = False
        self.closed = False
        self.title(t("pe_title") % self.name)
        self.configure(bg=BG)
        self.geometry("1160x700")
        self.minsize(1040, 660)
        self.transient(parent.winfo_toplevel())
        self.joy = sdl.open(self.index)
        sdl.pump()
        self.rest = sdl.state(self.joy)
        self.bind_buttons = {}
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.cancel_capture())
        self.after(30, self._poll)

    # ---- layout ------------------------------------------------------------------------------------------------
    def _build(self):
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=18, pady=(14, 4))
        tk.Label(head, text=self.name, bg=BG, fg=ACCENT, font=(FONT + " Semibold", 15)).pack(side="left")
        tk.Label(head, text="  GUID %s" % self.guid, bg=BG, fg=MUTED, font=(FONT, 8)).pack(side="left", pady=(6, 0))
        self.status = tk.Label(self, text=t("pe_intro"), bg=BG, fg=MUTED, font=(FONT, 10), anchor="w")
        self.status.pack(fill="x", padx=18)

        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=8)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="y")
        center = tk.Frame(body, bg=BG)
        center.pack(side="left", fill="both", expand=True, padx=10)
        right = tk.Frame(body, bg=BG)
        right.pack(side="right", fill="y")
        for title, side, items in GROUPS:
            self._group(left if side == "left" else right, title, items)

        self.canvas = tk.Canvas(center, width=460, height=330, bg=BG, highlightthickness=0)
        self.canvas.pack(pady=(4, 0))
        self._draw_pad()
        system = tk.Frame(center, bg=BG)
        system.pack(pady=(4, 0))
        self._group(system, ("SISTEM", "SYSTEM"), SYSTEM, horizontal=True)
        self.invert = {}
        inv = tk.Frame(center, bg=BG)
        inv.pack(pady=(6, 0))
        tk.Label(inv, text=t("pe_invert"), bg=BG, fg=MUTED, font=(FONT, 9)).pack(side="left", padx=(0, 6))
        for key, text in (("leftx", "L-X"), ("lefty", "L-Y"), ("rightx", "R-X"), ("righty", "R-Y")):
            var = tk.BooleanVar(value=self.assign.get(key, "").endswith("~"))
            cb = tk.Checkbutton(inv, text=text, variable=var, command=lambda k=key: self.toggle_invert(k), bg=BG, fg=TEXT,
                                selectcolor=PANEL2, activebackground=BG, activeforeground=TEXT, font=(FONT, 9))
            cb.pack(side="left", padx=4)
            self.invert[key] = var

        foot = tk.Frame(self, bg=BG)
        foot.pack(fill="x", padx=18, pady=(0, 14))
        ttk.Button(foot, text=t("ctl_save"), style="Accent2.TButton", command=self.save).pack(side="left")
        ttk.Button(foot, text=t("pe_revert"), command=self.revert).pack(side="left", padx=6)
        ttk.Button(foot, text=t("pe_wizard"), command=self.wizard).pack(side="left")
        ttk.Button(foot, text=t("pe_close"), command=self.close).pack(side="right")
        self.dirty_label = tk.Label(foot, text="", bg=BG, fg=WARN, font=(FONT, 10))
        self.dirty_label.pack(side="left", padx=14)

    def _group(self, parent, title, items, horizontal=False):
        box = tk.Frame(parent, bg=PANEL, highlightbackground=PANEL2, highlightthickness=1)
        box.pack(side="left" if horizontal else "top", fill="x", pady=5, padx=4)
        tk.Label(box, text=tr(title), bg=PANEL, fg=ACCENT, font=(FONT + " Semibold", 9)).grid(row=0, column=0, columnspan=4,
                                                                                         sticky="w", padx=10, pady=(6, 2))
        for i, (key, label) in enumerate(items):
            row, col = (1, i * 2) if horizontal else (i + 1, 0)
            tk.Label(box, text=tr(label), bg=PANEL, fg=TEXT, font=(FONT, 10), width=11 if not horizontal else 6,
                     anchor="w").grid(row=row, column=col, sticky="w", padx=(10, 4), pady=3)
            b = tk.Button(box, text="", width=13, relief="flat", bd=0, bg=PANEL2, fg=TEXT, activebackground="#3a3058",
                          activeforeground=TEXT, font=(FONT + " Semibold", 10), cursor="hand2",
                          command=lambda k=key: self.start_capture(k))
            b.grid(row=row, column=col + 1, sticky="w", padx=(0, 10), pady=3, ipady=3)
            b.bind("<Button-3>", lambda e, k=key: self.clear(k))
            self.bind_buttons[key] = b
            self._show(key)

    def _draw_pad(self):
        c = self.canvas
        self.shapes = {}
        # shoulders (drawn first, behind the body)
        for key, box, text in (("lefttrigger", (78, 22, 168, 44), "L2"), ("leftshoulder", (70, 48, 176, 70), "L1"),
                               ("righttrigger", (292, 22, 382, 44), "R2"), ("rightshoulder", (284, 48, 390, 70), "R1")):
            self.shapes[key] = c.create_rectangle(*box, fill=PART, outline=BODY_EDGE, width=1)
            c.create_text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, text=text, fill=TEXT, font=(FONT + " Semibold", 9))
        # body: a generic gamepad outline
        pts = [110, 66, 350, 66, 398, 84, 428, 160, 446, 262, 418, 312, 372, 312, 330, 244, 130, 244, 88, 312, 42, 312,
               14, 262, 32, 160, 62, 84]
        c.create_polygon(*pts, smooth=True, fill=BODY, outline=BODY_EDGE, width=2)
        # D-pad
        cx, cy, a, w = 110, 140, 22, 15
        for key, box, glyph in (("dpup", (cx - w / 2, cy - a - w / 2, cx + w / 2, cy - w / 2), "▲"),
                                ("dpdown", (cx - w / 2, cy + w / 2, cx + w / 2, cy + a + w / 2), "▼"),
                                ("dpleft", (cx - a - w / 2, cy - w / 2, cx - w / 2, cy + w / 2), "◀"),
                                ("dpright", (cx + w / 2, cy - w / 2, cx + a + w / 2, cy + w / 2), "▶")):
            self.shapes[key] = c.create_rectangle(*box, fill=PART, outline=BODY_EDGE)
            c.create_text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2, text=glyph, fill=MUTED, font=(FONT, 7))
        c.create_rectangle(cx - w / 2, cy - w / 2, cx + w / 2, cy + w / 2, fill=PART, outline=PART)
        # face buttons, symbols in their PS2 colours
        fx, fy, d, r = 350, 140, 30, 15
        for key, (x, y), glyph, colour in (("y", (fx, fy - d), "△", "#4fd1a5"), ("b", (fx + d, fy), "○", "#e0604f"),
                                           ("a", (fx, fy + d), "✕", "#7fa8e8"), ("x", (fx - d, fy), "□", "#d889c6")):
            self.shapes[key] = c.create_oval(x - r, y - r, x + r, y + r, fill=PART, outline=BODY_EDGE, width=1)
            c.create_text(x, y, text=glyph, fill=colour, font=(FONT + " Symbol", 12, "bold"))
        # Select / Start
        for key, x, text in (("back", 196, "SELECT"), ("start", 264, "START")):
            self.shapes[key] = c.create_rectangle(x - 22, 134, x + 22, 146, fill=PART, outline=BODY_EDGE)
            c.create_text(x, 158, text=text, fill=MUTED, font=(FONT, 7))
        # sticks: a ring (L3/R3 light it) and a dot that follows the stick
        self.sticks = {}
        for side, (x, y) in (("left", (172, 206)), ("right", (288, 206))):
            ring = c.create_oval(x - 30, y - 30, x + 30, y + 30, fill="#1a1528", outline=BODY_EDGE, width=2)
            dot = c.create_oval(x - 11, y - 11, x + 11, y + 11, fill=PART, outline=MUTED)
            self.shapes[side + "stick"] = ring
            self.sticks[side] = (x, y, dot)
        c.create_text(230, 296, text=t("pe_legend"), fill=MUTED, font=(FONT, 8))

    # ---- bindings ----------------------------------------------------------------------------------------------
    def _show(self, key):
        b = self.bind_buttons.get(key)
        if b is None:
            return
        el = self.assign.get(key, "")
        if key == self.capture_key:
            return
        b.configure(text=gdf_pad.describe(el), fg=TEXT if el else MUTED, bg=PANEL2)

    def _mark(self):
        changed = self.assign != self.start_assign
        self.dirty_label.configure(text=t("pe_unsaved") if changed else "")

    def start_capture(self, key):
        self.cancel_capture()
        self.capture_key = key
        self.capture_until = self._now() + CAPTURE_SECONDS
        self.wait_release = not gdf_pad.snapshot_released(self.sdl.state(self.joy), self.rest)
        what = t("pe_push") if KIND[key] == "axis" else t("pe_press")
        self.status.configure(text=t("pe_capturing") % (gdf_pad.label(key), what), fg=ACCENT)

    def cancel_capture(self):
        key, self.capture_key = self.capture_key, None
        if key:
            self._show(key)
            self.status.configure(text=t("pe_cancelled"), fg=MUTED)

    def clear(self, key):
        self.assign.pop(key, None)
        self._show(key)
        self._mark()
        self.status.configure(text=t("pe_cleared") % gdf_pad.label(key), fg=MUTED)

    def toggle_invert(self, key):
        el = self.assign.get(key, "")
        if not el.startswith("a"):
            self.invert[key].set(False)
            self.status.configure(text=t("pe_no_axis") % gdf_pad.label(key), fg=BAD)
            return
        base = el.rstrip("~")
        self.assign[key] = base + "~" if self.invert[key].get() else base
        self._show(key)
        self._mark()

    def _take(self, key, element):
        note = ""
        for other, el in list(self.assign.items()):
            if other != key and gdf_pad._clash(element, el):
                old = self.assign.get(key)
                if old:
                    self.assign[other] = old
                else:
                    self.assign.pop(other)
                self._show(other)
                note = t("pe_swapped") % gdf_pad.label(other)
        self.assign[key] = element
        self.capture_key = None
        self._show(key)
        if key in self.invert:
            self.invert[key].set(element.endswith("~"))
        self._mark()
        self.status.configure(text="%s = %s%s" % (gdf_pad.label(key), gdf_pad.describe(element), note), fg=ACCENT)

    @staticmethod
    def _now():
        import time
        return time.monotonic()

    # ---- live view ---------------------------------------------------------------------------------------------
    def _poll(self):
        if self.closed:
            return
        try:
            self.sdl.pump()
            state = self.sdl.state(self.joy)
        except Exception as e:
            self.status.configure(text=t("pe_unplugged") % e, fg=BAD)
            return
        if self.capture_key:
            key = self.capture_key
            left = self.capture_until - self._now()
            if self.wait_release:
                if gdf_pad.snapshot_released(state, self.rest):
                    self.wait_release = False
            else:
                element = gdf_pad.detect(state, self.rest, KIND[key])
                if element:
                    self._take(key, element)
            if self.capture_key:
                if left <= 0:
                    self.cancel_capture()
                    self.status.configure(text=t("pe_timeout"), fg=BAD)
                else:
                    self.bind_buttons[key].configure(text=t("pe_countdown") % (int(left) + 1), bg=ACCENT, fg="#1a1208")
        lit = set()
        for key, el in self.assign.items():
            on = gdf_pad.active(el, state, self.rest) and KIND[key] == "button"
            if on:
                lit.add(key)
            b = self.bind_buttons.get(key)
            if b is not None and key != self.capture_key:
                b.configure(bg="#6b5420" if on else PANEL2)
        for key, shape in self.shapes.items():
            self.canvas.itemconfigure(shape, fill=ACCENT if key in lit else (PART if not key.endswith("stick") else "#1a1528"))
        for side, (x, y, dot) in self.sticks.items():
            vx = gdf_pad.axis_value(self.assign.get(side + "x"), state)
            vy = gdf_pad.axis_value(self.assign.get(side + "y"), state)
            moved = abs(vx) > 0.25 or abs(vy) > 0.25
            self.canvas.coords(dot, x + vx * 19 - 11, y + vy * 19 - 11, x + vx * 19 + 11, y + vy * 19 + 11)
            self.canvas.itemconfigure(dot, fill=ACCENT if moved else PART)
            for axis in ("x", "y"):
                b = self.bind_buttons.get(side + axis)
                if b is not None and side + axis != self.capture_key:
                    v = vx if axis == "x" else vy
                    b.configure(bg="#6b5420" if abs(v) > 0.5 else PANEL2)
        self.after(30, self._poll)

    # ---- actions -----------------------------------------------------------------------------------------------
    def save(self):
        if len(self.assign) < 4:
            self.status.configure(text=t("pe_too_few"), fg=BAD)
            return
        mapping = gdf_pad.remember(self.guid, self.name, self.assign)
        try:
            self.sdl.add_mapping(mapping)
        except Exception:
            pass
        self.start_assign = dict(self.assign)
        self._mark()
        self.status.configure(text="✓ " + t("pe_saved"), fg=ACCENT)
        if self.on_saved:
            self.on_saved(self.name)

    def revert(self):
        self.cancel_capture()
        self.assign = dict(self.start_assign)
        for key in self.bind_buttons:
            self._show(key)
        for key, var in self.invert.items():
            var.set(self.assign.get(key, "").endswith("~"))
        self._mark()

    def wizard(self):
        dev, cb = self.dev, self.on_wizard
        self.close()
        if cb:
            cb(dev)

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.sdl.close(self.joy)
        except Exception:
            pass
        self.destroy()
