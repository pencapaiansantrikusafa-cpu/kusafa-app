-- ============================================================================
-- PEMULIHAN T8b SESI D (migrasi 000053) - hanya untuk QA jika perlu kembali.
-- DEFINISI LAMA diekstrak dari migrasi yang berlaku sebelum 000053:
--   - teaches_halaqah_subject / student_in_taught_halaqah /
--     student_in_taught_domain : 20261121000006_rls.sql (TANPA filter is_active;
--     sebelum 000053 tidak ada revoke anon -> EXECUTE PUBLIC + authenticated).
--   - pengampu_utama_halaqah     : 20261204000049_t8b_mapel_usulan.sql
--     (TANPA filter is_active).
--   - wasilah_input_boot         : 20261127000033_halaqah_mapel_aktif.sql
--     (SECURITY INVOKER, TANPA filter ht.is_active; catat: 000053 mengubahnya
--     ke SECURITY DEFINER + menambah ht.is_active, jadi pemulihan mengembalikan
--     versi 000033, bukan menyalin isi 000053).
-- Fungsi/trigger/RPC baru di-drop (idempoten). Kolom is_active di-drop.
-- Aman dijalankan ulang (create or replace + drop if exists + delete).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. teaches_halaqah_subject / student_in_taught_* : definisi lama (000006).
--    Hanya perbedaannya: TIDAK ada filter `ht.is_active`.
-- ----------------------------------------------------------------------------
create or replace function public.teaches_halaqah_subject(h uuid, s uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.halaqah_teachers ht
    where ht.halaqah_id = h and ht.profile_id = auth.uid()
      and (ht.subject_id is null or ht.subject_id = s)
  )
$$;

create or replace function public.student_in_taught_halaqah(st uuid, s uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.halaqah_members hm
    join public.halaqah_subjects hs on hs.halaqah_id = hm.halaqah_id and hs.subject_id = s
    join public.halaqah_teachers ht on ht.halaqah_id = hm.halaqah_id and ht.profile_id = auth.uid()
    where hm.student_id = st and hm.left_on is null
      and (ht.subject_id is null or ht.subject_id = s)
  )
$$;

create or replace function public.student_in_taught_domain(st uuid, d public.domain_kind)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.halaqah_members hm
    join public.halaqahs h on h.id = hm.halaqah_id and h.domain = d
    join public.halaqah_teachers ht on ht.halaqah_id = hm.halaqah_id and ht.profile_id = auth.uid()
    where hm.student_id = st and hm.left_on is null
  )
$$;

-- Sebelum 000053 ketiga fungsi ini TIDAK di-revoke dari anon (default EXECUTE
-- PUBLIC dari create function + grant authenticated dari 000006). 000053
-- menambah revoke public/anon -> pemulihan mengembalikan grant PUBLIC agar
-- keadaan GRANT kembali persis sebelum 000053 (service_role ikut via PUBLIC).
grant execute on function public.teaches_halaqah_subject(uuid, uuid) to public;
grant execute on function public.student_in_taught_halaqah(uuid, uuid) to public;
grant execute on function public.student_in_taught_domain(uuid, public.domain_kind) to public;
grant execute on function public.teaches_halaqah_subject(uuid, uuid) to authenticated;
grant execute on function public.student_in_taught_halaqah(uuid, uuid) to authenticated;
grant execute on function public.student_in_taught_domain(uuid, public.domain_kind) to authenticated;

-- ----------------------------------------------------------------------------
-- 2. pengampu_utama_halaqah : definisi lama (000049), TANPA filter is_active.
-- ----------------------------------------------------------------------------
create or replace function public.pengampu_utama_halaqah(p_halaqah uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.halaqah_teachers ht
    where ht.halaqah_id = p_halaqah
      and ht.profile_id = auth.uid()
      and ht.teacher_role = 'utama'
  )
$$;

