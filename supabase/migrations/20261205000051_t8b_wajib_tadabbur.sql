-- ============================================================================
-- T8b Bagian 2B (migrasi 000051): pengaturan WAJIB-TADABBUR Al Qur'an.
--
-- Keputusan Mudir (final; menggantikan keputusan tadabbur sebelumnya):
--   - Tadabbur WAJIB diisi seperti input capaian lain: santri yang tadabburnya
--     kosong dihitung "Data belum lengkap", muncul di kotak "Data belum
--     lengkap", dan angkanya ikut di dialog kunci bulan (jumlah data belum
--     lengkap), sama seperti capaian lain.
--   - Wajib berlaku mulai TAHUN AJARAN BARU nanti. Tahun ajaran ini tadabbur
--     masih OPSIONAL. Rancangan pengaturan: kolom nullable
--     `app_settings.wajib_tadabbur_mulai_month_id` (FK hijri_months).
--     NULL = BELUM AKTIF (bawaan). Bulan masuk cakupan bila
--     `v_months_ordered.ord(bulan) >= ord(bulan_mulai)`.
--   - Selama belum aktif, hitungan "Data belum lengkap" dan semua keluaran
--     terkait HARUS PERSIS SAMA seperti sebelumnya (dibuktikan uji perbandingan).
--   - Tadabbur hanya bermakna untuk domain `alquran` (kolom + CHECK sudah ada
--     di 000050). Wasilah/Ghayah tidak terpengaruh.
--   - Isian kosong / hanya spasi TIDAK dianggap terisi.
--   - Hanya Mudir/Admin boleh mengubah pengaturan (RPC), diaudit change_log.
--
-- Yang diubah:
--   1. `app_settings` + kolom `wajib_tadabbur_mulai_month_id` (nullable).
--   2. RPC `set_wajib_tadabbur(p_mulai_month_id)` (Mudir/Admin; NULL = matikan).
--   3. Helper `tadabbur_wajib(p_bulan)` (baca): wajib bila pengaturan aktif
--      DAN bulan masuk cakupan.
--   4. `kunci_bulan` dan `kalender_matriks`: hitungan "belum lengkap" menambah
--      kondisi tadabbur HANYA bila `tadabbur_wajib(bulan)` dan domain alquran.
--      Tanda tangan sama -> create or replace menjaga OID dan GRANT.
--
-- TIDAK diubah: kolom `note`/`tadabbur` monthly_notes (000050); RLS `notes_*`;
-- `v_monthly_report`; data lama. Pemulihan:
-- `scripts/db/fixes/2026-12-05_t8b_pulihkan_wajib_tadabbur.sql`.
-- ----------------------------------------------------------------------------

-- ----------------------------------------------------------------------------
-- 1. Pengaturan wajib-tadabbur (nullable; NULL = belum aktif).
-- ----------------------------------------------------------------------------
alter table public.app_settings
  add column if not exists wajib_tadabbur_mulai_month_id uuid
  references public.hijri_months (id);

-- ----------------------------------------------------------------------------
-- 2. RPC ganti pengaturan: hanya Mudir/Admin. NULL = matikan (kembali opsional).
--    Pembaruan baris app_settings tercatat otomatis lewat trigger
--    `catat_setelan_app` (migrasi 000042) ke change_log.
-- ----------------------------------------------------------------------------
create or replace function public.set_wajib_tadabbur(p_mulai_month_id uuid)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_no smallint;
  v_tahun integer;
  v_nama text;
  v_lama uuid;
