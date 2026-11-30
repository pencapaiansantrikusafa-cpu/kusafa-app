-- PRA-T8a: hapus 8 baris `targets` sisa uji pra-ada (izin khusus Mudir, 30 November 2026).
--
-- Latar belakang (lihat STATUS.md 2w butir 1c):
--   Dari 10 baris yang dilaporkan, HANYA 8 yang masih ada di database. Dua baris Wasilah
--   Sirah Level 1A (bulan 2 & 3) tidak ditemukan (kemungkinan sudah terhapus oleh sesi lain).
--   Atas persetujuan Mudir, hanya 8 ID eksplisit di bawah yang dihapus.
--
-- 6 baris Al Qur'an (pengaju `Ust. Fulan 1`, effective_month = bulan 7 / Rabiul Akhir,
-- dibuat 2026-11-29 07:57–07:58 UTC):
--   - Santriwan fulan 7  (disetujui — mempengaruhi laporan): Tilawah 1,3, Tahfidz 1, Kitabah 5,5 (harian)
--   - Santriwan fulan 16 (ditolak   — tidak mempengaruhi laporan): Tilawah 1,5, Tahfidz 1,5, Kitabah 1 (harian)
--
-- 2 baris Wasilah Hisab Level 1A (pengaju `Ust. Masul Wasilah`, disetujui, dibuat 2026-11-29 07:50–07:52 UTC):
--   - Bulan 2 (Dzul Qa'dah)  : target_item "Anak Islam Pandai Berhitung 1 - Halaman 15"
--   - Bulan 3 (Dzul Hijjah)  : target_item "Anak Islam Pandai Berhitung 1 - Halaman 30"
--
-- HANYA ID eksplisit di bawah yang dihapus. Skrip idempoten: bila ID sudah tidak ada,
-- DELETE tidak melakukan apa-apa. Trigger `catat_perubahan_targets` otomatis mencatat
-- tiap DELETE ke `public.change_log`.

DELETE FROM public.targets WHERE id IN (
  -- Al Qur'an Santriwan fulan 7 (disetujui)
  'a3d66d30-28f5-4f96-bbec-aa5572130b9f', -- Tilawah 1,3 harian
  '7fecd07c-9d14-426c-9e52-0111e1a06599', -- Tahfidz 1   harian
  'd981253b-3ff3-4049-accd-45e48eee560a', -- Kitabah 5,5 harian
  -- Al Qur'an Santriwan fulan 16 (ditolak)
  '7e9d9106-0fd8-4276-b7e4-1291f15d410b', -- Tilawah 1,5 harian
  'ebfedbec-70b2-47e2-a67e-d5b3f0a43adf', -- Tahfidz 1,5 harian
  '9c5a2976-e834-48d5-9df0-0996a171cf66', -- Kitabah 1   harian
  -- Wasilah Hisab Level 1A (disetujui)
  'd64c45df-812f-4720-aae5-a5f4ed4d3543', -- Bulan 2 (Dzul Qa'dah)
  '5eff0574-97a8-4d1c-89a2-9188b1392f48'  -- Bulan 3 (Dzul Hijjah)
);
