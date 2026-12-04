-- ============================================================================
-- T8b Bagian 2 (migrasi 000050): TADABBUR Al Qur'an (insidental, bukan mapel).
--
-- Keputusan Mudir:
--   - Tadabbur adalah materi INSIDENTAL (tidak rutin), BUKAN mapel/bidang.
--     Disimpan sebagai isian khusus domain Al Qur'an, terpisah dari "Catatan"
--     umum, per santri per bulan, BOLEH kosong.
--   - Bentuk minimal & konsisten: satu kolom teks `tadabbur` di `monthly_notes`
--     (bukan tabel baru). Kolom ini hanya bermakna untuk domain `alquran`.
--   - Pengampu boleh MENGOSONGKAN selama bulan terbuka. Penghapusan baris nyata
--     tetap hanya Mudir/Admin (RLS `notes_delete`); pengosongan dilakukan dengan
--     MEMPERBARUI ke kosong (note = '', tadabbur = NULL) lewat jalur upsert yang
--     sudah diizinkan RLS. TIDAK ada pelonggaran RLS dan TIDAK ada fungsi baru
--     untuk menulis: aturan tulis Catatan (Mudir/Admin; Masul domain; pengampu
--     halaqah di bulan terbuka) otomatis berlaku untuk kolom tadabbur karena ia
--     kolom pada tabel yang sama.
--   - Kolom tadabbur untuk domain selain `alquran` DITOLAK lewat CHECK, karena
--     tadabbur memang khusus Al Qur'an (bermakna hanya untuk alquran).
--
-- Yang diubah:
--   1. `monthly_notes` + kolom `tadabbur text` (nullable) + CHECK domain.
--   2. `input_alquran_data` menyertakan `tadabbur` pada objek `catatan` agar form
--      memuat isian yang sudah tersimpan (definisi selebihnya TIDAK berubah;
--      hanya satu baris jsonb_build_object ditambah 'tadabbur', n.tadabbur).
--
-- TIDAK diubah: `note` tetap NOT NULL; RLS `notes_*` tetap (`000006`+`000017`);
-- `v_monthly_report`/view lain tidak menyentuh catatan; data lama tidak diubah.
-- Pemulihan: `scripts/db/fixes/2026-12-04_t8b_pulihkan_tadabbur.sql`.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Kolom tadabbur (khusus domain alquran) pada monthly_notes.
-- ----------------------------------------------------------------------------
alter table public.monthly_notes
  add column if not exists tadabbur text;

-- Bermakna hanya untuk Al Qur'an: baris domain lain tidak boleh berisi tadabbur.
-- (NULL selalu boleh; nilai non-NULL hanya bila domain = 'alquran'.)
do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conname = 'monthly_notes_tadabbur_alquran'
      and conrelid = 'public.monthly_notes'::regclass
  ) then
    alter table public.monthly_notes
      add constraint monthly_notes_tadabbur_alquran
      check (tadabbur is null or domain = 'alquran');
  end if;
end $$;

-- ----------------------------------------------------------------------------
-- 2. `input_alquran_data`: sertakan tadabbur pada objek catatan.
--    (Definisi lama diekstrak dari 000012; hanya baris catatan yang ditambah
--     'tadabbur', n.tadabbur. Tanda tangan sama -> create or replace menjaga
--     OID dan GRANT; tidak ada DROP.)
-- ----------------------------------------------------------------------------
create or replace function public.input_alquran_data(
  p_halaqah uuid,
  p_bulan uuid,
  p_bulan_lalu uuid default null
)
returns jsonb
language plpgsql
stable
security invoker
set search_path = public, pg_temp
as $$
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
  where hm.halaqah_id = p_halaqah and hm.left_on is null;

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
end $$;

revoke execute on function public.input_alquran_data(uuid, uuid, uuid) from public, anon;
grant execute on function public.input_alquran_data(uuid, uuid, uuid) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 3. Catat migrasi (aturan AGENTS: setiap berkas mencatat dirinya).
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261204000050', 't8b_tadabbur')
on conflict (version) do nothing;
