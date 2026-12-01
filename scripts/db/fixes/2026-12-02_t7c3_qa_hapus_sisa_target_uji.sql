-- Perbaikan QA (T8a [2a-5]): hapus 5 target Wasilah sisa uji yang tidak ada di produksi.
--
-- Latar: putaran E2E test_t7c3_e2e.py 1 Desember 2026 13:29 lokal (06:29 UTC) berhenti
-- keras sehingga blok finally (pulihkan_data) tidak sempat jalan. Lima baris `targets`
-- tersisa; salah satunya berstatus `disetujui` sehingga simpan gabungan berikutnya DITOLAK
-- sah dengan pesan "Target bulan depan sudah disetujui..." (HTTP 400 P0001).
--
-- Bukti: produksi (44 migrasi) TIDAK punya satu pun baris untuk kunci yang sama
-- (Level Dasar A + Baca + bulan 7), sedangkan QA punya 3 baris; QA Wasilah 30 vs produksi 25.
--
-- Baris yang dihapus (kunci EKSPLISIT per ID, bukan pola like):
--   c1b2a345-1fe6-4207-bfe2-b4cf6a6b8565  Baca bulan 7, dibatalkan, note kosong
--   bc012aef-825a-4bcf-b41b-a9a00657dc17  Baca bulan 7, disetujui,  note kosong
--   96adc4e2-7bb3-494c-b333-c6c0596c6fe0  Baca bulan 7, diajukan,   marker notifikasi
--   9c0edf7f-f07f-4fbf-bbf1-69c90e5e5c0d  Tulis bulan 7, ditolak,    note kosong
--   28642f26-e3b0-478e-8247-0f146e3e88dc  Baca bulan 6, disetujui,  marker uji bulan lewat
--
-- Setelah dihapus: QA Wasilah = 25, semuanya DUMMY (sama dengan produksi).
-- Aman dijalankan ulang (idempoten): hanya ID di atas yang dihapus, dan hanya bila
-- domain-nya wasilah serta note BUKAN DUMMY (baris seed DUMMY tidak tersentuh).
-- HANYA untuk QA. Tidak boleh dijalankan ke produksi.

delete from public.targets
where id in (
  'c1b2a345-1fe6-4207-bfe2-b4cf6a6b8565',
  'bc012aef-825a-4bcf-b41b-a9a00657dc17',
  '96adc4e2-7bb3-494c-b333-c6c0596c6fe0',
  '9c0edf7f-f07f-4fbf-bbf1-69c90e5e5c0d',
  '28642f26-e3b0-478e-8247-0f146e3e88dc'
)
  and domain in ('wasilah', 'ghayah')
  and coalesce(note, '') not like 'DUMMY%';
