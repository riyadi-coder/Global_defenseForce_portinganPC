# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Colours and ttk styles shared by every page: night purple with EDF gold and a cyan glow, after the game's cover art."""

from tkinter import ttk

BG = "#14101f"
PANEL = "#1d1730"
PANEL2 = "#2b2245"
ACCENT = "#e8b84a"
ACCENT_DARK = "#b98a2b"
TEXT = "#efeaf7"
MUTED = "#a69cc0"
BAD = "#ef6a5a"
WARN = "#ffa04d"
CYAN = "#62d6e8"
FONT = "Segoe UI"


def apply(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, fieldbackground=PANEL2, bordercolor=PANEL2,
                lightcolor=PANEL2, darkcolor=PANEL2, font=(FONT, 10))
    s.configure("TFrame", background=BG)
    s.configure("Panel.TFrame", background=PANEL)
    s.configure("Card.TFrame", background=PANEL)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
    s.configure("Card.TLabel", background=PANEL, foreground=TEXT)
    s.configure("CardTitle.TLabel", background=PANEL, foreground=ACCENT, font=(FONT + " Semibold", 11))
    s.configure("Muted.TLabel", background=BG, foreground=MUTED)
    s.configure("Title.TLabel", background=BG, foreground=TEXT, font=(FONT + " Black", 26))
    s.configure("H1.TLabel", background=BG, foreground=TEXT, font=(FONT + " Semibold", 18))
    s.configure("H2.TLabel", background=BG, foreground=ACCENT, font=(FONT + " Semibold", 13))
    s.configure("Link.TLabel", background=PANEL, foreground=ACCENT, font=(FONT, 9, "underline"))
    s.configure("TButton", background=PANEL2, foreground=TEXT, padding=(12, 6), borderwidth=0)
    s.map("TButton", background=[("active", "#3a3058"), ("disabled", PANEL)], foreground=[("disabled", MUTED)])
    s.configure("Accent.TButton", background=ACCENT, foreground="#1a1208", font=(FONT + " Black", 20), padding=(44, 14))
    s.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", "#6b5420")])
    s.configure("Accent2.TButton", background=ACCENT, foreground="#1a1208", font=(FONT + " Semibold", 10), padding=(14, 6))
    s.map("Accent2.TButton", background=[("active", ACCENT_DARK), ("disabled", "#6b5420")])
    s.configure("Nav.TButton", background=PANEL, foreground=TEXT, anchor="w", padding=(18, 9), font=(FONT + " Semibold", 11))
    s.map("Nav.TButton", background=[("active", PANEL2)])
    s.configure("NavOn.TButton", background=PANEL2, foreground=ACCENT, anchor="w", padding=(18, 9), font=(FONT + " Semibold", 11))
    s.configure("NavSmall.TButton", background=PANEL, foreground=MUTED, anchor="w", padding=(18, 5), font=(FONT, 10))
    s.map("NavSmall.TButton", background=[("active", PANEL2)])
    s.configure("NavSmallOn.TButton", background=PANEL2, foreground=ACCENT, anchor="w", padding=(18, 5), font=(FONT, 10))
    s.configure("TEntry", fieldbackground=PANEL2, foreground=TEXT, insertcolor=TEXT)
    s.configure("TCombobox", fieldbackground=PANEL2, foreground=TEXT, background=PANEL2, arrowcolor=TEXT)
    s.map("TCombobox", fieldbackground=[("readonly", PANEL2)], foreground=[("readonly", TEXT)])
    s.configure("TCheckbutton", background=BG, foreground=TEXT)
    s.map("TCheckbutton", background=[("active", BG)])
    s.configure("Card.TCheckbutton", background=PANEL, foreground=TEXT, font=(FONT + " Semibold", 11))
    s.map("Card.TCheckbutton", background=[("active", PANEL)])
    s.configure("TNotebook", background=BG, borderwidth=0, bordercolor=PANEL2, lightcolor=PANEL2, darkcolor=PANEL2,
                tabmargins=(2, 4, 2, 0))
    s.configure("TNotebook.Tab", background=PANEL2, foreground=MUTED, padding=(18, 8), borderwidth=0,
                bordercolor=BG, lightcolor=PANEL2, darkcolor=PANEL2, font=(FONT + " Semibold", 10))
    s.map("TNotebook.Tab", background=[("selected", ACCENT), ("active", "#3a3058")],
          foreground=[("selected", "#1a1208"), ("active", TEXT)], expand=[("selected", (2, 3, 2, 0))],
          lightcolor=[("selected", ACCENT)], darkcolor=[("selected", ACCENT)])
    s.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL2, bordercolor=PANEL2)
    s.configure("Treeview", background=PANEL2, fieldbackground=PANEL2, foreground=TEXT, rowheight=24)
    s.configure("Treeview.Heading", background=PANEL, foreground=MUTED)
    root.option_add("*TCombobox*Listbox.background", PANEL2)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
