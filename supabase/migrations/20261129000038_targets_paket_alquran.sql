-- ============================================================================
-- T7d [1/2] BACKEND: pengajuan target Al Qur'an sebagai SATU PAKET per santri.
-- Keputusan Mudir: tampilan target Al Qur'an satu baris per santri dengan kolom
-- Tilawah, Tahfidz, Kitabah (halaman/baris per hari). Di database tiga bidang itu
-- tetap SATU BARIS per (santri, bidang) - aturan individu didahulukan dari halaqah,
-- effective_month_id, target_monthly = harian x Hadir, dan v_monthly_report TIDAK
-- berubah. Yang baru: tiga baris diajukan berbagi SATU `pengajuan_id` sehingga
-- tampilan bisa mengelompokkannya menjadi satu paket.
--
-- Migrasi ini IDEMPOTEN (aman dijalankan ulang): add column if not exists /
-- create index if not exists / create or replace function / drop policy if exists.
-- Protokol: berkas di-commit + push DULU, baru diterapkan, lalu dicatat di
-- schema_migrations (insert di bawah).
-- ============================================================================

-- 1) Kolom pengajuan_id: pengenal paket (satu per pengajuan; tiga baris Al Qur'an
--    berbagi satu nilai). NULL untuk baris lama (riwayat) bila backfill tidak
--    mengelompokkannya - baris lama tetap sah dan tetap dipakai laporan.
alter table public.targets
  add column if not exists pengajuan_id uuid;

comment on column public.targets.pengajuan_id is
  'Pengenal paket pengajuan. Tiga baris Al Qur''an (Tilawah/Tahfidz/Kitabah) yang '
  'diajukan bersama berbagi satu pengajuan_id. NULL = baris lama sebelum paket.';

-- 2) Backfill baris lama agar tampilan tetap bisa mengelompok per paket:
--    satu UUID deterministik per (santri, bulan berlaku, status, waktu dibuat).
--    Hanya mengisi baris yang pengajuan_id-nya masih NULL (idempoten).
update public.targets t
set pengajuan_id = sub.paket
from (
  select id,
         (md5('paket-lama:' || coalesce(student_id::text,'') || ':' ||
              coalesce(effective_month_id::text,'') || ':' || status::text || ':' ||
              coalesce(created_at::text,''))::uuid) as paket
  from public.targets
  where domain = 'alquran' and student_id is not null and pengajuan_id is null
) sub
where t.id = sub.id;

-- 3) Index pendukung: pencarian per paket dan per (santri, bulan, status).
create index if not exists targets_pengajuan_idx on public.targets (pengajuan_id);
create index if not exists targets_santri_bulan_status_idx
  on public.targets (student_id, effective_month_id, status)
  where student_id is not null;

-- ============================================================================
-- 5) Helper: halaqah Al Qur'an tempat santri saat ini menjadi anggota aktif.
--    Baris target Al Qur'an per santri memang halaqah_id = NULL (aturan bentuk),
--    jadi keanggotaan halaqah diambil dari halaqah_members pada saat pengajuan.
-- ============================================================================
create or replace function public.santri_halaqah_alquran(p_student_id uuid)
returns uuid language sql stable security definer set search_path = public, pg_temp as $$
  select h.id
  from public.halaqah_members hm
  join public.halaqahs h on h.id = hm.halaqah_id and h.domain = 'alquran'
  where hm.student_id = p_student_id and hm.left_on is null
  limit 1
$$;

-- Hak pengampu: pengguna mengampu halaqah Al Qur'an ini (pengampu santri halaqahnya).
create or replace function public.pengampu_halaqah_alquran(p_halaqah_id uuid)
returns boolean language sql stable security definer set search_path = public, pg_temp as $$
  select exists (
    select 1 from public.halaqah_teachers ht
    where ht.halaqah_id = p_halaqah_id and ht.profile_id = auth.uid()
  )
$$;

