# Petakode

Skill yang membuat AI agent mengenali modul project, memeriksa modul lain yang terhubung, dan mencatat perubahan.

AI sering hanya memperbaiki file yang disebut di prompt, lalu laporan, ekspor, atau role lain ikut rusak. Petakode menyimpan peta modul di repository Anda dan memasang aturan supaya AI membuka peta itu sebelum dan sesudah mengubah kode.

## Tata cara

Butuh Node.js 22.20+ untuk pemasangan, serta Python 3.9+ dan git untuk alatnya. Langkah 1 dan 2 cukup sekali per project.

### 1. Pasang

Buka terminal di folder project, lalu jalankan:

```sh
npx skills add nazara20/petakode -a claude-code -a codex -y
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gambar/1-pasang-gelap.png">
  <img src="docs/gambar/1-pasang-terang.png" width="680" alt="Terminal setelah pemasangan: Installation complete, Installed 1 skill, petakode terpasang untuk Codex dan Claude Code">
</picture>

Antigravity, OpenCode, dan GitHub Copilot memakai folder yang sama dengan Codex (`.agents/skills`), jadi tidak perlu ditambahkan.

Tanpa `-a` dan `-y`, pemasang akan bertanya dulu. Di daftar agent, **Claude Code belum tercentang**: tekan Spasi di barisnya sebelum Enter.

### 2. Petakan project

Buka chat baru di AI Anda, lalu tulis:

> Petakan project ini dengan petakode.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gambar/2-petakan-gelap.png">
  <img src="docs/gambar/2-petakan-terang.png" width="680" alt="Chat: pengguna meminta project dipetakan, AI menjawab Petakode aktif dengan 4 modul, 1 alur, 7 hubungan antarmodul, 8 file terpetakan, 0 terlewat">
</picture>

Pemasangan berhasil jika ada baris `Petakode aktif` dan `0 terlewat`. Anda bisa memeriksanya sendiri kapan saja:

```sh
python3 docs/ai/petakode.py check
```

Commit hasilnya supaya peta ikut tersedia di komputer lain.

### 3. Minta perubahan seperti biasa

Tidak perlu menyebut Petakode lagi. Di contoh ini permintaannya hanya soal pesanan, dan AI ikut membetulkan laporan dan pembayaran:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/gambar/3-minta-perubahan-gelap.png">
  <img src="docs/gambar/3-minta-perubahan-terang.png" width="680" alt="Chat: pengguna meminta status dibatalkan di pesanan, AI mengubah Pesanan, Laporan, dan Pembayaran, lalu menyebut modul lain yang diuji dan yang hanya dibaca">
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
| `docs/ai/petakode.py` | Alat pencari dan pemeriksa, tanpa dependency |
| `AGENTS.md` | Blok aturan Petakode; aturan Anda yang lain tidak diubah |

## Perintah

| Perintah | Guna |
|---|---|
| `find "absen pulang tidak bisa"` | Modul yang cocok dan modul yang bisa ikut terdampak |
| `affected` | Modul yang file-nya berubah dan modul lain yang perlu diperiksa |
| `check` | Tautan rusak, file yang belum terpetakan, dan hubungan tanpa alasan |

Awali dengan `python3 docs/ai/petakode.py`. AI menjalankannya sendiri karena diatur di `AGENTS.md`.

## AI yang didukung

Codex, OpenCode, GitHub Copilot, dan Antigravity membaca `AGENTS.md`. Claude Code membacanya langsung bila tidak ada `CLAUDE.md`; jika ada, isi `CLAUDE.md` dengan baris `@AGENTS.md`.

## Hasil uji

Diuji 23 Desember 2026 dengan Claude Sonnet pada dua aplikasi Laravel (presensi dan invoice). Tiap percobaan adalah chat baru yang mengerjakan satu fitur, 7 kali per kondisi. Agent tidak bisa menjalankan tes; tes dijalankan sesudahnya.

| | Tanpa Petakode | Dengan Petakode |
|---|---|---|
| Halaman modul dan log diperbarui tanpa diminta | 0 dari 7 | 7 dari 7 |
| Laporan menyebut modul lain yang diperiksa | 0 dari 7 | 6 dari 7 |
| Semua tes terkait lolos | 6 dari 7 | 5 dari 7 |
| Rata-rata biaya | $0,52 | $0,54 |
| Rata-rata panggilan alat | 39 | 47 |

Kondisi tanpa Petakode memang tidak punya peta untuk diperbarui, jadi baris pertama menunjukkan bahwa aturannya dipatuhi, bukan perbandingan kemampuan. Empat dari tujuh percobaan Petakode memakai aturan sebelum revisi terakhir.

Yang terbukti: perubahan selalu tercatat dan pemeriksaan modul lain hampir selalu dilaporkan. Yang **tidak** terbukti: hemat token atau kode yang lebih benar. Sampelnya kecil, dan AI selain Claude Code belum diuji menjalankan tugas.

## Pengembangan

```sh
tests/run.sh
```
