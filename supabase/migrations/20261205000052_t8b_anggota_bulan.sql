-- ============================================================================
-- T8b [1/2] SESI C (migrasi 000052): anggota halaqah per bulan
-- ============================================================================
-- Keputusan Mudir (MENGIKAT, docs/qa/T8B-RENCANA-1-2.md §11 + §11A sesi C):
--   - Satuan efektif = BULAN (bukan tanggal). joined_on 324 baris = seed
--     2026-11-22; JANGAN dipakai/ditampilkan sebagai tanggal masuk.
--   - Baris lama (seed) joined_month_id = NULL, left_month_id = NULL:
--     aktif sejak awal sampai sekarang (tidak diubah).
--   - Santri keluar  = isi left_on + left_month_id (bukan hapus); bisa
--     dibatalkan; riwayat tetap.
--   - Satu santri hanya satu keanggotaan aktif per domain pada satu bulan
--     (divalidasi trigger di DB).
--   - Yang boleh mengubah: Masul domain halaqah (bulan berjalan) dan
--     Mudir/Admin; pengampu TIDAK. Koreksi bulan lalu hanya Mudir/Admin +
--     konfirmasi; TIDAK ke bulan mendatang.
--   - Fungsi yang bergantung pada anggota dibuat sadar bulan untuk bulan
--     yang dipilih, TANPA mengubah hasil untuk kondisi saat ini (0 riwayat
--     pindah di produksi).
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Kolom bulan pada halaqah_members
--    joined_month_id : bulan pertama menjadi anggota (NULL = sejak awal)
--    left_month_id   : bulan pertama BUKAN anggota (NULL = masih aktif)
--    Kolom tanggal (joined_on/left_on) TETAP ada untuk kompatibilitas,
--    tetapi TIDAK dipakai sebagai logika bulan.
-- ----------------------------------------------------------------------------
alter table public.halaqah_members
  add column joined_month_id uuid references public.hijri_months (id),
  add column left_month_id   uuid references public.hijri_months (id);

create index halaqah_members_joined_month_idx on public.halaqah_members (joined_month_id);
create index halaqah_members_left_month_idx  on public.halaqah_members (left_month_id);

-- ----------------------------------------------------------------------------
-- 2. Backfill bulan mulai (idempoten, TANPA mengubah baris lama).
--    Nilai diturunkan dari KONDISI SEKARANG (semua baris aktif sejak awal),
--    bukan dari joined_on seed. Karena itu joined_month_id = NULL untuk semua
--    baris yang ada (sejak awal) — TIDAK ada perubahan data.
--    left_month_id hanya diisi untuk baris yang SUDAH keluar; tidak ada
--    pemetaan tanggal -> bulan Hijriah di skema, dan kini 0 baris memenuhi
--    (semua anggota aktif), jadi tidak berdampak.
-- ----------------------------------------------------------------------------
-- (tidak ada update joined_month_id: baris lama = NULL = sejak awal)
update public.halaqah_members
   set left_month_id = left_month_id
 where left_on is not null and left_month_id is null;

-- ----------------------------------------------------------------------------
-- 3. Trigger: satu keanggotaan aktif per (santri, domain) pada satu bulan.
--    Interval keanggotaan = [joined_ord, left_ord) (half-open); NULL = tak
--    terbatas. Dua baris TIDAK boleh tumpang tindih untuk santri yang sama di
--    domain yang sama. Diterapkan pada INSERT dan UPDATE.
-- ----------------------------------------------------------------------------
create or replace function public.halaqah_members_satu_aktif()
returns trigger
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_js integer;
  v_le integer;
begin
  -- interval [js, le); NULL = tak terbatas (awal / masih aktif)
  v_js := coalesce((select ord from public.v_months_ordered
                    where id = new.joined_month_id), -999999);
  v_le := coalesce((select ord from public.v_months_ordered
                    where id = new.left_month_id), 999999);

  if v_js >= v_le then
    raise exception 'Bulan keluar harus setelah bulan masuk (keanggotaan tidak boleh kosong).'
      using errcode = 'check_violation';
  end if;

  select h.domain into v_domain from public.halaqahs h where h.id = new.halaqah_id;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.' using errcode = 'foreign_key_violation';
  end if;

  if exists (
    select 1
    from public.halaqah_members om
    join public.halaqahs oh on oh.id = om.halaqah_id
    where om.student_id = new.student_id
      and oh.domain = v_domain
      and om.id is distinct from new.id
      and coalesce((select ord from public.v_months_ordered
                    where id = om.joined_month_id), -999999) < v_le
      and v_js < coalesce((select ord from public.v_months_ordered
                           where id = om.left_month_id), 999999)
  ) then
    raise exception 'Santri sudah menjadi anggota domain ini pada bulan tersebut.'
      using errcode = 'unique_violation';
  end if;

  return new;
end $$;

drop trigger if exists halaqah_members_satu_aktif_trg on public.halaqah_members;
create trigger halaqah_members_satu_aktif_trg
  before insert or update on public.halaqah_members
  for each row execute function public.halaqah_members_satu_aktif();

revoke execute on function public.halaqah_members_satu_aktif() from public, anon;
grant execute on function public.halaqah_members_satu_aktif() to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 4. Helper hak + bulan untuk RPC anggota.
--    Bulan berjalan : Masul domain atau Mudir/Admin.
--    Bulan lalu     : hanya Mudir/Admin + konfirmasi (p_setuju=true).
--    Bulan mendatang: DITOLAK semua role. Pengampu tidak pernah diizinkan.
-- ----------------------------------------------------------------------------
create or replace function public.anggota_boleh_ubah(p_domain public.domain_kind, p_bulan uuid, p_setuju boolean)
returns void
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_ord integer;
  v_ord_berjalan integer;
  v_ord_lalu integer;