-- 6) Ajukan target Al Qur'an SATU PAKET untuk satu santri.
--    - Hanya bidang yang diisi (tidak NULL) menjadi baris; kosong = tidak berubah
--      (bukan nol). Minimal satu bidang wajib diisi.
--    - Ketiga baris berbagi SATU pengajuan_id, bulan sama, ATOMIK: bila satu
--      bidang gagal divalidasi, SEMUA batal (exception menggulirkan seluruh fungsi).
--    - Pengampu (santri halaqahnya) -> status 'diajukan'; Masul Al Quran /
--      Mudir / Admin -> langsung 'disetujui'.
--    - Bulan lewat/terkunci hanya Mudir/Admin + konfirmasi eksplisit.
--    - Paket baru dari pengaju menggantikan paket yang masih 'diajukan' untuk
--      (santri, bulan berlaku) ini: baris lama menjadi 'dibatalkan' (riwayat tetap).
--    Peran di dalam fungsi (tanpa EXECUTE anon). subject_id divalidasi milik
--    bidang Al Qur'an itu (kode tilawah/tahfidz/kitabah) dan aktif.
-- ============================================================================
create or replace function public.ajukan_target_paket(
  p_student_id uuid,
  p_effective_month_id uuid,
  p_tilawah numeric default null,
  p_tahfidz numeric default null,
  p_kitabah numeric default null,
  p_konfirmasi boolean default false
) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_bulan uuid;
  v_halaqah uuid;
  v_status public.target_status;
  v_approved_by uuid;
  v_approved_at timestamptz;
  v_paket uuid := gen_random_uuid();
  v_buat integer := 0;
  v_ganti integer := 0;
  v_konf boolean := coalesce(p_konfirmasi, false);
  v_tilawah numeric := p_tilawah;
  v_tahfidz numeric := p_tahfidz;
  v_kitabah numeric := p_kitabah;
begin
  if v_uid is null then raise exception 'Harus masuk untuk mengajukan target.'; end if;
  if p_student_id is null then raise exception 'Santri wajib dipilih.'; end if;

  -- Minimal satu bidang diisi; kosong = tidak berubah, bukan nol.
  if v_tilawah is null and v_tahfidz is null and v_kitabah is null then
    raise exception 'Isi minimal satu bidang: Tilawah, Tahfidz, atau Kitabah.';
  end if;
  if v_tilawah is not null and v_tilawah < 0 then raise exception 'Nilai Tilawah tidak boleh negatif.'; end if;
  if v_tahfidz is not null and v_tahfidz < 0 then raise exception 'Nilai Tahfidz tidak boleh negatif.'; end if;
  if v_kitabah is not null and v_kitabah < 0 then raise exception 'Nilai Kitabah tidak boleh negatif.'; end if;

  -- Hak: Masul Al Quran / Mudir / Admin, atau pengampu santri halaqahnya.
  v_halaqah := public.santri_halaqah_alquran(p_student_id);
  if v_halaqah is null then raise exception 'Santri bukan anggota aktif halaqah Al Qur''an.'; end if;
  if not (public.is_full_access() or public.is_masul_of('alquran')) then
    if not public.pengampu_halaqah_alquran(v_halaqah) then
      raise exception 'Anda tidak berhak mengajukan target untuk santri ini.';
    end if;
  end if;

  v_bulan := coalesce(p_effective_month_id, public.target_bulan_berjalan('alquran'));
  if v_bulan is null then raise exception 'Bulan berlaku tidak ditemukan.'; end if;
  if exists (select 1 from public.hijri_months m where m.id = v_bulan and m.month_no = 0) then
    raise exception 'Bulan Data Awal tidak dapat menjadi bulan berlaku target.';
  end if;
  perform public.target_cek_konfirmasi(v_bulan, 'alquran', v_konf);

  if public.is_full_access() or public.is_masul_of('alquran') then
    v_status := 'disetujui'; v_approved_by := v_uid; v_approved_at := now();
  else
    v_status := 'diajukan'; v_approved_by := null; v_approved_at := null;
  end if;

  -- Paket baru menggantikan paket yang masih 'diajukan' untuk (santri, bulan) ini.
  update public.targets set status = 'dibatalkan'
  where student_id = p_student_id and effective_month_id = v_bulan
    and domain = 'alquran' and status = 'diajukan';
  get diagnostics v_ganti = row_count;

  -- Satu baris per bidang yang diisi (kosong = tidak berubah).
  -- Al Qur'an per santri: halaqah_id = NULL sesuai targets_bentuk_check.
  insert into public.targets
    (domain, subject_id, student_id, halaqah_id, effective_month_id,
     amount, amount_period, status, proposed_by, approved_by, approved_at, pengajuan_id)
  select 'alquran', s.id, p_student_id, null, v_bulan, x.amount, 'harian',
         v_status, v_uid, v_approved_by, v_approved_at, v_paket
  from (values ('tilawah', v_tilawah), ('tahfidz', v_tahfidz), ('kitabah', v_kitabah)) as x(kode, amount)
  join public.subjects s on s.code = x.kode and s.domain = 'alquran' and s.is_active
  where x.amount is not null;
  get diagnostics v_buat = row_count;

  if v_buat = 0 then raise exception 'Tidak ada bidang target yang sah untuk dibuat.'; end if;

  return jsonb_build_object(
    'pengajuan_id', v_paket, 'status', v_status, 'effective_month_id', v_bulan,
    'jumlah_bidang', v_buat, 'digantikan', v_ganti);
