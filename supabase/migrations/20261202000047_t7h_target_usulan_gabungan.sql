-- ============================================================================
-- T7h (keputusan Mudir 2 Desember 2026): simpan gabungan = capaian bulan ini +
-- target bulan depan, saat target bulan depan SUDAH DISETUJUI.
--
--   * 1a (belum ada target disetujui): perilaku lama. Pengampu -> `diajukan`.
--   * 1b (sudah ada target disetujui, pengampu memilih butir BERBEDA):
--       - capaian TETAP tersimpan;
--       - target yang sudah disetujui TETAP berlaku (tidak dibatalkan);
--       - perubahan target disimpan sebagai USULAN BARU (`diajukan`), menunggu
--         persetujuan Masul domain / Mudir / Admin.
--   * 2 Masul domain, Mudir, Admin: tetap menggantikan target langsung
--       (baris disetujui lama -> `dibatalkan`, baris baru -> `disetujui`).
--   * 3 Pengampu tetap tidak boleh mengosongkan target (aturan lama).
--   * 4 Bulan terkunci tetap mengikuti T8a (aturan lama).
--   * 5 `wasilah_simpan_gabungan` mengembalikan `target_diajukan` dan
--       `target_disetujui_tetap` supaya UI bisa menulis pesan yang jelas.
--
-- Hanya `create or replace`; berkas migrasi lama tidak diubah.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Target bulan depan. SECURITY DEFINER.
--    Hasil: {id, status, changed, menggantikan, disetujui_tetap}
--      - `disetujui_tetap` = id target yang sudah disetujui dan TETAP berlaku
--        (kasus 1b). Kosong bila tidak ada / bila target diganti langsung.
-- ----------------------------------------------------------------------------
drop function if exists public.wasilah_target_bulan_depan(uuid, uuid, uuid, uuid, boolean);
create function public.wasilah_target_bulan_depan(
  p_halaqah uuid,
  p_subject uuid,
  p_bulan_depan uuid,
  p_target_item uuid,
  p_konfirmasi boolean default false
)
returns jsonb
language plpgsql
volatile
security definer
set search_path = public, pg_temp
as $$
declare
  v_domain public.domain_kind;
  v_uid uuid := auth.uid();
  v_admin boolean := (
    auth.uid() is null
    and session_user in ('postgres', 'service_role', 'supabase_admin'));
  v_status public.target_status;
  v_id uuid;
  v_lama public.targets%rowtype;
  v_ada boolean := false;
  v_ganti boolean := false;
  v_usulan uuid;
