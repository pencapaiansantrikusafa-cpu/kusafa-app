-- ============================================================================
-- Pemulihan migrasi 000051 (wajib-tadabbur) — kembalikan keadaan 000050.
--
-- Diekstrak dari definisi yang berlaku SEBELUM 000051 (migrasi 000042 untuk
-- `kunci_bulan` dan `kalender_matriks`; definisi dipakai verbatim, bukan
-- ditulis ulang). Idempoten (aman diulang). Tidak menyentuh data:
--   - `monthly_notes` (termasuk kolom `tadabbur` 000050) TIDAK diubah.
--   - `app_settings` hanya kehilangan kolom pengaturan (nilainya memang NULL
--     bila belum pernah diaktifkan; jika sudah pernah diaktifkan, nilainya
--     hilang bersama kolom — sesuai tujuan pemulihan ke keadaan 000050).
--
-- Isi:
--   1. `kunci_bulan` kembali ke definisi 000042 (tanpa kondisi tadabbur).
--   2. `kalender_matriks` kembali ke definisi 000042.
--   3. Drop fungsi `set_wajib_tadabbur(uuid)` + `tadabbur_wajib(uuid)`.
--   4. Drop kolom `app_settings.wajib_tadabbur_mulai_month_id`.
--   5. Hapus catatan `schema_migrations` 20261205000051.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. kunci_bulan — definisi PERSIS migrasi 000042 (verbatim).
-- ----------------------------------------------------------------------------
create or replace function public.kunci_bulan(p_bulan uuid, p_domain public.domain_kind)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_no smallint;
  v_belum integer;
begin
  if not coalesce(public.is_full_access(), false)
     and not coalesce(public.is_masul_of(p_domain), false) then
    raise exception 'Hanya Mudir, Admin, atau Masul domain ini yang boleh mengunci bulan.'
      using errcode = 'insufficient_privilege';
  end if;

  select m.month_no into v_no from public.hijri_months m where m.id = p_bulan;
  if v_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;
  if v_no = 0 then
    raise exception 'Bulan 0 (Data Awal) tidak dapat dikunci.';
  end if;

  select count(*) into v_belum
  from public.halaqahs hh
  where hh.domain = p_domain and hh.is_active
    and exists (select 1 from public.halaqah_members hm
                where hm.halaqah_id = hh.id and hm.left_on is null)
    and exists (
      select 1 from public.halaqah_members hm
      where hm.halaqah_id = hh.id and hm.left_on is null
        and not exists (
          select 1 from public.attendance a
          where a.student_id = hm.student_id and a.month_id = p_bulan and a.domain = p_domain));

  insert into public.month_domain_settings (month_id, domain, is_locked)
  values (p_bulan, p_domain, true)
  on conflict (month_id, domain) do update set is_locked = true;

  return jsonb_build_object(
    'ok', true,
    'bulan', p_bulan,
    'domain', p_domain,
    'terkunci', true,
    'jumlah_belum_lengkap', v_belum
  );
end $$;

revoke execute on function public.kunci_bulan(uuid, public.domain_kind) from public, anon;
grant execute on function public.kunci_bulan(uuid, public.domain_kind) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 2. kalender_matriks — definisi PERSIS migrasi 000042 (verbatim).
-- ----------------------------------------------------------------------------
create or replace function public.kalender_matriks()
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_berjalan uuid;
  v_matriks jsonb;
begin
  if not coalesce(public.is_staff(), false)
     and not (public.current_app_role() is null
              and session_user in ('postgres', 'service_role', 'supabase_admin')) then
    return jsonb_build_object('boleh', false);
  end if;

  v_berjalan := public.bulan_berjalan();

  with belum as (
    select m.id as month_id, d.domain, count(hh.id) as n
    from public.hijri_months m
    cross join unnest(enum_range(null::public.domain_kind)) as d(domain)
    join public.halaqahs hh on hh.domain = d.domain and hh.is_active
    where exists (select 1 from public.halaqah_members hm
                  where hm.halaqah_id = hh.id and hm.left_on is null)
      and exists (
        select 1 from public.halaqah_members hm
        where hm.halaqah_id = hh.id and hm.left_on is null
          and not exists (
            select 1 from public.attendance a
            where a.student_id = hm.student_id and a.month_id = m.id and a.domain = d.domain))
    group by m.id, d.domain
  )
  select coalesce(jsonb_agg(row_to_json(x) order by x.tahun, x.month_no, x.domain), '[]'::jsonb)
  into v_matriks
  from (
    select ay.hijri_year as tahun,
           m.id as bulan,
           m.month_no,
           m.name as nama,
           d.domain,
           ms.effective_days as hari_efektif,
           ms.keterangan,
           coalesce(ms.is_locked, false) as terkunci,
           coalesce(b.n, 0) as jumlah_belum_lengkap,
           (m.id = v_berjalan) as berjalan,
           (m.month_no = 0) as bulan_nol,
           case when m.month_no between 1 and 3 then ay.hijri_year
                when m.month_no >= 4 then ay.hijri_year + 1
                else ay.hijri_year end as hijri_year_efektif
    from public.hijri_months m
    join public.academic_years ay on ay.id = m.academic_year_id
    cross join unnest(enum_range(null::public.domain_kind)) as d(domain)
    left join public.month_domain_settings ms on ms.month_id = m.id and ms.domain = d.domain
    left join belum b on b.month_id = m.id and b.domain = d.domain
  ) x;

  return jsonb_build_object('boleh', true, 'bulan_berjalan', v_berjalan, 'matriks', v_matriks);
end $$;

revoke execute on function public.kalender_matriks() from public, anon;
grant execute on function public.kalender_matriks() to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 3. Drop fungsi baru 000051.
-- ----------------------------------------------------------------------------
drop function if exists public.set_wajib_tadabbur(uuid);
drop function if exists public.tadabbur_wajib(uuid);

-- ----------------------------------------------------------------------------
-- 4. Drop kolom pengaturan 000051.
-- ----------------------------------------------------------------------------
alter table public.app_settings
  drop column if exists wajib_tadabbur_mulai_month_id;

-- ----------------------------------------------------------------------------
-- 5. Hapus catatan migrasi 000051.
-- ----------------------------------------------------------------------------
delete from supabase_migrations.schema_migrations
where version = '20261205000051';
