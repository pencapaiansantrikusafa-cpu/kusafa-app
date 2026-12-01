# Bukti T8a [2a-1] — paritas ACL produksi (butir A)

Ringkasan bukti yang dapat diperiksa ulang. Keluaran mentah (JSON) sengaja **tidak**
di-commit; berkasnya di `qa-output/` (gitignored) atau `/tmp` (lihat perintah di bawah).

## 1. Selisih ACL 000043+000044 di PRODUKSI (transaksi ROLLBACK)

Perintah:

```bash
python3 scripts/qa/acl_diff_rollback.py --env prod \
  supabase/migrations/20261201000043_qa_grant_samakan_bawaan_supabase.sql \
  supabase/migrations/20261201000044_qa_grant_pulihkan_pengecualian.sql \
  --out /tmp/acl_diff_prod_t8a2a1.json
```

Hasil: **total selisih 24**, tepat:

- `table_grants`: **1** baris · `public.targets` · `anon` · `SELECT`
- `column_grants`: **23** baris · seluruh kolom `public.targets` · `anon` · `SELECT`
- Tidak ada perubahan lain (fungsi, sequence, default privilege, objek).

Artinya 000044 **mencabut** SELECT `anon` pada `targets` (bukan no-op), persis seperti QA.

## 2. Sesudah diterapkan

- `schema_migrations` produksi: **44** (tercatat `20261201000043`, `20261201000044`).
- Anon REST ke `targets`: **401 / kode 42501** (sebelumnya 200 + `[]`).
- Hak tabel/kolom `anon`+`authenticated` QA vs produksi: **SAMA** (297 table grant, 1541 column grant).
  Perbedaan hanya `service_role` (hak bawaan Supabase di produksi, tidak dipasang seed QA).
- Sidik jari data produksi: **SAMA** (16.505 baris, 20 tabel) sebelum-sesudah.
- `rls_matrix` produksi: 94/97 OK, 3 SKIP, 0 GAGAL. `regression_execute` 11/11.
- Smoke produksi (baca saja, `smoke_e2e.py` ke Vercel): **42/42 PASS**.

## 3. Catatan

- `docs/qa/t7c3/*notif*.png` dan `docs/qa/t7/*notifikasi*.png` dipertahankan sebagai bukti
  tangkapan layar; laporan JSON uji lain kini ditulis ke `qa-output/` (gitignored).
