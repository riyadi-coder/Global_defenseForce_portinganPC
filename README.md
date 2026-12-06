<p align="center">
  <img src="launcher/assets/ry_logo_128.png" width="96" alt="RY">
</p>

<h1 align="center">GDF Native Launcher</h1>

<p align="center">
  <b>Global Defence Force (PS2, PAL SLES-54464) jadi game PC native, tanpa BIOS.</b><br>
  by <b>ry.riyadi</b> · <a href="https://www.tiktok.com/@ry.riyadi">tiktok.com/@ry.riyadi</a><br>
  Repo resmi: <a href="https://github.com/riyadi-coder/Global_defenseForce_portinganPC">github.com/riyadi-coder/Global_defenseForce_portinganPC</a>
</p>

---

Launcher ini mengubah ISO Global Defence Force milikmu sendiri menjadi program Windows native lewat engine
[ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) (static recompilation). Tidak pakai emulator
biasa, tidak perlu BIOS PS2. Cukup siapkan ISO, klik **SIAPKAN GAME** sekali, lalu **MAIN**.

> Proyek fan tidak resmi. Repo ini **tidak berisi** file game, ISO, BIOS, atau artwork resmi. Pakai salinan game
> milikmu sendiri.

## Download

Ambil **`GDF-Native-Launcher-vX.Y.Z-Windows.zip`** di halaman
[**Releases**](https://github.com/riyadi-coder/Global_defenseForce_portinganPC/releases/latest)
(bukan "Source code"). Ekstrak, jalankan `GDF Native Launcher.exe`, ikuti `CARA PAKAI.txt`.

## Fitur

| Halaman | Isi |
|---|---|
| **Main** | Setup sekali klik, MAIN dan HENTIKAN GAME, ganti ISO (build ulang otomatis), sesi terakhir (fps, suara), "Bikin lebih lancar" |
| **Kontroler** | Keyboard & mouse (tangkap tombol, preset, mouse jadi kamera). Gamepad: atur tombol satu per satu + Edit manual gaya RPCS3/Dolphin dengan gambar controller yang menyala. Stik USB generik ikut bisa dipakai |
| **Cheat** | Kebal (Invincibility), Tanpa reload (No Reload), dan kode sendiri (raw CodeBreaker/Action Replay atau PCSX2) |
| **Grafis & FPS** | Resolusi 1x-4x, Direct3D 12 / Vulkan, gaya gambar, layar penuh, **widescreen 16:9**, **mode 60 Hz**, batas FPS, VSync, overclock CPU PS2, prioritas tinggi |
| **Save** | Backup otomatis memory card sebelum main, backup manual, restore |
| **Log** | Log game, build, dan launcher |

Bahasa: Indonesia / English.

## Yang dibutuhkan

- Windows 10/11 64-bit, GPU yang mendukung Direct3D 12 atau Vulkan.
- **Python 3.10+** kalau menjalankan dari source (atau pakai `GDF Native Launcher.exe` dari Releases).
- ISO **Global Defence Force PAL Eropa, serial SLES-54464** (termasuk versi Undub PAL). Versi Jepang (SLPM-62652)
  belum bisa.
- Internet untuk setup pertama (engine + alat build ±300 MB) dan ruang disk ±3 GB.

## Cara pakai

1. Download repo ini (Code → Download ZIP) atau release terbaru, lalu ekstrak ke folder dengan path pendek
   (misal `D:\GDF\LAUNCHER`). Engine membatasi path maksimal 90 karakter.
2. Jalankan `run.bat` (atau `GDF Native Launcher.exe`).
3. Di halaman **Main**, pilih ISO game, lalu klik **SIAPKAN GAME**. Pertama kali 15-40 menit (download + build).
4. Klik **MAIN**.

Di dalam game: **F1** menu cepat & daftar tombol, **F2** gaya gambar, **F5 / F8** quick save / load,
**F11** layar penuh. Simpan progres lewat **EDF Headquarters → Save** (game tidak punya autosave).

## Build .exe

```bat
build.bat
```

Hasilnya `dist\GDF Native Launcher\` (PyInstaller, satu folder, ikon RY) plus
`dist\GDF-Native-Launcher-vX.Y.Z-Windows.zip` yang siap di-upload ke Releases.

## Struktur

```
LAUNCHER\
  launcher\        kode launcher (Python + Tkinter) dan assets (logo RY, entry point GDF)
  user\            setting, log, backup save, layout gamepad, cheat (dibuat saat dipakai, tidak di-upload)
  run.bat          menjalankan launcher dari source
  build.bat        membuat .exe
<folder projek>\GDFN\   engine + game hasil build (dibuat launcher, tidak di-upload)
```

## Kredit

- Launcher, UI, logo RY: **ry.riyadi**
- Engine: [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) oleh exoteric33 (MIT)
- Kode cheat: nolberto82 ([gamehacking.org](https://gamehacking.org))
- Patch widescreen: Yourgrandma & Aced14 ([PCSX2 patches](https://github.com/PCSX2/pcsx2_patches))

Detail lengkap: [NOTICE.md](NOTICE.md). Riwayat versi: [CHANGELOG.md](CHANGELOG.md).

## Lisensi

© 2026 **ry.riyadi**. All rights reserved. Boleh dipakai gratis untuk main dengan game milik sendiri; tidak boleh
diupload ulang, diakui sebagai buatan sendiri, atau dijual. Lihat [LICENSE](LICENSE).

Global Defence Force © SANDLOT / D3 PUBLISHER / D3Publisher of Europe. PlayStation dan PS2 adalah merek dagang
Sony Interactive Entertainment. Proyek ini tidak berafiliasi dengan mereka.
