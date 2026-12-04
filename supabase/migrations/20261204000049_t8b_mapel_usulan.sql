-- ============================================================================
-- T8b SESI B (migrasi 000049): usulan & penetapan mapel halaqah (Wasilah/Ghayah).
--
-- Dasar: docs/qa/T8B-RENCANA-1-2.md §11 (keputusan Q1-Q6 MENGIKAT) + §11A sesi B.
-- HANYA diterapkan ke QA di sesi ini (T7g: QA dulu, produksi setelah izin).
--
-- Isi migrasi:
--   1. Tabel `halaqah_mapel_proposals` + `halaqah_mapel_proposal_items` (enum
--      `halaqah_usulan_status`). Satu usulan = SELURUH daftar mapel mulai bulan X.
--   2. RLS + hak akses: baca staf; tulis HANYA lewat RPC SECURITY DEFINER.
--   3. Helper `pengampu_utama_halaqah` (Q6: pengusul = pengampu UTAMA).
--   4. Helper `target_cek_mapel_aktif` / `target_mapel_diblokir` (Q4).
--   5. Helper internal `terapkan_mapel_halaqah` (tutup/buka periode + sinkron
--      cermin `halaqah_subjects` DALAM TRANSAKSI YANG SAMA; Q5).
--   6. `target_validasi_tujuan` diubah: cek mapel pindah ke trigger (bulan-aware).
--   7. Trigger `target_cek_mapel_aktif_trg` pada `targets` (Q4: target baru untuk
--      mapel berhenti DITOLAK dengan pesan jelas; target lama TIDAK disentuh).
--   8. RPC: usul / setujui / tolak / batalkan / tetap / matriks / riwayat.
--
-- Batasan Q1: domain `alquran` DITOLAK (tetap 3 bidang baku; tidak ada mapel baru).
-- Skrip pemulihan: scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_usulan.sql
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Enum status usulan + tabel usulan.
-- ----------------------------------------------------------------------------
create type public.halaqah_usulan_status as enum
  ('diajukan', 'disetujui', 'ditolak', 'dibatalkan');

create table public.halaqah_mapel_proposals (
  id                 uuid primary key default gen_random_uuid(),
  halaqah_id         uuid not null references public.halaqahs (id) on delete cascade,
  domain             public.domain_kind not null,          -- denormalisasi (dari halaqah)
  effective_month_id uuid not null references public.hijri_months (id),
  status             public.halaqah_usulan_status not null default 'diajukan',
  proposed_by        uuid not null references public.profiles (id),
  approved_by        uuid references public.profiles (id),
  approved_at        timestamptz,
  rejected_by        uuid references public.profiles (id),
  rejected_at        timestamptz,
  alasan_tolak       text,
  catatan            text,
  created_at         timestamptz not null default now(),
  updated_by         uuid references public.profiles (id),
  updated_at         timestamptz not null default now()
);
create index halaqah_mapel_proposals_halaqah_idx
  on public.halaqah_mapel_proposals (halaqah_id, status);
-- Hanya SATU usulan 'diajukan' per (halaqah, bulan).
create unique index halaqah_mapel_proposals_diajukan_uk
  on public.halaqah_mapel_proposals (halaqah_id, effective_month_id)
  where status = 'diajukan';

create table public.halaqah_mapel_proposal_items (
  proposal_id uuid not null references public.halaqah_mapel_proposals (id) on delete cascade,
  subject_id  uuid not null references public.subjects (id) on delete cascade,
  primary key (proposal_id, subject_id)
);

-- ----------------------------------------------------------------------------
-- 2. RLS + hak akses (baca staf; tulis HANYA lewat RPC DEFINER).
-- ----------------------------------------------------------------------------
alter table public.halaqah_mapel_proposals enable row level security;
revoke all on public.halaqah_mapel_proposals from anon, authenticated;
grant select on public.halaqah_mapel_proposals to authenticated;
drop policy if exists halaqah_mapel_proposals_read on public.halaqah_mapel_proposals;
create policy halaqah_mapel_proposals_read on public.halaqah_mapel_proposals
  for select to authenticated using ((select public.is_staff()));

