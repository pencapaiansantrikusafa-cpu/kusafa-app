-- ============================================================================
-- T8a [1/2] BACKEND: kalender — bulan berjalan eksplisit, Hari Efektif +
-- keterangan, kunci bulan.
--
-- Keputusan Mudir (30 November 2026), SUDAH DISETUJUI (jangan ditanyakan ulang):
-- 1) "Bulan berjalan" = penanda EKSPLISIT, SATU untuk semua domain, diatur manual
--    oleh Mudir/Admin (BUKAN diturunkan dari month_domain_settings). Diganti di
--    awal bulan baru; bulan lama tetap boleh diinput sampai DIKUNCI.
-- 2) Kunci bulan: manual per bulan per domain; Masul boleh mengunci domainnya;
--    Mudir/Admin semua; hanya Mudir/Admin yang membuka kunci (tercatat). Saat
--    mengunci disediakan jumlah "data belum lengkap" untuk konfirmasi.
-- 3) Bulan 0 (Data Awal) TIDAK punya Hari Efektif (bukan bulan belajar; Hadir dan
--    Hari Efektif tetap NULL).
-- 4) Hari Efektif kecil itu SAH (libur): kolom keterangan ditambahkan. HE bulan
--    8-12 (semua domain) diisi Mudir lewat layar baru (BUKAN dummy).
-- 5) Label "Rabiul Akhir 1448 H (TA 1447)": bulan 1-3 = tahun hijriah TA; bulan
--    4-12 = TA+1; bulan 0 = "Data Awal (TA <TA>)". Diverifikasi terhadap data
--    hijri_months (lihat catatan di bawah); penerapan tampilan = T8a [2/2].
--
-- Verifikasi aturan label (30 Nov 2026): academic_years 1447 memuat 13 bulan
-- (month_no 0..12) dan SEMUA baris hijri_months menunjuk tahun ajaran 1447.
-- Muharram (bulan 4) dst. memang berganti ke tahun hijriah 1448, jadi aturan
-- "bulan 1-3 = TA; bulan 4-12 = TA+1" COCOK dengan data. Tidak ada penyimpangan.
--
-- Isi migrasi:
--   A. Tabel `app_settings` 1 baris + kolom `bulan_berjalan_month_id`
--      (nilai awal = bulan yang dipakai sistem sekarang = Rabiul Akhir 1447,
--      diambil dari setelan bulan terbesar yang ada agar perilaku tidak berubah).
--      Audit trigger change_log untuk app_settings + month_domain_settings;
--      constraint aksi change_log diperluas dengan 'insert'.
--   B. Fungsi `bulan_berjalan()` + RPC `set_bulan_berjalan(bulan)` (hanya
--      Mudir/Admin; tercatat; tolak bulan 0).
--   C. `target_bulan_berjalan` dan `target_info_konfirmasi` kini memakai penanda
--      (sebelumnya menurunkan bulan berjalan dari month_domain_settings).
--   D. Kolom `keterangan` di month_domain_settings + RPC `simpan_hari_efektif`
--      (HE + keterangan, validasi izin+sakit+alpha, jumlah santri terdampak),
--      `kunci_bulan`, `buka_kunci_bulan`, dan RPC baca `kalender_matriks`
--      (satu panggilan, matriks bulan x domain, tanpa fungsi per baris).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- A. Penanda bulan berjalan global (tabel 1 baris) + audit change_log
-- ----------------------------------------------------------------------------
create table public.app_settings (
  id integer primary key default 1 check (id = 1),
  bulan_berjalan_month_id uuid not null references public.hijri_months (id),
  updated_at timestamptz not null default now(),
  updated_by uuid references public.profiles (id)
);

alter table public.app_settings enable row level security;
revoke all on public.app_settings from anon, authenticated;
grant select on public.app_settings to authenticated;

drop policy if exists app_settings_read on public.app_settings;
create policy app_settings_read on public.app_settings
  for select to authenticated
  using ((select public.is_staff()));

-- change_log.aksi sebelumnya hanya 'update'/'delete'. Setelan bulan (HE) bisa
-- dibuat BARU (bulan 8-12), jadi 'insert' perlu diizinkan agar tercatat.
alter table public.change_log drop constraint change_log_aksi_check;
alter table public.change_log add constraint change_log_aksi_check
  check (aksi in ('insert', 'update', 'delete'));

