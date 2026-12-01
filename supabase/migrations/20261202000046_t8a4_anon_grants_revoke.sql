-- ============================================================================
-- Migrasi 20261202000046: cabut hak anon dan atur ulang default privilege
-- (T8a [2a-4] — usulan A2 untuk membatasi anon di schema public).
-- ============================================================================
-- Tujuan:
--   1. Cabut SEMUA hak anon (GRANT level-tabel: ALL, beserta kolom terjemahan)
--      pada semua tabel, view, dan sequence di schema public.
--   2. Batalkan ALTER DEFAULT PRIVILEGES 000043 agar tabel/sequence/fungsi baru
--      tidak otomatis memberi hak ke anon (tetapi tetap ada untuk authenticated).
--   3. Authenticated dan service_role TIDAK diubah (RLS tetap penjaga).
-- IDEMPOTEN: ya. REVOKE ALL sekalipun anon belum punya hak akan sukses (no-op).
-- ============================================================================

begin;

-- 1) Cabut semua hak anon pada semua tabel dan view di schema public.
revoke all on all tables in schema public from anon;

-- 2) Cabut semua hak anon pada semua sequence di schema public.
revoke all on all sequences in schema public from anon;

-- 3) ALTER DEFAULT PRIVILEGES: batalkan efek 000043 agar objek baru di schema public
--    tidak auto-grant ke anon. Hanya anon yang dibatalkan; authenticated tetap
--    terjaga (RLS tetap penjaga).
alter default privileges for role postgres in schema public revoke all on tables from anon;
alter default privileges for role postgres in schema public revoke all on sequences from anon;
alter default privileges for role postgres in schema public revoke all on functions from anon;

-- 4) Catat migrasi ini di schema_migrations (wajib, lihat AGENTS.md).
insert into supabase_migrations.schema_migrations (version, name)
values ('20261202000046', 't8a4_anon_grants_revoke')
on conflict (version) do nothing;

commit;