alter table public.halaqah_mapel_proposal_items enable row level security;
revoke all on public.halaqah_mapel_proposal_items from anon, authenticated;
grant select on public.halaqah_mapel_proposal_items to authenticated;
drop policy if exists halaqah_mapel_proposal_items_read on public.halaqah_mapel_proposal_items;
create policy halaqah_mapel_proposal_items_read on public.halaqah_mapel_proposal_items
  for select to authenticated using ((select public.is_staff()));

-- ----------------------------------------------------------------------------
-- 3. Helper: apakah pengguna pengampu UTAMA halaqah ini (Q6). Pendamping TIDAK.
--    (Sesi D menambah `is_active`; di sesi B filter itu belum ada.)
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
-- 4. Helper target (Q4): mapel aktif untuk halaqah pada bulan M; dan "terblokir".
--    p_bulan NULL = bulan berjalan.
-- ----------------------------------------------------------------------------
create or replace function public.target_cek_mapel_aktif(
  p_halaqah uuid, p_subject uuid, p_bulan uuid default null)
returns boolean
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  select exists (
    select 1 from public.halaqah_mapel_aktif(
      p_halaqah, coalesce(p_bulan, public.bulan_berjalan())) m
    where m.subject_id = p_subject
  )
$$;
revoke execute on function public.target_cek_mapel_aktif(uuid, uuid, uuid) from public, anon;
grant execute on function public.target_cek_mapel_aktif(uuid, uuid, uuid) to authenticated, service_role;

create or replace function public.target_mapel_diblokir(
  p_halaqah uuid, p_subject uuid, p_bulan uuid default null)
returns boolean
language sql
stable
security invoker
set search_path = public, pg_temp
as $$
  -- Target untuk (halaqah, mapel) pada bulan itu TERBLOKIR bila mapel sudah
  -- dihentikan (tidak aktif) untuk bulan tersebut.
  select not public.target_cek_mapel_aktif(p_halaqah, p_subject,
                                           coalesce(p_bulan, public.bulan_berjalan()))
