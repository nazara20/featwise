# Petakode

Skill yang membuat AI agent mengenali modul project, memeriksa modul lain yang terhubung, dan mencatat perubahan.

AI sering hanya memperbaiki file yang disebut di prompt, lalu laporan, ekspor, atau role lain ikut rusak. Petakode menyimpan peta modul di repository Anda dan memasang aturan supaya AI membuka peta itu sebelum dan sesudah mengubah kode.

## Pasang

Butuh Node.js 22.20+ untuk pemasangan, serta Python 3.9+ dan git untuk alatnya. Dari folder project:

```sh
npx skills add nazara20/petakode
```

Lalu minta AI Anda:

> Petakan project ini dengan petakode.

## Bukti sudah terpasang

```sh
npx skills list
python3 docs/ai/petakode.py check
```

Perintah kedua menampilkan jumlah modul, alur, hubungan antarmodul, dan file yang terpetakan atau terlewat.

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
