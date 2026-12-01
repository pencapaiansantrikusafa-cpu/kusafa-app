-- Perbaikan QA (T8a [2a]): hapus 1 target Wasilah sisa uji yang tidak ada di produksi.
--
-- Latar: putaran E2E sebelumnya (30 Nov 2026, aktor masul_wasilah via aplikasi) menyisakan
-- SATU baris `targets` yang tidak pernah dipulihkan, sehingga uji `test_t7c_target_tujuan`
-- kasus G1 ("DUMMY bentuk baru: 25 Wasilah + 11 Ghayah") GAGAL di QA: QA menghitung
-- 24 DUMMY Wasilah (karena baris sisa ini note-nya KOSONG) padahal produksi 25 DUMMY.
--
-- Baris yang dihapus (kunci EKSPLISIT per ID, bukan pola like):
--   wasilah, id = dfc518b3-a62a-4282-94e9-b3315332a840
--     (status disetujui, note kosong, amount kosong, dibuat 2026-11-30 22:13:57)
--   ID ini TIDAK ADA di produksi (diverifikasi: count = 0), jadi murni residu QA.
--
-- Setelah dihapus: QA Wasilah = 25, semuanya DUMMY = 25 (sama dengan produksi).
-- Aman dijalankan ulang (idempoten): hapus hanya bila ID itu ada DAN note-nya masih kosong.
-- HANYA untuk QA. Tidak boleh dijalankan ke produksi.

delete from public.targets
where id = 'dfc518b3-a62a-4282-94e9-b3315332a840'
  and domain = 'wasilah'
  and (note is null or note = '');