$$;
revoke execute on function public.target_mapel_diblokir(uuid, uuid, uuid) from public, anon;
grant execute on function public.target_mapel_diblokir(uuid, uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 5. Helper internal: terapkan SELURUH daftar mapel halaqah mulai bulan X.
--    - Tutup periode mapel yang tidak ada di daftar pada bulan X-1 (atau hapus
--      periode masa depan yang belum mulai).
--    - Buka periode mapel baru mulai X (perpanjang bila sudah aktif lewat
--      periode tertutup).
--    - Sinkron cermin `halaqah_subjects` = hasil fungsi periode UNTUK BULAN
--      BERJALAN, dalam transaksi yang SAMA (Q5).
--    Tidak memeriksa hak (pemanggil RPC DEFINER sudah memeriksa).
-- ----------------------------------------------------------------------------
create or replace function public.terapkan_mapel_halaqah(
  p_halaqah uuid, p_bulan uuid, p_subject_ids uuid[])
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_uid uuid := auth.uid();
  v_now uuid := public.bulan_berjalan();
  v_x_ord bigint;
  v_prev uuid;
  v_prev_ord bigint;
  v_ids uuid[];
  r record;
begin
  select domain into v_domain from public.halaqahs where id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if v_domain = 'alquran' then
    raise exception 'Mapel Al Qur''an tidak dapat diubah: Al Qur''an tetap 3 bidang baku (Tilawah, Tahfidz, Kitabah).'
      using errcode = 'insufficient_privilege';
  end if;
  if p_bulan is null then raise exception 'Bulan berlaku wajib diisi.'; end if;
  if exists (select 1 from public.hijri_months m where m.id = p_bulan and m.month_no = 0) then
    raise exception 'Bulan Data Awal tidak dapat menjadi bulan berlaku mapel.';
  end if;
  select ord, prev_month_id into v_x_ord, v_prev
    from public.v_months_ordered where id = p_bulan;
  if v_x_ord is null then raise exception 'Bulan berlaku tidak ditemukan.'; end if;
  select ord into v_prev_ord from public.v_months_ordered where id = v_prev;

  -- Dedup + validasi: mapel harus ada, domain cocok, aktif.
  select array_agg(distinct sid) into v_ids
    from unnest(coalesce(p_subject_ids, '{}'::uuid[])) as sid;
  if v_ids is not null and exists (
       select 1 from unnest(v_ids) sid
       left join public.subjects s on s.id = sid
       where s.id is null or s.domain <> v_domain or not s.is_active) then
    raise exception 'Ada mata pelajaran yang tidak valid untuk domain halaqah ini.';
  end if;

  -- (1a) Mapel yang DIHAPUS (tidak ada di daftar) dan periodenya sudah berjalan:
  --      tutup pada bulan X-1.
  update public.halaqah_subject_periods p
     set effective_to_month_id = v_prev,
         updated_by = v_uid, updated_at = now()
   where p.halaqah_id = p_halaqah
     and p.effective_to_month_id is null
     and (v_ids is null or not (p.subject_id = any(v_ids)))
     and (p.effective_from_month_id is null
          or (select ord from public.v_months_ordered where id = p.effective_from_month_id) <= v_prev_ord);

  -- (1b) Mapel yang DIHAPUS tetapi periodenya baru mulai >= bulan X (belum berjalan):
  --      hapus periode terbuka itu (belum pernah berlaku).
  delete from public.halaqah_subject_periods p
   where p.halaqah_id = p_halaqah
     and p.effective_to_month_id is null
     and (v_ids is null or not (p.subject_id = any(v_ids)))
     and p.effective_from_month_id is not null
     and (select ord from public.v_months_ordered where id = p.effective_from_month_id) >= v_x_ord;

  -- (2) Mapel yang DITAMBAH (di daftar, belum punya periode terbuka).
  if v_ids is not null then
    for r in
      select sid from unnest(v_ids) sid
      where not exists (
        select 1 from public.halaqah_subject_periods p
        where p.halaqah_id = p_halaqah and p.subject_id = sid
          and p.effective_to_month_id is null)
    loop
      -- Bila mapel sudah aktif lewat periode TERTUTUP yang mencakup bulan X,
      -- perpanjang periode itu (hindari tumpang-tindih).
      update public.halaqah_subject_periods p
         set effective_to_month_id = null,
             updated_by = v_uid, updated_at = now()
       where p.id = (
         select p2.id from public.halaqah_subject_periods p2
         where p2.halaqah_id = p_halaqah and p2.subject_id = r.sid
           and (p2.effective_from_month_id is null
                or (select ord from public.v_months_ordered where id = p2.effective_from_month_id) <= v_x_ord)
           and (p2.effective_to_month_id is null
                or (select ord from public.v_months_ordered where id = p2.effective_to_month_id) >= v_x_ord)
         order by p2.created_at desc, p2.id desc
         limit 1);
      if not found then
        insert into public.halaqah_subject_periods
          (halaqah_id, subject_id, effective_from_month_id, effective_to_month_id,
           created_by, updated_by)
        values (p_halaqah, r.sid, p_bulan, null, v_uid, v_uid);
      end if;
    end loop;
  end if;

  -- (3) Sinkron cermin `halaqah_subjects` = fungsi periode UNTUK BULAN BERJALAN (Q5).
  delete from public.halaqah_subjects hs
   where hs.halaqah_id = p_halaqah
     and not exists (
       select 1 from public.halaqah_mapel_aktif(p_halaqah, v_now) m
       where m.subject_id = hs.subject_id);
  insert into public.halaqah_subjects (halaqah_id, subject_id)
  select p_halaqah, m.subject_id
    from public.halaqah_mapel_aktif(p_halaqah, v_now) m
   where not exists (
     select 1 from public.halaqah_subjects hs
     where hs.halaqah_id = p_halaqah and hs.subject_id = m.subject_id);
end $$;
-- Internal: hanya dipanggil RPC DEFINER (bukan dari aplikasi langsung).
revoke execute on function public.terapkan_mapel_halaqah(uuid, uuid, uuid[])
  from public, anon, authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 6. `target_validasi_tujuan`: tanda tangan LAMA dipertahankan (7 parameter,
--    tanpa overload). Cek "mapel ditetapkan untuk halaqah" yang lama membaca
--    cermin `halaqah_subjects` (hanya benar untuk bulan berjalan) DIPINDAH ke
--    trigger `target_cek_mapel_aktif_trg` (bulan-aware, Q4). Validasi bentuk
--    domain/santri/halaqah/nilai TIDAK berubah.
-- ----------------------------------------------------------------------------
create or replace function public.target_validasi_tujuan(
  p_domain public.domain_kind,
  p_subject_id uuid,
  p_student_id uuid,
  p_halaqah_id uuid,
  p_amount numeric,
  p_amount_period public.target_period,
  p_target_item_id uuid
) returns void language plpgsql stable security definer set search_path = public, pg_temp as $$
declare v_subj public.domain_kind; v_halaqah public.domain_kind;
begin
  if p_subject_id is null then raise exception 'Mata pelajaran wajib diisi.'; end if;
  select domain into v_subj from public.subjects where id = p_subject_id;
  if v_subj is null then raise exception 'Mata pelajaran tidak ditemukan.'; end if;
  if v_subj <> p_domain then raise exception 'Mata pelajaran tidak sesuai domain.'; end if;

  if p_domain = 'alquran' then
    if p_student_id is null then raise exception 'Target Al Qur''an harus per santri.'; end if;
    if p_halaqah_id is not null then raise exception 'Target Al Qur''an per santri, bukan per halaqah.'; end if;
    if p_target_item_id is not null then raise exception 'Target Al Qur''an memakai jumlah, bukan butir kurikulum.'; end if;
    if p_amount_period <> 'harian' then raise exception 'Target Al Qur''an harus harian.'; end if;
    if p_amount is null or p_amount < 0 then raise exception 'Nilai target Al Qur''an wajib diisi dan tidak boleh negatif.'; end if;
  elsif p_domain in ('wasilah', 'ghayah') then
    if p_halaqah_id is null then raise exception 'Target Wasilah/Ghayah harus per halaqah.'; end if;
    if p_student_id is not null then raise exception 'Target Wasilah/Ghayah per halaqah, bukan per santri.'; end if;
    if p_target_item_id is null then raise exception 'Target Wasilah/Ghayah wajib memilih butir kurikulum (tujuan akhir).'; end if;
    if p_amount is not null then raise exception 'Target Wasilah/Ghayah memakai butir kurikulum (posisi), bukan jumlah.'; end if;
    if p_amount_period <> 'bulanan' then raise exception 'Target Wasilah/Ghayah harus bulanan.'; end if;
    select domain into v_halaqah from public.halaqahs where id = p_halaqah_id;
    if v_halaqah is null then raise exception 'Halaqah tidak ditemukan.'; end if;
    if v_halaqah <> p_domain then raise exception 'Halaqah tidak sesuai domain target.'; end if;
    -- Cek mapel aktif dipindah ke trigger (Q4) supaya berlaku per bulan target.
  else
    raise exception 'Domain target tidak dikenal.';
  end if;
end $$;

revoke execute on function public.target_validasi_tujuan(public.domain_kind, uuid, uuid, uuid, numeric, public.target_period, uuid) from public, anon;

-- ----------------------------------------------------------------------------
-- 7. Trigger (Q4): target BARU untuk mapel yang sudah dihentikan DITOLAK dengan
--    pesan jelas. Target lama TIDAK disentuh (tidak dibatalkan otomatis).
--    Hanya INSERT (perubahan status tidak divalidasi ulang).
-- ----------------------------------------------------------------------------
create or replace function public.target_cek_mapel_aktif_trg()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
begin
  if new.domain in ('wasilah', 'ghayah')
     and new.halaqah_id is not null and new.subject_id is not null
     and not public.target_cek_mapel_aktif(new.halaqah_id, new.subject_id, new.effective_month_id) then
    -- Mapel TIDAK aktif untuk bulan target. Bedakan pesan:
    --   * pernah ditetapkan hingga bulan target  -> sudah dihentikan (Q4).
    --   * tidak pernah ditetapkan               -> pesan lama (test_t7c A9).
    if exists (
         select 1 from public.halaqah_subject_periods p
         left join public.v_months_ordered fm on fm.id = p.effective_from_month_id
         cross join (select ord from public.v_months_ordered
                     where id = new.effective_month_id) t
         where p.halaqah_id = new.halaqah_id and p.subject_id = new.subject_id
           and (p.effective_from_month_id is null or fm.ord <= t.ord)) then
      raise exception 'Mata pelajaran itu sudah dihentikan untuk halaqah ini pada bulan target; target baru tidak dapat dibuat.'
        using errcode = 'check_violation';
    else
      raise exception 'Mata pelajaran itu tidak ditetapkan untuk halaqah ini.'
        using errcode = 'check_violation';
    end if;
  end if;
  return new;
end $$;
revoke execute on function public.target_cek_mapel_aktif_trg()
  from public, anon, authenticated, service_role;

drop trigger if exists target_cek_mapel_aktif_trg on public.targets;
create trigger target_cek_mapel_aktif_trg
  before insert on public.targets
  for each row execute function public.target_cek_mapel_aktif_trg();

-- ----------------------------------------------------------------------------
-- 8. RPC tulis usulan/penetapan.
-- ----------------------------------------------------------------------------

-- 8a. Usul: pengampu UTAMA halaqah + Mudir/Admin (Q6). Bulan {berjalan, mendatang}.
create or replace function public.usul_mapel_halaqah(
  p_halaqah uuid,
  p_bulan uuid,
  p_subject_ids uuid[],
  p_catatan text default null
) returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_uid uuid := auth.uid();
  v_domain public.domain_kind;
  v_now uuid := public.bulan_berjalan();
  v_now_ord bigint;
  v_x_ord bigint;
  v_ids uuid[];
  v_id uuid;
  v_diganti integer := 0;
begin
  if v_uid is null then raise exception 'Harus masuk untuk mengusulkan mapel.'; end if;
  select domain into v_domain from public.halaqahs where id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if v_domain = 'alquran' then
    raise exception 'Mapel Al Qur''an tidak dapat diusulkan: Al Qur''an tetap 3 bidang baku (Tilawah, Tahfidz, Kitabah).'
      using errcode = 'insufficient_privilege';
  end if;
  if not (public.is_full_access() or public.pengampu_utama_halaqah(p_halaqah)) then
    raise exception 'Hanya pengampu utama halaqah ini atau Mudir/Admin yang dapat mengusulkan mapel.'
      using errcode = 'insufficient_privilege';
  end if;
  if p_bulan is null then raise exception 'Bulan berlaku wajib diisi.'; end if;
  if exists (select 1 from public.hijri_months m where m.id = p_bulan and m.month_no = 0) then
    raise exception 'Bulan Data Awal tidak dapat menjadi bulan berlaku mapel.';
  end if;
  select ord into v_now_ord from public.v_months_ordered where id = v_now;
  select ord into v_x_ord from public.v_months_ordered where id = p_bulan;
  if v_x_ord is null then raise exception 'Bulan berlaku tidak ditemukan.'; end if;
  if v_x_ord < v_now_ord then
    raise exception 'Bulan lalu tidak dapat diusulkan; penetapan bulan lalu hanya oleh Mudir/Admin.';
  end if;
  select array_agg(distinct sid) into v_ids
    from unnest(coalesce(p_subject_ids, '{}'::uuid[])) as sid;
  if v_ids is not null and exists (
       select 1 from unnest(v_ids) sid
       left join public.subjects s on s.id = sid
       where s.id is null or s.domain <> v_domain or not s.is_active) then
    raise exception 'Ada mata pelajaran yang tidak valid untuk domain halaqah ini.';
  end if;

  update public.halaqah_mapel_proposals
     set status = 'dibatalkan', updated_by = v_uid, updated_at = now()
   where halaqah_id = p_halaqah and effective_month_id = p_bulan and status = 'diajukan';
  get diagnostics v_diganti = row_count;

  insert into public.halaqah_mapel_proposals
    (halaqah_id, domain, effective_month_id, status, proposed_by, catatan)
  values
    (p_halaqah, v_domain, p_bulan, 'diajukan', v_uid, nullif(trim(p_catatan), ''))
  returning id into v_id;

  if v_ids is not null then
    insert into public.halaqah_mapel_proposal_items (proposal_id, subject_id)
    select v_id, sid from unnest(v_ids) sid;
  end if;

  return jsonb_build_object('id', v_id, 'status', 'diajukan',
    'effective_month_id', p_bulan, 'digantikan', v_diganti);
end $$;
revoke execute on function public.usul_mapel_halaqah(uuid, uuid, uuid[], text) from public, anon;
grant execute on function public.usul_mapel_halaqah(uuid, uuid, uuid[], text) to authenticated, service_role;

-- 8b. Setujui usulan (Masul domain / Mudir / Admin). Atomik; tidak menyentuh targets.
create or replace function public.setujui_usul_mapel(p_proposal_id uuid)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_uid uuid := auth.uid();
  v_halaqah uuid;
  v_domain public.domain_kind;
  v_bulan uuid;
  v_status public.halaqah_usulan_status;
  v_ids uuid[];
begin
  if v_uid is null then raise exception 'Harus masuk untuk menyetujui usulan.'; end if;
  select halaqah_id, domain, effective_month_id, status
    into v_halaqah, v_domain, v_bulan, v_status
    from public.halaqah_mapel_proposals where id = p_proposal_id;
  if v_halaqah is null then raise exception 'Usulan tidak ditemukan.'; end if;
  if not (public.is_full_access() or public.is_masul_of(v_domain)) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat menetapkan usulan.'
      using errcode = 'insufficient_privilege';
  end if;
  if v_status <> 'diajukan' then
    raise exception 'Usulan ini sudah tidak menunggu persetujuan (status %).', v_status;
  end if;
  select array_agg(subject_id) into v_ids
    from public.halaqah_mapel_proposal_items where proposal_id = p_proposal_id;
  perform public.terapkan_mapel_halaqah(v_halaqah, v_bulan, v_ids);
  update public.halaqah_mapel_proposals
     set status = 'disetujui', approved_by = v_uid, approved_at = now(),
         updated_by = v_uid, updated_at = now()
   where id = p_proposal_id;
  return jsonb_build_object('id', p_proposal_id, 'status', 'disetujui',
    'effective_month_id', v_bulan, 'mapel', coalesce(array_length(v_ids, 1), 0));
end $$;
revoke execute on function public.setujui_usul_mapel(uuid) from public, anon;
grant execute on function public.setujui_usul_mapel(uuid) to authenticated, service_role;

-- 8c. Tolak usulan (Masul domain / Mudir / Admin). Alasan wajib.
create or replace function public.tolak_usul_mapel(p_proposal_id uuid, p_alasan text)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_uid uuid := auth.uid();
  v_domain public.domain_kind;
  v_status public.halaqah_usulan_status;
begin
  if v_uid is null then raise exception 'Harus masuk untuk menolak usulan.'; end if;
  if p_alasan is null or length(trim(p_alasan)) = 0 then
    raise exception 'Alasan penolakan wajib diisi.';
  end if;
  select domain, status into v_domain, v_status
    from public.halaqah_mapel_proposals where id = p_proposal_id;
  if v_domain is null then raise exception 'Usulan tidak ditemukan.'; end if;
  if not (public.is_full_access() or public.is_masul_of(v_domain)) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat menolak usulan.'
      using errcode = 'insufficient_privilege';
  end if;
  if v_status <> 'diajukan' then
    raise exception 'Usulan ini sudah tidak menunggu persetujuan (status %).', v_status;
  end if;
  update public.halaqah_mapel_proposals
     set status = 'ditolak', rejected_by = v_uid, rejected_at = now(),
         alasan_tolak = trim(p_alasan), updated_by = v_uid, updated_at = now()
   where id = p_proposal_id;
  return jsonb_build_object('id', p_proposal_id, 'status', 'ditolak');
end $$;
revoke execute on function public.tolak_usul_mapel(uuid, text) from public, anon;
grant execute on function public.tolak_usul_mapel(uuid, text) to authenticated, service_role;

-- 8d. Batalkan usulan (pengusul / Masul domain / Mudir / Admin). Hanya 'diajukan'.
create or replace function public.batalkan_usul_mapel(p_proposal_id uuid)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_uid uuid := auth.uid();
  v_domain public.domain_kind;
  v_status public.halaqah_usulan_status;
  v_pengusul uuid;
begin
  if v_uid is null then raise exception 'Harus masuk untuk membatalkan usulan.'; end if;
  select domain, status, proposed_by into v_domain, v_status, v_pengusul
    from public.halaqah_mapel_proposals where id = p_proposal_id;
  if v_domain is null then raise exception 'Usulan tidak ditemukan.'; end if;
  if v_status <> 'diajukan' then
    raise exception 'Hanya usulan yang masih menunggu dapat dibatalkan (status %).', v_status;
  end if;
  if not (v_pengusul = v_uid or public.is_full_access() or public.is_masul_of(v_domain)) then
    raise exception 'Hanya pengusul, Masul domain ini, atau Mudir/Admin yang dapat membatalkan usulan.'
      using errcode = 'insufficient_privilege';
  end if;
  update public.halaqah_mapel_proposals
     set status = 'dibatalkan', updated_by = v_uid, updated_at = now()
   where id = p_proposal_id;
  return jsonb_build_object('id', p_proposal_id, 'status', 'dibatalkan');
end $$;
revoke execute on function public.batalkan_usul_mapel(uuid) from public, anon;
grant execute on function public.batalkan_usul_mapel(uuid) to authenticated, service_role;

-- 8e. Tetap langsung (tanpa usulan). Masul hanya bulan berjalan; bulan mendatang
--     hanya Mudir/Admin; bulan lalu hanya Mudir/Admin + p_setuju (Q2).
create or replace function public.tetap_mapel_halaqah(
  p_halaqah uuid,
  p_bulan uuid,
  p_subject_ids uuid[],
  p_setuju boolean default false
) returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_uid uuid := auth.uid();
  v_admin boolean := (
    auth.uid() is null and session_user in ('postgres', 'service_role', 'supabase_admin'));
  v_domain public.domain_kind;
  v_full boolean;
  v_masul boolean;
  v_now uuid := public.bulan_berjalan();
  v_now_ord bigint;
  v_x_ord bigint;
  v_ids uuid[];
begin
  if v_uid is null and not v_admin then
    raise exception 'Harus masuk untuk menetapkan mapel.';
  end if;
  select domain into v_domain from public.halaqahs where id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  if v_domain = 'alquran' then
    raise exception 'Mapel Al Qur''an tidak dapat diubah: Al Qur''an tetap 3 bidang baku (Tilawah, Tahfidz, Kitabah).'
      using errcode = 'insufficient_privilege';
  end if;
  if p_bulan is null then raise exception 'Bulan berlaku wajib diisi.'; end if;
  if exists (select 1 from public.hijri_months m where m.id = p_bulan and m.month_no = 0) then
    raise exception 'Bulan Data Awal tidak dapat menjadi bulan berlaku mapel.';
  end if;
  v_full := v_admin or coalesce(public.is_full_access(), false);
  v_masul := coalesce(public.is_masul_of(v_domain), false);
  if not (v_full or v_masul) then
    raise exception 'Hanya Masul domain ini atau Mudir/Admin yang dapat menetapkan mapel.'
      using errcode = 'insufficient_privilege';
  end if;
  select ord into v_now_ord from public.v_months_ordered where id = v_now;
  select ord into v_x_ord from public.v_months_ordered where id = p_bulan;
  if v_x_ord is null then raise exception 'Bulan berlaku tidak ditemukan.'; end if;
  if not v_full then
    if v_x_ord > v_now_ord then
      raise exception 'Bulan mendatang hanya dapat ditetapkan oleh Mudir/Admin.'
        using errcode = 'insufficient_privilege';
    elsif v_x_ord < v_now_ord then
      raise exception 'Bulan lalu hanya dapat ditetapkan oleh Mudir/Admin dengan konfirmasi.'
        using errcode = 'insufficient_privilege';
    end if;
  elsif v_x_ord < v_now_ord and not coalesce(p_setuju, false) then
    raise exception 'Bulan lalu memerlukan konfirmasi eksplisit (p_setuju = true).';
  end if;
  select array_agg(distinct sid) into v_ids
    from unnest(coalesce(p_subject_ids, '{}'::uuid[])) as sid;
  perform public.terapkan_mapel_halaqah(p_halaqah, p_bulan, v_ids);
  return jsonb_build_object('tersimpan', true, 'halaqah', p_halaqah, 'bulan', p_bulan,
    'mapel', coalesce(array_length(v_ids, 1), 0));
end $$;
revoke execute on function public.tetap_mapel_halaqah(uuid, uuid, uuid[], boolean) from public, anon;
grant execute on function public.tetap_mapel_halaqah(uuid, uuid, uuid[], boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 9. RPC baca (satu panggilan per layar; tanpa N+1).
-- ----------------------------------------------------------------------------
create or replace function public.usul_mapel_matriks(p_domain public.domain_kind)
returns jsonb
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  with akses as (
    select public.is_full_access() as full,
           public.is_masul_of(p_domain) as masul,
           auth.uid() as uid
  )
  select coalesce(jsonb_agg(x order by (x->>'diajukan') desc, (x->>'created_at') desc), '[]'::jsonb)
  from (
    select jsonb_build_object(
      'id', p.id,
      'halaqah_id', p.halaqah_id,
      'halaqah_code', h.code,
      'halaqah_name', h.name,
      'domain', p.domain,
      'status', p.status,
      'effective_month_id', p.effective_month_id,
      'month_name', m.name,
      'proposed_by', p.proposed_by,
      'proposed_by_name', pb.full_name,
      'created_at', p.created_at,
      'approved_at', p.approved_at,
      'alasan_tolak', p.alasan_tolak,
      'catatan', p.catatan,
      'diajukan', (p.status = 'diajukan')::text,
      'items', coalesce((
        select jsonb_agg(jsonb_build_object('subject_id', it.subject_id, 'name', s.name)
                         order by s.sort_order, s.name)
        from public.halaqah_mapel_proposal_items it
        join public.subjects s on s.id = it.subject_id
        where it.proposal_id = p.id), '[]'::jsonb)
    ) as x
    from public.halaqah_mapel_proposals p
    join public.halaqahs h on h.id = p.halaqah_id
    join public.hijri_months m on m.id = p.effective_month_id
    left join public.profiles pb on pb.id = p.proposed_by
    cross join akses a
    where p.domain = p_domain
      and (a.full or a.masul
           or (a.uid is not null and exists (
                 select 1 from public.halaqah_teachers ht
                 where ht.halaqah_id = p.halaqah_id and ht.profile_id = a.uid)))
    order by p.created_at desc
    limit 200
  ) q
$$;
revoke execute on function public.usul_mapel_matriks(public.domain_kind) from public, anon;
grant execute on function public.usul_mapel_matriks(public.domain_kind) to authenticated, service_role;

create or replace function public.riwayat_mapel_halaqah(p_halaqah uuid)
returns jsonb
language plpgsql
stable
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_uid uuid := auth.uid();
  v_ok boolean;
begin
  select domain into v_domain from public.halaqahs where id = p_halaqah;
  if v_domain is null then raise exception 'Halaqah tidak ditemukan.'; end if;
  v_ok := public.is_full_access() or public.is_masul_of(v_domain)
          or (v_uid is not null and exists (
                select 1 from public.halaqah_teachers ht
                where ht.halaqah_id = p_halaqah and ht.profile_id = v_uid));
  if not v_ok then
    raise exception 'Anda tidak berhak melihat riwayat mapel halaqah ini.'
      using errcode = 'insufficient_privilege';
  end if;
  return jsonb_build_object(
    'halaqah_id', p_halaqah,
    'domain', v_domain,
    'periode', coalesce((
      select jsonb_agg(jsonb_build_object(
        'subject_id', p.subject_id, 'name', s.name,
        'from_month', fm.name, 'to_month', tm.name,
        'aktif', (p.effective_to_month_id is null))
        order by s.sort_order, s.name, fm.ord)
      from public.halaqah_subject_periods p
      join public.subjects s on s.id = p.subject_id
      left join public.v_months_ordered fm on fm.id = p.effective_from_month_id
      left join public.v_months_ordered tm on tm.id = p.effective_to_month_id
      where p.halaqah_id = p_halaqah), '[]'::jsonb),
    'usulan', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', pr.id, 'status', pr.status, 'month_name', m.name,
        'created_at', pr.created_at, 'alasan_tolak', pr.alasan_tolak)
        order by pr.created_at desc)
      from public.halaqah_mapel_proposals pr
      join public.hijri_months m on m.id = pr.effective_month_id
      where pr.halaqah_id = p_halaqah), '[]'::jsonb)
  );
end $$;
revoke execute on function public.riwayat_mapel_halaqah(uuid) from public, anon;
grant execute on function public.riwayat_mapel_halaqah(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 10. Catat migrasi.
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261204000049', 't8b_mapel_usulan')
on conflict (version) do nothing;
