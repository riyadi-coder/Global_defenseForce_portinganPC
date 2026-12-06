# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""The Controller page: keyboard and mouse (keys.ini) and gamepads (SDL layouts, gdf_pad)."""

import tkinter as tk
from tkinter import messagebox, ttk

import gdf_engine
import gdf_keys
import gdf_pad
import gdf_pad_editor
from gdf_i18n import t, tr
from gdf_theme import ACCENT, BAD, MUTED, PANEL, TEXT


class ControlsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.values = {}
        self.dirty = False
        self.sdl = None
        self.joy = None
        self.gc = None
        self.learn = None
        ttk.Label(self, text=t("nav_controls"), style="H2.TLabel").pack(anchor="w")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, pady=(6, 0))
        self.tabs.add(self._keys_tab(), text=t("ctl_tab_keys"))
        self.tabs.add(self._pad_tab(), text=t("ctl_tab_pad"))
        self.tabs.bind("<<NotebookTabChanged>>", lambda e: self.on_tab())

    # ---- keyboard and mouse ---------------------------------------------------------------------------------
    def _keys_tab(self):
        f = ttk.Frame(self, padding=10)
        ttk.Label(f, text=t("ctl_keys_intro"), style="Muted.TLabel", wraplength=900, justify="left").pack(anchor="w")
        top = ttk.Frame(f)
        top.pack(fill="x", pady=6)
        ttk.Label(top, text=t("preset")).pack(side="left")
        self.preset_var = tk.StringVar()
        names = [tr(v[0]) for v in gdf_keys.PRESETS.values()]
        self.preset_combo = ttk.Combobox(top, textvariable=self.preset_var, values=names, state="readonly", width=48)
        self.preset_combo.pack(side="left", padx=8)
        self.preset_var.set(names[0])
        ttk.Button(top, text=t("ctl_apply_preset"), command=self.apply_preset).pack(side="left")
        top2 = ttk.Frame(f)
        top2.pack(fill="x", pady=(0, 6))
        top = top2
        ttk.Label(top, text=t("ctl_mouse_stick")).pack(side="left")
        self.mstick = tk.StringVar()
        ttk.Combobox(top, textvariable=self.mstick, values=gdf_keys.MOUSE_STICK, state="readonly", width=7).pack(side="left", padx=4)
        ttk.Label(top, text=t("ctl_mouse_speed")).pack(side="left", padx=(10, 0))
        self.mspeed = tk.StringVar()
        ttk.Spinbox(top, from_=0.2, to=5.0, increment=0.1, textvariable=self.mspeed, width=5).pack(side="left", padx=4)
        self.mstick.trace_add("write", lambda *a: self._mark())
        self.mspeed.trace_add("write", lambda *a: self._mark())

        holder = ttk.Frame(f)
        holder.pack(fill="both", expand=True)
        canvas = tk.Canvas(holder, bg=PANEL, highlightthickness=0, height=330)
        bar = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        self.rows = ttk.Frame(canvas, style="Card.TFrame", padding=8)
        self.rows.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.rows, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units")
                        if self.winfo_ismapped() and self.tabs.index("current") == 0 and not self.capturing() else None)
        self.key_labels = {}
        group = None
        r = 0
        for name, label, grp in gdf_keys.ACTIONS:
            if grp != group:
                group = grp
                ttk.Label(self.rows, text=tr(grp).upper(), style="Card.TLabel", foreground=MUTED,
                          font=("Segoe UI", 8, "bold")).grid(row=r, column=0, sticky="w", pady=(8 if r else 0, 2))
                r += 1
            ttk.Label(self.rows, text=tr(label), style="Card.TLabel", width=24).grid(row=r, column=0, sticky="w")
            lab = ttk.Label(self.rows, text="", style="Card.TLabel", foreground=ACCENT, width=30)
            lab.grid(row=r, column=1, sticky="w", padx=6)
            self.key_labels[name] = lab
            ttk.Button(self.rows, text=t("ctl_change"), command=lambda n=name: self.capture(n, False)).grid(row=r, column=2, padx=2, pady=1)
            ttk.Button(self.rows, text=t("ctl_add"), command=lambda n=name: self.capture(n, True)).grid(row=r, column=3, padx=2)
            ttk.Button(self.rows, text=t("ctl_clear"), command=lambda n=name: self.set_keys(n, [])).grid(row=r, column=4, padx=2)
            r += 1
        bottom = ttk.Frame(f)
        bottom.pack(fill="x", pady=(8, 0))
        ttk.Button(bottom, text=t("ctl_save"), style="Accent.TButton", command=self.save_keys).pack(side="left")
        ttk.Button(bottom, text=t("ctl_defaults"), command=self.defaults).pack(side="left", padx=8)
        self.keys_state = ttk.Label(bottom, text="", style="Muted.TLabel")
        self.keys_state.pack(side="left", padx=14)
        self._popup = None
        return f

    def capturing(self):
        return self._popup is not None

    def load_keys(self):
        self.values = gdf_keys.current(gdf_engine.keys_ini(self.app.cfg))
        self.mstick.set(self.values.get("mouse_stick", "off") if self.values.get("mouse_stick") in gdf_keys.MOUSE_STICK else "off")
        self.mspeed.set(self.values.get("mouse_speed", "1") or "1")
        for name in gdf_keys.NAMES:
            self._show(name)
        self.dirty = False
        self.keys_state.configure(text="", foreground=MUTED)

    def _show(self, name):
        keys = self.values.get(name, [])
        self.key_labels[name].configure(text=", ".join(keys) if keys else "-", foreground=ACCENT if keys else MUTED)

    def _mark(self, text=None):
        self.dirty = True
        self.keys_state.configure(text=text or t("ctl_unsaved"), foreground=TEXT)

    def set_keys(self, name, keys, note=None):
        self.values[name] = keys
        self._show(name)
        self._mark(note)

    def capture(self, name, add):
        if self._popup:
            return
        top = tk.Toplevel(self)
        top.title(gdf_keys.label(name))
        top.configure(bg=PANEL)
        top.transient(self.winfo_toplevel())
        top.geometry("+%d+%d" % (self.winfo_rootx() + 200, self.winfo_rooty() + 150))
        msg = tk.Label(top, text=t("ctl_press_key") % gdf_keys.label(name), bg=PANEL, fg=TEXT, font=("Segoe UI", 13),
                       padx=40, pady=30, justify="center")
        msg.pack(fill="both", expand=True)
        ttk.Button(top, text=t("pad_cancel"), command=lambda: self._close_popup()).pack(pady=(0, 14))
        self._popup = top

        def take(key):
            if not key:
                return "break"
            if key in gdf_keys.RESERVED:
                msg.configure(text=t("ctl_reserved") % key, fg=BAD)
                return "break"
            self._close_popup()
            note = None
            other = gdf_keys.owner(self.values, key, skip=name)
            if other:
                self.values[other] = [k for k in self.values[other] if k.lower() != key.lower()]
                self._show(other)
                note = t("ctl_moved") % (key, gdf_keys.label(other), gdf_keys.label(name))
            keys = list(self.values.get(name, [])) if add else []
            if key.lower() not in [k.lower() for k in keys]:
                keys.append(key)
            self.set_keys(name, keys, note)
            return "break"
        top.bind("<KeyPress>", lambda e: take(gdf_keys.key_from_event(e)))
        msg.bind("<ButtonPress>", lambda e: take(gdf_keys.MOUSE_BUTTONS.get(e.num, "")))
        msg.bind("<MouseWheel>", lambda e: take("Wheel Up" if e.delta > 0 else "Wheel Down"))
        msg.bind("<Button-4>", lambda e: take("Wheel Up"))   # X11 wheel
        msg.bind("<Button-5>", lambda e: take("Wheel Down"))
        top.protocol("WM_DELETE_WINDOW", self._close_popup)
        top.focus_force()
        top.grab_set()

    def _close_popup(self):
        if self._popup:
            try:
                self._popup.grab_release()
                self._popup.destroy()
            except tk.TclError:
                pass
        self._popup = None

    def apply_preset(self):
        for key, (title, keys, extra) in gdf_keys.PRESETS.items():
            if tr(title) == self.preset_var.get():
                for name in gdf_keys.NAMES:
                    self.values[name] = list(keys.get(name, []))
                    self._show(name)
                self.mstick.set(extra.get("mouse_stick", "off"))
                if extra.get("mouse_speed"):
                    self.mspeed.set(extra["mouse_speed"])
                self._mark()

    def defaults(self):
        self.preset_var.set(tr(gdf_keys.PRESETS["default"][0]))
        self.apply_preset()

    def save_keys(self):
        path = gdf_engine.keys_ini(self.app.cfg)
        values = {name: self.values.get(name, []) for name in gdf_keys.NAMES}
        values["mouse_stick"] = self.mstick.get() or "off"
        try:
            speed = min(10.0, max(0.1, float(self.mspeed.get())))
            values["mouse_speed"] = ("%.1f" % speed).rstrip("0").rstrip(".")
        except ValueError:
            values["mouse_speed"] = "1"
        try:
            gdf_keys.backup(path)
            if not gdf_keys.write(path, values):
                gdf_keys.create(path, values)
        except OSError as e:
            messagebox.showerror(t("failed"), str(e))
            return
        self.dirty = False
        self.keys_state.configure(text="✓ " + t("ctl_saved"), foreground=ACCENT)
        self.app.say(t("ctl_saved"))

    # ---- gamepads ------------------------------------------------------------------------------------------
    def _pad_tab(self):
        f = ttk.Frame(self, padding=10)
        ttk.Label(f, text=t("ctl_pad_intro"), style="Muted.TLabel", wraplength=900, justify="left").pack(anchor="w")
        self.pad_tree = ttk.Treeview(f, columns=("state",), show="tree headings", height=5)
        self.pad_tree.heading("#0", text="Controller")
        self.pad_tree.heading("state", text=t("pad_state"))
        self.pad_tree.column("#0", width=380)
        self.pad_tree.column("state", width=420)
        self.pad_tree.pack(fill="x", pady=8)
        b = ttk.Frame(f)
        b.pack(fill="x")
        ttk.Button(b, text=t("pad_refresh"), command=self.refresh_pads).pack(side="left")
        ttk.Button(b, text=t("pad_learn"), style="Accent.TButton", command=self.start_learn).pack(side="left", padx=6)
        ttk.Button(b, text=t("pad_edit"), command=lambda: self.open_editor()).pack(side="left")
        ttk.Button(b, text=t("pad_forget"), command=self.forget_pad).pack(side="left", padx=6)
        box = ttk.Frame(f, style="Card.TFrame", padding=18)
        box.pack(fill="both", expand=True, pady=(10, 0))
        self.pad_big = ttk.Label(box, text="", style="Card.TLabel", font=("Segoe UI Black", 22), foreground=ACCENT)
        self.pad_big.pack(anchor="w")
        self.pad_small = ttk.Label(box, text="", style="Card.TLabel", foreground=MUTED, wraplength=860, justify="left")
        self.pad_small.pack(anchor="w", pady=(6, 10))
        self.pad_buttons = ttk.Frame(box, style="Card.TFrame")
        self.pad_buttons.pack(anchor="w")
        self.skip_btn = ttk.Button(self.pad_buttons, text=t("pad_skip"), command=self.skip_step)
        self.cancel_btn = ttk.Button(self.pad_buttons, text=t("pad_cancel"), command=self.stop_pad)
        self.pad_devices = []
        self.editor = None
        return f

    def open_editor(self, dev=None, assign=None):
        dev = dev or self._selected()
        if not dev or not self._sdl():
            return
        self.stop_pad()
        if self.editor is not None and self.editor.winfo_exists():
            self.editor.close()
        if assign is None:
            store = gdf_pad.load_store()
            assign = store.get(dev[2], {}).get("assign") or gdf_pad.assign_from_mapping(dev[3])
        try:
            self.editor = gdf_pad_editor.PadEditor(self, self.sdl, dev, assign,
                                                   on_saved=lambda name: (self.app.say(t("pad_done") % name),
                                                                          self.refresh_pads()),
                                                   on_wizard=lambda d: self._wizard_for(d))
        except OSError as e:
            messagebox.showerror(t("failed"), str(e))

    def _wizard_for(self, dev):
        for i in self.pad_tree.get_children():
            if i == str(dev[0]):
                self.pad_tree.selection_set(i)
        self.start_learn()

    def on_tab(self):
        if self.tabs.index("current") == 1:
            self.refresh_pads()
        else:
            self.stop_pad()

    def on_show(self):
        if not self.dirty:
            self.load_keys()
        if self.tabs.index("current") == 1:
            self.refresh_pads()

    def on_hide(self):
        self.stop_pad()
        if self.editor is not None and self.editor.winfo_exists():
            self.editor.close()

    def _sdl(self):
        if self.sdl is None:
            try:
                self.sdl = gdf_pad.sdl(gdf_engine.sdl_dll(self.app.cfg))
            except Exception as e:
                self.pad_big.configure(text="")
                self.pad_small.configure(text=t("pad_no_sdl") % e, foreground=BAD)
                return None
        return self.sdl

    def refresh_pads(self):
        sdl = self._sdl()
        self.pad_tree.delete(*self.pad_tree.get_children())
        if not sdl:
            return
        store = gdf_pad.load_store()
        self.pad_devices = sdl.devices()
        for index, name, guid, mapping in self.pad_devices:
            state = []
            if guid in store:
                state.append("✓ " + t("pad_ry") + " (%s)" % store[guid].get("when", ""))
            elif mapping:
                state.append(t("pad_known"))
            else:
                state.append("✗ " + t("pad_unknown"))
            self.pad_tree.insert("", "end", iid=str(index), text="%d. %s" % (index + 1, name), values=("  ".join(state),))
        if self.pad_devices:
            self.pad_tree.selection_set(str(self.pad_devices[0][0]))
            if not self.learn:
                self.pad_big.configure(text="")
                self.pad_small.configure(text="", foreground=MUTED)
        else:
            self.pad_big.configure(text="")
            self.pad_small.configure(text=t("pad_none"), foreground=MUTED)

    def _selected(self):
        sel = self.pad_tree.selection()
        for dev in self.pad_devices:
            if sel and str(dev[0]) == sel[0]:
                return dev
        return None

    def start_learn(self):
        dev = self._selected()
        if not dev or not self._sdl():
            return
        self.stop_pad()
        try:
            self.joy = self.sdl.open(dev[0])
        except OSError as e:
            messagebox.showerror(t("failed"), str(e))
            return
        self.sdl.pump()
        self.learn = {"dev": dev, "step": 0, "assign": {}, "rest": self.sdl.state(self.joy), "wait_release": False}
        self.skip_btn.pack(side="left")
        self.cancel_btn.pack(side="left", padx=6)
        self._show_step()
        self.after(30, self._poll)

    def _show_step(self, note=""):
        st = self.learn
        key, _, _ = gdf_pad.STEPS[st["step"]]
        label = gdf_pad.label(key)
        self.pad_big.configure(text=t("pad_step") % label, foreground=ACCENT)
        self.pad_small.configure(text=(note + "\n" if note else "") + t("pad_step_n") % (st["step"] + 1, len(gdf_pad.STEPS)),
                                 foreground=BAD if note else MUTED)

    def skip_step(self):
        if self.learn:
            self._next()

    def _next(self):
        st = self.learn
        st["step"] += 1
        st["wait_release"] = True
        if st["step"] >= len(gdf_pad.STEPS):
            self._finish_learn()
        else:
            self._show_step()

    def _poll(self):
        if self.learn and self.joy:
            self.sdl.pump()
            state = self.sdl.state(self.joy)
            st = self.learn
            if st["wait_release"]:
                if gdf_pad.snapshot_released(state, st["rest"]):
                    st["wait_release"] = False
            else:
                key, _, kind = gdf_pad.STEPS[st["step"]]
                element = gdf_pad.detect(state, st["rest"], kind)
                if element:
                    clash = [k for k, v in st["assign"].items() if gdf_pad._clash(element, v)]
                    if clash:
                        self._show_step(t("pad_used") % gdf_pad.label(clash[0]))
                        st["wait_release"] = True
                    else:
                        st["assign"][key] = element
                        self._next()
            self.after(30, self._poll)

    def _finish_learn(self):
        st = self.learn
        index, name, guid, _ = st["dev"]
        if len(st["assign"]) < 4:
            self.stop_pad()
            self.pad_big.configure(text="")
            self.pad_small.configure(text=t("pad_too_few"), foreground=BAD)
            return
        mapping = gdf_pad.remember(guid, name, st["assign"])
        try:
            self.sdl.add_mapping(mapping)
        except Exception:
            pass
        self.stop_pad()
        self.pad_big.configure(text="✓", foreground=ACCENT)
        self.pad_small.configure(text=t("pad_done") % name + "  " + t("pad_edit_hint"), foreground=ACCENT)
        self.app.say(t("pad_done") % name)
        self.refresh_pads()
        dev = st["dev"]
        self.after(200, lambda: self.open_editor(dev, dict(st["assign"])))

    def stop_pad(self):
        self.learn = None
        if self.sdl:
            self.sdl.close(self.joy)
            self.sdl.close_controller(self.gc)
        self.joy = None
        self.gc = None
        self.skip_btn.pack_forget()
        self.cancel_btn.pack_forget()

    def forget_pad(self):
        dev = self._selected()
        if dev and gdf_pad.forget(dev[2]):
            self.app.say(t("pad_forgot") % dev[1])
            self.refresh_pads()