begin
  select ord into v_ord from public.v_months_ordered where id = p_bulan;
  if v_ord is null then
    raise exception 'Bulan tidak ditemukan.' using errcode = 'check_violation';
  end if;
  select ord into v_ord_berjalan from public.v_months_ordered
   where id = public.bulan_berjalan();
  select ord into v_ord_lalu from public.v_months_ordered
   where id = (select prev_month_id from public.v_months_ordered
               where id = public.bulan_berjalan());

  if v_ord > v_ord_berjalan then
    raise exception 'Tidak dapat mengubah anggota untuk bulan mendatang.'
      using errcode = 'insufficient_privilege';
  end if;
  if v_ord < v_ord_berjalan then
    if not coalesce(public.is_full_access(), false) then
      raise exception 'Koreksi bulan lalu hanya oleh Mudir atau Admin.'
        using errcode = 'insufficient_privilege';
    end if;
    if not coalesce(p_setuju, false) then
      raise exception 'Koreksi bulan lalu memerlukan konfirmasi (p_setuju = true).'
        using errcode = 'insufficient_privilege';
    end if;
  end if;
  if not (public.is_masul_of(p_domain) or public.is_full_access()) then
    raise exception 'Hanya Masul domain atau Mudir/Admin yang boleh mengubah anggota halaqah.'
      using errcode = 'insufficient_privilege';
  end if;
end $$;

