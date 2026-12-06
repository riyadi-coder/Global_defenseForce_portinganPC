# GDF Native Launcher - Copyright (c) 2026 ry.riyadi (https://www.tiktok.com/@ry.riyadi). All rights reserved.
"""A small ISO 9660 reader and builder for a PS2 disc whose files all sit in the root.

GDF finds its files by name (sceCdSearchFile, "cdrom0:\\EDF2.DAT;1"), so a disc image rebuilt
from the extracted files keeps working: no file is read by a fixed sector number.
An image dumped straight from your own disc is still the safest input.
"""

import datetime
import hashlib
import os
import re
import struct

SECTOR = 2048
SYSTEM_AREA = 16
# The order the files go on the rebuilt disc: small boot files first, the stream file last.
PREFERRED_ORDER = ["SYSTEM.CNF", "SLES_544.64", "IOPRP300.IMG", "EDF2.DAT", "D3LOGO.PSS", "OPMOVIE.PSS", "STEDF2.STR"]
_NAME_OK = re.compile(r"^[A-Z0-9_]{1,30}(\.[A-Z0-9_]{0,30})?$")


class IsoError(Exception):
    pass


# ---- helpers -------------------------------------------------------------------------------------

def _both16(v):
    return struct.pack("<H", v) + struct.pack(">H", v)


def _both32(v):
    return struct.pack("<I", v) + struct.pack(">I", v)


def _text(s, n):
    b = s.encode("ascii", "replace")[:n]
    return b + b" " * (n - len(b))


def _dir_date(ts):
    d = datetime.datetime.fromtimestamp(ts) if ts else datetime.datetime.now()
    return bytes([max(0, d.year - 1900), d.month, d.day, d.hour, d.minute, d.second, 0])


def _vol_date(d):
    return d.strftime("%Y%m%d%H%M%S").encode("ascii") + b"00" + b"\x00"


def _dir_record(name_bytes, lba, size, ts, is_dir):
    length = 33 + len(name_bytes)
    pad = b"\x00" if length % 2 else b""
    length += len(pad)
    rec = bytes([length, 0]) + _both32(lba) + _both32(size) + _dir_date(ts)
    rec += bytes([2 if is_dir else 0, 0, 0]) + _both16(1) + bytes([len(name_bytes)]) + name_bytes + pad
    assert len(rec) == length
    return rec


def _sectors(size):
    return (size + SECTOR - 1) // SECTOR


# ---- reading -------------------------------------------------------------------------------------

