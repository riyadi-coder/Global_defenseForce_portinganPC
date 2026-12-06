# Changelog

Semua versi GDF Native Launcher oleh **ry.riyadi**.

## v0.5.0 (2026-12-06)
- **Cheat**: halaman baru. Cheat bawaan Kebal (Invincibility) dan Tanpa reload (No Reload), plus kode sendiri
  (raw CodeBreaker/Action Replay atau baris PCSX2). Cheat dipasang ke program game waktu build.
- **Widescreen 16:9** di Grafis & FPS (patch FOV dari PCSX2 patches).
- **Mode 60 Hz**: game jalan 60 fps dengan gambar utuh (perbaikan tampilan dipasang ke engine).
- Batas FPS ikut mode (25/30, 17/20).
- Preset grafis diukur ulang di RTX 3080 Ti: Seimbang = 2x + Vulkan (disarankan), Kualitas = 3x + Vulkan. 3x/4x ditandai berat.
- Tulisan "no BIOS" di bawah versi dihapus.

## v0.4.0 (2026-12-06)
- **Kontroler**: keyboard & mouse (tangkap tombol, preset, mouse jadi stik) dan gamepad (atur tombol satu per
  satu + Edit manual gaya RPCS3/Dolphin dengan gambar controller yang menyala). Stik USB generik jadi bisa dipakai.
- **HENTIKAN GAME** (game ditutup baik-baik, memory card tetap tersimpan).
- **Grafis & FPS**: preset Ringan/Seimbang/Kualitas, batas FPS, VSync, overclock CPU PS2, mipmap, prioritas tinggi,
  rekam diagnosa lag.
- Tema baru ungu malam + emas, header artwork (dari file pemain sendiri), "by ry.riyadi" + link TikTok.
- Kotak File game (ISO) dengan tombol ganti ISO; "Siap main" hanya kalau ISO ada.
- "Bikin lebih lancar": compile program grafis yang terekam waktu main.
- Halaman Engine dan tombol-tombol yang jarang dipakai dihapus; sisa jalur PS2Native/BIOS dibersihkan.
- Dwibahasa Indonesia / English.

## v0.3.0 (2026-12-05)
- Pindah ke engine ps2-native-recomp: **tanpa BIOS**. Pilih ISO, SIAPKAN GAME, MAIN.
- Daftar 92 entry point GDF (`assets/gdf_entries.txt`) supaya build tidak berhenti di "missing code".

## v0.2.0 (2026-12-05)
- Versi awal dengan PS2Native (butuh BIOS). Sudah tidak dipakai.
