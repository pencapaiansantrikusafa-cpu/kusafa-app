-- ============================================================================
-- Migrasi 20261201000044: pulihkan pengecualian GRANT yang tertimpa 000043
-- (T7g-B butir 5 — perbaikan lingkungan QA agar suite uji hijau).
-- ============================================================================
-- LATAR:
--   Migrasi 000043 memberi `GRANT ALL ON ALL TABLES` ke anon/authenticated agar QA
--   sama dengan bawaan Supabase. Namun TIGA tabel sengaja diproteksi lebih ketat di
--   produksi (migrasi 000019, 000021, 000042): hanya SELECT untuk authenticated dan
--   TANPA hak untuk anon. GRANT ALL menghidupkan kembali hak tulis itu di QA sehingga
--   uji hak akses `change_log` gagal.
--
-- Tabel yang dipulihkan ke keadaan produksi (SELECT-only utk authenticated, anon nol):
--   - change_log   (audit append-only; migrasi 000019)
--   - app_settings (penanda bulan berjalan; migrasi 000042)
--   - targets      (tulis hanya lewat RPC; migrasi 000021)
--
-- IDEMPOTEN & AMAN: revoke/grant select boleh diulang. Menjalankan ini di PRODUKSI
--   bersifat no-op (keadaan sudah seperti ini), tidak menaikkan hak apa pun.
-- ============================================================================

begin;

-- 1) Cabut seluruh hak anon pada ketiga tabel (produksi: anon tanpa hak).
revoke all on public.change_log from anon;
revoke all on public.app_settings from anon;
revoke all on public.targets from anon;

-- 2) Authenticated hanya SELECT (tulis lewat RPC/trigger SECURITY DEFINER).
revoke all on public.change_log from authenticated;
revoke all on public.app_settings from authenticated;
revoke all on public.targets from authenticated;
grant select on public.change_log to authenticated;
grant select on public.app_settings to authenticated;
grant select on public.targets to authenticated;

-- 3) Default privilege 000043 tetap; ketiga tabel ini dijaga ulang di sini agar
--    objek yang dibuat belakangan tidak ikut kebuka. (Tabel sudah ada, jadi cukup.)

-- 4) Catat migrasi ini di schema_migrations (wajib, lihat AGENTS.md).
insert into supabase_migrations.schema_migrations (version, name)
values ('20261201000044', 'qa_grant_pulihkan_pengecualian_tabel_proteksi')
on conflict (version) do nothing;

commit;
