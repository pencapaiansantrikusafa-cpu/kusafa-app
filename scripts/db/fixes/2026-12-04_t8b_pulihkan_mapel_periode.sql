-- ============================================================================
-- PEMULIHAN T8b sesi A (migrasi 000048) - hanya untuk QA jika perlu kembali.
-- DEFINISI LAMA diekstrak dari supabase/migrations/20261127000033 (BUKAN ditulis
-- ulang). Tabel `halaqah_subject_periods` TIDAK di-drop (data aman); pemulihan
-- hanya mengembalikan dua fungsi ke perilaku lama (baca halaqah_subjects).
-- Aman dijalankan ulang (create or replace).
-- ============================================================================

-- halaqah_mapel_aktif: definisi lama (000033 bagian 1) - p_bulan diabaikan.
create or replace function public.halaqah_mapel_aktif(p_halaqah uuid, p_bulan uuid default null)
returns table (subject_id uuid, name text, sort_order integer)
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  -- p_bulan dipakai mulai T8 (masa berlaku mapel). Saat ini diabaikan:
  -- mapel aktif = mapel yang ditetapkan halaqah dan mapelnya aktif.
  select s.id, s.name, s.sort_order
  from public.halaqah_subjects hs
  join public.subjects s on s.id = hs.subject_id
  where hs.halaqah_id = p_halaqah and s.is_active
  order by s.sort_order, s.name
$$;

revoke execute on function public.halaqah_mapel_aktif(uuid, uuid) from public, anon;
grant execute on function public.halaqah_mapel_aktif(uuid, uuid) to authenticated, service_role;

-- halaqah_tanpa_mapel: definisi lama (000033 bagian 4) - baca halaqah_subjects.
create or replace function public.halaqah_tanpa_mapel(p_halaqah uuid)
returns boolean
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  select not exists (select 1 from public.halaqah_subjects where halaqah_id = p_halaqah)
$$;

revoke execute on function public.halaqah_tanpa_mapel(uuid) from public, anon;
grant execute on function public.halaqah_tanpa_mapel(uuid) to authenticated, service_role;
