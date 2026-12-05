-- ============================================================================
-- PEMULIHAN T8b SESI C (migrasi 000052) - hanya untuk QA jika perlu kembali.
-- DEFINISI LAMA mapel_tuntas diekstrak dari supabase/migrations/20261127000033
-- (BUKAN ditulis ulang). Fungsi/trigger baru di-drop (idempoten). Kolom bulan
-- di-drop. Aman dijalankan ulang (create or replace + drop if exists).
-- ============================================================================

-- mapel_tuntas: definisi lama (000033 bagian 3) - anggota "aktif sekarang".
create or replace function public.mapel_tuntas(p_halaqah uuid, p_subject uuid, p_bulan uuid)
returns boolean
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  select coalesce((
    -- nilai capaian halaqah ini (satu per mapel; ambil baris anggota pertama)
    select (array_agg(pe.item_id order by pe.student_id))[1]
    from public.progress_entries pe
    where pe.subject_id = p_subject and pe.month_id = p_bulan
      and pe.student_id in (
        select hm.student_id from public.halaqah_members hm
        where hm.halaqah_id = p_halaqah and hm.left_on is null)
  ) = public.mapel_butir_terakhir(p_subject), false)
$$;

revoke execute on function public.mapel_tuntas(uuid, uuid, uuid) from public, anon;
grant execute on function public.mapel_tuntas(uuid, uuid, uuid) to authenticated, service_role;

-- Hapus fungsi/trigger baru (idempoten).
drop trigger if exists halaqah_members_satu_aktif_trg on public.halaqah_members;
drop function if exists public.halaqah_members_satu_aktif() cascade;
drop function if exists public.anggota_boleh_ubah(public.domain_kind, uuid, boolean) cascade;
drop function if exists public.pindah_santri(uuid, uuid, uuid, boolean) cascade;
drop function if exists public.keluar_anggota(uuid, uuid, uuid, boolean) cascade;
drop function if exists public.batalkan_keluar(uuid, uuid) cascade;
drop function if exists public.anggota_bulan(uuid, uuid) cascade;
drop function if exists public.riwayat_keanggotaan(uuid) cascade;

-- Hapus kolom bulan (idempoten).
alter table public.halaqah_members
  drop column if exists joined_month_id,
  drop column if exists left_month_id;

-- Hapus catatan migrasi ini (idempoten).
delete from supabase_migrations.schema_migrations
 where version = '20261205000052';
