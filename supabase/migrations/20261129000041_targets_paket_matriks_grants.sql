-- ============================================================================
-- T7d [2/2] UI: pulihkan hak EXECUTE `target_paket_matriks`.
--
-- Migrasi `20261129000040` meng-`DROP` lalu `CREATE OR REPLACE` fungsi ini karena
-- tipe baliknya berubah (tambah `pengajuan_id`). Fungsi baru kembali ikut role
-- `PUBLIC`, sehingga `anon` bisa memanggil RPC baca target santri. Ini melanggar
-- aturan proyek (anon tidak boleh EXECUTE fungsi target, lihat migrasi `000024`).
-- Uji `test_targets_t7.py` menangkapnya.
--
-- Perbaikan: REVOKE dari PUBLIC/anon, GRANT ke `authenticated` + `service_role`.
-- Aturan di dalam fungsi (`is_staff()` + pengampu halaqah) tetap penjaga utama.
-- Migrasi IDEMPOTEN. Di-commit DULU sebelum diterapkan (aturan AGENTS.md).
-- ============================================================================

revoke execute on function public.target_paket_matriks(uuid, uuid) from public, anon;
grant execute on function public.target_paket_matriks(uuid, uuid) to authenticated, service_role;

insert into supabase_migrations.schema_migrations (version, name)
values ('20261129000041', 'targets_paket_matriks_grants')
on conflict (version) do nothing;
