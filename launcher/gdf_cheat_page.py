# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""The Cheat page: built-in cheats and the player's own codes; Apply builds the game again with the ones that are on."""

import os
import tkinter as tk
from tkinter import messagebox, ttk

import gdf_cheats
import gdf_engine
import gdf_setup
from gdf_i18n import t, tr
from gdf_theme import ACCENT, BAD, MUTED, PANEL, PANEL2, TEXT, WARN


class CheatsPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.data = gdf_cheats.load()
        self.vars = {}
        ttk.Label(self, text=t("nav_cheats"), style="H2.TLabel").pack(anchor="w")
        ttk.Label(self, text=t("ch_intro"), style="Muted.TLabel", wraplength=940, justify="left").pack(anchor="w", pady=(2, 8))

        state = ttk.Frame(self, style="Card.TFrame", padding=(14, 10))
        state.pack(fill="x")
        self.active_label = ttk.Label(state, text="", style="Card.TLabel", font=("Segoe UI Semibold", 11))
        self.active_label.pack(anchor="w")
        self.pending_label = ttk.Label(state, text="", style="Card.TLabel", foreground=WARN)
        self.pending_label.pack(anchor="w")

        ttk.Label(self, text=t("ch_builtin"), style="H2.TLabel").pack(anchor="w", pady=(14, 4))
        grid = ttk.Frame(self)
        grid.pack(fill="x")
        for i, (key, (name, desc, credit, _)) in enumerate(gdf_cheats.BUILTIN.items()):
            card = ttk.Frame(grid, style="Card.TFrame", padding=12)
            card.grid(row=0, column=i, sticky="nsew", padx=(0, 10))
            grid.columnconfigure(i, weight=1)
            var = tk.BooleanVar(value=key in self.data["on"])
            cb = ttk.Checkbutton(card, text=tr(name), variable=var, style="Card.TCheckbutton",
                                 command=lambda k=key: self.toggle_builtin(k))
            cb.pack(anchor="w")
            ttk.Label(card, text=tr(desc), style="Card.TLabel", foreground=TEXT, wraplength=380,
                      justify="left").pack(anchor="w", pady=(4, 0))
            note = ttk.Label(card, text=t("ch_by") % credit, style="Card.TLabel", foreground=MUTED, font=("Segoe UI", 8))
            note.pack(anchor="w", pady=(4, 0))
            self.vars[key] = (var, cb, note, credit)

        ttk.Label(self, text=t("ch_custom"), style="H2.TLabel").pack(anchor="w", pady=(14, 4))
        box = ttk.Frame(self)
        box.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(box, columns=("on", "codes"), show="headings", height=5)
        self.tree.heading("on", text=t("ch_col_on"))
        self.tree.heading("codes", text=t("ch_col_name"))
        self.tree.column("on", width=70, anchor="center", stretch=False)
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.toggle_custom())
        side = ttk.Frame(box)
        side.pack(side="left", fill="y", padx=(10, 0))
        ttk.Button(side, text=t("ch_add"), command=lambda: self.edit_custom(None)).pack(fill="x")
        ttk.Button(side, text=t("ch_edit"), command=self.edit_selected).pack(fill="x", pady=4)
        ttk.Button(side, text=t("ch_toggle"), command=self.toggle_custom).pack(fill="x")
        ttk.Button(side, text=t("ch_delete"), command=self.delete_custom).pack(fill="x", pady=4)

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", pady=(12, 0))
        self.apply_btn = ttk.Button(bottom, text=t("ch_apply"), style="Accent.TButton", command=self.apply)
        self.apply_btn.pack(side="left")
        ttk.Label(bottom, text=t("ch_apply_note"), style="Muted.TLabel", wraplength=520,
                  justify="left").pack(side="left", padx=16)

    # ---- state --------------------------------------------------------------------------------------------------
    def on_show(self):
        self.data = gdf_cheats.load()
        bad = gdf_cheats.check_builtin(gdf_engine.elf_path(self.app.cfg).replace(
            os.path.join("patched", ""), os.path.join("disc", ""))) if gdf_engine.built(self.app.cfg) else {}
        for key, (var, cb, note, credit) in self.vars.items():
            var.set(key in self.data["on"])
            if key in bad:
                cb.state(["disabled"])
                var.set(False)
                note.configure(text=t("ch_wrong_disc"), foreground=BAD)
            else:
                cb.state(["!disabled"])
                note.configure(text=t("ch_by") % credit, foreground=MUTED)
        self.fill_tree()
        self.refresh_state()

    def fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        for i, c in enumerate(self.data["custom"]):
            self.tree.insert("", "end", iid=str(i), values=("✓" if c.get("on") else "", c.get("name", "?")))

    def refresh_state(self):
        app_sig = gdf_engine.read_app(self.app.cfg).get("cheats", "")
        names = [title for title, _ in gdf_cheats.enabled(self.data)]
        applied = app_sig == gdf_cheats.signature(self.data)
        if applied:
            self.active_label.configure(text=(t("ch_active") % ", ".join(names)) if names else t("ch_none"),
                                        foreground=ACCENT if names else MUTED)
            self.pending_label.configure(text="")
        else:
            self.active_label.configure(text=t("ch_differs"), foreground=TEXT)
            self.pending_label.configure(text=t("ch_pending"))
        busy = self.app.busy or self.app.game_running
        self.apply_btn.configure(state="disabled" if busy else "normal")

    def _save(self):
        gdf_cheats.save(self.data)
        self.refresh_state()

    # ---- built-in --------------------------------------------------------------------------------------------
    def toggle_builtin(self, key):
        on = set(self.data["on"])
        if self.vars[key][0].get():
            on.add(key)
        else:
            on.discard(key)
        self.data["on"] = [k for k in gdf_cheats.BUILTIN if k in on]
        self._save()

    # ---- custom -----------------------------------------------------------------------------------------------
    def _selected(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def toggle_custom(self):
        i = self._selected()
        if i is None:
            return
        self.data["custom"][i]["on"] = not self.data["custom"][i].get("on")
        self.fill_tree()
        self.tree.selection_set(str(i))
        self._save()

    def delete_custom(self):
        i = self._selected()
        if i is None or not messagebox.askyesno(t("nav_cheats"), t("ch_confirm_delete") % self.data["custom"][i]["name"]):
            return
        del self.data["custom"][i]
        self.fill_tree()
        self._save()

    def edit_selected(self):
        i = self._selected()
        if i is not None:
            self.edit_custom(i)

    def edit_custom(self, index):
        item = self.data["custom"][index] if index is not None else {"name": "", "codes": "", "on": True}
        top = tk.Toplevel(self)
        top.title(t("ch_add") if index is None else t("ch_edit"))
        top.configure(bg=PANEL)
        top.transient(self.winfo_toplevel())
        top.geometry("+%d+%d" % (self.winfo_rootx() + 120, self.winfo_rooty() + 80))
        f = ttk.Frame(top, style="Card.TFrame", padding=16)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text=t("ch_name"), style="Card.TLabel").pack(anchor="w")
        name = tk.StringVar(value=item["name"])
        ttk.Entry(f, textvariable=name, width=60).pack(fill="x", pady=(2, 10))
        ttk.Label(f, text=t("ch_codes"), style="Card.TLabel").pack(anchor="w")
        codes = tk.Text(f, width=60, height=10, bg=PANEL2, fg=TEXT, insertbackground=TEXT, relief="flat",
                        font=("Consolas", 10))
        codes.pack(fill="both", expand=True, pady=(2, 4))
        codes.insert("1.0", item["codes"])
        ttk.Label(f, text=t("ch_codes_hint"), style="Card.TLabel", foreground=MUTED, wraplength=520,
                  justify="left").pack(anchor="w")
        err = ttk.Label(f, text="", style="Card.TLabel", foreground=BAD, wraplength=520, justify="left")
        err.pack(anchor="w", pady=(6, 0))

        def ok():
            text = codes.get("1.0", "end").strip()
            if not name.get().strip():
                err.configure(text=t("ch_need_name"))
                return
            try:
                gdf_cheats.parse_codes(text)
            except gdf_cheats.CodeError as e:
                err.configure(text=str(e))
                return
            entry = {"name": name.get().strip(), "codes": text, "on": item.get("on", True)}
            if index is None:
                self.data["custom"].append(entry)
            else:
                self.data["custom"][index] = entry
            top.destroy()
            self.fill_tree()
            self._save()
        b = ttk.Frame(f, style="Card.TFrame")
        b.pack(fill="x", pady=(10, 0))
        ttk.Button(b, text=t("ctl_save"), style="Accent2.TButton", command=ok).pack(side="left")
        ttk.Button(b, text=t("pad_cancel"), command=top.destroy).pack(side="left", padx=6)
        top.grab_set()

    # ---- apply ------------------------------------------------------------------------------------------------
    def apply(self):
        cfg = self.app.cfg
        if self.app.game_running:
            messagebox.showinfo(t("nav_cheats"), t("ch_close_game"))
            return
        if not gdf_engine.tools_ready(cfg) or not gdf_engine.libs_ready(cfg):
            messagebox.showinfo(t("nav_cheats"), t("need_build"))
            return
        source = gdf_engine.read_app(cfg).get("source") or ""
        if not os.path.isfile(source):
            messagebox.showerror(t("failed"), t("iso_missing") % source)
            return
        gdf_cheats.save(self.data)
        self.apply_btn.configure(state="disabled")

        def job():
            self.app.put("spin")
            code = gdf_engine.run_port(cfg, source, on_line=lambda s: self.app.put("line", s), faster=True)
            if code != 0:
                raise gdf_setup.SetupError(t("build_failed") % code)
            return t("ch_done")
        self.app.run_job(t("ch_apply"), job)
