-- ============================================================================
-- PEMULIHAN T8b sesi B (migrasi 000049) - hanya untuk QA jika perlu kembali.
-- Mengembalikan `target_validasi_tujuan` ke definisi LAMA (000032, termasuk cek
-- cermin `halaqah_subjects`), lalu menghapus trigger/fungsi/tabel baru.
-- Tabel baru (`halaqah_mapel_proposals` / `_items`) hanya berisi data uji QA,
-- sehingga aman di-drop pada pemulihan. Data produksi tidak tersentuh.
-- Aman dijalankan ulang (if exists). Definisi lama diekstrak dari 000032.
-- ============================================================================

-- 1) Trigger baru (Q4) dihapus dulu.
drop trigger if exists target_cek_mapel_aktif_trg on public.targets;
drop function if exists public.target_cek_mapel_aktif_trg();

-- 2) `target_validasi_tujuan` kembali ke definisi 000032 (dengan cek cermin).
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
    if not exists (select 1 from public.halaqah_subjects hs
                   where hs.halaqah_id = p_halaqah_id and hs.subject_id = p_subject_id) then
      raise exception 'Mata pelajaran itu tidak ditetapkan untuk halaqah ini.';
    end if;
  else
    raise exception 'Domain target tidak dikenal.';
  end if;
end $$;

revoke execute on function public.target_validasi_tujuan(public.domain_kind, uuid, uuid, uuid, numeric, public.target_period, uuid) from public, anon;

-- 3) RPC tulis/baca usulan.
drop function if exists public.usul_mapel_halaqah(uuid, uuid, uuid[], text);
drop function if exists public.setujui_usul_mapel(uuid);
drop function if exists public.tolak_usul_mapel(uuid, text);
drop function if exists public.batalkan_usul_mapel(uuid);
drop function if exists public.tetap_mapel_halaqah(uuid, uuid, uuid[], boolean);
drop function if exists public.usul_mapel_matriks(public.domain_kind);
drop function if exists public.riwayat_mapel_halaqah(uuid);

-- 4) Helper internal + helper target/pengampu.
drop function if exists public.terapkan_mapel_halaqah(uuid, uuid, uuid[]);
drop function if exists public.pengampu_utama_halaqah(uuid);
drop function if exists public.target_cek_mapel_aktif(uuid, uuid, uuid);
drop function if exists public.target_mapel_diblokir(uuid, uuid, uuid);

-- 5) Tabel baru (hanya data uji QA).
drop table if exists public.halaqah_mapel_proposal_items;
drop table if exists public.halaqah_mapel_proposals;

-- 6) Enum status usulan.
drop type if exists public.halaqah_usulan_status;

-- 7) Lepas catatan migrasi agar dapat diterapkan ulang.
delete from supabase_migrations.schema_migrations where version = '20261204000049';
