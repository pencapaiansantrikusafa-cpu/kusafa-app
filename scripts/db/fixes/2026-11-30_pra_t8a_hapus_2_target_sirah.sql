-- PRA-T8a (koreksi): hapus 2 baris `targets` Wasilah Sirah sisa uji pra-ada
-- (izin khusus Mudir, 30 November 2026; melengkapi
-- `2026-11-30_pra_t8a_hapus_8_target_percobaan.sql` yang menghapus 8 baris lain).
--
-- Latar belakang: dari 10 baris percobaan di STATUS 2w butir 1c, 8 dihapus 30 Nov 2026;
-- 2 baris Sirah Level 1A bulan 2–3 saat pemeriksaan pertama dilaporkan "tidak ditemukan",
-- padahal ternyata MASIH ADA. Keduanya ditemukan lewat kueri "target Wasilah bukan DUMMY
-- bawaan T7c" dan identik dengan uraian 2w butir 1c, jadi termasuk dalam izin hapus Mudir:
--
-- 2 baris Wasilah Sirah Level 1A (pengaju = penyetuju `Ust. Masul Wasilah`, disetujui,
-- dibuat 2026-11-29 07:50 / 07:52 UTC, tanpa catatan, tanpa `note`):
--   - Bulan 2 (Dzul Qa'dah): target_item "Sirah Nabawiyah 1 - Pelajaran 2 : Sumur Zamzam"
--   - Bulan 3 (Dzul Hijjah): target_item "Sirah Nabawiyah 1 - Pelajaran 3 : Abdullah Wafat"
--
-- HANYA 2 ID eksplisit di bawah yang dihapus. Skrip idempoten: bila ID sudah tidak ada,
-- DELETE tidak melakukan apa-apa. Trigger `catat_perubahan_targets` otomatis mencatat
-- tiap DELETE ke `public.change_log`.

DELETE FROM public.targets WHERE id IN (
  '160eb4e2-f90c-4001-8e89-eb86110db98c', -- Sirah Level 1A, bulan 2 (Dzul Qa'dah)
  'b2573366-30e6-40bf-8c55-7e2cec19795f'  -- Sirah Level 1A, bulan 3 (Dzul Hijjah)
);