def list_root(iso_path):
    """[(name, lba, size)] of the files in the image's root directory."""
    with open(iso_path, "rb") as f:
        f.seek(SYSTEM_AREA * SECTOR)
        pvd = f.read(SECTOR)
        if len(pvd) < SECTOR or pvd[0] != 1 or pvd[1:6] != b"CD001":
            raise IsoError("Bukan image ISO 9660 2048-byte (PVD tidak ketemu di sektor 16).")
        root = pvd[156:190]
        root_lba = struct.unpack("<I", root[2:6])[0]
        root_size = struct.unpack("<I", root[10:14])[0]
        f.seek(root_lba * SECTOR)
        data = f.read(root_size)
    out = []
    pos = 0
    while pos < len(data):
        length = data[pos]
        if length == 0:
            pos = (pos // SECTOR + 1) * SECTOR
            continue
        rec = data[pos:pos + length]
        name_len = rec[32]
        name = rec[33:33 + name_len]
        flags = rec[25]
        if name not in (b"\x00", b"\x01") and not flags & 2:
            text = name.decode("ascii", "replace").split(";")[0]
            out.append((text, struct.unpack("<I", rec[2:6])[0], struct.unpack("<I", rec[10:14])[0]))
        pos += length
    return out


def read_file(iso_path, name):
    for n, lba, size in list_root(iso_path):
        if n.upper() == name.upper():
            with open(iso_path, "rb") as f:
                f.seek(lba * SECTOR)
                return f.read(size)
    raise IsoError("%s tidak ada di root image." % name)


def parse_system_cnf(text):
    """{'boot': 'SLES_544.64', 'serial': 'SLES-54464', 'vmode': 'PAL', 'ver': '1.02'}"""
    info = {}
    for line in text.splitlines():
        if "=" not in line:
            continue
        key, value = [x.strip() for x in line.split("=", 1)]
        info[key.upper()] = value
    boot = info.get("BOOT2", "")
    m = re.search(r"\\([A-Za-z0-9_.]+)(;1)?$", boot)
    exe = m.group(1) if m else ""
    serial = ""
    m2 = re.match(r"^([A-Z]{4})_(\d{3})\.(\d{2})$", exe.upper())
    if m2:
        serial = "%s-%s%s" % m2.groups()
    return {"boot": exe, "serial": serial, "vmode": info.get("VMODE", ""), "ver": info.get("VER", "")}


def iso_info(iso_path):
    cnf = read_file(iso_path, "SYSTEM.CNF").decode("ascii", "replace")
    info = parse_system_cnf(cnf)
    info["files"] = list_root(iso_path)
    return info


def folder_info(folder):
    path = os.path.join(folder, "SYSTEM.CNF")
    with open(path, "r", encoding="ascii", errors="replace") as f:
        return parse_system_cnf(f.read())


# ---- building ------------------------------------------------------------------------------------

def plan_files(folder):
    entries = []
    for name in os.listdir(folder):
        path = os.path.join(folder, name)
        if os.path.isdir(path):
            raise IsoError("Folder %r punya subfolder (%s); builder ini cuma untuk file di root." % (folder, name))
        upper = name.upper()
        if not _NAME_OK.match(upper):
            raise IsoError("Nama file %r tidak valid untuk ISO 9660." % name)
        entries.append((upper, path, os.path.getsize(path), os.path.getmtime(path)))
    if not any(e[0] == "SYSTEM.CNF" for e in entries):
        raise IsoError("SYSTEM.CNF tidak ada di %s." % folder)
    rank = {n: i for i, n in enumerate(PREFERRED_ORDER)}
    entries.sort(key=lambda e: (rank.get(e[0], len(rank)), e[0]))
    return entries


def build_iso(folder, out_path, volume_id="GDF", progress=None):
    """Write a 2048-byte-sector ISO of every file in `folder` (root only). Returns out_path."""
    files = plan_files(folder)
    names = [(n + ";1").encode("ascii") for n, _, _, _ in files]

    # Root directory: ".", "..", then the files; records never cross a sector.
    sizes = [34, 34] + [33 + len(b) + (1 if (33 + len(b)) % 2 else 0) for b in names]
    root_sectors, used = 1, 0
    for s in sizes:
        if used + s > SECTOR:
            root_sectors += 1
            used = 0
        used += s

    lba_lpath, lba_mpath, lba_root = 18, 19, 20
    lba = lba_root + root_sectors
    layout = []
    for (name, path, size, mtime), nb in zip(files, names):
        layout.append((name, nb, path, size, mtime, lba))
        lba += max(1, _sectors(size))
    total_sectors = lba
    now = datetime.datetime.now()
    root_size = root_sectors * SECTOR

    # Root directory sectors.
    root = bytearray()
    cur = bytearray()
    recs = [_dir_record(b"\x00", lba_root, root_size, now.timestamp(), True),
            _dir_record(b"\x01", lba_root, root_size, now.timestamp(), True)]
    # Records sorted by name, as ISO 9660 wants; the data keeps PREFERRED_ORDER on the disc.
    recs += [_dir_record(nb, l, size, mtime, False) for _, nb, _, size, mtime, l in sorted(layout, key=lambda e: e[1])]
    for r in recs:
        if len(cur) + len(r) > SECTOR:
            root += cur + b"\x00" * (SECTOR - len(cur))
            cur = bytearray()
        cur += r
    root += cur + b"\x00" * (SECTOR - len(cur))
    assert len(root) == root_size

    # Path tables (one entry: the root).
    lpath = bytes([1, 0]) + struct.pack("<I", lba_root) + struct.pack("<H", 1) + b"\x00\x00"
    mpath = bytes([1, 0]) + struct.pack(">I", lba_root) + struct.pack(">H", 1) + b"\x00\x00"

    pvd = bytearray(SECTOR)
    pvd[0] = 1
    pvd[1:6] = b"CD001"
    pvd[6] = 1
    pvd[8:40] = _text("PLAYSTATION", 32)
    pvd[40:72] = _text(volume_id.upper(), 32)
    pvd[80:88] = _both32(total_sectors)
    pvd[120:124] = _both16(1)
    pvd[124:128] = _both16(1)
    pvd[128:132] = _both16(SECTOR)
    pvd[132:140] = _both32(len(lpath))
    pvd[140:144] = struct.pack("<I", lba_lpath)
    pvd[148:152] = struct.pack(">I", lba_mpath)
    pvd[156:190] = _dir_record(b"\x00", lba_root, root_size, now.timestamp(), True)
    pvd[190:318] = _text("", 128)
    pvd[318:446] = _text("", 128)
    pvd[446:574] = _text("GDF NATIVE LAUNCHER", 128)
    pvd[574:702] = _text("PLAYSTATION", 128)
    pvd[702:813] = _text("", 111)
    pvd[813:830] = _vol_date(now)
    pvd[830:847] = _vol_date(now)
    pvd[847:864] = b"0" * 16 + b"\x00"
    pvd[864:881] = b"0" * 16 + b"\x00"
    pvd[881] = 1

    term = bytearray(SECTOR)
    term[0] = 255
    term[1:6] = b"CD001"
    term[6] = 1

    total_bytes = total_sectors * SECTOR
    done = 0
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".part"
    with open(tmp, "wb") as out:
        out.write(b"\x00" * (SYSTEM_AREA * SECTOR))
        out.write(pvd)
        out.write(term)
        out.write(lpath + b"\x00" * (SECTOR - len(lpath)))
        out.write(mpath + b"\x00" * (SECTOR - len(mpath)))
        out.write(root)
        done = out.tell()
        for name, _, path, size, _, l in layout:
            assert out.tell() == l * SECTOR, name
            with open(path, "rb") as src:
                while True:
                    chunk = src.read(4 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if progress:
                        progress(done, total_bytes, name)
            pad = max(1, _sectors(size)) * SECTOR - size
            out.write(b"\x00" * pad)
            done += pad
    if os.path.getsize(tmp) != total_bytes:
        raise IsoError("Ukuran ISO tidak cocok (%d vs %d)." % (os.path.getsize(tmp), total_bytes))
    os.replace(tmp, out_path)
    return out_path


def _edges_digest(f, offset, size, span=1 << 20):
    h = hashlib.sha1()
    f.seek(offset)
    h.update(f.read(min(span, size)))
    if size > span:
        f.seek(offset + size - span)
        h.update(f.read(span))
    return h.hexdigest()


def verify_iso(folder, iso_path):
    """Compare each file in `folder` with its copy in the image (size, then the first and last MiB)."""
    problems = []
    in_iso = {n.upper(): (lba, size) for n, lba, size in list_root(iso_path)}
    with open(iso_path, "rb") as iso:
        for name, path, size, _ in plan_files(folder):
            if name not in in_iso:
                problems.append("%s: tidak ada di ISO" % name)
                continue
            lba, isize = in_iso[name]
            if isize != size:
                problems.append("%s: ukuran beda (%d vs %d)" % (name, isize, size))
                continue
            with open(path, "rb") as src:
                if _edges_digest(src, 0, size) != _edges_digest(iso, lba * SECTOR, size):
                    problems.append("%s: isi beda" % name)
    return problems