revoke execute on function public.anggota_boleh_ubah(public.domain_kind, uuid, boolean) from public, anon;
grant execute on function public.anggota_boleh_ubah(public.domain_kind, uuid, boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 5. RPC `pindah_santri`: tutup keanggotaan lama, buka baru di halaqah tujuan.
--    Domain lama = domain tujuan (wajib). Atomik. Tidak ada DELETE.
-- ----------------------------------------------------------------------------
create or replace function public.pindah_santri(
  p_student uuid, p_halaqah_tujuan uuid, p_bulan uuid, p_setuju boolean default false)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_halaqah_lama uuid;
  v_domain public.domain_kind;
  v_domain_tujuan public.domain_kind;
begin
  select domain into v_domain_tujuan from public.halaqahs where id = p_halaqah_tujuan;
  if v_domain_tujuan is null then
    raise exception 'Halaqah tujuan tidak ditemukan.';
  end if;
  select hm.halaqah_id, h.domain into v_halaqah_lama, v_domain
  from public.halaqah_members hm
  join public.halaqahs h on h.id = hm.halaqah_id
  where hm.student_id = p_student and h.domain = v_domain_tujuan and hm.left_on is null
  order by hm.id limit 1;
  if v_halaqah_lama is null then
    raise exception 'Santri tidak memiliki keanggotaan aktif di domain halaqah tujuan.';
  end if;
  if p_halaqah_tujuan = v_halaqah_lama then
    raise exception 'Halaqah tujuan sama dengan halaqah saat ini.';
  end if;
  if v_domain_tujuan <> v_domain then
    raise exception 'Pindah hanya boleh dilakukan di dalam domain yang sama.';
  end if;
  perform public.anggota_boleh_ubah(v_domain, p_bulan, p_setuju);

  update public.halaqah_members
     set left_on = current_date, left_month_id = p_bulan
   where student_id = p_student and halaqah_id = v_halaqah_lama and left_on is null;
  insert into public.halaqah_members (halaqah_id, student_id, joined_on, joined_month_id)
  values (p_halaqah_tujuan, p_student, current_date, p_bulan);

  return jsonb_build_object('ok', true, 'halaqah_lama', v_halaqah_lama,
                            'halaqah_baru', p_halaqah_tujuan, 'bulan', p_bulan);
end $$;

revoke execute on function public.pindah_santri(uuid, uuid, uuid, boolean) from public, anon;
grant execute on function public.pindah_santri(uuid, uuid, uuid, boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 6. RPC `keluar_anggota`: isi left_on + left_month_id (bukan hapus).
-- ----------------------------------------------------------------------------
create or replace function public.keluar_anggota(
  p_student uuid, p_halaqah uuid, p_bulan uuid, p_setuju boolean default false)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
begin
  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  if not exists (
    select 1 from public.halaqah_members hm
    where hm.student_id = p_student and hm.halaqah_id = p_halaqah and hm.left_on is null)
  then
    raise exception 'Santri tidak menjadi anggota aktif halaqah ini.';
  end if;
  perform public.anggota_boleh_ubah(v_domain, p_bulan, p_setuju);

  update public.halaqah_members
     set left_on = current_date, left_month_id = p_bulan
   where student_id = p_student and halaqah_id = p_halaqah and left_on is null;

  return jsonb_build_object('ok', true, 'halaqah', p_halaqah,
                            'bulan', p_bulan);
end $$;

revoke execute on function public.keluar_anggota(uuid, uuid, uuid, boolean) from public, anon;
grant execute on function public.keluar_anggota(uuid, uuid, uuid, boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 7. RPC `batalkan_keluar`: kembalikan keanggotaan aktif (hapus penanda keluar).
--    Ditolak bila santri sudah aktif di halaqah lain domain itu (cegah dobel).
-- ----------------------------------------------------------------------------
create or replace function public.batalkan_keluar(p_student uuid, p_halaqah uuid)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
begin
  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  if not (public.is_masul_of(v_domain) or public.is_full_access()) then
    raise exception 'Hanya Masul domain atau Mudir/Admin yang boleh membatalkan keluarnya anggota.'
      using errcode = 'insufficient_privilege';
  end if;
  if exists (
    select 1 from public.halaqah_members om
    join public.halaqahs oh on oh.id = om.halaqah_id
    where om.student_id = p_student and oh.domain = v_domain
      and om.left_on is null and om.halaqah_id <> p_halaqah)
  then
    raise exception 'Santri sudah menjadi anggota aktif halaqah lain di domain ini.'
      using errcode = 'unique_violation';
  end if;
  if not exists (
    select 1 from public.halaqah_members hm
    where hm.student_id = p_student and hm.halaqah_id = p_halaqah and hm.left_on is not null)
  then
    raise exception 'Tidak ada keanggotaan yang dibatalkan (santri masih aktif atau bukan anggota).';
  end if;

  update public.halaqah_members
     set left_on = null, left_month_id = null
   where student_id = p_student and halaqah_id = p_halaqah and left_on is not null;

  return jsonb_build_object('ok', true, 'halaqah', p_halaqah);
end $$;

revoke execute on function public.batalkan_keluar(uuid, uuid) from public, anon;
grant execute on function public.batalkan_keluar(uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 8. RPC baca `anggota_bulan(p_halaqah, p_bulan)`: anggota aktif pada bulan M.
--    Logika: aktif saat ord(joined) <= ord(M) < ord(left) (NULL = tak terbatas).
--    p_bulan NULL berarti "aktif sekarang" (left_on is null).
-- ----------------------------------------------------------------------------
create or replace function public.anggota_bulan(p_halaqah uuid, p_bulan uuid)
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
  if p_bulan is null then
    return jsonb_build_object('boleh', true, 'anggota', coalesce((
      select jsonb_agg(jsonb_build_object('student_id', hm.student_id,
                                          'halaqah_id', hm.halaqah_id)
                       order by s.name)
      from public.halaqah_members hm
      join public.students s on s.id = hm.student_id
      where hm.halaqah_id = p_halaqah and hm.left_on is null
    ), '[]'::jsonb));
  end if;
  return jsonb_build_object('boleh', true, 'anggota', coalesce((
    select jsonb_agg(jsonb_build_object('student_id', hm.student_id,
                                        'halaqah_id', hm.halaqah_id)
                     order by s.name)
    from public.halaqah_members hm
    join public.students s on s.id = hm.student_id
    left join public.v_months_ordered jm on jm.id = hm.joined_month_id
    left join public.v_months_ordered lm on lm.id = hm.left_month_id
    left join public.v_months_ordered cu on cu.id = p_bulan
    where hm.halaqah_id = p_halaqah
      and (jm.id is null or jm.ord <= cu.ord)
      and (lm.id is null or cu.ord < lm.ord)
  ), '[]'::jsonb));
end $$;

revoke execute on function public.anggota_bulan(uuid, uuid) from public, anon;
grant execute on function public.anggota_bulan(uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 9. RPC baca `riwayat_keanggotaan(p_student)`: riwayat masuk/keluar/pindah.
--    TIDAK menampilkan joined_on seed sebagai "tanggal masuk": joined_month_id
--    NULL berarti "sejak awal" (bukan tanggal).
-- ----------------------------------------------------------------------------
create or replace function public.riwayat_keanggotaan(p_student uuid)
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
  return jsonb_build_object('boleh', true, 'riwayat', coalesce((
    select jsonb_agg(jsonb_build_object(
             'id', hm.id,
             'halaqah_id', hm.halaqah_id,
             'kode_halaqah', h.code,
             'domain', h.domain,
             'bulan_masuk', hm.joined_month_id,
             'bulan_keluar', hm.left_month_id,
             'masuk_sejak_awal', hm.joined_month_id is null,
             'masih_aktif', hm.left_on is null)
           order by coalesce(jm.ord, -999999), h.code)
    from public.halaqah_members hm
    join public.halaqahs h on h.id = hm.halaqah_id
    left join public.v_months_ordered jm on jm.id = hm.joined_month_id
    where hm.student_id = p_student
  ), '[]'::jsonb));
end $$;

revoke execute on function public.riwayat_keanggotaan(uuid) from public, anon;
grant execute on function public.riwayat_keanggotaan(uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 10. `mapel_tuntas` sadar bulan: keanggotaan halaqah pada BULAN yang dipilih
--     (bukan "aktif sekarang"). Kondisi saat ini (0 pindahan) hasil PERSIS
--     sama. Tanda tangan sama -> create or replace menjaga GRANT.
-- ----------------------------------------------------------------------------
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
        select hm.student_id
        from public.halaqah_members hm
        left join public.v_months_ordered jm on jm.id = hm.joined_month_id
        left join public.v_months_ordered lm on lm.id = hm.left_month_id
        left join public.v_months_ordered cu on cu.id = p_bulan
        where hm.halaqah_id = p_halaqah
          and (jm.id is null or jm.ord <= cu.ord)
          and (lm.id is null or cu.ord < lm.ord))
  ) = public.mapel_butir_terakhir(p_subject), false)
$$;

revoke execute on function public.mapel_tuntas(uuid, uuid, uuid) from public, anon;
grant execute on function public.mapel_tuntas(uuid, uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 10b. Fungsi input/daftar santri SADAR BULAN (create or replace, tanda tangan
--      sama -> GRANT terjaga; definisi diekstrak dari QA lalu hanya predikat
--      keanggotaan diganti. Kondisi saat ini (0 pindahan) hasil PERSIS sama.)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.input_alquran_data(p_halaqah uuid, p_bulan uuid, p_bulan_lalu uuid DEFAULT NULL::uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE
 SET search_path TO 'public', 'pg_temp'
AS $function$
declare
  v_boleh boolean;
  v_bidang jsonb;
  v_anggota uuid[];
  v_jml integer;
  v_eff integer;
  v_kunci boolean;
  v_capaian jsonb;
  v_item_terpilih jsonb;
  v_buku jsonb;
  v_presensi jsonb;
  v_catatan jsonb;
  v_lalu jsonb;
  v_kini jsonb;
  v_setelah jsonb;
  v_santri jsonb;
begin
  -- Pengguna aplikasi: harus staf (lewat profil). Koneksi admin/skrip lokal tanpa JWT
  -- (postgres/service_role/supabase_admin) diizinkan, pola sama dengan migrasi 000009/000011.
  v_boleh := coalesce(public.is_staff(), false)
             or (public.current_app_role() is null
                 and session_user in ('postgres', 'service_role', 'supabase_admin'));
  if not v_boleh then
    return jsonb_build_object('boleh', false);
  end if;

  -- Bidang domain Al Qur'an (urutan sama dengan halaman lama: sort_order).
  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'name', s.name) order by s.sort_order, s.name), '[]'::jsonb)
    into v_bidang
  from public.subjects s
  where s.domain = 'alquran';

  -- Hari Efektif & kunci bulan (boleh kosong bila bulan belum punya setelan).
  select mds.effective_days, mds.is_locked
    into v_eff, v_kunci
  from public.month_domain_settings mds
  where mds.month_id = p_bulan and mds.domain = 'alquran';

  -- Anggota halaqah yang masih aktif (left_on is null), sama dengan halaman lama.
  select array_agg(hm.student_id)
    into v_anggota
  from public.halaqah_members hm
  left join public.v_months_ordered jm on jm.id = hm.joined_month_id
  left join public.v_months_ordered lm on lm.id = hm.left_month_id
  left join public.v_months_ordered cu on cu.id = p_bulan
  where hm.halaqah_id = p_halaqah
    and (jm.id is null or jm.ord <= cu.ord)
    and (lm.id is null or cu.ord < lm.ord);

  v_jml := coalesce(array_length(v_anggota, 1), 0);
  if v_jml > 2000 then
    raise exception 'Anggota halaqah terlalu banyak (%) untuk dimuat sekaligus.', v_jml;
  end if;

  if v_jml = 0 then
    return jsonb_build_object(
      'boleh', true, 'bidang', v_bidang, 'hari_efektif', v_eff, 'terkunci', coalesce(v_kunci, false),
      'santri', '[]'::jsonb, 'capaian', '[]'::jsonb, 'item_terpilih', '[]'::jsonb, 'buku', '[]'::jsonb,
      'presensi', '[]'::jsonb, 'catatan', '[]'::jsonb, 'lalu', '[]'::jsonb, 'kini', '[]'::jsonb,
      'setelah', '[]'::jsonb);
  end if;

  -- Santri (nama; urut nama seperti halaman lama).
  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'full_name', s.full_name)
                            order by s.full_name, s.id), '[]'::jsonb)
    into v_santri
  from public.students s
  where s.id = any (v_anggota);

  -- Capaian bulan ini untuk halaqah ini (item + putaran + label item).
  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', pe.student_id, 'subject_id', pe.subject_id, 'item_id', pe.item_id,
           'putaran', pe.putaran, 'label', ci.label) order by pe.student_id, pe.subject_id), '[]'::jsonb)
    into v_capaian
  from public.progress_entries pe
  join public.curriculum_items ci on ci.id = pe.item_id
  where pe.month_id = p_bulan and pe.halaqah_id = p_halaqah;

  -- Detail item yang sudah terpilih (label berawalan bidang, nilai, siklik).
  with terpilih as (
    select distinct pe.item_id
    from public.progress_entries pe
    where pe.month_id = p_bulan and pe.halaqah_id = p_halaqah
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'id', ci.id, 'subject_id', b.subject_id,
           'label', s.name || ' · ' || ci.label, 'value', ci.value, 'siklik', b.is_cyclic)
           order by ci.seq, ci.id), '[]'::jsonb)
    into v_item_terpilih
  from terpilih t
  join public.curriculum_items ci on ci.id = t.item_id
  join public.books b on b.id = ci.book_id
  join public.subjects s on s.id = b.subject_id;

  -- Daftar buku aktif domain Al Qur'an (urutan buku).
  select coalesce(jsonb_agg(jsonb_build_object('id', b.id, 'subject_id', b.subject_id,
           'is_cyclic', b.is_cyclic, 'sort_order', b.sort_order)
           order by b.stage_order, b.sort_order), '[]'::jsonb)
    into v_buku
  from public.books b
  join public.subjects s on s.id = b.subject_id
  where s.domain = 'alquran' and b.is_active;

  -- Kehadiran bulan ini.
  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', a.student_id, 'month_id', a.month_id,
           'izin', a.izin, 'sakit', a.sakit, 'alpha', a.alpha,
           'effective_days_override', a.effective_days_override) order by a.student_id), '[]'::jsonb)
    into v_presensi
  from public.attendance a
  where a.month_id = p_bulan and a.domain = 'alquran' and a.student_id = any (v_anggota);

  -- Catatan bulanan.
  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', n.student_id, 'month_id', n.month_id, 'note', n.note, 'tadabbur', n.tadabbur) order by n.student_id), '[]'::jsonb)
    into v_catatan
  from public.monthly_notes n
  where n.month_id = p_bulan and n.domain = 'alquran' and n.student_id = any (v_anggota);

  -- Pos, putaran, teks capaian bulan lalu (pembanding otomatis) — dari view.
  if p_bulan_lalu is not null then
    select coalesce(jsonb_agg(jsonb_build_object(
             'student_id', v.student_id, 'subject_id', v.subject_id, 'pos', v.pos,
             'putaran', v.putaran, 'item_label', v.item_label) order by v.student_id, v.subject_id), '[]'::jsonb)
      into v_lalu
    from public.v_monthly_report v
    where v.halaqah_id = p_halaqah and v.month_id = p_bulan_lalu and v.domain = 'alquran';
  else
    v_lalu := '[]'::jsonb;
  end if;

  -- Isi tersimpan bulan ini menurut view (pos, selisih, teks).
  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', v.student_id, 'subject_id', v.subject_id, 'pos', v.pos,
           'putaran', v.putaran, 'item_label', v.item_label,
           'prev_item_label', v.prev_item_label, 'selisih', v.selisih)
           order by v.student_id, v.subject_id), '[]'::jsonb)
    into v_kini
  from public.v_monthly_report v
  where v.halaqah_id = p_halaqah and v.month_id = p_bulan and v.domain = 'alquran';

  -- Bulan-bulan SESUDAH bulan ini yang sudah terisi (peringatan peninjauan putaran).
  -- Urutan bulan lintas tahun memakai `v_months_ordered.ord` (hijri_year*100 + month_no),
  -- bukan perbandingan id/akademik apa pun.
  select coalesce(jsonb_agg(distinct jsonb_build_object(
           'student_id', pe.student_id, 'subject_id', pe.subject_id)), '[]'::jsonb)
    into v_setelah
  from public.progress_entries pe
  join public.v_months_ordered vm on vm.id = pe.month_id
  join public.v_months_ordered vb on vb.id = p_bulan
  where pe.student_id = any (v_anggota)
    and vm.ord > vb.ord;

  return jsonb_build_object(
    'boleh', true,
    'bidang', v_bidang,
    'hari_efektif', v_eff,
    'terkunci', coalesce(v_kunci, false),
    'santri', v_santri,
    'capaian', v_capaian,
    'item_terpilih', v_item_terpilih,
    'buku', v_buku,
    'presensi', v_presensi,
    'catatan', v_catatan,
    'lalu', v_lalu,
    'kini', v_kini,
    'setelah', v_setelah
  );
