-- ============================================================================
-- T8b [1/2] SESI A: masa berlaku mapel per halaqah (migrasi 000048).
--
-- Keputusan Mudir 4 Des 2026 (Q1-Q6) dan rencana: docs/qa/T8B-RENCANA-1-2.md.
-- HANYA diterapkan ke QA di sesi ini (aturan T7g: QA dulu, produksi setelah izin).
--
-- Isi migrasi:
--   1. Tabel `halaqah_subject_periods` (masa berlaku mapel per halaqah).
--   2. Trigger urutan bulan (from <= to, lewat v_months_ordered.ord).
--   3. RLS + hak akses (baca staf; tulis hanya lewat RPC DEFINER, sesi B).
--   4. Backfill SATU periode "terbuka" per baris halaqah_subjects (78 baris).
--      `halaqah_subjects` TIDAK diubah (78 baris utuh; Q5).
--   5. `halaqah_mapel_aktif` kini sadar bulan (p_bulan NULL = berlaku sekarang).
--   6. `halaqah_tanpa_mapel` baca periode (bukan halaqah_subjects).
--
-- Skrip pemulihan: scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql
--   (definisi lama diekstrak dari 20261127000033, BUKAN ditulis ulang).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Tabel masa berlaku mapel per halaqah (sumber kebenaran bulan; Q5).
-- ----------------------------------------------------------------------------
create table public.halaqah_subject_periods (
  id                      uuid primary key default gen_random_uuid(),
  halaqah_id              uuid not null references public.halaqahs (id) on delete cascade,
  subject_id              uuid not null references public.subjects (id) on delete cascade,
  effective_from_month_id uuid references public.hijri_months (id),  -- null = sejak awal
  effective_to_month_id   uuid references public.hijri_months (id),  -- null = masih aktif
  created_by              uuid references public.profiles (id),
  created_at              timestamptz not null default now(),
  updated_by              uuid references public.profiles (id),
  updated_at              timestamptz not null default now()
);

-- Satu periode TERBUKA per (halaqah, mapel): tidak boleh ada dua periode
-- "masih aktif" untuk pasangan yang sama.
create unique index halaqah_subject_periods_terbuka_uk
  on public.halaqah_subject_periods (halaqah_id, subject_id)
  where effective_to_month_id is null;

create index halaqah_subject_periods_halaqah_idx
  on public.halaqah_subject_periods (halaqah_id, effective_to_month_id);

-- ----------------------------------------------------------------------------
-- 2. Validasi urutan bulan (from <= to). Trigger, bukan CHECK: PostgreSQL tidak
--    mengizinkan subquery di CHECK, dan `ord` berasal dari view v_months_ordered.
-- ----------------------------------------------------------------------------
create or replace function public.halaqah_subject_periods_cek_urutan()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
declare
  v_from bigint;
  v_to   bigint;
begin
  if new.effective_from_month_id is null or new.effective_to_month_id is null then
    return new;
  end if;
  select ord into v_from from public.v_months_ordered where id = new.effective_from_month_id;
  select ord into v_to   from public.v_months_ordered where id = new.effective_to_month_id;
  if v_from is null then
    raise exception 'Bulan awal periode tidak dikenal.' using errcode = 'check_violation';
  end if;
  if v_to is null then
    raise exception 'Bulan akhir periode tidak dikenal.' using errcode = 'check_violation';
  end if;
  if v_from > v_to then
    raise exception 'Bulan awal periode tidak boleh setelah bulan akhirnya.'
      using errcode = 'check_violation';
  end if;
  return new;
end $$;

revoke execute on function public.halaqah_subject_periods_cek_urutan()
  from public, anon, authenticated;

drop trigger if exists halaqah_subject_periods_cek_urutan on public.halaqah_subject_periods;
create trigger halaqah_subject_periods_cek_urutan
  before insert or update on public.halaqah_subject_periods
  for each row execute function public.halaqah_subject_periods_cek_urutan();

-- ----------------------------------------------------------------------------
-- 3. RLS + hak akses. Baca untuk staf; tulis HANYA lewat RPC DEFINER (sesi B).
-- ----------------------------------------------------------------------------
alter table public.halaqah_subject_periods enable row level security;
revoke all on public.halaqah_subject_periods from anon, authenticated;
grant select on public.halaqah_subject_periods to authenticated;

drop policy if exists halaqah_subject_periods_read on public.halaqah_subject_periods;
create policy halaqah_subject_periods_read on public.halaqah_subject_periods
  for select to authenticated
  using ((select public.is_staff()));

-- ----------------------------------------------------------------------------
-- 4. Backfill: satu periode TERBUKA per baris halaqah_subjects (sejak awal,
--    masih aktif). Idempoten. `halaqah_subjects` tidak disentuh.
-- ----------------------------------------------------------------------------
insert into public.halaqah_subject_periods
  (halaqah_id, subject_id, effective_from_month_id, effective_to_month_id)
select hs.halaqah_id, hs.subject_id, null, null
from public.halaqah_subjects hs
on conflict do nothing;

-- ----------------------------------------------------------------------------
-- 5. halaqah_mapel_aktif: sumber tunggal mapel aktif per (halaqah, bulan).
--    p_bulan NULL = "yang berlaku sekarang" (dibanding bulan berjalan), supaya
--    pemanggil lama (wasilah_input_boot -> null) tidak rusak. Setelah backfill,
--    hasilnya IDENTIK dengan kondisi lama untuk SEMUA halaqah x bulan (38x13).
-- ----------------------------------------------------------------------------
create or replace function public.halaqah_mapel_aktif(p_halaqah uuid, p_bulan uuid default null)
returns table (subject_id uuid, name text, sort_order integer)
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  with cu as (
    select ord from public.v_months_ordered
    where id = coalesce(p_bulan, public.bulan_berjalan())
  )
  select s.id, s.name, s.sort_order
  from public.halaqah_subject_periods p
  join public.subjects s on s.id = p.subject_id
  left join public.v_months_ordered fm on fm.id = p.effective_from_month_id
  left join public.v_months_ordered tm on tm.id = p.effective_to_month_id
  cross join cu
  where p.halaqah_id = p_halaqah
    and s.is_active
    and (p.effective_from_month_id is null or fm.ord <= cu.ord)
    and (p.effective_to_month_id is null or tm.ord >= cu.ord)
  order by s.sort_order, s.name
$$;

revoke execute on function public.halaqah_mapel_aktif(uuid, uuid) from public, anon;
grant execute on function public.halaqah_mapel_aktif(uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 6. halaqah_tanpa_mapel: cek periode (bukan halaqah_subjects) supaya konsisten
--    dengan sumber baru. Setelah backfill, Level 6 (0 baris) tetap terdeteksi.
-- ----------------------------------------------------------------------------
create or replace function public.halaqah_tanpa_mapel(p_halaqah uuid)
returns boolean
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  select not exists (
    select 1 from public.halaqah_subject_periods where halaqah_id = p_halaqah)
$$;

revoke execute on function public.halaqah_tanpa_mapel(uuid) from public, anon;
grant execute on function public.halaqah_tanpa_mapel(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 7. Catat migrasi (aturan AGENTS: setiap berkas mencatat dirinya).
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261204000048', 't8b_mapel_periode')
on conflict (version) do nothing;