end $$;

-- 7) Setujui satu paket (satu pengajuan_id; hanya baris masih 'diajukan').
create or replace function public.setujui_paket(
  p_pengajuan_id uuid,
  p_konfirmasi boolean default false
) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_bulan uuid;
  v_n integer := 0;
begin
  if v_uid is null then raise exception 'Harus masuk.'; end if;
  if p_pengajuan_id is null then raise exception 'Pengajuan tidak ditemukan.'; end if;
  if not (public.is_full_access() or public.is_masul_of('alquran')) then
    raise exception 'Hanya Masul Al Quran, Mudir, atau Admin yang dapat menyetujui paket target.';
  end if;
  select effective_month_id into v_bulan from public.targets
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' order by effective_month_id limit 1;
  if v_bulan is null then raise exception 'Paket target tidak ditemukan.'; end if;
  perform public.target_cek_konfirmasi(v_bulan, 'alquran', coalesce(p_konfirmasi, false));

  update public.targets
  set status = 'disetujui', approved_by = v_uid, approved_at = now(),
      alasan_tolak = null, rejected_by = null, rejected_at = null
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' and status = 'diajukan';
  get diagnostics v_n = row_count;
  return jsonb_build_object('pengajuan_id', p_pengajuan_id, 'status', 'disetujui', 'jumlah', v_n);
end $$;

-- 8) Tolak satu paket (alasan wajib; satu alasan untuk seluruh paket).
create or replace function public.tolak_paket(
  p_pengajuan_id uuid,
  p_alasan text,
  p_konfirmasi boolean default false
) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_bulan uuid;
  v_alasan text := nullif(trim(coalesce(p_alasan, '')), '');
  v_n integer := 0;
begin
  if v_uid is null then raise exception 'Harus masuk.'; end if;
  if v_alasan is null then raise exception 'Alasan penolakan wajib diisi.'; end if;
  if p_pengajuan_id is null then raise exception 'Pengajuan tidak ditemukan.'; end if;
  if not (public.is_full_access() or public.is_masul_of('alquran')) then
    raise exception 'Hanya Masul Al Quran, Mudir, atau Admin yang dapat menolak paket target.';
  end if;
  select effective_month_id into v_bulan from public.targets
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' order by effective_month_id limit 1;
  if v_bulan is null then raise exception 'Paket target tidak ditemukan.'; end if;
  perform public.target_cek_konfirmasi(v_bulan, 'alquran', coalesce(p_konfirmasi, false));

  update public.targets
  set status = 'ditolak', alasan_tolak = v_alasan, rejected_by = v_uid, rejected_at = now(),
      approved_by = null, approved_at = null
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' and status = 'diajukan';
  get diagnostics v_n = row_count;
  return jsonb_build_object('pengajuan_id', p_pengajuan_id, 'status', 'ditolak', 'jumlah', v_n);
end $$;

-- 9) Batalkan satu paket: hanya pengaju, hanya bila masih 'diajukan'.
create or replace function public.batalkan_paket(p_pengajuan_id uuid)
returns jsonb language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_n integer := 0;
  v_pengaju uuid;
begin
  if v_uid is null then raise exception 'Harus masuk untuk membatalkan pengajuan.'; end if;
  if p_pengajuan_id is null then raise exception 'Pengajuan tidak ditemukan.'; end if;
  select proposed_by into v_pengaju from public.targets
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' and status = 'diajukan'
  order by created_at limit 1;
  if v_pengaju is distinct from v_uid then
    raise exception 'Hanya pengaju paket ini yang dapat membatalkannya.';
  end if;
  if not exists (select 1 from public.targets
                 where pengajuan_id = p_pengajuan_id and domain = 'alquran' and status = 'diajukan') then
    raise exception 'Hanya paket berstatus diajukan yang dapat dibatalkan.';
  end if;
  update public.targets set status = 'dibatalkan'
  where pengajuan_id = p_pengajuan_id and domain = 'alquran' and status = 'diajukan';
  get diagnostics v_n = row_count;
  return jsonb_build_object('pengajuan_id', p_pengajuan_id, 'status', 'dibatalkan', 'jumlah', v_n);