begin
  if v_uid is null and not v_admin then
    raise exception 'Harus masuk untuk menyimpan target.';
  end if;
  select h.domain into v_domain from public.halaqahs h where h.id = p_halaqah;
  if v_domain is null then
    raise exception 'Halaqah tidak ditemukan.';
  end if;
  if v_domain not in ('wasilah', 'ghayah') then
    raise exception 'Fungsi ini hanya untuk Ilmu Wasilah atau Ilmu Ghayah.';
  end if;
  if p_bulan_depan is null then
    raise exception 'Bulan berikutnya tidak ditemukan; target bulan depan tidak dapat disimpan.';
  end if;
  if p_target_item is null then
    raise exception 'Butir target bulan depan belum dipilih.';
  end if;
  if not v_admin
     and not public.target_boleh_ajukan(v_domain, p_subject, null, p_halaqah) then
    raise exception 'Anda tidak berhak mengajukan target untuk halaqah ini.';
  end if;
  -- Butir harus milik mapel itu dan aktif (trigger juga memeriksa).
  if not exists (
    select 1 from public.curriculum_items ci
    join public.books b on b.id = ci.book_id
    where ci.id = p_target_item and b.subject_id = p_subject and ci.is_active
  ) then
    raise exception 'Butir target bukan milik mata pelajaran tersebut (atau sudah nonaktif).';
  end if;

  -- Hak ganti langsung: Masul domain / Mudir / Admin.
  v_ganti := v_admin
             or coalesce(public.is_full_access(), false)
             or coalesce(public.is_masul_of(v_domain), false);
  if v_ganti then
    v_status := 'disetujui';
  else
    v_status := 'diajukan';
  end if;

  -- Target hidup terbaru untuk kunci ini (target disetujui didahulukan).
  select * into v_lama from public.targets
   where halaqah_id = p_halaqah and subject_id = p_subject
     and effective_month_id = p_bulan_depan
     and status in ('diajukan', 'disetujui')
   order by (status = 'disetujui') desc, created_at desc, id desc
   limit 1;
  v_ada := found;

  if v_ada then
    if v_lama.target_item_id = p_target_item then
      -- Butir sama: tidak menulis apa pun.
      return jsonb_build_object(
        'id', v_lama.id, 'status', v_lama.status, 'changed', false,
        'menggantikan', null,
        'disetujui_tetap', case when v_lama.status = 'disetujui' then v_lama.id end);
    end if;

    if v_lama.status = 'disetujui' and not v_ganti then
      -- T7h kasus 1b: target disetujui TETAP berlaku; perubahan menjadi usulan.
      -- Bila usulan yang SAMA sudah menunggu, tidak menulis apa pun.
      select t.id into v_usulan from public.targets t
       where t.halaqah_id = p_halaqah and t.subject_id = p_subject
         and t.effective_month_id = p_bulan_depan
         and t.status = 'diajukan' and t.target_item_id = p_target_item
       order by t.created_at desc, t.id desc
       limit 1;
      if v_usulan is not null then
        return jsonb_build_object(
          'id', v_usulan, 'status', 'diajukan', 'changed', false,
          'menggantikan', null, 'disetujui_tetap', v_lama.id);
      end if;
      -- Hanya usulan lama yang dibatalkan; target disetujui tidak disentuh.
      update public.targets
         set status = 'dibatalkan', updated_by = v_uid, updated_at = now()
       where halaqah_id = p_halaqah and subject_id = p_subject
         and effective_month_id = p_bulan_depan
         and status = 'diajukan';
      v_usulan := null;
    else
      -- Perilaku lama: pengampu mengganti usulan, atau Masul/Mudir/Admin
      -- mengganti langsung (termasuk target yang sudah disetujui).
      update public.targets
         set status = 'dibatalkan', updated_by = v_uid, updated_at = now()
       where halaqah_id = p_halaqah and subject_id = p_subject
         and effective_month_id = p_bulan_depan
         and status in ('diajukan', 'disetujui');
      v_usulan := v_lama.id;
    end if;
  end if;

  insert into public.targets
    (domain, subject_id, student_id, halaqah_id, effective_month_id,
     amount, amount_period, target_item_id, status, proposed_by)
  values
    (v_domain, p_subject, null, p_halaqah, p_bulan_depan,
     null, 'bulanan', p_target_item, v_status, v_uid)
  returning id into v_id;

  if v_status = 'disetujui' then
    update public.targets set approved_by = v_uid, approved_at = now() where id = v_id;
  end if;

  return jsonb_build_object(
    'id', v_id, 'status', v_status, 'changed', true,
    'menggantikan', v_usulan,
    'disetujui_tetap',
      case when v_ada and v_lama.status = 'disetujui' and not v_ganti
           then v_lama.id end);
end $$;

revoke execute on function public.wasilah_target_bulan_depan(uuid, uuid, uuid, uuid, boolean) from public, anon;
grant execute on function public.wasilah_target_bulan_depan(uuid, uuid, uuid, uuid, boolean) to authenticated, service_role;

-- ----------------------------------------------------------------------------
-- 2. Simpan gabungan: tambah `target_diajukan` + `target_disetujui_tetap` pada
--    hasil. Badan fungsi SAMA dengan migrasi 000036 kecuali penambahan itu;
--    kewajiban target dan aturan bulan terkunci tidak berubah.
-- ----------------------------------------------------------------------------
create or replace function public.wasilah_simpan_gabungan(
  p_halaqah uuid,
  p_bulan uuid,
  p_capaian jsonb,
  p_target jsonb,
  p_konfirmasi boolean default false
)
returns jsonb
language plpgsql
volatile
security invoker
set search_path = public, pg_temp
as $$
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
  where hm.halaqah_id = p_halaqah and hm.left_on is null;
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
end $$;

revoke execute on function public.wasilah_simpan_gabungan(uuid, uuid, jsonb, jsonb, boolean) from public, anon;
grant execute on function public.wasilah_simpan_gabungan(uuid, uuid, jsonb, jsonb, boolean) to authenticated, service_role;
