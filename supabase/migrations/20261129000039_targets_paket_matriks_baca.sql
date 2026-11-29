-- ============================================================================
-- T7d [1/2] BACKEND (baca): matriks target Al Qur'an SATU BARIS PER SANTRI.
-- Satu panggilan untuk satu halaqah x satu bulan. Mengembalikan, per santri:
--   * nilai BERLAKU per bidang (Tilawah/Tahfidz/Kitabah) = target `disetujui`
--     TERBARU yang berlaku <= bulan dipilih (meniru aturan laporan);
--   * nilai MENUNGGU per bidang bila ada paket masih `diajukan`;
--   * `berlaku_mulai` (nama bulan efektif target terbaru), `status` ringkas
--     (Menunggu bila ada paket diajukan, dst.), nama pengaju & penyetuju.
-- TANPA pemanggilan fungsi per baris (pelajaran 000037): semua nilai diambil dari
-- SATU query `targets` lalu digabung dengan agregat bersyarat (FILTER).
-- Aturan lama TIDAK berubah: v_monthly_report, individu didahulukan, harian x Hadir.
--
-- Hak: Masul Al Quran / Mudir / Admin boleh semua halaqah; pengampu (Musyrif/
-- Mudarris) hanya halaqah Al Qur'an yang diampu. Peran dicek DI DALAM fungsi
-- (tanpa EXECUTE untuk anon). Migrasi IDEMPOTEN; di-commit DULU sebelum diterapkan.
-- ============================================================================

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
  -- Hanya staf; pengampu non-Masul/Mudir/Admin dibatasi ke halaqah yang diampu.
  with izin as (
    select (public.is_staff() and (
              public.is_full_access()
              or public.is_masul_of('alquran')
              or coalesce(public.pengampu_halaqah_alquran(p_halaqah_id), false))) as boleh
  ),
  -- Ordinal bulan dipilih (target berlaku = disetujui dengan ord <= ord bulan ini).
  bulan as (select vm.ord from public.v_months_ordered vm where vm.id = p_effective_month_id),
  -- Anggota aktif halaqah Al Qur'an ini = satu baris per santri.
  anggota as (
    select s.id as student_id, s.nis, s.full_name as nama
    from public.halaqah_members hm
    join public.halaqahs h on h.id = hm.halaqah_id and h.domain = 'alquran'
    join public.students s on s.id = hm.student_id
    where hm.halaqah_id = p_halaqah_id and hm.left_on is null
  ),
  -- Target anggota halaqah ini (SATU query, memakai index santri/bulan/status).
  t as (
    select tg.student_id, s.code as bidang, tg.amount, tg.status,
           tg.created_at, vm.ord as bulan_ord,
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
  -- Ringkasan per santri. Nilai 'berlaku' dipilih dengan scalar subquery
  -- bersyarat per bidang; nilai 'menunggu' dengan agregat FILTER.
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
      bool_or(status = 'diajukan') as ada_menunggu,
      count(*) filter (where status = 'disetujui' and bulan_ord <= (select ord from bulan)) as ada_berlaku
    from t
    group by student_id
  )
  select a.student_id, a.nis, a.nama,
    r.tilawah, r.tahfidz, r.kitabah,
    r.tilawah_menunggu, r.tahfidz_menunggu, r.kitabah_menunggu,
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

revoke execute on function public.target_paket_matriks(uuid, uuid) from public, anon;
grant execute on function public.target_paket_matriks(uuid, uuid) to authenticated, service_role;

insert into supabase_migrations.schema_migrations (version, name)
values ('20261129000039', 'targets_paket_matriks_baca')
on conflict (version) do nothing;
