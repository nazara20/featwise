---
name: petakode
description: Membuat dan merawat peta project di docs/ai/ supaya AI agent menemukan modul yang tepat, memahami tujuan permintaan, memeriksa modul lain yang terhubung, dan mencatat perubahan. Gunakan saat pengguna meminta memetakan project, membuat atau memperbarui docs/ai, knowledge base, atau dokumentasi untuk AI, memasang Petakode, atau mengeluh AI tidak paham project atau hanya memperbaiki satu modul. Also use for "map this codebase", "project knowledge base for agents", or "document modules for AI".
---

# Petakode

Hasil akhirnya tiga hal di repository pengguna: peta di `docs/ai/`, alat `docs/ai/petakode.py`, dan aturan kerja di `AGENTS.md`. Aturan itulah yang bekerja di setiap chat, termasuk di AI yang tidak memasang skill ini.

## 1. Lihat kondisi project

Cek `git status`, file instruksi (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`), dan `docs/ai/`. Lalu pilih:

- **Belum ada peta:** kerjakan bagian 2 sampai 6.
- **Peta lama tanpa Petakode:** kerjakan bagian 2, lalu lengkapi halaman yang ada. Jangan menulis ulang isi yang masih benar.
- **Petakode sudah terpasang:** jalankan `python3 docs/ai/petakode.py check`, lalu `affected <commit terakhir yang menyentuh docs/ai>`, dan perbaiki hanya halaman yang disebut.
- **Pengguna hanya minta diperiksa:** jalankan `check` dan bandingkan isi beberapa halaman dengan source. Laporkan tanpa mengubah file.

## 2. Pasang

Jalankan dari root repository pengguna, dengan path folder skill ini:

```sh
python3 <folder-skill>/scripts/petakode.py init
```

Perintah ini aman diulang dan tidak menimpa aturan atau indeks yang ada. Tindak lanjuti pesannya:

- **`CLAUDE.md` atau `GEMINI.md` belum memuat `@AGENTS.md`:** tambahkan baris `@AGENTS.md` di atasnya. Claude Code tidak membaca `AGENTS.md` bila ada `CLAUDE.md`. Jika isinya salinan `AGENTS.md`, pindahkan aturan yang unik, lalu sisakan barisnya saja, karena salinan mudah usang dan saling bertentangan. Jangan membuat kedua file itu bila belum ada.
- **Ada blok aturan docs yang lama di `AGENTS.md`:** gabungkan agar tidak ada dua kebijakan.
- **File masuk `.gitignore`:** beri tahu pengguna bahwa peta hanya berlaku di komputer ini.

## 3. Kenali modul dari source

Mulai dari route, menu, dan manifest, bukan dari tebakan nama folder. Satu modul adalah satu area yang dikenali pengguna, misalnya "Presensi" atau "Invoice", bukan satu lapisan teknis seperti "Controllers". Project kecil biasanya cukup 3–6 modul, project sedang 6–12.

Kode bersama seperti layout, helper, dan konfigurasi masuk ke satu modul tersendiri, misalnya `FONDASI`. File yang tidak perlu dipetakan ditulis di `docs/ai/petakode.json`: `{"ignore": ["legacy/**"]}`.

Jangan membaca `.env`, kredensial, dump database, atau data pengguna. Jangan menjalankan migration, seeder, atau perintah yang mengubah data.

## 4. Tulis halaman

Baca [references/halaman.md](references/halaman.md) untuk bentuk halaman modul, alur, indeks, dan log. Dua bagian menentukan apakah peta ini berguna:

- **`Istilah:`** berisi kata yang diucapkan pengguna, seperti nama menu, tombol, status, dan sebutan sehari-hari. `find` memakainya untuk menerjemahkan permintaan ke modul.
- **`## Terhubung ke modul`** berisi modul yang ikut terdampak bila modul ini berubah, beserta alasan konkretnya. Temukan dengan mencari pemakai model, tabel, status, service, dan komponen modul ini di seluruh repo. Alasan seperti "saling berkaitan" tidak membantu; tulis apa yang rusak dan di mana.

Cukup tulis hubungan dari satu sisi. Alat akan menampilkannya dari dua arah.

Tulis hanya yang sudah dilihat di source. Tandai yang belum pasti sebagai "belum diverifikasi". Jangan mendokumentasikan hal yang cepat diketahui dari satu pencarian; utamakan aturan bisnis, hubungan, dan jebakan yang tidak terlihat dari nama file. Usahakan satu halaman di bawah 12 KB.

## 5. Uji peta

1. `python3 docs/ai/petakode.py check` harus lolos.
2. Jalankan `find` dengan 3 kalimat gaya pengguna untuk fitur berbeda. Jika modulnya salah, perbaiki `Istilah:`.
3. Ambil satu commit lama yang menyentuh beberapa file, lalu bandingkan `find <salah satu path>` dengan file lain di commit itu. Jika modul lain tidak muncul, ada hubungan yang belum tercatat.

## 6. Laporkan

Tampilkan baris hasil `check` apa adanya sebagai bukti pemasangan, contoh `find` yang dicoba, bagian yang belum diverifikasi, dan file yang berubah. Jangan commit atau push tanpa diminta. Jangan menjanjikan penghematan token, karena hasilnya bergantung pada project dan tugas.