revoke execute on function public.pengampu_utama_halaqah(uuid) from public, anon;
grant execute on function public.pengampu_utama_halaqah(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 3. wasilah_input_boot : definisi lama (000033), SECURITY INVOKER dan TANPA
--    filter ht.is_active pada daftar guru. (000053 memakai SECURITY DEFINER +
--    ht.is_active; pemulihan mengembalikan persis 000033.)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.wasilah_input_boot(p_domain domain_kind)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE
 SECURITY INVOKER
 SET search_path TO 'public', 'pg_temp'
AS $function$
declare
  v_boleh boolean;
  v_halaqah jsonb;
  v_guru jsonb;
  v_bulan jsonb;
  v_mapel jsonb;
  v_setelan jsonb;
begin
  v_boleh := coalesce(public.is_staff(), false)
             or (public.current_app_role() is null
                 and session_user in ('postgres', 'service_role', 'supabase_admin'));
  if not v_boleh then
    return jsonb_build_object('boleh', false);
  end if;
  if p_domain not in ('wasilah', 'ghayah') then
    raise exception 'Fungsi ini hanya untuk Ilmu Wasilah atau Ilmu Ghayah.';
  end if;

  select coalesce(jsonb_agg(jsonb_build_object('id', h.id, 'code', h.code) order by h.code), '[]'::jsonb)
    into v_halaqah
  from public.halaqahs h
  where h.domain = p_domain and h.is_active;

  select coalesce(jsonb_agg(jsonb_build_object(
           'halaqah_id', ht.halaqah_id, 'profile_id', ht.profile_id,
           'subject_id', ht.subject_id, 'full_name', p.full_name)
           order by ht.halaqah_id, p.full_name), '[]'::jsonb)
    into v_guru
  from public.halaqah_teachers ht
  join public.profiles p on p.id = ht.profile_id
  join public.halaqahs h on h.id = ht.halaqah_id
  where h.domain = p_domain and h.is_active
  limit 2000;

  select coalesce(jsonb_agg(jsonb_build_object(
           'id', m.id, 'month_no', m.month_no, 'name', m.name, 'hijri_year', ay.hijri_year)
           order by ay.hijri_year, m.month_no), '[]'::jsonb)
    into v_bulan
  from public.hijri_months m
  join public.academic_years ay on ay.id = m.academic_year_id;

  -- Mata pelajaran tiap halaqah: lewat SUMBER TUNGGAL halaqah_mapel_aktif.
  select coalesce(jsonb_agg(jsonb_build_object(
           'halaqah_id', h.id, 'subject_id', mp.subject_id, 'name', mp.name)
           order by h.code, mp.sort_order), '[]'::jsonb)
    into v_mapel
  from public.halaqahs h
  cross join lateral public.halaqah_mapel_aktif(h.id, null) mp
  where h.domain = p_domain and h.is_active;

  select coalesce(jsonb_agg(jsonb_build_object(
           'month_id', ms.month_id, 'effective_days', ms.effective_days, 'terkunci', ms.is_locked)
           order by ms.month_id), '[]'::jsonb)
    into v_setelan
  from public.month_domain_settings ms
  where ms.domain = p_domain;

  return jsonb_build_object(
    'boleh', true,
    'domain', p_domain,
    'halaqah', v_halaqah,
    'guru', v_guru,
    'bulan', v_bulan,
    'mapel', v_mapel,
    'setelan', v_setelan
  );
end $function$;

revoke execute on function public.wasilah_input_boot(public.domain_kind) from public, anon;
grant execute on function public.wasilah_input_boot(public.domain_kind) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 4. Hapus trigger audit + fungsi catat_perubahan_halaqah (baru di 000053).
--    Idempoten; cascade sebagai pengaman tambahan.
-- ----------------------------------------------------------------------------
drop trigger if exists catat_perubahan_halaqah on public.halaqahs;
drop trigger if exists catat_perubahan_halaqah_teachers on public.halaqah_teachers;
drop trigger if exists catat_perubahan_halaqah_members on public.halaqah_members;
drop trigger if exists catat_perubahan_halaqah_subjects on public.halaqah_subjects;
drop function if exists public.catat_perubahan_halaqah() cascade;

-- ----------------------------------------------------------------------------
-- 5. Hapus RPC baru (000053). Signature persis seperti di 000053.
-- ----------------------------------------------------------------------------
drop function if exists public.buat_halaqah(uuid, public.domain_kind, text, text, text, text) cascade;
drop function if exists public.ubah_halaqah(uuid, text, text, text, boolean) cascade;
drop function if exists public.pengampu_boleh_ubah(public.domain_kind) cascade;
drop function if exists public.tetap_pengampu(uuid, uuid, uuid, text, text, smallint) cascade;
drop function if exists public.hentikan_pengampu(uuid, uuid, uuid, text) cascade;
drop function if exists public.pengampu_halaqah(uuid) cascade;

-- ----------------------------------------------------------------------------
-- 6. Hapus kolom is_active (idempoten).
-- ----------------------------------------------------------------------------
alter table public.halaqah_teachers
  drop column if exists is_active;

-- ----------------------------------------------------------------------------
-- 7. Hapus catatan migrasi ini (idempoten).
-- ----------------------------------------------------------------------------
delete from supabase_migrations.schema_migrations
 where version = '20261205000053';