-- Satu penulis log untuk setelan: trigger SECURITY DEFINER (pola sama dengan
-- catat_perubahan). Untuk INSERT, nilai_lama diisi '{}' (kolom change_log NOT NULL).
create or replace function public.catat_perubahan_setelan() returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_kunci jsonb;
  v_aktor uuid := auth.uid();
  v_role public.app_role;
  v_sumber text;
begin
  if tg_table_name = 'app_settings' then
    v_kunci := jsonb_build_object('id', coalesce(new.id, old.id));
  else
    v_kunci := jsonb_build_object('month_id', coalesce(new.month_id, old.month_id),
                                  'domain', coalesce(new.domain, old.domain));
  end if;

  if v_aktor is not null then
    select p.role into v_role from public.profiles p where p.id = v_aktor;
    v_sumber := 'aplikasi';
  else
    v_role := null;
    v_sumber := 'skrip:' || current_user;
  end if;

  insert into public.change_log
    (tabel, aksi, kunci, nilai_lama, nilai_baru, aktor, aktor_role, sumber)
  values
    (tg_table_name, lower(tg_op), v_kunci,
     case when tg_op = 'INSERT' then '{}'::jsonb else to_jsonb(old) end,
     case when tg_op = 'DELETE' then null else to_jsonb(new) end,
     v_aktor, v_role, v_sumber);

  return coalesce(new, old);
end $$;

revoke execute on function public.catat_perubahan_setelan()
  from public, anon, authenticated;

drop trigger if exists catat_setelan_app on public.app_settings;
create trigger catat_setelan_app
  after update on public.app_settings
  for each row execute function public.catat_perubahan_setelan();

drop trigger if exists catat_setelan_bulan on public.month_domain_settings;
create trigger catat_setelan_bulan
  after insert or update or delete on public.month_domain_settings
  for each row execute function public.catat_perubahan_setelan();

-- Nilai awal penanda = bulan berjalan SISTEM SEKARANG (bulan terbesar yang punya
-- setelan). Semua domain punya bulan 1-7, jadi ini Rabiul Akhir 1447 (bulan 7) —
-- perilaku lama dan seluruh uji tetap identik. Idempoten (aman diulang).
insert into public.app_settings (id, bulan_berjalan_month_id)
select 1, s.month_id
from public.month_domain_settings s
join public.hijri_months m on m.id = s.month_id
join public.academic_years ay on ay.id = m.academic_year_id
where m.month_no <> 0
order by ay.hijri_year desc, m.month_no desc
limit 1
on conflict (id) do nothing;

-- ----------------------------------------------------------------------------
-- B. Fungsi penanda + RPC pengganti bulan berjalan
-- ----------------------------------------------------------------------------
-- Sumber tunggal "bulan berjalan" (SATU untuk semua domain).
create or replace function public.bulan_berjalan()
returns uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select bulan_berjalan_month_id from public.app_settings where id = 1
$$;

revoke execute on function public.bulan_berjalan() from public, anon;
grant execute on function public.bulan_berjalan() to authenticated, service_role;

-- Ganti bulan berjalan: hanya Mudir/Admin; tolak bulan 0; tercatat via trigger.
create or replace function public.set_bulan_berjalan(p_bulan uuid)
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
    raise exception 'Hanya Mudir atau Admin yang boleh mengganti bulan berjalan.'
      using errcode = 'insufficient_privilege';
  end if;

  select m.month_no, ay.hijri_year, m.name into v_no, v_tahun, v_nama
  from public.hijri_months m
  join public.academic_years ay on ay.id = m.academic_year_id
  where m.id = p_bulan;
  if v_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;
  if v_no = 0 then
    raise exception 'Bulan 0 (Data Awal) tidak boleh menjadi bulan berjalan.';
  end if;

  select bulan_berjalan_month_id into v_lama from public.app_settings where id = 1;

  update public.app_settings
  set bulan_berjalan_month_id = p_bulan, updated_at = now(), updated_by = auth.uid()
  where id = 1;

  return jsonb_build_object(
    'ok', true,
    'bulan_berjalan', p_bulan,
    'month_no', v_no,
    'name', v_nama,
    'hijri_year', v_tahun,
    'bulan_sebelumnya', v_lama
  );