end $function$;


CREATE OR REPLACE FUNCTION public.wasilah_input_form(p_halaqah uuid, p_bulan uuid)
 RETURNS jsonb
 LANGUAGE plpgsql
 STABLE
 SET search_path TO 'public', 'pg_temp'
AS $function$
declare
  v_boleh boolean;
  v_domain public.domain_kind;
  v_anggota uuid[];
  v_jml integer;
  v_bulan_no integer;
  v_eff integer;
  v_kunci boolean;
  v_mapel jsonb;
  v_santri jsonb;
  v_capaian jsonb;
  v_terpilih jsonb;
  v_presensi jsonb;
  v_catatan jsonb;
  v_lalu jsonb;
  v_boleh_tulis jsonb;
  v_target_depan jsonb;
  v_target_ini jsonb;
  v_bulan_depan jsonb;
  v_depan uuid;
  v_tanpa_mapel boolean;
begin
  v_boleh := coalesce(public.is_staff(), false)
             or (public.current_app_role() is null
                 and session_user in ('postgres', 'service_role', 'supabase_admin'));
  if not v_boleh then
    return jsonb_build_object('boleh', false);
  end if;

  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  if v_domain not in ('wasilah', 'ghayah') then
    raise exception 'Fungsi ini hanya untuk Ilmu Wasilah atau Ilmu Ghayah.';
  end if;

  select m.month_no into v_bulan_no from public.hijri_months m where m.id = p_bulan;
  if v_bulan_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;

  select ms.effective_days, ms.is_locked into v_eff, v_kunci
  from public.month_domain_settings ms
  where ms.month_id = p_bulan and ms.domain = v_domain;

  v_depan := public.bulan_berikutnya(p_bulan);
  v_tanpa_mapel := public.halaqah_tanpa_mapel(p_halaqah);

  select to_jsonb(x) into v_bulan_depan
  from public.v_months_ordered x where x.id = v_depan;

  select coalesce(jsonb_agg(jsonb_build_object(
           'id', mp.subject_id, 'name', mp.name,
           'tuntas', public.mapel_tuntas(p_halaqah, mp.subject_id, p_bulan),
           'boleh_tulis', public.wasilah_can_write(p_halaqah, mp.subject_id))
           order by mp.sort_order, mp.name), '[]'::jsonb)
    into v_mapel
  from public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp;

  select coalesce(jsonb_object_agg(x.id, x.boleh_tulis), '{}'::jsonb)
    into v_boleh_tulis
  from jsonb_to_recordset(v_mapel) as x(id uuid, name text, tuntas boolean, boleh_tulis boolean);

  select array_agg(hm.student_id)
    into v_anggota
  from public.halaqah_members hm
  left join public.v_months_ordered jm on jm.id = hm.joined_month_id
  left join public.v_months_ordered lm on lm.id = hm.left_month_id
  left join public.v_months_ordered cu on cu.id = p_bulan
  where hm.halaqah_id = p_halaqah
    and (jm.id is null or jm.ord <= cu.ord)
    and (lm.id is null or cu.ord < lm.ord);

  v_jml := coalesce(array_length(v_anggota, 1), 0);
  if v_jml > 2000 then
    raise exception 'Anggota halaqah terlalu banyak (%) untuk dimuat sekaligus.', v_jml;
  end if;
  if v_jml = 0 then
    return jsonb_build_object(
      'boleh', true, 'domain', v_domain, 'hari_efektif', v_eff,
      'terkunci', coalesce(v_kunci, false), 'mapel', v_mapel, 'boleh_tulis', v_boleh_tulis,
      'santri', '[]'::jsonb, 'capaian', '[]'::jsonb, 'item_terpilih', '[]'::jsonb,
      'presensi', '[]'::jsonb, 'catatan', '[]'::jsonb, 'lalu', '[]'::jsonb,
      'target_depan', '[]'::jsonb, 'target_ini', '[]'::jsonb,
      'bulan_depan', v_bulan_depan, 'tanpa_mapel', v_tanpa_mapel);
  end if;

  select coalesce(jsonb_agg(jsonb_build_object('id', s.id, 'full_name', s.full_name)
                            order by s.full_name, s.id), '[]'::jsonb)
    into v_santri
  from public.students s
  where s.id = any (v_anggota);

  select coalesce(jsonb_agg(jsonb_build_object(
           'subject_id', t.subject_id, 'item_id', t.item_id, 'pos', t.pos,
           'jumlah', t.jumlah, 'variasi', t.variasi) order by t.subject_id), '[]'::jsonb)
    into v_capaian
  from (
    select pe.subject_id,
           (array_agg(pe.item_id order by pe.student_id))[1] as item_id,
           public.item_position((array_agg(pe.item_id order by pe.student_id))[1], 1) as pos,
           count(*) as jumlah,
           count(distinct pe.item_id) as variasi
    from public.progress_entries pe
    join public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp on mp.subject_id = pe.subject_id
    where pe.month_id = p_bulan and pe.student_id = any (v_anggota)
    group by pe.subject_id
  ) t;

  with terpilih as (
    select distinct pe.item_id
    from public.progress_entries pe
    join public.curriculum_items ci on ci.id = pe.item_id
    join public.books b on b.id = ci.book_id
    join public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp on mp.subject_id = b.subject_id
    where pe.month_id = p_bulan and pe.student_id = any (v_anggota)
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'id', ci.id, 'subject_id', b.subject_id,
           'label', s.name || ' · ' || ci.label, 'value', ci.value, 'siklik', b.is_cyclic)
           order by s.sort_order, ci.seq, ci.id), '[]'::jsonb)
    into v_terpilih
  from terpilih t
  join public.curriculum_items ci on ci.id = t.item_id
  join public.books b on b.id = ci.book_id
  join public.subjects s on s.id = b.subject_id;

  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', v.student_id, 'izin', v.izin, 'sakit', v.sakit, 'alpha', v.alpha,
           'hadir', v.hadir, 'effective_days', v.effective_days,
           'effective_days_override', a.effective_days_override) order by v.student_id), '[]'::jsonb)
    into v_presensi
  from public.v_attendance v
  join public.attendance a
    on a.student_id = v.student_id and a.month_id = v.month_id and a.domain = v.domain
  where v.month_id = p_bulan and v.domain = v_domain and v.student_id = any (v_anggota);

  select coalesce(jsonb_agg(jsonb_build_object(
           'student_id', n.student_id, 'note', n.note) order by n.student_id), '[]'::jsonb)
    into v_catatan
  from public.monthly_notes n
  where n.month_id = p_bulan and n.domain = v_domain and n.student_id = any (v_anggota);

  select coalesce(jsonb_agg(jsonb_build_object(
           'subject_id', t.subject_id, 'item_label', t.item_label, 'pos', t.pos, 'putaran', t.putaran)
           order by t.subject_id), '[]'::jsonb)
    into v_lalu
  from (
    select distinct on (v.subject_id)
           v.subject_id, v.item_label, v.pos, v.putaran
    from public.v_monthly_report v
    join public.v_months_ordered vm on vm.id = p_bulan
    where v.halaqah_id = p_halaqah
      and v.month_id = vm.prev_month_id
      and v.domain = v_domain
    order by v.subject_id, v.student_id
  ) t;

  -- Target yang sudah ada untuk BULAN INI (dibuat saat input bulan lalu).
  select coalesce(jsonb_agg(jsonb_build_object(
           'subject_id', t.subject_id, 'target_item_id', t.target_item_id,
           'status', t.status, 'item_label', t.item_label, 'pos', t.pos)
           order by t.subject_id), '[]'::jsonb)
    into v_target_ini
  from (
    select distinct on (t.subject_id)
           t.subject_id, t.target_item_id, t.status,
           s.name || ' · ' || ci.label as item_label,
           public.item_position(t.target_item_id, 1) as pos
    from public.targets t
    join public.subjects s on s.id = t.subject_id
    join public.curriculum_items ci on ci.id = t.target_item_id
    where t.halaqah_id = p_halaqah and t.effective_month_id = p_bulan
      and t.status in ('diajukan', 'disetujui')
    order by t.subject_id, (t.status = 'disetujui') desc, t.created_at desc, t.id desc
  ) t;

  -- Target yang sudah ada untuk BULAN BERIKUTNYA (ditampilkan & boleh diubah).
  select coalesce(jsonb_agg(jsonb_build_object(
           'subject_id', t.subject_id, 'target_item_id', t.target_item_id,
           'status', t.status, 'item_label', t.item_label, 'pos', t.pos)
           order by t.subject_id), '[]'::jsonb)
    into v_target_depan
  from (
    select distinct on (t.subject_id)
           t.subject_id, t.target_item_id, t.status,
           s.name || ' · ' || ci.label as item_label,
           public.item_position(t.target_item_id, 1) as pos
    from public.targets t
    join public.subjects s on s.id = t.subject_id
    join public.curriculum_items ci on ci.id = t.target_item_id
    where t.halaqah_id = p_halaqah and t.effective_month_id = v_depan
      and t.status in ('diajukan', 'disetujui')
    order by t.subject_id, (t.status = 'disetujui') desc, t.created_at desc, t.id desc
  ) t;

  return jsonb_build_object(
    'boleh', true,
    'domain', v_domain,
    'hari_efektif', v_eff,
    'terkunci', coalesce(v_kunci, false),
    'mapel', v_mapel,
    'boleh_tulis', v_boleh_tulis,
    'santri', v_santri,
    'capaian', v_capaian,
    'item_terpilih', v_terpilih,
    'presensi', v_presensi,
    'catatan', v_catatan,
    'lalu', v_lalu,
    'target_depan', v_target_depan,
    'target_ini', v_target_ini,
    'bulan_depan', v_bulan_depan,
    'tanpa_mapel', v_tanpa_mapel
  );