end $$;

-- 10) Pembuatan massal per halaqah: SATU PAKET per santri anggota (santri tertentu
--     bisa dikecualikan lewat p_keluarkan). Bidang kosong (NULL) = tidak dibuat
--     baris untuk bidang itu (bukan nol). Hak: Masul Al Quran/Mudir/Admin, atau
--     pengampu halaqah itu. Bulan lewat/terkunci hanya Mudir/Admin + konfirmasi.
create or replace function public.ajukan_target_massal_alquran_paket(
  p_halaqah_id uuid,
  p_effective_month_id uuid default null,
  p_tilawah numeric default null,
  p_tahfidz numeric default null,
  p_kitabah numeric default null,
  p_keluarkan uuid[] default null,
  p_konfirmasi boolean default false
) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_bulan uuid;
  v_status public.target_status;
  v_approved_by uuid; v_approved_at timestamptz;
  v_paket uuid;
  v_n integer := 0;
  v_buat integer := 0;
  v_sid uuid;
  v_konf boolean := coalesce(p_konfirmasi, false);
begin
  if v_uid is null then raise exception 'Harus masuk.'; end if;
  if p_tilawah is null and p_tahfidz is null and p_kitabah is null then
    raise exception 'Isi minimal satu bidang: Tilawah, Tahfidz, atau Kitabah.';
  end if;
  if p_tilawah is not null and p_tilawah < 0 then raise exception 'Nilai Tilawah tidak boleh negatif.'; end if;
  if p_tahfidz is not null and p_tahfidz < 0 then raise exception 'Nilai Tahfidz tidak boleh negatif.'; end if;
  if p_kitabah is not null and p_kitabah < 0 then raise exception 'Nilai Kitabah tidak boleh negatif.'; end if;
  if not exists (select 1 from public.halaqahs h where h.id = p_halaqah_id and h.domain = 'alquran') then
    raise exception 'Halaqah Al Qur''an tidak ditemukan.';
  end if;
  if not (public.is_full_access() or public.is_masul_of('alquran')
          or public.pengampu_halaqah_alquran(p_halaqah_id)) then
    raise exception 'Anda tidak berhak mengajukan target massal untuk halaqah ini.';
  end if;

  v_bulan := coalesce(p_effective_month_id, public.target_bulan_berjalan('alquran'));
  if v_bulan is null then raise exception 'Bulan berlaku tidak ditemukan.'; end if;
  if exists (select 1 from public.hijri_months m where m.id = v_bulan and m.month_no = 0) then
    raise exception 'Bulan Data Awal tidak dapat menjadi bulan berlaku target.';
  end if;
  perform public.target_cek_konfirmasi(v_bulan, 'alquran', v_konf);

  if public.is_full_access() or public.is_masul_of('alquran') then
    v_status := 'disetujui'; v_approved_by := v_uid; v_approved_at := now();
  else
    v_status := 'diajukan'; v_approved_by := null; v_approved_at := null;
  end if;

  -- Satu paket per santri anggota aktif (kecuali yang dikeluarkan).
  for v_sid in
    select hm.student_id from public.halaqah_members hm
    where hm.halaqah_id = p_halaqah_id and hm.left_on is null
      and (p_keluarkan is null or not (hm.student_id = any (p_keluarkan)))
  loop
    -- Paket baru menggantikan paket yang masih diajukan untuk santri+bulan ini.
    update public.targets set status = 'dibatalkan'
    where student_id = v_sid and effective_month_id = v_bulan
      and domain = 'alquran' and status = 'diajukan';

    v_paket := gen_random_uuid();
    insert into public.targets
      (domain, subject_id, student_id, halaqah_id, effective_month_id,
       amount, amount_period, status, proposed_by, approved_by, approved_at, pengajuan_id)
    select 'alquran', s.id, v_sid, null, v_bulan, x.amount, 'harian',
           v_status, v_uid, v_approved_by, v_approved_at, v_paket
    from (values ('tilawah', p_tilawah), ('tahfidz', p_tahfidz), ('kitabah', p_kitabah)) as x(kode, amount)
    join public.subjects s on s.code = x.kode and s.domain = 'alquran' and s.is_active
    where x.amount is not null;
    get diagnostics v_buat = row_count;
    if v_buat > 0 then v_n := v_n + 1; end if;
  end loop;

  return jsonb_build_object('status', v_status, 'effective_month_id', v_bulan,
                            'jumlah_santri', v_n);
