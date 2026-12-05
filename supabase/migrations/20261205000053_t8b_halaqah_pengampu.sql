-- ============================================================================
-- T8b [1/2] SESI D (migrasi 000053): pengampu per mapel, hari/sesi, halaqah.
-- ============================================================================
-- Keputusan Mudir (MENGIKAT, docs/qa/T8B-RENCANA-1-2.md §11 + §11A sesi D):
--   - Pengampu utama + pendamping (halaqah_teachers.teacher_role sudah ada).
--     Riwayat TIDAK dihapus: mengganti/menghentikan pengampu = menandai
--     is_active = false (bukan DELETE). Tambah kolom `is_active`
--     (default true -> 55 baris lama TIDAK berubah).
--   - Hari/sesi OPSIONAL untuk SEMUA domain (boleh kosong); 25 baris Wasilah
--     yang terisi TIDAK diubah; JANGAN mengisi 30 baris kosong (tanpa dummy).
--     "Wajib per domain" = aturan validasi RPC/layar nanti, bukan kolom baru.
--   - Yang mengelola: Masul domain halaqah itu dan Mudir/Admin; pengampu TIDAK.
--   - Pengampu utama menentukan siapa yang boleh MENGUSULKAN mapel
--     (usul_mapel_halaqah); penggantian pengampu utama harus konsisten:
--     pengusul mengikuti pengampu utama yang baru (aktif).
--   - Halaqah: RPC buat/ubah halaqah + status aktif (is_active), tanpa DELETE.
--   - Audit: halaqah_members / halaqah_teachers / halaqah_subjects (dan
--     halaqahs) kini punya trigger change_log (pola catat_perubahan_setelan);
--     baris lama TIDAK diubah.
--   - KRITIS: RLS/fungsi input capaian memakai halaqah_teachers. Menambah
--     filter `is_active` TIDAK mengubah hak pengampu hari ini karena semua
--     baris lama is_active = true (dibuktikan baseline identik).
--   - Pengampu TIDAK dapat ditetapkan untuk mapel yang tidak aktif di bulan
--     itu (cek halaqah_mapel_aktif pada bulan berjalan).
--   - Atomik: kegagalan di tengah tidak meninggalkan setengah-perubahan
--     (satu fungsi = satu transaksi; diuji rollback).
--   - Level 6 (0 mapel, 0 pengampu, 4 anggota) dikenal, bukan temuan baru.
--
-- Skrip pemulihan: scripts/db/fixes/2026-12-05_t8b_pulihkan_pengampu.sql
--   (definisi lama diekstrak dari 000006/000013/000015/000049, BUKAN ditulis
--   ulang; idempoten).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Kolom riwayat pengampu: is_active (default true, tanpa UPDATE baris lama).
--    Mengganti/menghentikan pengampu = is_active = false, BUKAN DELETE.
-- ----------------------------------------------------------------------------
alter table public.halaqah_teachers
  add column is_active boolean not null default true;

-- ----------------------------------------------------------------------------
-- 2. Fungsi lama yang membaca halaqah_teachers kini menyaring is_active.
--    Semua baris lama is_active = true -> keluaran IDENTIK dengan sebelumnya
--    (bukti: baseline t8b_pengampu). Tanda tangan sama -> create or replace
--    menjaga GRANT (pelajaran 000041).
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
      and ht.is_active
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
      and ht.is_active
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
      and ht.is_active
  )
$$;

-- Pengusul mapel (Q6) mengikuti pengampu UTAMA yang AKTIF: pengampu utama yang
-- sudah diganti/dihentikan tidak lagi bisa mengusulkan.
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
      and ht.is_active
  )
$$;

revoke execute on function public.teaches_halaqah_subject(uuid, uuid) from public, anon;
revoke execute on function public.student_in_taught_halaqah(uuid, uuid) from public, anon;
revoke execute on function public.student_in_taught_domain(uuid, public.domain_kind) from public, anon;
revoke execute on function public.pengampu_utama_halaqah(uuid) from public, anon;
grant execute on function public.teaches_halaqah_subject(uuid, uuid) to authenticated, service_role;
grant execute on function public.student_in_taught_halaqah(uuid, uuid) to authenticated, service_role;
grant execute on function public.student_in_taught_domain(uuid, public.domain_kind) to authenticated, service_role;
grant execute on function public.pengampu_utama_halaqah(uuid) to authenticated, service_role;

