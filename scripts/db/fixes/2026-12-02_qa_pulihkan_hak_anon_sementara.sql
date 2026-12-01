-- PEMULIHAN SEMENTARA hak anon di QA (T8a [2a-5] butir 1b).
--
-- Tujuan: membuktikan/menyangkal bahwa migrasi 000046 (cabut hak anon) menyebabkan
-- kegagalan test_t7c3_e2e. Jalankan HANYA ke QA, jalankan uji yang gagal, lalu CABUT LAGI
-- dengan menjalankan ulang supabase/migrations/20261202000046_t8a4_anon_grants_revoke.sql.
--
-- Isi = kebalikan 000046 untuk tabel/sequence + default privilege milik role postgres,
-- sama seperti keadaan sebelum 000046 (efek 000043). Tidak menyentuh authenticated.
-- IDEMPOTEN. JANGAN dijalankan ke produksi.

begin;

grant all on all tables in schema public to anon;
grant all on all sequences in schema public to anon;

alter default privileges for role postgres in schema public grant all on tables to anon;
alter default privileges for role postgres in schema public grant all on sequences to anon;

commit;
