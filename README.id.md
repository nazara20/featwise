# Featwise

[English](README.md) | **Bahasa Indonesia**

Skill yang membantu AI agent menemukan modul yang tepat, memeriksa modul lain yang terhubung, dan mencatat perubahan.

AI sering hanya memperbaiki file yang disebut di prompt, lalu laporan, ekspor, atau role lain ikut rusak. Featwise menyimpan peta modul di repository Anda dan memasang aturan supaya AI membuka peta itu sebelum dan sesudah mengubah kode.

<a href="https://cdn.jsdelivr.net/gh/nazara20/featwise@main/docs/videos/featwise-id.mp4"><img src="docs/images/video-id.png" width="680" alt="Putar video Featwise: peta modul project untuk AI Anda"></a>

Lihat cara kerjanya (43 detik, bersuara). Animasinya ilustrasi berdasarkan project contoh di bawah.

## Tata cara

Butuh Node.js 22.20+ untuk pemasangan, serta Python 3.9+ dan git untuk alatnya. Langkah 1 dan 2 cukup sekali per project.

### 1. Pasang

Buka terminal di folder project, lalu jalankan:

```sh
npx skills add nazara20/featwise -a claude-code -a codex -y
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/1-install-dark.png">
  <img src="docs/images/1-install-light.png" width="680" alt="Terminal setelah pemasangan: Installation complete, Installed 1 skill, featwise terpasang untuk Codex dan Claude Code">
</picture>

Antigravity, OpenCode, dan GitHub Copilot memakai folder yang sama dengan Codex (`.agents/skills`), jadi tidak perlu ditambahkan.

Tanpa `-a` dan `-y`, pemasang akan bertanya dulu. Di daftar agent, **Claude Code belum tercentang**: tekan Spasi di barisnya sebelum Enter.

### 2. Petakan project

Buka chat baru di AI Anda, lalu tulis:

> Petakan project ini dengan featwise.

Jika AI meminta izin menjalankan `featwise.py`, setujui. Tanpa itu, aturannya tidak terpasang.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/2-map-id-dark.png">
  <img src="docs/images/2-map-id-light.png" width="680" alt="Chat: pengguna meminta project dipetakan, AI melaporkan Featwise active dengan 4 modul, 1 alur, 5 hubungan antarmodul, 8 file terpetakan, 0 terlewat">
</picture>

Pemasangan berhasil jika ada baris `Featwise active` dan `0 missed` (0 file terlewat). Anda bisa memeriksanya sendiri kapan saja:

```sh
python3 docs/ai/featwise.py check
```

Commit hasilnya supaya peta ikut tersedia di komputer lain.

### 3. Minta perubahan seperti biasa

Tidak perlu menyebut Featwise lagi. Di contoh ini permintaannya hanya soal pesanan, dan AI ikut membetulkan pembayaran dan laporan:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/3-change-id-dark.png">
  <img src="docs/images/3-change-id-light.png" width="680" alt="Chat: pengguna meminta status dibatalkan di pesanan, AI mengubah Pesanan, Pembayaran, dan Laporan, lalu memperbarui tes dan dokumen">
</picture>

Jika laporan AI tidak menyebut modul lain, tanyakan: "Modul lain sudah dicek?"

Teks di gambar diambil dari percobaan sungguhan memakai Claude Sonnet pada project contoh berisi 8 file. Tanda "…" berarti sebagian teks dipotong. Ini satu contoh; angka perbandingannya ada di [Hasil uji](#hasil-uji).

## Yang dibuat di project

| File | Isi |
|---|---|
| `docs/ai/README.md` | Indeks modul dan istilah yang dipakai pengguna |
| `docs/ai/modules/` | Aturan bisnis, lokasi kode, dan modul yang terhubung |
| `docs/ai/flows/` | Alur yang melewati beberapa modul |
| `docs/ai/log/` | Catatan perubahan per bulan |
| `docs/ai/featwise.py` | Alat pencari dan pemeriksa, tanpa dependency |
| `AGENTS.md` | Blok aturan Featwise; aturan Anda yang lain tidak diubah |

Peta ditulis dalam bahasa yang sudah dipakai project Anda. Aturan dan pesan alatnya berbahasa Inggris.

## Perintah

| Perintah | Guna |
|---|---|
| `find "absen pulang tidak bisa"` | Modul yang cocok dan modul yang bisa ikut terdampak |
| `affected` | Modul yang file-nya berubah dan modul lain yang perlu diperiksa |
| `check` | Tautan rusak, file yang belum terpetakan, dan hubungan tanpa alasan |

Awali dengan `python3 docs/ai/featwise.py`. Aturan di `AGENTS.md` menyuruh AI menjalankannya.

## AI yang didukung

Codex, OpenCode, GitHub Copilot, dan Antigravity membaca `AGENTS.md`. Claude Code membacanya langsung bila tidak ada `CLAUDE.md`; jika ada, tambahkan baris `@AGENTS.md` di dalamnya.

## Hasil uji

Diuji 23 Desember 2026 dengan Claude Sonnet pada dua aplikasi Laravel (presensi dan invoice). Tiap percobaan adalah chat baru yang mengerjakan satu fitur, 7 kali per kondisi. Agent tidak bisa menjalankan tes; tes dijalankan sesudahnya.

| | Tanpa | Dengan |
|---|---|---|
| Halaman modul dan log diperbarui tanpa diminta | 0 dari 7 | 7 dari 7 |
| Laporan menyebut modul lain yang diperiksa | 0 dari 7 | 6 dari 7 |
| Semua tes terkait lolos | 6 dari 7 | 5 dari 7 |
| Rata-rata biaya | $0,52 | $0,54 |
| Rata-rata panggilan alat | 39 | 47 |

Percobaan ini memakai versi bahasa Indonesia, saat skill masih bernama Petakode, dan empat dari tujuh memakai aturan sebelum revisi terakhir. Versi bahasa Inggris baru dicoba pada project contoh di atas. Kondisi tanpa skill tidak punya peta untuk diperbarui, jadi baris pertama menunjukkan bahwa aturannya dipatuhi, bukan perbandingan kemampuan.

Yang terbukti: perubahan selalu tercatat dan pemeriksaan modul lain hampir selalu dilaporkan. Yang **tidak** terbukti: hemat token atau kode yang lebih benar. Sampelnya kecil, dan AI selain Claude Code belum diuji menjalankan tugas.

## Pengembangan

```sh
tests/run.sh
```

## Lisensi

[MIT](LICENSE), kecuali video di `docs/videos`: suaranya dibuat dengan [ElevenLabs](https://elevenlabs.io) dan hanya untuk pemakaian nonkomersial.