end $$;

revoke execute on function public.set_bulan_berjalan(uuid) from public, anon;
grant execute on function public.set_bulan_berjalan(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- C. Bulan berjalan kini dari PENANDA (bukan dari month_domain_settings).
--    Dua fungsi ini adalah SATU-SATUNYA tempat yang menurunkan bulan berjalan;
--    seluruh RPC target (default bulan) dan notifikasi memanggil keduanya.
--    Tanda tangan dipertahankan (p_domain) agar frontend/uji lama tetap jalan;
--    penanda bersifat global, jadi p_domain diabaikan.
-- ----------------------------------------------------------------------------
create or replace function public.target_bulan_berjalan(p_domain public.domain_kind)
returns uuid
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select public.bulan_berjalan()
$$;

revoke execute on function public.target_bulan_berjalan(public.domain_kind)
  from public, anon;
grant execute on function public.target_bulan_berjalan(public.domain_kind)
  to authenticated, service_role;

-- Info konfirmasi target: aturan "bulan lewat" kini memakai penanda bulan berjalan.
create or replace function public.target_info_konfirmasi(p_month_id uuid, p_domain public.domain_kind)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_ord integer;
  v_no integer;
  v_cur_ord integer;
  v_locked boolean;
  v_lewat boolean;
begin
  select vm.ord, vm.month_no into v_ord, v_no
  from public.v_months_ordered vm where vm.id = p_month_id;
  if v_ord is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;

  select vm.ord into v_cur_ord
  from public.v_months_ordered vm
  where vm.id = public.bulan_berjalan();

  v_lewat := v_cur_ord is not null and v_ord < v_cur_ord;

  select coalesce(s.is_locked, false) into v_locked
  from public.month_domain_settings s
  where s.month_id = p_month_id and s.domain = p_domain;

  return jsonb_build_object(
    'month_no', v_no,
    'lewat', coalesce(v_lewat, false),
    'terkunci', coalesce(v_locked, false),
    'perlu_konfirmasi', coalesce(v_lewat, false) or coalesce(v_locked, false)
  );
end $$;

revoke execute on function public.target_info_konfirmasi(uuid, public.domain_kind)
  from public, anon;
grant execute on function public.target_info_konfirmasi(uuid, public.domain_kind)
  to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- D. Hari Efektif + keterangan, kunci/buka kunci, dan matriks baca
-- ----------------------------------------------------------------------------
alter table public.month_domain_settings add column if not exists keterangan text;

-- Simpan Hari Efektif + keterangan per (bulan, domain).
-- Hak: Mudir/Admin semua domain; Masul domainnya; lainnya ditolak. Bulan 0 ditolak.
-- Validasi: HE >= izin+sakit+alpha TERBESAR pada bulan itu (Hadir tak boleh minus).
-- Bila mengubah HE pada bulan yang SUDAH punya kehadiran, kembalikan jumlah santri
-- terdampak + perlu_konfirmasi (UI meminta konfirmasi, lalu kirim p_setuju=true).
-- Tercatat via trigger catat_setelan_bulan.
create or replace function public.simpan_hari_efektif(
  p_bulan uuid,
  p_domain public.domain_kind,
  p_hari_efektif integer,
  p_keterangan text default null,
  p_setuju boolean default false
)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_no smallint;
  v_lama integer;
  v_absen_max integer;
  v_jml_hadir integer;
  v_perlu_konfir boolean;
begin
  if not coalesce(public.is_full_access(), false)
     and not coalesce(public.is_masul_of(p_domain), false) then
    raise exception 'Hanya Mudir, Admin, atau Masul domain ini yang boleh mengubah Hari Efektif.'
      using errcode = 'insufficient_privilege';
  end if;

  select m.month_no into v_no from public.hijri_months m where m.id = p_bulan;
  if v_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;
  if v_no = 0 then
    raise exception 'Bulan 0 (Data Awal) tidak punya Hari Efektif (bukan bulan belajar).';
  end if;
  if p_hari_efektif is null or p_hari_efektif < 0 then
    raise exception 'Hari Efektif harus angka >= 0.';
  end if;

  select coalesce(max(a.izin + a.sakit + a.alpha), 0) into v_absen_max
  from public.attendance a
  where a.month_id = p_bulan and a.domain = p_domain;
  if p_hari_efektif < v_absen_max then
    raise exception
      'Hari Efektif (%) tidak boleh lebih kecil dari izin+sakit+alpha terbesar (%) pada bulan ini.',
      p_hari_efektif, v_absen_max;
  end if;

  select ms.effective_days into v_lama
  from public.month_domain_settings ms
  where ms.month_id = p_bulan and ms.domain = p_domain;

  select count(*) into v_jml_hadir
  from public.attendance a
  where a.month_id = p_bulan and a.domain = p_domain;

  v_perlu_konfir := (v_lama is distinct from p_hari_efektif) and (v_jml_hadir > 0);

  if v_perlu_konfir and not coalesce(p_setuju, false) then
    return jsonb_build_object(
      'ok', false,
      'perlu_konfirmasi', true,
      'jumlah_terdampak', v_jml_hadir,
      'hari_efektif_lama', v_lama,
      'hari_efektif_baru', p_hari_efektif,
      'pesan', 'Hari Efektif diubah pada bulan yang sudah punya kehadiran. Konfirmasi untuk melanjutkan.'
    );
  end if;

  insert into public.month_domain_settings (month_id, domain, effective_days, keterangan)
  values (p_bulan, p_domain, p_hari_efektif, p_keterangan)
  on conflict (month_id, domain)
  do update set effective_days = excluded.effective_days, keterangan = excluded.keterangan;

  return jsonb_build_object(
    'ok', true,
    'bulan', p_bulan,
    'domain', p_domain,
    'hari_efektif', p_hari_efektif,
    'keterangan', p_keterangan,
    'jumlah_terdampak', case when v_perlu_konfir then v_jml_hadir else 0 end
  );
end $$;

revoke execute on function public.simpan_hari_efektif(uuid, public.domain_kind, integer, text, boolean)
  from public, anon;
grant execute on function public.simpan_hari_efektif(uuid, public.domain_kind, integer, text, boolean)
  to authenticated, service_role;

-- Kunci bulan (per bulan per domain). Hak: Mudir/Admin semua domain; Masul
-- domainnya. Membuka kunci TIDAK lewat fungsi ini (lihat buka_kunci_bulan).
-- Mengembalikan jumlah "data belum lengkap" (halaqah aktif yang masih ada
-- anggotanya yang belum mengisi kehadiran pada bulan itu) untuk konfirmasi.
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

-- Buka kunci bulan: HANYA Mudir/Admin (Masul tidak bisa). Tercatat.
create or replace function public.buka_kunci_bulan(p_bulan uuid, p_domain public.domain_kind)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_no smallint;
begin
  if not coalesce(public.is_full_access(), false) then
    raise exception 'Hanya Mudir atau Admin yang dapat membuka kunci bulan.'
      using errcode = 'insufficient_privilege';
  end if;

  select m.month_no into v_no from public.hijri_months m where m.id = p_bulan;
  if v_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;
  if v_no = 0 then
    raise exception 'Bulan 0 (Data Awal) tidak dapat dibuka kuncinya.';
  end if;

  update public.month_domain_settings set is_locked = false
  where month_id = p_bulan and domain = p_domain;

  return jsonb_build_object('ok', true, 'bulan', p_bulan, 'domain', p_domain, 'terkunci', false);
end $$;

revoke execute on function public.buka_kunci_bulan(uuid, public.domain_kind) from public, anon;
grant execute on function public.buka_kunci_bulan(uuid, public.domain_kind) to authenticated, service_role;

-- RPC baca: matriks bulan x domain dalam SATU panggilan (satu query, tanpa fungsi
-- per baris — pelajaran migrasi 000037). Mengembalikan bulan berjalan + per baris:
-- Hari Efektif, keterangan, terkunci, jumlah data belum lengkap, label, penanda.
-- "Jumlah data belum lengkap" = jumlah halaqah aktif di domain itu yang masih ada
-- anggota aktifnya yang belum mengisi kehadiran pada bulan+domain tersebut.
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

insert into supabase_migrations.schema_migrations (version, name)
values ('20261130000042', 't8a_kalender_bulan_berjalan')
on conflict (version) do nothing;
