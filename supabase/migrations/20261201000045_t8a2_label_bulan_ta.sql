-- T8a [2a-2]: Label bulan seragam TA/Hijriyah
-- Format baru: "Rabiul Akhir 1448 H (TA 1447)", Data Awal: "Data Awal (TA 1447)"
-- Memperbarui target_paket_matriks agar berlaku_mulai memakai aturan baru.
-- Fungsi lain (riwayat_target) sudah mengembalikan bulan_berlaku + month_no +
-- hijri_year sehingga UI dapat memformatnya sendiri lewat src/lib/bulan.ts.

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
           case when vm.month_no = 0
             then 'Data Awal (TA ' || vm.hijri_year || ')'
             else vm.name || ' ' || case when vm.month_no between 1 and 3 then vm.hijri_year when vm.month_no >= 4 then vm.hijri_year + 1 else vm.hijri_year end || ' H (TA ' || vm.hijri_year || ')'
           end as bulan_label,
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

revoke all on function public.target_paket_matriks(uuid, uuid) from public, anon;
grant execute on function public.target_paket_matriks(uuid, uuid) to authenticated, service_role;

insert into supabase_migrations.schema_migrations (version, name)
values ('20261201000045', 't8a2_label_bulan_ta')
on conflict (version) do nothing;
