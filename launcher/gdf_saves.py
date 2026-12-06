# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""Memory-card backups. The engine keeps the card beside the game (<engine>\\games\\gdf\\gdf.ps2); the old PS2Native
port kept them in <game>\\data\\...\\memcards\\*.ps2."""

import datetime
import glob
import os
import shutil

import gdf_paths


def find_cards(game_folder):
    if not game_folder:
        return []
    top = [c for c in glob.glob(os.path.join(game_folder, "*.ps2"))
           if not os.path.basename(c).lower().startswith("explore")]
    data = os.path.join(game_folder, "data")
    cards = glob.glob(os.path.join(data, "**", "*.ps2"), recursive=True)
    return sorted(top) + sorted(c for c in cards if os.path.basename(os.path.dirname(c)).lower() == "memcards")


def backups_root():
    path = os.path.join(gdf_paths.user_dir(), "saves")
    os.makedirs(path, exist_ok=True)
    return path


def list_backups():
    root = backups_root()
    out = []
    for name in sorted(os.listdir(root), reverse=True):
        path = os.path.join(root, name)
        if os.path.isdir(path):
            cards = [c for c in os.listdir(path) if c.lower().endswith(".ps2")]
            out.append((name, path, cards))
    return out


def backup(game_folder, reason="manual", keep=15):
    cards = find_cards(game_folder)
    if not cards:
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = os.path.join(backups_root(), "%s_%s" % (stamp, reason))
    os.makedirs(dest, exist_ok=True)
    for c in cards:
        shutil.copy2(c, os.path.join(dest, os.path.basename(c)))
    with open(os.path.join(dest, "from.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(cards) + "\n")
    prune(keep)
    return dest


def prune(keep):
    items = list_backups()
    for _, path, _ in items[keep:]:
        shutil.rmtree(path, ignore_errors=True)


def restore(game_folder, backup_path):
    """Put a backup's cards back (the current ones are backed up first)."""
    cards = find_cards(game_folder)
    if not cards:
        raise RuntimeError("Memory card di folder game belum ada; main sekali dulu sampai save.")
    backup(game_folder, reason="before-restore", keep=1000)
    names = {os.path.basename(c).lower() for c in cards}
    if not any(n.lower() in names for n in os.listdir(backup_path) if n.lower().endswith(".ps2")):
        raise RuntimeError("Backup ini dari versi lama (PS2Native, Mcd001/Mcd002) dan tidak cocok dengan memory card "
                           "engine baru (%s)." % ", ".join(sorted(names)))
    target_dir = os.path.dirname(cards[0])
    restored = []
    for name in os.listdir(backup_path):
        if name.lower().endswith(".ps2"):
            shutil.copy2(os.path.join(backup_path, name), os.path.join(target_dir, name))
            restored.append(name)
    return restored