begin
  if not coalesce(public.is_full_access(), false) then
    raise exception 'Hanya Mudir atau Admin yang boleh mengubah pengaturan wajib tadabbur.'
      using errcode = 'insufficient_privilege';
  end if;

  if p_mulai_month_id is not null then
    select m.month_no, ay.hijri_year, m.name
      into v_no, v_tahun, v_nama
    from public.hijri_months m
    join public.academic_years ay on ay.id = m.academic_year_id
    where m.id = p_mulai_month_id;
    if v_no is null then
      raise exception 'Bulan tidak ditemukan.';
    end if;
    if v_no = 0 then
      raise exception 'Bulan 0 (Data Awal) tidak boleh menjadi awal wajib tadabbur.';
    end if;
  end if;

  select wajib_tadabbur_mulai_month_id into v_lama from public.app_settings where id = 1;

  update public.app_settings
  set wajib_tadabbur_mulai_month_id = p_mulai_month_id,
      updated_at = now(),
      updated_by = auth.uid()
  where id = 1;

  return jsonb_build_object(
    'ok', true,
    'wajib_tadabbur_mulai', p_mulai_month_id,
    'wajib_tadabbur_mulai_sebelumnya', v_lama,
    'month_no', v_no,
    'name', v_nama,
    'hijri_year', v_tahun
  );
end $$;

revoke execute on function public.set_wajib_tadabbur(uuid) from public, anon;
grant execute on function public.set_wajib_tadabbur(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 3. Helper baca: apakah tadabbur WAJIB pada bulan p_bulan.
--    Aktif bila pengaturan diisi (bukan NULL) DAN ord(bulan) >= ord(bulan mulai).
--    Dipakai kunci_bulan/kalender_matriks (SECURITY DEFINER) dan boleh dipanggil
--    aplikasi untuk menampilkan penanda wajib.
-- ----------------------------------------------------------------------------
create or replace function public.tadabbur_wajib(p_bulan uuid)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select exists (
    select 1
    from public.app_settings a
    join public.v_months_ordered sm on sm.id = a.wajib_tadabbur_mulai_month_id
    join public.v_months_ordered bm on bm.id = p_bulan
    where a.id = 1
      and a.wajib_tadabbur_mulai_month_id is not null
      and bm.ord >= sm.ord
  )
$$;

revoke execute on function public.tadabbur_wajib(uuid) from public, anon;
grant execute on function public.tadabbur_wajib(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 4. `kunci_bulan`: hitungan "data belum lengkap" menambah tadabbur.
--    Definisi lama (000042) dipertahankan untuk kehadiran; kondisi tadabbur
--    ditambahkan sebagai OR dan hanya aktif bila `tadabbur_wajib` dan domain
--    alquran. Selama pengaturan NULL, hasil PERSIS sama dengan sebelumnya.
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
    and (
      exists (
        select 1 from public.halaqah_members hm
        where hm.halaqah_id = hh.id and hm.left_on is null
          and not exists (
            select 1 from public.attendance a
            where a.student_id = hm.student_id and a.month_id = p_bulan and a.domain = p_domain))
      or (p_domain = 'alquran' and public.tadabbur_wajib(p_bulan)
          and exists (
            select 1 from public.halaqah_members hm
            where hm.halaqah_id = hh.id and hm.left_on is null
              and not exists (
                select 1 from public.monthly_notes n
                where n.student_id = hm.student_id and n.month_id = p_bulan
                  and n.domain = 'alquran'
                  and n.tadabbur is not null and btrim(n.tadabbur) <> '')))
    );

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
-- 5. `kalender_matriks`: hitungan "belum lengkap" per bulan x domain menambah
--    tadabbur (hanya alquran + wajib aktif). Selama pengaturan NULL, hasil
--    PERSIS sama dengan sebelumnya.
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
      and (
        exists (
          select 1 from public.halaqah_members hm
          where hm.halaqah_id = hh.id and hm.left_on is null
            and not exists (
              select 1 from public.attendance a
              where a.student_id = hm.student_id and a.month_id = m.id and a.domain = d.domain))
        or (d.domain = 'alquran' and public.tadabbur_wajib(m.id)
            and exists (
              select 1 from public.halaqah_members hm
              where hm.halaqah_id = hh.id and hm.left_on is null
                and not exists (
                  select 1 from public.monthly_notes n
                  where n.student_id = hm.student_id and n.month_id = m.id
                    and n.domain = 'alquran'
                    and n.tadabbur is not null and btrim(n.tadabbur) <> '')))
      )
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
-- 6. Catat migrasi (aturan AGENTS: setiap berkas mencatat dirinya).
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261205000051', 't8b_wajib_tadabbur')
on conflict (version) do nothing;
