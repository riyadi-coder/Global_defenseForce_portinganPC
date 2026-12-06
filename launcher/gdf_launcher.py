# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""GDF Native Launcher: Global Defence Force (PAL) as a native PC program, without a BIOS.

The player chooses the game (an ISO or a folder of the disc's files) and presses SET UP GAME once; the launcher gets the
ps2-native-recomp engine and its build tools, translates and builds the game (gdf_setup, gdf_engine), then PLAY starts it.
"""

import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import gdf_cheat_page
import gdf_cheats
import gdf_config
import gdf_ctl
import gdf_engine
import gdf_i18n
import gdf_pad
import gdf_paths
import gdf_saves
import gdf_setup
import gdf_theme
from gdf_i18n import t
from gdf_theme import ACCENT, BAD, BG, CYAN, MUTED, PANEL, TEXT, WARN

NAV_MAIN = ("home", "controls", "cheats", "graphics", "saves")
NAV_MORE = ("logs",)

SCALES = ["", "1", "2", "3", "4"]
SCALE_LABELS = ["default (1x, 480p)", "1x (480p)", "2x (960p)", "3x (1440p, berat)", "4x (1920p, sangat berat)"]
BACKENDS = ["", "dx12", "vulkan"]
BACKEND_LABELS = ["default (Direct3D 12)", "Direct3D 12", "Vulkan"]
SHARP = ["", "0", "1", "2"]
SHARP_LABELS = ["default (sharp)", "soft", "sharp", "sharpest"]
FPS_CAPS = ["", "25", "17"]
FPS_LABELS = ["Bebas (sampai 50/60 fps, bawaan)", "Setengah: 25 fps (30 di 60 Hz)", "Sepertiga: 17 fps (20 di 60 Hz)"]
VSYNCS = ["", "on", "off"]
VSYNC_LABELS = ["Bawaan (Mailbox, tanpa tearing)", "On (Fifo, paling rata)", "Off (Immediate, latensi terendah)"]
EE_SPEEDS = ["", "130", "160", "200"]
EE_LABELS = ["100% (asli PS2)", "130%", "160%", "200% (CPU PC kuat)"]
PRESETS = {
    "preset_light": {"gfx_scale": "1", "gfx_backend": "", "gfx_sharp_2d": "", "mipmap_off": True, "fps_cap": "", "vsync": "", "ee_speed": "",
                     "high_priority": True},
    # measured 2026-12-06 (RTX 3080 Ti, heaviest mission scene, no speed limit): 2x Vulkan ~65-74 fps, 2x DX12 ~60,
    # 3x DX12 ~45, 4x DX12 ~35. The PS2 picture is drawn by compute programs, so the scale costs far more than in PC games.
    "preset_balanced": {"gfx_scale": "2", "gfx_backend": "vulkan", "gfx_sharp_2d": "", "mipmap_off": False, "fps_cap": "", "vsync": "", "ee_speed": "",
                        "high_priority": True},
    "preset_quality": {"gfx_scale": "3", "gfx_backend": "vulkan", "gfx_sharp_2d": "", "mipmap_off": False, "fps_cap": "", "vsync": "", "ee_speed": "",
                       "high_priority": True},
}


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.cfg = gdf_config.load()
        gdf_i18n.set_lang(self.cfg.get("lang", "id"))
        self.q = queue.Queue()
        self.busy = False
        self.game_running = False
        self._stage = None
        self._force_setup = False
        self.title("%s  -  %s" % (gdf_paths.GAME_TITLE, gdf_paths.APP_NAME))
        self.geometry("1200x860")
        self.minsize(1080, 760)
        self.configure(bg=BG)
        self._icons = {}
        try:
            if sys.platform == "win32" and os.path.isfile(gdf_paths.asset("ry.ico")):
                self.iconbitmap(default=gdf_paths.asset("ry.ico"))
            else:
                self.iconphoto(True, self.image("ry_logo_64.png"))
        except tk.TclError:
            pass
        gdf_theme.apply(self)
        self._build()
        self.show("home")
        self.after(100, self._pump)
        gdf_config.log("launcher start %s (engine %s)" % (gdf_paths.APP_VERSION, gdf_engine.root(self.cfg)))

    def image(self, name):
        if name not in self._icons:
            self._icons[name] = tk.PhotoImage(file=gdf_paths.asset(name))
        return self._icons[name]

    # ---- frame -------------------------------------------------------------------------------------
    def _build(self):
        side = ttk.Frame(self, style="Panel.TFrame", width=220)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        brand = ttk.Frame(side, style="Panel.TFrame")
        brand.pack(fill="x", padx=16, pady=(18, 14))
        try:
            logo = tk.Label(brand, image=self.image("ry_logo_64.png"), bg=PANEL, bd=0, cursor="hand2")
            logo.pack(side="left")
            logo.bind("<Button-1>", lambda e: self.about())
        except tk.TclError:
            pass
        names = ttk.Frame(brand, style="Panel.TFrame")
        names.pack(side="left", padx=10)
        ttk.Label(names, text="GDF", style="Panel.TLabel", font=("Segoe UI Black", 24), foreground=ACCENT).pack(anchor="w")
        ttk.Label(names, text="NATIVE PC", style="Panel.TLabel", foreground=MUTED).pack(anchor="w")

        self.nav = {}
        for key in NAV_MAIN:
            b = ttk.Button(side, text=t("nav_" + key), style="Nav.TButton", command=lambda k=key: self.show(k))
            b.pack(fill="x")
            self.nav[key] = b
        ttk.Label(side, text=t("nav_more").upper(), style="Panel.TLabel", foreground=MUTED,
                  font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=18, pady=(18, 2))
        for key in NAV_MORE:
            b = ttk.Button(side, text=t("nav_" + key), style="NavSmall.TButton", command=lambda k=key: self.show(k))
            b.pack(fill="x")
            self.nav[key] = b

        foot = ttk.Frame(side, style="Panel.TFrame")
        foot.pack(side="bottom", fill="x", padx=18, pady=14)
        ttk.Label(foot, text="© 2026 %s" % gdf_paths.AUTHOR, style="Panel.TLabel",
                  font=("Segoe UI Semibold", 10)).pack(anchor="w")
        link = ttk.Label(foot, text=gdf_paths.AUTHOR_LINK_TEXT, style="Link.TLabel", cursor="hand2")
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda e: webbrowser.open(gdf_paths.AUTHOR_URL))
        ttk.Label(foot, text="v%s" % gdf_paths.APP_VERSION,
                  style="Panel.TLabel", foreground=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(4, 0))

        main = ttk.Frame(self)
        main.pack(side="left", fill="both", expand=True)
        bottom = ttk.Frame(main)
        bottom.pack(side="bottom", fill="x", padx=20, pady=(0, 10))
        self.progress = ttk.Progressbar(bottom, mode="determinate", maximum=1000)
        self.progress.pack(fill="x")
        self.status = ttk.Label(bottom, text="", style="Muted.TLabel")
        self.status.pack(anchor="w", pady=(4, 0))

        self.stack = ttk.Frame(main)
        self.stack.pack(fill="both", expand=True, padx=20, pady=14)
        self.controls = gdf_ctl.ControlsPage(self.stack, self)
        self.cheats = gdf_cheat_page.CheatsPage(self.stack, self)
        self.pages = {"home": self._page_home(), "controls": self.controls, "cheats": self.cheats, "graphics": self._page_graphics(), "saves": self._page_saves(),
                      "logs": self._page_logs()}
        # build output (Compile sekarang, ISO change) is kept off screen: the status bar shows the step, user\\logs has it all
        self.console = tk.Text(self)

    def show(self, key):
        if key != "controls" and self.controls.winfo_ismapped():
            self.controls.on_hide()
        for k, page in self.pages.items():
            page.pack_forget()
            small = k in NAV_MORE
            self.nav[k].configure(style=("NavSmallOn.TButton" if small else "NavOn.TButton") if k == key
                                  else ("NavSmall.TButton" if small else "Nav.TButton"))
        self.pages[key].pack(fill="both", expand=True)
        if key == "home":
            self.refresh_status()
        elif key == "saves":
            self.refresh_saves()
        elif key == "logs":
            self.refresh_log()
        elif key == "graphics":
            self.load_graphics()
        elif key == "controls":
            self.controls.on_show()
        elif key == "cheats":
            self.cheats.on_show()

    def about(self):
        messagebox.showinfo(t("about_title"), t("about_text") % (gdf_paths.APP_VERSION, gdf_paths.AUTHOR,
                                                                 gdf_paths.AUTHOR_LINK_TEXT, gdf_engine.ENGINE_NAME,
                                                                 gdf_engine.ENGINE_VERSION))

    # ---- Main: first-run setup, or Play -------------------------------------------------------------
    def _page_home(self):
        p = ttk.Frame(self.stack)
        self._hero(p)
        self.home_setup = self._home_setup(p)
        self.home_ready = self._home_ready(p)
        return p

    def _hero(self, parent):
        """The header of the Main page: the cover art the player added (user\\art\\hero.png, personal use only, never shipped
        with the launcher) on the right, fading into the background, with the title over the dark side. Without the picture: text."""
        path = gdf_paths.user_file("art", "hero.png")
        try:
            img = tk.PhotoImage(file=path) if os.path.isfile(path) else None
        except tk.TclError:
            img = None
        if img is None:
            ttk.Label(parent, text=gdf_paths.GAME_TITLE.upper(), style="Title.TLabel").pack(anchor="w")
            ttk.Label(parent, text="by " + gdf_paths.AUTHOR, style="Muted.TLabel").pack(anchor="w")
            link = ttk.Label(parent, text=gdf_paths.AUTHOR_LINK_TEXT, style="Muted.TLabel", foreground=CYAN, cursor="hand2")
            link.pack(anchor="w", pady=(0, 12))
            link.bind("<Button-1>", lambda e: webbrowser.open(gdf_paths.AUTHOR_URL))
            return
        self._icons["hero"] = img
        c = tk.Canvas(parent, height=img.height(), bg=BG, highlightthickness=0)
        c.pack(fill="x", pady=(0, 12))
        pic = c.create_image(0, 0, image=img, anchor="ne")
        c.create_text(4, 62, text="GLOBAL", anchor="w", fill=TEXT, font=("Segoe UI Black", 30))
        c.create_text(4, 106, text="DEFENCE FORCE", anchor="w", fill=ACCENT, font=("Segoe UI Black", 30))
        c.create_line(6, 136, 230, 136, fill=CYAN, width=2)
        c.create_text(6, 148, text="by " + gdf_paths.AUTHOR, anchor="nw", fill=TEXT, font=("Segoe UI Semibold", 12))
        link = c.create_text(6, 172, text="♪ " + gdf_paths.AUTHOR_LINK_TEXT, anchor="nw", fill=CYAN,
                             font=("Segoe UI", 10, "underline"))
        c.tag_bind(link, "<Button-1>", lambda e: webbrowser.open(gdf_paths.AUTHOR_URL))
        c.tag_bind(link, "<Enter>", lambda e: (c.configure(cursor="hand2"), c.itemconfigure(link, fill=ACCENT)))
        c.tag_bind(link, "<Leave>", lambda e: (c.configure(cursor=""), c.itemconfigure(link, fill=CYAN)))
        c.bind("<Configure>", lambda e: c.coords(pic, e.width, 0))

    def _home_setup(self, parent):
        f = ttk.Frame(parent)
        ttk.Label(f, text=t("wiz_title"), style="H1.TLabel").pack(anchor="w")
        ttk.Label(f, text=t("wiz_intro"), style="Muted.TLabel", wraplength=860, justify="left").pack(anchor="w", pady=(2, 10))
        card = ttk.Frame(f, style="Card.TFrame", padding=14)
        card.pack(fill="x")
        card.columnconfigure(1, weight=1)
        self.src_var = tk.StringVar()
        ttk.Label(card, text="1", style="Card.TLabel", foreground=ACCENT, font=("Segoe UI Black", 18)).grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 12))
        ttk.Label(card, text=t("wiz_game"), style="CardTitle.TLabel").grid(row=0, column=1, sticky="w")
        row = ttk.Frame(card, style="Card.TFrame")
        row.grid(row=1, column=1, sticky="we", pady=(4, 0))
        ttk.Entry(row, textvariable=self.src_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text=t("wiz_pick_iso"), command=self.pick_iso).pack(side="left", padx=(8, 0))
        ttk.Button(row, text=t("wiz_pick_folder"), command=self.pick_folder).pack(side="left", padx=(6, 0))
        self.src_state = ttk.Label(card, text="", style="Card.TLabel", foreground=MUTED)
        self.src_state.grid(row=2, column=1, sticky="w", pady=(2, 10))

        ttk.Label(card, text="2", style="Card.TLabel", foreground=ACCENT, font=("Segoe UI Black", 18)).grid(row=3, column=0, sticky="n", padx=(0, 12))
        go = ttk.Frame(card, style="Card.TFrame")
        go.grid(row=3, column=1, sticky="we")
        self.setup_btn = ttk.Button(go, text=t("wiz_go"), style="Accent.TButton", command=self.on_setup)
        self.setup_btn.pack(side="left")
        ttk.Label(go, text=t("wiz_go_note"), style="Card.TLabel", foreground=MUTED, wraplength=520,
                  justify="left").pack(side="left", padx=16)

        steps = ttk.Frame(f, style="Card.TFrame", padding=12)
        steps.pack(fill="x", pady=(10, 0))
        self.stage_labels = []
        for i, key in enumerate(gdf_setup.STAGES):
            lab = ttk.Label(steps, text="○  " + t(key), style="Card.TLabel", foreground=MUTED)
            lab.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 30), pady=2)
            self.stage_labels.append(lab)
        self.setup_log = tk.Text(f, bg=PANEL, fg=MUTED, relief="flat", height=8, font=("Consolas", 9), wrap="none")
        self.setup_log.pack(fill="both", expand=True, pady=(8, 0))
        self.src_var.trace_add("write", lambda *a: self.check_inputs())
        return f

    def _home_ready(self, parent):
        f = ttk.Frame(parent)
        row = ttk.Frame(f)
        row.pack(fill="x")
        btns = ttk.Frame(row)
        btns.pack(side="left", anchor="n")
        self.play_btn = ttk.Button(btns, text=t("play"), style="Accent.TButton", command=self.on_play)
        self.play_btn.pack(fill="x")
        self.stop_btn = ttk.Button(btns, text="■  " + t("stop_game"), command=self.on_stop, state="disabled")
        self.stop_btn.pack(fill="x", pady=(8, 0), ipady=4)
        info = ttk.Frame(row)
        info.pack(side="left", padx=20, fill="x", expand=True)
        self.ready_label = ttk.Label(info, text="", font=("Segoe UI Semibold", 12))
        self.ready_label.pack(anchor="w")
        iso = ttk.Frame(info, style="Card.TFrame", padding=(14, 10))
        iso.pack(anchor="w", fill="x", pady=(8, 0))
        ttk.Label(iso, text=t("iso_title"), style="CardTitle.TLabel").pack(anchor="w")
        self.iso_label = ttk.Label(iso, text="", style="Card.TLabel", foreground=MUTED, wraplength=520, justify="left")
        self.iso_label.pack(anchor="w", pady=(2, 8))
        ttk.Button(iso, text="💿  " + t("iso_pick"), style="Accent2.TButton", command=self.change_iso).pack(anchor="w")
        ttk.Label(iso, text=t("iso_which"), style="Card.TLabel", foreground=MUTED, wraplength=520,
                  justify="left").pack(anchor="w", pady=(8, 0))

        cards = ttk.Frame(f)
        cards.pack(fill="x", pady=(18, 0))
        for c in range(2):
            cards.columnconfigure(c, weight=1)
        last = ttk.Frame(cards, style="Card.TFrame", padding=14)
        last.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        ttk.Label(last, text=t("last_session"), style="CardTitle.TLabel").pack(anchor="w")
        self.last_big = ttk.Label(last, text="", style="Card.TLabel", font=("Segoe UI Black", 22))
        self.last_big.pack(anchor="w", pady=(4, 0))
        self.last_text = ttk.Label(last, text="", style="Card.TLabel", foreground=MUTED, justify="left")
        self.last_text.pack(anchor="w")

        ctl = ttk.Frame(cards, style="Card.TFrame", padding=14)
        ctl.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        ttk.Label(ctl, text=t("nav_controls"), style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(ctl, text=t("home_ctl2"), style="Card.TLabel", foreground=MUTED, justify="left",
                  wraplength=380).pack(anchor="w", pady=(4, 8))
        btns = ttk.Frame(ctl, style="Card.TFrame")
        btns.pack(anchor="w")
        ttk.Button(btns, text=t("nav_controls") + "...", command=lambda: self.show("controls")).pack(side="left")

        self.faster_card = ttk.Frame(f, style="Card.TFrame", padding=14)
        ttk.Label(self.faster_card, text=t("faster_title"), style="CardTitle.TLabel").pack(anchor="w")
        frow = ttk.Frame(self.faster_card, style="Card.TFrame")
        frow.pack(fill="x", pady=(4, 0))
        self.faster_text = ttk.Label(frow, text="", style="Card.TLabel", foreground=MUTED, wraplength=640, justify="left")
        self.faster_text.pack(side="left", fill="x", expand=True)
        ttk.Button(frow, text=t("faster_btn"), command=lambda: self.on_rebuild(True)).pack(side="right")
        self.close_note = ttk.Label(f, text=t("close_hint"), style="Muted.TLabel", wraplength=860, justify="left")
        self.close_note.pack(anchor="w", pady=(16, 0))
        return f

    def refresh_status(self):
        if self.busy and self.home_setup.winfo_ismapped():
            return
        ready = gdf_setup.ready(self.cfg)
        self.home_ready.pack_forget()
        self.home_setup.pack_forget()
        if not ready or self._force_setup:
            self.prefill_setup()
            self.home_setup.pack(fill="both", expand=True)
            return
        self.home_ready.pack(fill="both", expand=True)
        source = gdf_engine.read_app(self.cfg).get("source") or ""
        has_iso = bool(source) and os.path.isfile(source)
        self.play_btn.configure(state="disabled" if self.game_running or not has_iso else "normal")
        self.stop_btn.configure(state="normal" if self.game_running else "disabled")
        try:
            recorded = 0 if self.game_running else gdf_engine.recorded_count(self.cfg)
        except OSError:
            recorded = 0
        if recorded:
            self.faster_text.configure(text=t("faster_text") % recorded)
            self.faster_card.pack(fill="x", pady=(14, 0), before=self.close_note)
        else:
            self.faster_card.pack_forget()
        if has_iso:
            self.ready_label.configure(text="● " + t("ready_all"), foreground=ACCENT)
            self.iso_label.configure(text=os.path.basename(source), foreground=MUTED)
        else:
            self.ready_label.configure(text="● " + t("iso_needed"), foreground=WARN)
            self.iso_label.configure(text=(t("iso_missing") % source) if source else t("iso_none"), foreground=BAD)
        self.refresh_last()

    def refresh_last(self):
        try:
            last = gdf_engine.last_session(self.cfg)
        except Exception:
            last = {}
        if "seconds" not in last:
            self.last_big.configure(text="-", foreground=MUTED)
            self.last_text.configure(text=t("no_session"))
            return
        fps = last.get("fps", 0.0)
        self.last_big.configure(text=t("last_fps") % fps, foreground=ACCENT if fps >= 40 else (WARN if fps >= 25 else BAD))
        m, sec = divmod(int(last["seconds"]), 60)
        self.last_text.configure(text=t("last_lines") % (m, sec, last.get("hz", 0.0), fps, last.get("dry", 0),
                                                         last.get("gpu", "")))

    def change_iso(self):
        """Pick another disc image (or the same one again): the game is translated and built again from it."""
        if self.game_running or self.busy:
            messagebox.showinfo(gdf_paths.APP_NAME, t("busy"))
            return
        v = filedialog.askopenfilename(title=t("iso_pick"), filetypes=[("PS2 ISO", "*.iso"), ("*", "*.*")])
        if not v:
            return
        v = os.path.normpath(v)
        try:
            gdf_setup.inspect_source(v)
        except gdf_setup.SetupError as e:
            messagebox.showerror(t("failed"), str(e))
            return
        if not messagebox.askyesno(gdf_paths.APP_NAME, t("iso_confirm") % os.path.basename(v)):
            return
        self._force_setup = True
        self.src_var.set(v)
        self.refresh_status()
        self.on_setup(force_port=True)

    def prefill_setup(self):
        if not self.src_var.get():
            found = gdf_setup.guess_source(self.cfg)
            if found:
                self.src_var.set(found[1])
        self.check_inputs()

    def check_inputs(self):
        ok = False
        try:
            kind, _, info = gdf_setup.inspect_source(self.src_var.get().strip())
            self.src_state.configure(text="✓ " + t("wiz_game_ok") % (info["serial"], t("wiz_kind_" + kind)), foreground=ACCENT)
            ok = True
        except gdf_setup.SetupError as e:
            self.src_state.configure(text=("✗ " + str(e)) if self.src_var.get().strip() else t("wiz_game_hint"),
                                     foreground=BAD if self.src_var.get().strip() else MUTED)
        problem = gdf_engine.path_problem(self.cfg)
        if ok and problem:
            self.src_state.configure(text="✗ " + problem, foreground=BAD)
            ok = False
        self.setup_btn.configure(state="normal" if ok and not self.busy else "disabled")

    def pick_iso(self):
        v = filedialog.askopenfilename(title=t("wiz_pick_iso"), filetypes=[("PS2 ISO", "*.iso"), ("*", "*.*")])
        if v:
            self.src_var.set(os.path.normpath(v))

    def pick_folder(self):
        v = filedialog.askdirectory(title=t("wiz_pick_folder"))
        if v:
            self.src_var.set(os.path.normpath(v))

    def on_setup(self, force_port=None):
        source = self.src_var.get().strip()
        if force_port is None:
            force_port = self._force_setup
        cfg = self.cfg
        for lab, key in zip(self.stage_labels, gdf_setup.STAGES):
            lab.configure(text="○  " + t(key), foreground=MUTED)
        self.setup_log.delete("1.0", "end")

        def job():
            gdf_setup.run(cfg, source, stage=lambda i, k: self.put("stage", i),
                          line=lambda s: self.put("setup_line", s),
                          progress=lambda d, tot, w: self.put("progress", (d, tot, w)), force_port=force_port)
            self.put("stage", len(gdf_setup.STAGES))
            return t("wiz_done")
        self._force_setup = False
        self.setup_btn.configure(state="disabled")
        self.run_job(t("wiz_go"), job)

    # ---- Graphics --------------------------------------------------------------------------------------
    def _page_graphics(self):
        p = ttk.Frame(self.stack)
        ttk.Label(p, text=t("nav_graphics"), style="H2.TLabel").pack(anchor="w")
        pre = ttk.Frame(p)
        pre.pack(anchor="w", pady=(6, 2))
        ttk.Label(pre, text=t("preset") + ":").pack(side="left")
        for key in PRESETS:
            ttk.Button(pre, text=t(key), command=lambda k=key: self.apply_gfx_preset(k)).pack(side="left", padx=4)
        cols = ttk.Frame(p)
        cols.pack(fill="x", pady=6)
        self.gvars = {}

        def section(col, title):
            box = ttk.Frame(cols, style="Card.TFrame", padding=12)
            box.grid(row=0, column=col, sticky="nsew", padx=(0, 10) if col == 0 else 0)
            ttk.Label(box, text=title, style="CardTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
            return box

        def combo(box, row, key, values, labels):
            ttk.Label(box, text=t(key), style="Card.TLabel").grid(row=row, column=0, sticky="w", pady=4)
            var = tk.StringVar()
            ttk.Combobox(box, textvariable=var, values=labels, state="readonly", width=30).grid(row=row, column=1, sticky="w", padx=10)
            self.gvars[key] = (var, values, labels)

        cols.columnconfigure(0, weight=1)
        cols.columnconfigure(1, weight=1)
        pic = section(0, t("gfx_section_pic"))
        combo(pic, 1, "gfx_scale", SCALES, SCALE_LABELS)
        combo(pic, 2, "gfx_backend", BACKENDS, BACKEND_LABELS)
        combo(pic, 3, "gfx_sharp_2d", SHARP, SHARP_LABELS)
        combo(pic, 4, "gfx_look", gdf_engine.LOOKS, gdf_engine.LOOKS)
        combo(pic, 5, "lang", ["id", "en"], ["Bahasa Indonesia", "English"])
        self.full_var = tk.BooleanVar()
        ttk.Checkbutton(pic, text=t("fullscreen"), variable=self.full_var).grid(row=6, column=1, sticky="w", padx=10, pady=2)
        self.mip_var = tk.BooleanVar()
        ttk.Checkbutton(pic, text=t("mipmap_off"), variable=self.mip_var).grid(row=7, column=1, sticky="w", padx=10, pady=2)
        self.ws_var = tk.BooleanVar()
        ttk.Checkbutton(pic, text=t("ws_label"), variable=self.ws_var).grid(row=8, column=1, sticky="w", padx=10, pady=2)
        self.ws_note = ttk.Label(pic, text="", style="Card.TLabel", foreground=MUTED, wraplength=330, justify="left")
        self.ws_note.grid(row=9, column=1, sticky="w", padx=10)

        fps = section(1, t("gfx_section_fps"))
        combo(fps, 1, "fps_cap", FPS_CAPS, FPS_LABELS)
        combo(fps, 2, "vsync", VSYNCS, VSYNC_LABELS)
        combo(fps, 3, "ee_speed", EE_SPEEDS, EE_LABELS)
        self.hz60_var = tk.BooleanVar()
        ttk.Checkbutton(fps, text=t("hz60_label"), variable=self.hz60_var).grid(row=4, column=0, columnspan=2, sticky="w", pady=2)
        self.hz60_note = ttk.Label(fps, text="", style="Card.TLabel", foreground=MUTED, wraplength=420, justify="left")
        self.hz60_note.grid(row=5, column=0, columnspan=2, sticky="w", padx=(22, 0), pady=(0, 4))
        self.prio_var = tk.BooleanVar()
        ttk.Checkbutton(fps, text=t("high_priority"), variable=self.prio_var).grid(row=6, column=0, columnspan=2, sticky="w", pady=2)
        self.hitch_var = tk.BooleanVar()
        ttk.Checkbutton(fps, text=t("hitch_log"), variable=self.hitch_var).grid(row=7, column=0, columnspan=2, sticky="w", pady=2)
        self.bk_var = tk.BooleanVar()
        ttk.Checkbutton(fps, text=t("backup_before_play"), variable=self.bk_var).grid(row=8, column=0, columnspan=2, sticky="w", pady=2)

        ttk.Label(p, text=t("gfx_note") + " " + t("fps_note"), style="Muted.TLabel", wraplength=900, justify="left").pack(anchor="w")
        ttk.Button(p, text=t("save_settings"), style="Accent.TButton", command=self.save_graphics).pack(anchor="w", pady=10)
        return p

    def load_graphics(self, cfg=None):
        cfg = cfg or self.cfg
        current = {"gfx_scale": cfg.get("gfx_scale", ""), "gfx_backend": cfg.get("gfx_backend", ""),
                   "gfx_sharp_2d": cfg.get("gfx_sharp_2d", ""),
                   "gfx_look": gdf_engine.read_key_setting(self.cfg, "look") or cfg.get("gfx_look") or "sharp_edges",
                   "lang": cfg.get("lang", "id"), "fps_cap": cfg.get("fps_cap", ""), "vsync": cfg.get("vsync", ""),
                   "ee_speed": cfg.get("ee_speed", "")}
        for key, (var, values, labels) in self.gvars.items():
            v = str(current.get(key, ""))
            var.set(labels[values.index(v)] if v in values else labels[0])
        self.full_var.set(bool(cfg.get("fullscreen")))
        self.bk_var.set(bool(cfg.get("backup_before_play", True)))
        self.mip_var.set(bool(cfg.get("mipmap_off")))
        self.ws_var.set(bool(cfg.get("widescreen")))
        self.hz60_var.set(bool(cfg.get("hz60")))
        ready60 = gdf_engine.hz60_ready(self.cfg)
        self.hz60_note.configure(text=t("hz60_ready") if ready60 else t("hz60_need"), foreground=ACCENT if ready60 else MUTED)
        built_wide = bool(gdf_engine.read_app(self.cfg).get("widescreen"))
        self.ws_note.configure(text=t("ws_on_now") if built_wide else t("ws_off_now"),
                               foreground=ACCENT if built_wide else MUTED)
        self.prio_var.set(bool(cfg.get("high_priority", True)))
        self.hitch_var.set(bool(cfg.get("hitch_log")))

    def apply_gfx_preset(self, key):
        cfg = dict(self.cfg)
        cfg.update(PRESETS[key])
        self.load_graphics(cfg)
        self.say(t(key) + ": " + t("ctl_unsaved"))

    def save_graphics(self):
        for key, (var, values, labels) in self.gvars.items():
            self.cfg[key] = values[labels.index(var.get())] if var.get() in labels else values[0]
        self.cfg["fullscreen"] = bool(self.full_var.get())
        self.cfg["backup_before_play"] = bool(self.bk_var.get())
        self.cfg["mipmap_off"] = bool(self.mip_var.get())
        self.cfg["high_priority"] = bool(self.prio_var.get())
        self.cfg["hitch_log"] = bool(self.hitch_var.get())
        want_wide = bool(self.ws_var.get())
        if want_wide and gdf_engine.built(self.cfg) and not gdf_cheats.widescreen_ok(
                os.path.join(gdf_engine.game_dir(self.cfg), "disc", gdf_paths.GAME_BOOT)):
            messagebox.showerror(t("failed"), t("ws_wrong_disc"))
            want_wide = False
            self.ws_var.set(False)
        self.cfg["widescreen"] = want_wide
        want60 = bool(self.hz60_var.get())
        if want60 and not gdf_engine.patch_hz60(self.cfg):
            messagebox.showerror(t("failed"), t("hz60_engine"))
            want60 = False
            self.hz60_var.set(False)
        self.cfg["hz60"] = want60
        look_written = gdf_engine.write_key_setting(self.cfg, "look", self.cfg["gfx_look"])
        lang_changed = self.cfg.get("lang") != gdf_i18n._lang
        gdf_config.save(self.cfg)
        self.say(t("saved") + ("" if look_written else "  " + t("look_later")))
        if lang_changed:
            messagebox.showinfo(gdf_paths.APP_NAME, "Restart launcher untuk ganti bahasa / Restart to change language.")
        built_wide = bool(gdf_engine.read_app(self.cfg).get("widescreen"))
        need60 = want60 and not gdf_engine.hz60_ready(self.cfg)
        if gdf_engine.built(self.cfg) and (want_wide != built_wide or need60):
            if self.game_running:
                messagebox.showinfo(gdf_paths.APP_NAME, t("ch_close_game"))
            elif messagebox.askyesno(gdf_paths.APP_NAME, t("ws_rebuild_ask")):
                self.rebuild_options(t("hz60_label") if need60 and want_wide == built_wide else t("ws_label"))

    def rebuild_options(self, title):
        """Builds the game again with the current extras (cheats, widescreen): port.sh --pnach, about a minute."""
        cfg = self.cfg
        if not gdf_engine.tools_ready(cfg) or not gdf_engine.libs_ready(cfg):
            messagebox.showinfo(gdf_paths.APP_NAME, t("need_build"))
            return
        source = gdf_engine.read_app(cfg).get("source") or ""
        if not os.path.isfile(source):
            messagebox.showerror(t("failed"), t("iso_missing") % source)
            return

        def job():
            self.put("spin")
            code = gdf_engine.run_port(cfg, source, on_line=lambda s: self.put("line", s), faster=True)
            if code != 0:
                raise gdf_setup.SetupError(t("build_failed") % code)
            return t("ws_done")
        self.run_job(title, job)

    # ---- Saves --------------------------------------------------------------------------------------
    def _page_saves(self):
        p = ttk.Frame(self.stack)
        ttk.Label(p, text=t("nav_saves"), style="H2.TLabel").pack(anchor="w")
        self.cards_label = ttk.Label(p, text="", style="Muted.TLabel", wraplength=780)
        self.cards_label.pack(anchor="w", pady=4)
        self.tree = ttk.Treeview(p, columns=("cards",), show="tree headings", height=14)
        self.tree.heading("#0", text="Backup")
        self.tree.heading("cards", text="Memory card")
        self.tree.column("#0", width=300)
        self.tree.pack(fill="both", expand=True)
        b = ttk.Frame(p)
        b.pack(fill="x", pady=8)
        ttk.Button(b, text=t("backup_now"), command=self.on_backup).pack(side="left")
        ttk.Button(b, text=t("restore"), command=self.on_restore).pack(side="left", padx=6)
        return p

    def refresh_saves(self):
        cards = gdf_saves.find_cards(gdf_engine.game_dir(self.cfg))
        self.cards_label.configure(text=", ".join(cards) if cards else t("no_cards"))
        self.tree.delete(*self.tree.get_children())
        for name, path, names in gdf_saves.list_backups():
            self.tree.insert("", "end", iid=path, text=name, values=(", ".join(names),))

    def on_backup(self):
        dest = gdf_saves.backup(gdf_engine.game_dir(self.cfg), "manual", int(self.cfg.get("backups_kept", 15)))
        self.say(dest or t("no_cards"))
        self.refresh_saves()

    def on_restore(self):
        sel = self.tree.selection()
        if not sel or not messagebox.askyesno(gdf_paths.APP_NAME, t("confirm_restore")):
            return
        try:
            names = gdf_saves.restore(gdf_engine.game_dir(self.cfg), sel[0])
            self.say("Restore: " + ", ".join(names))
        except Exception as e:
            messagebox.showerror(t("failed"), str(e))
        self.refresh_saves()

    # ---- Engine (advanced) ------------------------------------------------------------------------------
    def on_rebuild(self, faster):
        if not gdf_engine.tools_ready(self.cfg) or not gdf_engine.libs_ready(self.cfg):
            messagebox.showinfo(gdf_paths.APP_NAME, t("need_build"))
            return
        iso = gdf_engine.read_app(self.cfg).get("source") or self.cfg.get("iso", "")
        if not os.path.isfile(iso):
            messagebox.showerror(t("failed"), t("iso_missing") % iso)
            return
        cfg = self.cfg

        def job():
            self.put("spin")
            code = gdf_engine.run_port(cfg, iso, on_line=lambda s: self.put("line", s), faster=faster)
            if code != 0:
                raise gdf_setup.SetupError(t("build_failed") % code)
            return gdf_engine.exe(cfg)
        self.run_job(t("eng_faster") if faster else t("eng_rebuild"), job)

    # ---- Logs ---------------------------------------------------------------------------------------
    def _page_logs(self):
        p = ttk.Frame(self.stack)
        top = ttk.Frame(p)
        top.pack(fill="x")
        ttk.Label(top, text=t("nav_logs"), style="H2.TLabel").pack(side="left")
        self.log_choice = tk.StringVar()
        self.log_combo = ttk.Combobox(top, textvariable=self.log_choice, state="readonly", width=34)
        self.log_combo.pack(side="left", padx=12)
        self.log_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_log())
        ttk.Button(top, text=t("refresh"), command=self.refresh_log).pack(side="left")
        self.log_text = tk.Text(p, bg=PANEL, fg=TEXT, relief="flat", font=("Consolas", 9), wrap="none")
        self.log_text.pack(fill="both", expand=True, pady=8)
        return p

    def refresh_log(self):
        logs = gdf_engine.logs(self.cfg)
        self.log_combo.configure(values=list(logs))
        if self.log_choice.get() not in logs:
            self.log_choice.set(next(iter(logs)))
        path = logs[self.log_choice.get()]
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", gdf_engine.tail(path, 400) or "(%s)" % path)
        self.log_text.see("end")

    # ---- jobs --------------------------------------------------------------------------------------
    def say(self, text):
        self.status.configure(text=text)

    def put(self, kind, payload=None):
        self.q.put((kind, payload))

    def _pump(self):
        try:
            while True:
                kind, payload = self.q.get_nowait()
                if kind == "line":
                    self.console.insert("end", payload + "\n")
                    self.console.see("end")
                    step = gdf_engine.port_step(payload)
                    if step:
                        self.say("Build %d/6: %s" % (step, gdf_engine.PORT_STEPS.get(step, "")))
                elif kind == "progress":
                    done, total, what = payload
                    if total:
                        self.progress.stop()
                        self.progress.configure(mode="determinate", value=1000.0 * done / total)
                        self.say("%s  %.1f%%" % (what, 100.0 * done / total))
                elif kind == "setup_line":
                    self.setup_log.insert("end", payload + "\n")
                    self.setup_log.see("end")
                    self.console.insert("end", payload + "\n")
                    step = gdf_engine.port_step(payload)
                    if step:
                        self.say("Build %d/6: %s" % (step, gdf_engine.PORT_STEPS.get(step, "")))
                elif kind == "stage":
                    self._stage = payload
                    for i, (lab, key) in enumerate(zip(self.stage_labels, gdf_setup.STAGES)):
                        if i < payload:
                            lab.configure(text="✓  " + t(key), foreground=ACCENT)
                        elif i == payload:
                            lab.configure(text="◐  " + t(key), foreground=TEXT)
                    if payload < len(gdf_setup.STAGES) and gdf_setup.STAGES[payload] in ("stg_libs", "stg_port", "stg_engine"):
                        self.progress.configure(mode="indeterminate")
                        self.progress.start(12)
                    else:
                        self.progress.stop()
                        self.progress.configure(mode="determinate", value=0)
                elif kind == "say":
                    self.say(payload)
                elif kind == "spin":
                    self.progress.configure(mode="indeterminate")
                    self.progress.start(12)
                elif kind == "end":
                    ok, msg = payload
                    self.busy = False
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=1000 if ok else 0)
                    self.say(msg)
                    gdf_config.log(msg)
                    if not ok:
                        stage = self._stage
                        if stage is not None and stage < len(self.stage_labels):
                            self.stage_labels[stage].configure(text="✗  " + t(gdf_setup.STAGES[stage]), foreground=BAD)
                        messagebox.showerror(t("failed"), msg)
                    self._stage = None
                    self.refresh_status()
                    if self.cheats.winfo_ismapped():
                        self.cheats.refresh_state()
                    if self.pages["graphics"].winfo_ismapped():
                        self.load_graphics()
                    self.check_inputs()
                elif kind == "game_end":
                    code = payload
                    self.game_running = False
                    self.game_proc = None
                    self.say(t("game_exit") % code)
                    gdf_config.log("game exit %s" % code)
                    self.refresh_status()
                    stopped, self._stopping = getattr(self, "_stopping", False), False
                    if code not in (0, None) and not stopped:
                        messagebox.showerror(t("failed"), t("game_error2") % code)
                        self.log_choice.set("game (terakhir)")
                        self.show("logs")
        except queue.Empty:
            pass
        self.after(100, self._pump)

    def run_job(self, name, fn):
        if self.busy:
            messagebox.showinfo(gdf_paths.APP_NAME, t("busy"))
            return
        self.busy = True
        self.say(name + "...")
        self.put("line", "==== %s ====" % name)

        def work():
            try:
                msg = fn() or t("done")
                self.put("end", (True, "%s: %s" % (name, msg)))
            except Exception as e:
                self.put("line", "ERROR: %s" % e)
                self.put("end", (False, "%s: %s" % (name, e)))
        threading.Thread(target=work, daemon=True).start()

    def on_play(self):
        if self.game_running:
            return
        cfg = dict(self.cfg)
        if not gdf_engine.built(cfg):
            messagebox.showinfo(gdf_paths.APP_NAME, t("need_build"))
            return
        self.controls.on_hide()
        self.controls.sdl = None
        gdf_pad.release()
        look = cfg.get("gfx_look") or ""
        if look and gdf_engine.read_key_setting(cfg, "look") not in ("", look):
            gdf_engine.write_key_setting(cfg, "look", look)
        if cfg.get("backup_before_play", True):
            gdf_saves.backup(gdf_engine.game_dir(cfg), "before-play", int(cfg.get("backups_kept", 15)))
        try:
            proc = gdf_engine.play(cfg)
        except Exception as e:
            messagebox.showerror(t("failed"), str(e))
            return
        self.game_running = True
        self.game_proc = proc
        self.play_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.say(t("playing"))
        threading.Thread(target=lambda: self.put("game_end", proc.wait()), daemon=True).start()

    def on_stop(self):
        proc = getattr(self, "game_proc", None)
        if not self.game_running or proc is None:
            return
        self.stop_btn.configure(state="disabled")
        self._stopping = True
        self.say(t("stopping"))

        def work():
            how = gdf_engine.stop(proc)
            gdf_config.log("stop game: %s" % how)
            if how == "killed":
                self.put("line", t("stop_killed"))
                self.put("say", t("stop_killed"))
        threading.Thread(target=work, daemon=True).start()


def main():
    app = Launcher()
    app.mainloop()


if __name__ == "__main__":
    main()