end $$;

-- 11) Setujui SEMUA paket menunggu untuk santri di satu halaqah (satu bulan).
--     Hak: Masul Al Quran/Mudir/Admin. Aturan bulan sama (lewat/terkunci =
--     konfirmasi).
create or replace function public.setujui_semua_alquran_halaqah(
  p_halaqah_id uuid,
  p_effective_month_id uuid default null,
  p_konfirmasi boolean default false
) returns jsonb
language plpgsql volatile security definer set search_path = public, pg_temp as $$
declare
  v_uid uuid := auth.uid();
  v_bulan uuid;
  v_n integer := 0;
  v_paket uuid;
begin
  if v_uid is null then raise exception 'Harus masuk.'; end if;
  if not (public.is_full_access() or public.is_masul_of('alquran')) then
    raise exception 'Hanya Masul Al Quran, Mudir, atau Admin yang dapat menyetujui target halaqah ini.';
  end if;
  if not exists (select 1 from public.halaqahs h where h.id = p_halaqah_id and h.domain = 'alquran') then
    raise exception 'Halaqah Al Qur''an tidak ditemukan.';
  end if;

  -- Satu paket = satu pengajuan_id yang masih punya baris 'diajukan'.
  for v_paket, v_bulan in
    select distinct t.pengajuan_id, t.effective_month_id
    from public.targets t
    join public.halaqah_members hm
      on hm.student_id = t.student_id and hm.left_on is null and hm.halaqah_id = p_halaqah_id
    where t.domain = 'alquran' and t.pengajuan_id is not null and t.status = 'diajukan'
      and (p_effective_month_id is null or t.effective_month_id = p_effective_month_id)
  loop
    perform public.target_cek_konfirmasi(v_bulan, 'alquran', coalesce(p_konfirmasi, false));
    update public.targets
    set status = 'disetujui', approved_by = v_uid, approved_at = now(),
        alasan_tolak = null, rejected_by = null, rejected_at = null
    where pengajuan_id = v_paket and domain = 'alquran' and status = 'diajukan';
    v_n := v_n + 1;
  end loop;

  return jsonb_build_object('jumlah_paket', v_n, 'halaqah_id', p_halaqah_id,
                            'effective_month_id', p_effective_month_id);
end $$;

-- 12) Hak eksekusi: hanya authenticated + service_role (tanpa EXECUTE anon/public).
revoke execute on function public.santri_halaqah_alquran(uuid) from public, anon;
grant execute on function public.santri_halaqah_alquran(uuid) to authenticated, service_role;
revoke execute on function public.pengampu_halaqah_alquran(uuid) from public, anon;
grant execute on function public.pengampu_halaqah_alquran(uuid) to authenticated, service_role;
revoke execute on function public.ajukan_target_paket(uuid, uuid, numeric, numeric, numeric, boolean) from public, anon;
grant execute on function public.ajukan_target_paket(uuid, uuid, numeric, numeric, numeric, boolean) to authenticated, service_role;
revoke execute on function public.setujui_paket(uuid, boolean) from public, anon;
grant execute on function public.setujui_paket(uuid, boolean) to authenticated, service_role;
revoke execute on function public.tolak_paket(uuid, text, boolean) from public, anon;
grant execute on function public.tolak_paket(uuid, text, boolean) to authenticated, service_role;
revoke execute on function public.batalkan_paket(uuid) from public, anon;
grant execute on function public.batalkan_paket(uuid) to authenticated, service_role;
revoke execute on function public.ajukan_target_massal_alquran_paket(uuid, uuid, numeric, numeric, numeric, uuid[], boolean) from public, anon;
grant execute on function public.ajukan_target_massal_alquran_paket(uuid, uuid, numeric, numeric, numeric, uuid[], boolean) to authenticated, service_role;
revoke execute on function public.setujui_semua_alquran_halaqah(uuid, uuid, boolean) from public, anon;
grant execute on function public.setujui_semua_alquran_halaqah(uuid, uuid, boolean) to authenticated, service_role;


-- 4) Catat migrasi ini di schema_migrations (wajib, lihat AGENTS.md).
insert into supabase_migrations.schema_migrations (version, name)
values ('20261129000038', 'targets_paket_alquran')
on conflict (version) do nothing;