end $function$;


CREATE OR REPLACE FUNCTION public.wasilah_simpan_gabungan(p_halaqah uuid, p_bulan uuid, p_capaian jsonb, p_target jsonb, p_konfirmasi boolean DEFAULT false)
 RETURNS jsonb
 LANGUAGE plpgsql
 SET search_path TO 'public', 'pg_temp'
AS $function$
declare
  v_boleh boolean;
  v_domain public.domain_kind;
  v_bulan_no integer;
  v_kunci boolean;
  v_anggota uuid[];
  v_jml integer;
  v_mapel_aktif integer;
  v_depan uuid;
  v_baris integer := 0;
  v_mapel_capaian integer := 0;
  v_target integer := 0;
  v_target_diajukan integer := 0;
  v_target_tetap integer := 0;
  v_tidak_boleh text;
  v_msg text := '';
  v_item uuid;
  v_tuntas boolean;
  v_sudah boolean;
  v_pos_capaian integer;
  v_pos_target integer;
  v_nama text;
  v_bawah jsonb := '[]'::jsonb;
  v_bawah_nama text := '';
  v_hasil jsonb;
  r record;
begin
  v_boleh := coalesce(public.is_staff(), false)
             or (public.current_app_role() is null
                 and session_user in ('postgres', 'service_role', 'supabase_admin'));
  if not v_boleh then
    raise exception 'Profil akun belum aktif atau tidak punya akses untuk menyimpan.';
  end if;

  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  if v_domain not in ('wasilah', 'ghayah') then
    raise exception 'Fungsi ini hanya untuk Ilmu Wasilah atau Ilmu Ghayah.';
  end if;

  select m.month_no into v_bulan_no from public.hijri_months m where m.id = p_bulan;
  if v_bulan_no is null then
    raise exception 'Bulan tidak ditemukan.';
  end if;
  if v_bulan_no = 0 then
    raise exception 'Bulan Data Awal bukan bulan input. Data Awal hanya diisi Admin/Mudir.';
  end if;

  select coalesce(ms.is_locked, false) into v_kunci
  from public.month_domain_settings ms
  where ms.month_id = p_bulan and ms.domain = v_domain;
  if coalesce(v_kunci, false) and not coalesce(public.is_full_access(), false) then
    raise exception 'Bulan ini sudah dikunci. Hanya Mudir atau Admin yang dapat mengubahnya.';
  end if;

  if p_capaian is not null and jsonb_typeof(p_capaian) <> 'array' then
    raise exception 'Data capaian tidak dikenali.';
  end if;
  if p_target is not null and jsonb_typeof(p_target) <> 'array' then
    raise exception 'Data target tidak dikenali.';
  end if;

  -- Level 6: halaqah tanpa mapel aktif -> tuntas, tidak menulis apa pun.
  select count(*) into v_mapel_aktif from public.halaqah_mapel_aktif(p_halaqah, p_bulan);
  if v_mapel_aktif = 0 then
    return jsonb_build_object(
      'tersimpan', true, 'tanpa_mapel', true, 'mapel_capaian', 0, 'target', 0, 'baris', 0,
      'mapel', 0, 'anggota', 0,
      'pesan', 'Tuntas, belum ada pelajaran lanjutan');
  end if;

  select array_agg(hm.student_id) into v_anggota
  from public.halaqah_members hm
  left join public.v_months_ordered jm on jm.id = hm.joined_month_id
  left join public.v_months_ordered lm on lm.id = hm.left_month_id
  left join public.v_months_ordered cu on cu.id = p_bulan
  where hm.halaqah_id = p_halaqah
    and (jm.id is null or jm.ord <= cu.ord)
    and (lm.id is null or cu.ord < lm.ord);
  v_jml := coalesce(array_length(v_anggota, 1), 0);
  if v_jml = 0 then
    raise exception 'Halaqah ini belum punya anggota aktif.';
  end if;

  v_depan := public.bulan_berikutnya(p_bulan);

  -- (1) Periksa SEMUA baris capaian (mapel aktif, item milik mapel, hak tulis).
  for r in
    select (x->>'subject_id')::uuid as subject_id, (x->>'item_id')::uuid as item_id
    from jsonb_array_elements(coalesce(p_capaian, '[]'::jsonb)) as x
  loop
    if r.subject_id is null or r.item_id is null then
      raise exception 'Data capaian tidak lengkap (mata pelajaran atau item kosong).';
    end if;
    if not exists (select 1 from public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp
                   where mp.subject_id = r.subject_id) then
      raise exception 'Mata pelajaran itu tidak aktif untuk halaqah ini.';
    end if;
    if not exists (select 1 from public.curriculum_items ci
                   join public.books b on b.id = ci.book_id
                   where ci.id = r.item_id and b.subject_id = r.subject_id) then
      raise exception 'Item yang dipilih bukan milik mata pelajaran tersebut.';
    end if;
    if not public.wasilah_can_write(p_halaqah, r.subject_id) then
      select string_agg(s.name, ', ') into v_tidak_boleh
      from public.subjects s where s.id = r.subject_id;
      raise exception 'Anda tidak mengampu mata pelajaran % di halaqah ini.', coalesce(v_tidak_boleh, 'itu');
    end if;
  end loop;

  -- (2) Periksa baris target (mapel aktif, butir milik mapel, hak tulis).
  for r in
    select (x->>'subject_id')::uuid as subject_id, (x->>'target_item_id')::uuid as target_item_id
    from jsonb_array_elements(coalesce(p_target, '[]'::jsonb)) as x
  loop
    if r.subject_id is null or r.target_item_id is null then
      raise exception 'Data target tidak lengkap (mata pelajaran atau butir kosong).';
    end if;
    if not exists (select 1 from public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp
                   where mp.subject_id = r.subject_id) then
      raise exception 'Mata pelajaran target tidak aktif untuk halaqah ini.';
    end if;
    if not exists (select 1 from public.curriculum_items ci
                   join public.books b on b.id = ci.book_id
                   where ci.id = r.target_item_id and b.subject_id = r.subject_id and ci.is_active) then
      raise exception 'Butir target bukan milik mata pelajaran tersebut (atau sudah nonaktif).';
    end if;
    if not public.wasilah_can_write(p_halaqah, r.subject_id) then
      select string_agg(s.name, ', ') into v_tidak_boleh
      from public.subjects s where s.id = r.subject_id;
      raise exception 'Anda tidak mengampu mata pelajaran % di halaqah ini.', coalesce(v_tidak_boleh, 'itu');
    end if;
  end loop;

  -- (3) Kewajiban target: HANYA mapel yang capaiannya dikirim; lewati tuntas
  --     dan mapel yang sudah punya target hidup bulan depan.
  if v_depan is not null then
    for r in select mp.subject_id, mp.name from public.halaqah_mapel_aktif(p_halaqah, p_bulan) mp
             where public.wasilah_can_write(p_halaqah, mp.subject_id)
    loop
      if not exists (
        select 1 from jsonb_array_elements(coalesce(p_capaian, '[]'::jsonb)) x
        where (x->>'subject_id')::uuid = r.subject_id
      ) then
        continue;
      end if;

      select (x->>'item_id')::uuid into v_item
      from jsonb_array_elements(coalesce(p_capaian, '[]'::jsonb)) x
      where (x->>'subject_id')::uuid = r.subject_id
      limit 1;
      v_tuntas := (v_item is not null and v_item = public.mapel_butir_terakhir(r.subject_id));

      select exists (
        select 1 from public.targets t
        where t.halaqah_id = p_halaqah and t.subject_id = r.subject_id
          and t.effective_month_id = v_depan
          and t.status in ('diajukan', 'disetujui')
      ) into v_sudah;

      if not v_tuntas and not v_sudah and not exists (
        select 1 from jsonb_array_elements(coalesce(p_target, '[]'::jsonb)) x
        where (x->>'subject_id')::uuid = r.subject_id
          and nullif(x->>'target_item_id', '') is not null
      ) then
        v_msg := v_msg || r.name || ', ';
      end if;
    end loop;
    if v_msg <> '' then
      raise exception 'Target bulan depan belum diisi untuk mata pelajaran: % (kecuali yang sudah tuntas atau sudah punya target).',
        rtrim(v_msg, ', ');
    end if;
  elsif jsonb_array_length(coalesce(p_target, '[]'::jsonb)) > 0 then
    raise exception 'Tidak ada bulan berikutnya; target bulan depan tidak dapat disimpan.';
  end if;

  -- (4) Peringatan target di bawah capaian (pengulangan): periksa SEBELUM menulis.
  --     Posisi dibaca dari fungsi database, bukan dihitung React.
  for r in
    select (x->>'subject_id')::uuid as subject_id, (x->>'target_item_id')::uuid as target_item_id
    from jsonb_array_elements(coalesce(p_target, '[]'::jsonb)) as x
  loop
    select (x->>'item_id')::uuid into v_item
    from jsonb_array_elements(coalesce(p_capaian, '[]'::jsonb)) x
    where (x->>'subject_id')::uuid = r.subject_id
    limit 1;
    if v_item is null then
      select (array_agg(pe.item_id order by pe.student_id))[1] into v_item
      from public.progress_entries pe
      where pe.subject_id = r.subject_id and pe.month_id = p_bulan
        and pe.student_id = any (v_anggota);
    end if;
    if v_item is not null then
      v_pos_capaian := public.item_position(v_item, 1);
      v_pos_target := public.item_position(r.target_item_id, 1);
      if v_pos_target < v_pos_capaian then
        select name into v_nama from public.subjects where id = r.subject_id;
        v_bawah := v_bawah || jsonb_build_array(jsonb_build_object(
          'subject_id', r.subject_id, 'name', v_nama,
          'pos_capaian', v_pos_capaian, 'pos_target', v_pos_target));
        v_bawah_nama := v_bawah_nama || coalesce(v_nama, 'mata pelajaran') || ', ';
      end if;
    end if;
  end loop;
  if v_bawah_nama <> '' and not coalesce(p_konfirmasi, false) then
    raise exception 'Target bulan depan di bawah capaian (pengulangan) untuk mata pelajaran: %. Centang konfirmasi untuk melanjutkan.',
      rtrim(v_bawah_nama, ', ');
  end if;

  -- (5) Tulis capaian (salin ke semua anggota aktif), satu baris per anggota per mapel.
  for r in
    select (x->>'subject_id')::uuid as subject_id, (x->>'item_id')::uuid as item_id
    from jsonb_array_elements(coalesce(p_capaian, '[]'::jsonb)) as x
  loop
    insert into public.progress_entries (student_id, halaqah_id, subject_id, month_id, item_id, putaran)
    select a, p_halaqah, r.subject_id, p_bulan, r.item_id, 1
    from unnest(v_anggota) as a
    on conflict (student_id, subject_id, month_id) do update
      set item_id = excluded.item_id,
          halaqah_id = excluded.halaqah_id,
          putaran = excluded.putaran,
          entered_at = now();
    v_baris := v_baris + v_jml;
    v_mapel_capaian := v_mapel_capaian + 1;
  end loop;

  -- (6) Tulis target bulan depan lewat fungsi DEFINER (cek hak di dalamnya).
  for r in
    select (x->>'subject_id')::uuid as subject_id, (x->>'target_item_id')::uuid as target_item_id
    from jsonb_array_elements(coalesce(p_target, '[]'::jsonb)) as x
  loop
    v_hasil := public.wasilah_target_bulan_depan(p_halaqah, r.subject_id, v_depan, r.target_item_id, p_konfirmasi);
    if coalesce((v_hasil->>'changed')::boolean, false) then
      v_target := v_target + 1;
    end if;
    -- T7h: target yang masih menunggu persetujuan / target disetujui yang tetap
    -- berlaku (kasus 1b) dilaporkan terpisah supaya UI tidak menulis "berhasil" polos.
    if v_hasil->>'status' = 'diajukan' then
      v_target_diajukan := v_target_diajukan + 1;
    end if;
    if nullif(v_hasil->>'disetujui_tetap', '') is not null then
      v_target_tetap := v_target_tetap + 1;
    end if;
  end loop;

  return jsonb_build_object(
    'tersimpan', true,
    'tanpa_mapel', false,
    'bulan_depan', v_depan,
    'baris', v_baris,
    'mapel', v_mapel_capaian,
    'anggota', v_jml,
    'mapel_capaian', v_mapel_capaian,
    'target', v_target,
    'target_diajukan', v_target_diajukan,
    'target_disetujui_tetap', v_target_tetap,
    'di_bawah_capaian', v_bawah
  );
end $function$;


-- ----------------------------------------------------------------------------
-- 11. Catat migrasi ini.
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261205000052', 't8b_anggota_bulan')
on conflict do nothing;