-- Dropdown pengampu (layar Input) hanya menawarkan pengampu yang masih aktif.
-- Definisi diambil persis dari yang berlaku (000013 + 000033); satu-satunya
-- perubahan adalah filter `ht.is_active` pada daftar guru.
CREATE OR REPLACE FUNCTION public.wasilah_input_boot(p_domain domain_kind)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE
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
  where h.domain = p_domain and h.is_active and ht.is_active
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
-- 3. Audit change_log untuk halaqah/halaqah_members/halaqah_teachers/
--    halaqah_subjects (belum punya trigger). Pola sama dengan
--    `catat_perubahan_setelan` (000042): SECURITY DEFINER, INSERT/UPDATE/DELETE,
--    kunci per tabel, REVOKE PUBLIC+anon+authenticated. Baris lama TIDAK
--    diubah; trigger hanya mencatat penulisan berikutnya.
-- ----------------------------------------------------------------------------
create or replace function public.catat_perubahan_halaqah()
returns trigger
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
  if tg_table_name = 'halaqah_subjects' then
    v_kunci := jsonb_build_object(
      'halaqah_id', coalesce(new.halaqah_id, old.halaqah_id),
      'subject_id', coalesce(new.subject_id, old.subject_id));
  else
    v_kunci := jsonb_build_object('id', coalesce(new.id, old.id));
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

revoke execute on function public.catat_perubahan_halaqah()
  from public, anon, authenticated;

drop trigger if exists catat_perubahan_halaqah on public.halaqahs;
create trigger catat_perubahan_halaqah
  after insert or update or delete on public.halaqahs
  for each row execute function public.catat_perubahan_halaqah();

drop trigger if exists catat_perubahan_halaqah_teachers on public.halaqah_teachers;
create trigger catat_perubahan_halaqah_teachers
  after insert or update or delete on public.halaqah_teachers
  for each row execute function public.catat_perubahan_halaqah();

drop trigger if exists catat_perubahan_halaqah_members on public.halaqah_members;
create trigger catat_perubahan_halaqah_members
  after insert or update or delete on public.halaqah_members
  for each row execute function public.catat_perubahan_halaqah();

drop trigger if exists catat_perubahan_halaqah_subjects on public.halaqah_subjects;
create trigger catat_perubahan_halaqah_subjects
  after insert or update or delete on public.halaqah_subjects
  for each row execute function public.catat_perubahan_halaqah();

-- ----------------------------------------------------------------------------
-- 4. RPC `buat_halaqah`: buat halaqah baru. Masul domain atau Mudir/Admin.
--    Validasi unik (tahun, domain, kode); is_active = true. Tanpa DELETE.
-- ----------------------------------------------------------------------------
create or replace function public.buat_halaqah(
  p_academic_year uuid, p_domain public.domain_kind, p_code text,
  p_name text, p_category text default null, p_level_label text default null)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_id uuid;
  v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception 'Harus masuk untuk membuat halaqah.'; end if;
  if not (public.is_full_access() or public.is_masul_of(p_domain)) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat membuat halaqah.'
      using errcode = 'insufficient_privilege';
  end if;
  if p_academic_year is null then raise exception 'Tahun ajaran wajib diisi.'; end if;
  if not exists (select 1 from public.academic_years where id = p_academic_year) then
    raise exception 'Tahun ajaran tidak ditemukan.';
  end if;
  if p_code is null or length(trim(p_code)) = 0 then
    raise exception 'Kode halaqah wajib diisi.';
  end if;
  if p_name is null or length(trim(p_name)) = 0 then
    raise exception 'Nama halaqah wajib diisi.';
  end if;
  if p_category is not null and p_category not in ('Putra', 'Putri') then
    raise exception 'Kategori halaqah harus Putra, Putri, atau kosong.';
  end if;
  if exists (select 1 from public.halaqahs
             where academic_year_id = p_academic_year and domain = p_domain and code = trim(p_code)) then
    raise exception 'Halaqah dengan kode % sudah ada untuk domain dan tahun ini.', trim(p_code);
  end if;

  insert into public.halaqahs
    (academic_year_id, domain, code, name, category, level_label, is_active)
  values
    (p_academic_year, p_domain, trim(p_code), trim(p_name), p_category, p_level_label, true)
  returning id into v_id;

  return jsonb_build_object('ok', true, 'id', v_id,
    'code', trim(p_code), 'domain', p_domain, 'is_active', true);
end $$;

