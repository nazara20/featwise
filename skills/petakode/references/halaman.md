# Bentuk halaman

## Modul: `docs/ai/modules/<NAMA>.md`

Judul `Cakupan file` dan `Terhubung ke modul` serta baris `Istilah:` dibaca alat, jadi tulis persis seperti ini. Hapus bagian lain yang tidak relevan.

```markdown
# Presensi harian

Istilah: absen, absen pulang, terlambat, tombol absen

**Tujuan:** satu atau dua kalimat, termasuk role yang memakainya.

## Aturan bisnis

- Aturan, perubahan status, validasi, dan efek samping yang penting.

## Peta implementasi

| Kebutuhan | Lokasi |
|---|---|
| Simpan absen masuk | `user.absen.store` → [AbsenController](../../../app/Http/Controllers/AbsenController.php)`.store` |

Sertakan halaman, tabel, dan tes yang membuktikannya.

## Jebakan

- Perilaku yang tidak terlihat dari nama file atau mudah rusak.

## Cakupan file

- `app/Http/Controllers/Absen*.php`
- `resources/views/absen/**`

## Terhubung ke modul

- [Laporan](LAPORAN.md): ekspor membaca kolom `status`; status baru harus ditambahkan di `LaporanExport`
```

- `*` tidak melewati garis miring, `**` melewatinya. Satu pola per baris, di dalam backtick.
- Satu file boleh masuk beberapa modul. Setiap file source harus masuk minimal satu halaman.
- Jika benar-benar tidak ada hubungan, tulis `- Tidak ada: <alasan>`.

## Alur: `docs/ai/flows/<nama>.md`

Buat 2–5 alur yang melewati lebih dari satu modul, misalnya checkout. Lewati bila project kecil.

```markdown
# Alur: pemesanan sampai lunas

Modul: [Pesanan](../modules/PESANAN.md), [Pembayaran](../modules/PEMBAYARAN.md)

**Aktor dan pemicu:** siapa, dari halaman mana.

| # | Route | Action | Perubahan data | Berikutnya |
|---|---|---|---|---|

**Cabang dan akhir:** gagal, ditolak, kedaluwarsa, dan cara alur berakhir.

**Tes:** tautan ke tes.
```

Tautkan ke modul untuk detail, jangan menyalinnya.

## Indeks: `docs/ai/README.md`

Di bawah 100 baris: tujuan project, stack, tabel modul dengan istilah pengguna, tabel alur, dan bagian yang belum diverifikasi.

## Log: `docs/ai/log/YYYY-MM.md`

```markdown
## 2026-12-23 — Presensi: batas alasan terlambat jadi 20 karakter
- Diubah: `AbsenController`, `form.blade.php`
- Alasan: permintaan pengguna
- Sisa: tidak ada
```
