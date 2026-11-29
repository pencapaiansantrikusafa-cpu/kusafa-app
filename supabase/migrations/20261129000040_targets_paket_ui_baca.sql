-- ============================================================================
-- T7d [2/2] UI: pelengkap baca untuk tampilan target Al Qur'an SATU PAKET per santri.
-- Tampilan (UI) membaca lewat `target_paket_matriks`; aksi paket (setujui/tolak/
-- batalkan) butuh `pengajuan_id`, dan riwayat per santri harus merinci PER BIDANG
-- dan PER PAKET. Maka:
--   * `target_paket_matriks` kini juga mengembalikan `pengajuan_id` (paket menunggu
--     yang terbaru untuk santri itu; NULL bila tidak ada paket diajukan).
--   * `riwayat_target` kini menyertakan `bidang` (kode mapel) untuk riwayat Al Qur'an
--     per santri, dan `pengajuan_id` agar riwayat bisa dikelompokkan per paket.
-- TIDAK ada perubahan aturan tulis; `v_monthly_report` tidak tersentuh.
-- Migrasi IDEMPOTEN (create or replace function). Di-commit DULU sebelum diterapkan.
-- ============================================================================

-- 1) Matriks baca: tambah kolom `pengajuan_id` (paket menunggu terbaru per santri).
--    Return type berubah -> DROP dulu (belum dipakai UI; aman).
drop function if exists public.target_paket_matriks(uuid, uuid);
create or replace function public.target_paket_matriks(
  p_halaqah_id uuid,
  p_effective_month_id uuid
) returns table (
  student_id uuid,
  nis text,
  nama text,
  tilawah numeric,
  tahfidz numeric,
  kitabah numeric,
  tilawah_menunggu numeric,
  tahfidz_menunggu numeric,
  kitabah_menunggu numeric,
  pengajuan_id uuid,
  berlaku_mulai text,
  status text,
  pengaju text,
  penyetuju text
)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
  with izin as (
    select (public.is_staff() and (
              public.is_full_access()
              or public.is_masul_of('alquran')
              or coalesce(public.pengampu_halaqah_alquran(p_halaqah_id), false))) as boleh
  ),
  bulan as (select vm.ord from public.v_months_ordered vm where vm.id = p_effective_month_id),
  anggota as (
    select s.id as student_id, s.nis, s.full_name as nama
    from public.halaqah_members hm
    join public.halaqahs h on h.id = hm.halaqah_id and h.domain = 'alquran'
    join public.students s on s.id = hm.student_id
    where hm.halaqah_id = p_halaqah_id and hm.left_on is null
  ),
  t as (
    select tg.student_id, s.code as bidang, tg.amount, tg.status,
           tg.created_at, tg.pengajuan_id, vm.ord as bulan_ord,
           vm.name || ' ' || vm.hijri_year as bulan_label,
           pb.full_name as pengaju, ab.full_name as penyetuju
    from public.targets tg
    join public.subjects s on s.id = tg.subject_id and s.domain = 'alquran'
    join public.v_months_ordered vm on vm.id = tg.effective_month_id
    left join public.profiles pb on pb.id = tg.proposed_by
    left join public.profiles ab on ab.id = tg.approved_by
    where tg.domain = 'alquran'
      and tg.student_id in (select student_id from anggota)
      and tg.status in ('disetujui', 'diajukan')
  ),
  ringkas as (
    select student_id,
      (array_agg(amount order by bulan_ord desc)
        filter (where bidang = 'tilawah' and status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as tilawah,
      (array_agg(amount order by bulan_ord desc)
        filter (where bidang = 'tahfidz' and status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as tahfidz,
      (array_agg(amount order by bulan_ord desc)
        filter (where bidang = 'kitabah' and status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as kitabah,
      (array_agg(bulan_label order by bulan_ord desc)
        filter (where status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as berlaku_mulai,
      (array_agg(pengaju order by bulan_ord desc)
        filter (where status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as pengaju,
      (array_agg(penyetuju order by bulan_ord desc)
        filter (where status = 'disetujui' and bulan_ord <= (select ord from bulan)))[1]
        as penyetuju,
      (array_agg(amount order by created_at desc) filter (where bidang = 'tilawah' and status = 'diajukan'))[1]
        as tilawah_menunggu,
      (array_agg(amount order by created_at desc) filter (where bidang = 'tahfidz' and status = 'diajukan'))[1]
        as tahfidz_menunggu,
      (array_agg(amount order by created_at desc) filter (where bidang = 'kitabah' and status = 'diajukan'))[1]
        as kitabah_menunggu,
      (array_agg(pengajuan_id order by created_at desc) filter (where status = 'diajukan'))[1]
        as pengajuan_id,
      bool_or(status = 'diajukan') as ada_menunggu,
      count(*) filter (where status = 'disetujui' and bulan_ord <= (select ord from bulan)) as ada_berlaku
    from t
    group by student_id
  )
  select a.student_id, a.nis, a.nama,
    r.tilawah, r.tahfidz, r.kitabah,
    r.tilawah_menunggu, r.tahfidz_menunggu, r.kitabah_menunggu,
    r.pengajuan_id,
    coalesce(r.berlaku_mulai, '') as berlaku_mulai,
    case
      when coalesce(r.ada_menunggu, false) then 'Menunggu'
      when coalesce(r.ada_berlaku, 0) > 0 then 'Disetujui'
      else 'Belum ada target'
    end as status,
    r.pengaju, r.penyetuju
  from anggota a
  left join ringkas r on r.student_id = a.student_id
  where (select boleh from izin);
$$;

-- 2) Riwayat: sertakan `bidang` (kode mapel Al Qur'an) dan `pengajuan_id` per baris.
create or replace function public.riwayat_target(
  p_subject_id uuid,
  p_student_id uuid default null,
  p_halaqah_id uuid default null
) returns jsonb
language plpgsql stable security definer set search_path = public, pg_temp as $$
declare v_res jsonb;
begin
  if (p_student_id is null) = (p_halaqah_id is null) then
    raise exception 'Isi tepat satu: santri atau halaqah.';
  end if;
  select coalesce(jsonb_agg(row_to_json(x) order by x.ord desc, x.created_at desc), '[]'::jsonb)
  into v_res
  from (
    select t.id, t.amount, t.amount_period, t.status, t.note, t.alasan_tolak,
           t.pengajuan_id, s.code as bidang, s.name as bidang_nama,
           t.target_item_id, ci.label as butir, b.name as buku,
           t.effective_month_id, vm.name as bulan_berlaku, vm.month_no, vm.hijri_year, vm.ord,
           t.proposed_by, pb.full_name as pengaju,
           t.approved_by, ab.full_name as penyetuju, t.approved_at,
           t.rejected_by, rb.full_name as penolak, t.rejected_at,
           t.created_at
    from public.targets t
    join public.subjects s on s.id = t.subject_id
    join public.v_months_ordered vm on vm.id = t.effective_month_id
    left join public.curriculum_items ci on ci.id = t.target_item_id
    left join public.books b on b.id = ci.book_id
    left join public.profiles pb on pb.id = t.proposed_by
    left join public.profiles ab on ab.id = t.approved_by
    left join public.profiles rb on rb.id = t.rejected_by
    where t.subject_id = p_subject_id
      and ((p_student_id is not null and t.student_id = p_student_id)
        or (p_halaqah_id is not null and t.student_id is null and t.halaqah_id = p_halaqah_id))
  ) x;
  return v_res;
end $$;

-- 3) Catat migrasi ini di schema_migrations (wajib, lihat AGENTS.md).
insert into supabase_migrations.schema_migrations (version, name)
values ('20261129000040', 'targets_paket_ui_baca')
on conflict (version) do nothing;
