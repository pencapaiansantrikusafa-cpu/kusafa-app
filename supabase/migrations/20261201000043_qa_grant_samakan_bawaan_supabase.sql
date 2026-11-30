-- ============================================================================
-- Migrasi 20261201000043: samakan GRANT tabel/sequence dengan bawaan Supabase
-- (T7g-B butir 5 — perbaikan lingkungan QA agar suite uji hijau).
-- ============================================================================
-- LATAR BELAKANG:
--   Seed QA (apply_migrations + 01_curriculum.sql + 02_school_data.sql) tidak
--   menjalankan GRANT bawaan Supabase, sehingga role `anon` dan `authenticated`
--   di QA hanya punya REFERENCES/TRIGGER/TRUNCATE pada tabel public. Produksi
--   mempunyai GRANT ALL (dipasang Supabase CLI saat proyek dibuat). Akibatnya
--   uji yang membaca lewat koneksi `authenticated` (mis. regression_execute,
--   rls_matrix) gagal "permission denied for table books" di QA saja.
--
-- DAMPAK KEAMANAN: TIDAK ADA. RLS tetap penjaga akses sesungguhnya. GRANT hanya
--   membuat perintah bisa mencapai policy RLS; baris yang tidak diizinkan policy
--   tetap tersembunyi/ditolak. Ini menyamakan QA dengan keadaan produksi.
--
-- IDEMPOTEN: ya. GRANT dan ALTER DEFAULT PRIVILEGES aman dijalankan berulang.
--   Di produksi ini no-op (hak sudah ada).
-- ============================================================================

begin;

-- 1) GRANT ALL pada seluruh tabel & view skema public untuk anon + authenticated.
grant all on all tables in schema public to anon, authenticated;

-- 2) GRANT ALL pada seluruh sequence skema public.
grant all on all sequences in schema public to anon, authenticated;

-- 3) Default privilege untuk objek baru agar tidak kekurangan hak lagi.
alter default privileges in schema public grant all on tables to anon, authenticated;
alter default privileges in schema public grant all on sequences to anon, authenticated;

-- 4) Catat migrasi ini di schema_migrations (wajib, lihat AGENTS.md).
insert into supabase_migrations.schema_migrations (version, name)
values ('20261201000043', 'qa_grant_samakan_bawaan_supabase')
on conflict (version) do nothing;

commit;