revoke execute on function public.buat_halaqah(uuid, public.domain_kind, text, text, text, text) from public, anon;
grant execute on function public.buat_halaqah(uuid, public.domain_kind, text, text, text, text) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 5. RPC `ubah_halaqah`: ubah nama/kategori/label/is_active. Nonaktif =
--    is_active = false (bukan hapus; riwayat tetap). Masul domain atau Mudir.
--    Parameter NULL berarti "biarkan nilai sekarang" (kecuali p_name yang
--    wajib diisi bila ingin mengubah nama).
-- ----------------------------------------------------------------------------
create or replace function public.ubah_halaqah(
  p_halaqah uuid, p_name text default null, p_category text default null,
  p_level_label text default null, p_is_active boolean default null)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_code text;
  v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception 'Harus masuk untuk mengubah halaqah.'; end if;
  select h.domain, h.code into v_domain, v_code from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if not (public.is_full_access() or public.is_masul_of(v_domain)) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat mengubah halaqah.'
      using errcode = 'insufficient_privilege';
  end if;
  if p_name is not null and length(trim(p_name)) = 0 then
    raise exception 'Nama halaqah tidak boleh kosong.';
  end if;
  if p_category is not null and p_category not in ('Putra', 'Putri') then
    raise exception 'Kategori halaqah harus Putra, Putri, atau kosong.';
  end if;

  update public.halaqahs
     set name       = coalesce(nullif(trim(p_name), ''), name),
         category   = coalesce(p_category, category),
         level_label= coalesce(p_level_label, level_label),
         is_active  = coalesce(p_is_active, is_active)
   where id = p_halaqah;

  return jsonb_build_object('ok', true, 'id', p_halaqah, 'code', v_code,
    'domain', v_domain, 'is_active', coalesce(p_is_active, true));
end $$;

