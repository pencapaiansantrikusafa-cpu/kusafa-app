-- T7f: bersihkan SISA baris uji dari satu kali uji E2E yang dibatalkan paksa.
--
-- Latar: satu kali menjalankan `scripts/qa/test_t6d2_e2e_masul.py` dipaksa berhenti
-- oleh batas waktu, sehingga blok `finally` (pemulihan) tidak sempat jalan. Sisa baris
-- yang dibuat langkah "Masul Al Quran: Simpan menulis capaian":
--   progress_entries : 1 baris  (Tilawah, HLQ-PA-1, Ramadhan, putaran 1)
--   attendance       : 7 baris  (alquran)
-- Semuanya ditulis oleh akun DUMMY `Ust. Masul Al Quran 1` pada 30 Nov 2026 05:39 UTC.
--
-- SKRIP INI HANYA MENGHAPUS baris milik akun dummy itu pada jendela waktu tersebut.
-- Idempoten: bila tidak ada baris yang cocok, tidak ada yang dihapus.
-- Jangan memperlebar jendela waktu atau menghapus berdasarkan pola nama lain.

-- 1) progress_entries milik uji
delete from public.progress_entries pe
using public.profiles p
where p.id = pe.entered_by
  and p.full_name = 'Ust. Masul Al Quran 1'
  and pe.entered_at >= '2026-11-30'
  and pe.entered_at <  '2026-11-30 06:00';

-- 2) attendance milik uji
delete from public.attendance a
using public.profiles p
where p.id = a.entered_by
  and p.full_name = 'Ust. Masul Al Quran 1'
  and a.entered_at >= '2026-11-30'
  and a.entered_at <  '2026-11-30 06:00';
