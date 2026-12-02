# Pemetaan uji pensiun T7h: test_t7_target_tulis.py -> uji pengganti

Tanggal: 2 Desember 2026. Alasan pensiun: uji lama menggerakkan **formulir target
per-mapel Al Qur'an** (`/target/alquran` versi lama, tiga isian terpisah per bidang)
yang **sudah diganti halaman paket sejak T7d** (satu baris per santri, `ajukan_target_paket`).
Semua 36 pernyataan (`catat(...)`) dipetakan di bawah; berkas dihapus hanya karena
semuanya terpetakan. Pengujian T7h sendiri ada di `test_t7_target_usulan.py`.

Singkatan berkas:
- `paket-db` = `scripts/qa/test_t7d_paket_alquran.py` (RPC paket Al Qur'an, database)
- `paket-ui` = `scripts/qa/test_t7d_paket_ui_e2e.py` (halaman paket, tulis lewat UI)
- `target-ui` = `scripts/qa/test_t7_target_ui.py` (halaman `/target`, tampilan & hak)
- `tujuan` = `scripts/qa/test_t7c_target_tujuan.py` (RPC tujuan akhir, per role)
- `gabungan` = `scripts/qa/test_t7c_simpan_gabungan.py` (simpan gabungan + laporan)
- `kalender` = `scripts/qa/test_t8a_ui.py` (kalender, HE, kunci bulan)
- `t7h` = `scripts/qa/test_t7h_target_usulan.py` (uji baru T7h)
- `rls` = `scripts/qa/rls_matrix.py` (matriks RLS: penyetujuan target per role)

| # | Pernyataan di test_t7_target_tulis.py | Uji pengganti | Catatan |
|---|---|---|---|
| 1 | S1 halaman target pengampu: halaqah amanah tanpa 'Semua halaqah' | target-ui 13; rls | |
| 2 | S1a bulan berlaku default = bulan berjalan | target-ui 11b, 11e | |
| 3 | S1b pesan 'diajukan' tampil setelah Simpan | paket-ui 1; t7h 1a | |
| 4 | S1c tiga target uji tampil berstatus Diajukan | paket-ui 1 | kini SATU baris per santri, tiga bidang |
| 5 | S1d database: 3 baris diajukan, approved_by kosong, pengaju pengampu | paket-db 2a; t7h 1a | ATOMIK satu paket_id |
| 6 | S1e pengampu TIDAK melihat tombol Setujui/Tolak | target-ui 14; tujuan C1; rls | |
| 7 | S1f bulan lewat: pengampu diberi peringatan & Simpan dinonaktifkan | paket-db 10a; kalender "Input pengampu: bulan terkunci ditolak" | |
| 8 | S2a Masul Al Quran dialihkan dari /target/wasilah ke /target/alquran | target-ui 1 | |
| 9 | S2b dialog setujui menyebut sasaran, mapel, nilai, bulan | paket-ui 5 | teks dialog TIDAK dicek kata per kata; dinyatakan sebagian |
| 10 | S2c pesan 'target disetujui' tampil | paket-ui 5 | |
| 11 | S2d pesan 'target ditolak' tampil | paket-ui 6 | |
| 12 | S2e database: Tilawah disetujui oleh Masul Al Quran | paket-db 4a | |
| 13 | S2f database: Tahfidz ditolak + alasan tersimpan | paket-db 4b, 4c | |
| 14 | S2g laporan (v_monthly_report) memakai target baru | tujuan F2; gabungan 9a, 9b | |
| 15 | S3a Masul Wasilah dialihkan dari /target/alquran ke /target/wasilah | target-ui 7 | |
| 16 | S3b target Al Qur'an uji tidak terlihat di domain Wasilah | target-ui 7, 8, 9 | |
| 17 | S3c Masul lintas domain tidak menyetujui: target tetap 'diajukan' | tujuan C4, D2; rls | |
| 18 | S4a pengampu melihat status Ditolak dan alasannya | paket-ui 6 | |
| 19 | S4b dialog batalkan menjelaskan 'bukan dihapus' | tujuan E5; paket-ui 7 | |
| 20 | S4c pesan 'dibatalkan' tampil | paket-ui 7 | |
| 21 | S4d database: Kitabah berstatus dibatalkan | tujuan E5; paket-db 4e | |
| 22 | S5a bulan lewat: Mudir/Admin melihat centang konfirmasi & Simpan terkunci | paket-db 10b; kalender "Kunci bulan" | |
| 23 | S5b setelah dicentang, Simpan aktif | paket-db 10b | |
| 24 | S5c target bulan lewat tersimpan (pesan sukses) | paket-db 10b | |
| 25 | S5d database: target bulan lewat disetujui, pengaju Mudir | paket-db 10b | |
| 26 | S5e bulan terkunci: peringatan + centang konfirmasi | tujuan D5; kalender "Kunci bulan"/"Buka kunci" | |
| 27 | S6a 1280 px: /target -> /target/alquran, 3 tab | target-ui 1, 2, 6b | |
| 28 | S6b 1280 px: klik tab mengganti URL | target-ui 7 | |
| 29 | S6c 360 px: URL benar, 3 tab >=44 px, tidak bergeser | t7e "HP 360 px tanpa geser samping" | ukuran sentuh >=44 px spesifik halaman target TIDAK ada penggantinya (dilaporkan) |
| 30 | konsol browser bersih | paket-ui 10; t7e "konsol browser bersih" | |
| 31 | data uji dipulihkan: tidak ada baris target lama yang hilang | paket-ui "Semua data dipulihkan PERSIS + sidik jari SAMA" | |
| 32 | data uji dipulihkan: nilai baris target lama tidak berubah | (sama) | |
| 33 | tidak ada baris target uji (bertanda) yang tertinggal | (sama); bersihkan_residu_qa.py | |
| 34 | baris target baru milik orang lain dibiarkan utuh | (sama) | |
| 35 | sidik jari database SAMA | (sama); pelari qa_test membandingkan | |
| 36 | change_log bertambah (append-only, baris lama utuh) | (sama); migrasi 000042 audit | |

Yang **tidak** dipetakan 1:1 (jujur dilaporkan):
- S2b (isi dialog setujui kata per kata) hanya tercakup sebagian oleh `paket-ui 5`;
  tidak ada pengganti yang memeriksa teks dialog secara eksplisit.
- S6c (ukuran sentuh >=44 px pada halaman target) diuji oleh `t7e` secara lintas halaman,
  bukan spesifik halaman target.
