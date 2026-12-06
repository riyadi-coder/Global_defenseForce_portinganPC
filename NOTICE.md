# Pihak ketiga / Third-party notices

GDF Native Launcher © 2026 ry.riyadi. Launcher ini tidak membawa kode atau file milik pihak lain selain yang
disebut di bawah. Semua yang lain diunduh atau dibuat di PC pemain sendiri.

| Komponen | Dipakai untuk | Lisensi / sumber |
|---|---|---|
| [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) (exoteric33) | Engine yang menerjemahkan kode game PS2 jadi program PC native. Diunduh oleh launcher ke folder `GDFN`, tidak ikut di repo ini. | MIT |
| SDL2 (dari engine) | Launcher memanggil `SDL2.dll` milik game untuk membaca controller (halaman Kontroler). | zlib |
| Python + Tkinter | Bahasa dan toolkit UI launcher. | PSF License |
| Kode cheat Invincibility & No Reload | Cheat bawaan (`launcher/gdf_cheats.py`). | nolberto82, [gamehacking.org](https://gamehacking.org) (game 110910) |
| Patch widescreen 16:9 | Nilai FOV kamera (`launcher/gdf_cheats.py`). | Yourgrandma & Aced14, [PCSX2 patches](https://github.com/PCSX2/pcsx2_patches) (`SLES-54464_DD35AC9F.pnach`) |
| Patch tampilan 60 Hz | 2 baris yang dipasang launcher ke `runtime/src/gs/gs.cpp` engine (`launcher/gdf_engine.py`). | Ditulis untuk launcher ini |

## Yang TIDAK ada di repo ini

- File game, ISO, BIOS PS2, atau kode hasil terjemahan game. Pemain memakai salinan game miliknya sendiri
  (Global Defence Force PAL, SLES-54464).
- Artwork resmi game. Gambar header di halaman Main dibaca dari `user\art\hero.png` milik pemain dan
  tidak dibagikan.
- Memory card, save, log, atau setting pemain (folder `user\`).

Global Defence Force © SANDLOT / D3 PUBLISHER / D3Publisher of Europe. Proyek fan tidak resmi, tidak berafiliasi
dengan pemilik game maupun Sony Interactive Entertainment.