revoke execute on function public.ubah_halaqah(uuid, text, text, text, boolean) from public, anon;
grant execute on function public.ubah_halaqah(uuid, text, text, text, boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 6. Helper hak pengampu: Masul domain halaqah itu atau Mudir/Admin.
--    Pengampu TIDAK boleh (keputusan Mudir).
-- ----------------------------------------------------------------------------
create or replace function public.pengampu_boleh_ubah(p_domain public.domain_kind)
returns boolean
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  select coalesce(public.is_full_access() or public.is_masul_of(p_domain), false)
$$;

revoke execute on function public.pengampu_boleh_ubah(public.domain_kind) from public, anon;
grant execute on function public.pengampu_boleh_ubah(public.domain_kind) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 7. RPC `tetap_pengampu`: tetapkan pengampu utama/pendamping + hari/sesi.
--    Upsert: baris (halaqah, pengampu, mapel, peran) yang sudah ada dinaktifkan
--    atau diaktifkan kembali; yang belum ada di-INSERT. Mengganti pengampu =
--    baris lama is_active = false (riwayat tersimpan, BUKAN DELETE), lalu
--    pengampu baru is_active = true. Hari/sesi boleh NULL (semua domain).
--    Mapel wajib aktif pada bulan berjalan (tidak bisa menetapkan pengampu
--    untuk mapel yang sudah dihentikan). Atomik.
-- ----------------------------------------------------------------------------
create or replace function public.tetap_pengampu(
  p_halaqah uuid, p_profile uuid, p_subject uuid, p_role text,
  p_hari text default null, p_sesi smallint default null)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_uid uuid := auth.uid();
  v_role public.teacher_role;
  v_baris_baru integer := 0;
begin
  if v_uid is null then raise exception 'Harus masuk untuk menetapkan pengampu.'; end if;
  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if not public.pengampu_boleh_ubah(v_domain) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat menetapkan pengampu.'
      using errcode = 'insufficient_privilege';
  end if;
  if p_profile is null then raise exception 'Pengampu wajib dipilih.'; end if;
  if not exists (select 1 from public.profiles where id = p_profile and is_active) then
    raise exception 'Profil pengampu tidak ditemukan atau tidak aktif.';
  end if;
  if p_role not in ('utama', 'pendamping') then
    raise exception 'Peran pengampu harus utama atau pendamping.';
  end if;
  v_role := p_role::public.teacher_role;
  if p_subject is not null then
    if not exists (select 1 from public.halaqah_mapel_aktif(p_halaqah, public.bulan_berjalan()) m
                   where m.subject_id = p_subject) then
      raise exception 'Mata pelajaran itu tidak aktif untuk halaqah ini pada bulan berjalan.';
    end if;
  end if;
  if p_hari is not null and length(trim(p_hari)) = 0 then
    raise exception 'Hari KBM tidak boleh kosong (boleh dikosongkan sepenuhnya).';
  end if;
  if p_sesi is not null and p_sesi not between 1 and 3 then
    raise exception 'Sesi KBM harus 1, 2, atau 3 (atau dikosongkan).';
  end if;

  -- Ganti pengampu: nonaktifkan pengampu aktif LAIN pada (halaqah, mapel,
  -- peran) yang sama. Riwayat tetap (is_active = false, bukan DELETE).
  update public.halaqah_teachers
     set is_active = false
   where halaqah_id = p_halaqah
     and teacher_role = v_role
     and subject_id is not distinct from p_subject
     and profile_id is distinct from p_profile
     and is_active;

  -- Upsert pengampu tujuan (index unik (halaqah, pengampu, mapel, peran)
  -- tidak memandang is_active, jadi baris lama nonaktif diaktifkan kembali).
  insert into public.halaqah_teachers
    (halaqah_id, profile_id, subject_id, schedule_days, kbm_session, teacher_role, is_active)
  values
    (p_halaqah, p_profile, p_subject, nullif(trim(p_hari), ''), p_sesi, v_role, true)
  on conflict (halaqah_id, profile_id,
               coalesce(subject_id, '00000000-0000-0000-0000-000000000000'::uuid),
               teacher_role)
  do update set schedule_days = excluded.schedule_days,
                kbm_session = excluded.kbm_session,
                is_active = true;
  get diagnostics v_baris_baru = row_count;

  return jsonb_build_object('ok', true, 'halaqah', p_halaqah, 'pengampu', p_profile,
    'mapel', p_subject, 'peran', v_role::text, 'hari', nullif(trim(p_hari), ''),
    'sesi', p_sesi, 'is_active', true);
end $$;

revoke execute on function public.tetap_pengampu(uuid, uuid, uuid, text, text, smallint) from public, anon;
grant execute on function public.tetap_pengampu(uuid, uuid, uuid, text, text, smallint) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 8. RPC `hentikan_pengampu`: is_active = false (bukan DELETE; riwayat tetap).
-- ----------------------------------------------------------------------------
create or replace function public.hentikan_pengampu(
  p_halaqah uuid, p_profile uuid, p_subject uuid, p_role text)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_uid uuid := auth.uid();
  v_role public.teacher_role;
  v_n integer;
begin
  if v_uid is null then raise exception 'Harus masuk untuk menghentikan pengampu.'; end if;
  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if not public.pengampu_boleh_ubah(v_domain) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat menghentikan pengampu.'
      using errcode = 'insufficient_privilege';
  end if;
  if p_role not in ('utama', 'pendamping') then
    raise exception 'Peran pengampu harus utama atau pendamping.';
  end if;
  v_role := p_role::public.teacher_role;

  update public.halaqah_teachers
     set is_active = false
   where halaqah_id = p_halaqah
     and profile_id = p_profile
     and subject_id is not distinct from p_subject
     and teacher_role = v_role
     and is_active;
  get diagnostics v_n = row_count;
  if v_n = 0 then
    raise exception 'Pengampu tidak ditemukan (atau sudah tidak aktif) pada halaqah, mapel, dan peran itu.';
  end if;

  return jsonb_build_object('ok', true, 'halaqah', p_halaqah, 'pengampu', p_profile,
    'mapel', p_subject, 'peran', v_role::text, 'is_active', false);
end $$;

revoke execute on function public.hentikan_pengampu(uuid, uuid, uuid, text) from public, anon;
grant execute on function public.hentikan_pengampu(uuid, uuid, uuid, text) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 9. RPC baca `pengampu_halaqah`: daftar pengampu aktif + riwayat.
--    Hari/sesi kosong ditampilkan apa adanya (UI: "belum diatur").
-- ----------------------------------------------------------------------------
create or replace function public.pengampu_halaqah(p_halaqah uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
begin
  if not coalesce(public.is_staff(), false) then
    return jsonb_build_object('boleh', false);
  end if;
  if not exists (select 1 from public.halaqahs where id = p_halaqah) then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  return jsonb_build_object('boleh', true, 'pengampu', coalesce((
    select jsonb_agg(jsonb_build_object(
             'id', ht.id,
             'profile_id', ht.profile_id, 'nama', p.full_name,
             'subject_id', ht.subject_id, 'mapel', s.name,
             'peran', ht.teacher_role, 'hari', ht.schedule_days,
             'sesi', ht.kbm_session, 'is_active', ht.is_active)
           order by ht.is_active desc, ht.teacher_role, p.full_name, s.name)
    from public.halaqah_teachers ht
    join public.profiles p on p.id = ht.profile_id
    left join public.subjects s on s.id = ht.subject_id
    where ht.halaqah_id = p_halaqah
  ), '[]'::jsonb));
end $$;

revoke execute on function public.pengampu_halaqah(uuid) from public, anon;
grant execute on function public.pengampu_halaqah(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 10. Catat migrasi ini.
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261205000053', 't8b_halaqah_pengampu')
on conflict (version) do nothing;
