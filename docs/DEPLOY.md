# DEPLOY - urutan migrasi, seed, dan deploy KUSAFA

Panduan singkat memindahkan aplikasi ke lingkungan baru (atau menyegarkan QA) TANPA menjebol
aturan bisnis. Rujukan lengkap: `docs/SPEC.md` (aturan), `docs/STATUS.md` (status nyata).

## 0. Dua lingkungan

| | Produksi | QA |
|---|---|---|
| Proyek Supabase | kusafa-app (host `aws-0-...:5432`) | kusafa-qa (host `aws-1-...:6543`) |
| Berkas rahasia | `.env.local` (`DATABASE_URL`, `SUPABASE_*`) | `.env.qa.local` (`QA_DATABASE_URL`, `QA_*`) |
| Frontend | `dist/` → Vercel `kusafa-app.vercel.app` | `dist-qa/` (gitignored; `npm run qa:build` → `vite build --mode qa` dengan `VITE_*` QA + pemindaian) |
| Kata sandi akun | `scripts/seed/output/users.prod.csv` (**TIDAK pernah direset**) | `scripts/seed/output/users.qa.csv` |

- **Uji yang MENULIS hanya ke QA.** Produksi hanya smoke baca saja.
- Migrasi: **QA lebih dulu**, suite penuh hijau + sidik jari QA SAMA, **baru produksi**.

## 1. Urutan wajib menyegarkan QA dari nol

1. `npm run qa:db:apply` — terapkan seluruh migrasi ke QA (`supabase/migrations/*.sql`).
2. Seed data: `01_curriculum.sql` lalu `02_school_data.sql` ke QA.
3. **Set bulan berjalan** (lihat peringatan di bawah) — wajib, jangan dilewati.
4. Skrip `scripts/db/fixes/` sesuai urutan tanggal (membentuk keadaan produksi).
5. Akun dummy: `create_auth_users.py --env qa` (menulis ke `users.qa.csv`).
6. Verifikasi: `qa_fingerprint` QA vs produksi (jumlah baris/tabel), `npm run qa:test`.

> **PERINGATAN — ketergantungan urutan migrasi `000042` (T8a).** Migrasi `000042` membuat tabel
> `app_settings` dan mengisi nilai awal `bulan_berjalan_month_id` dengan membaca
> `month_domain_settings` **yang sudah terisi**. Bila `000042` dijalankan saat `month_domain_settings`
> masih KOSONG (seed belum masuk), penanda bulan berjalan bisa kosong/salah. Karena itu, setelah seed
> QA (atau setelah mengisi Hari Efektif bulan 1-7), **set ulang bulan berjalan secara eksplisit**:
> `select public.set_bulan_berjalan(<month_id bulan berjalan>);` (mis. bulan 7 = Rabiul Akhir).
> `set_bulan_berjalan` hanya boleh dipanggil Mudir/Admin dan diaudit ke `change_log`.

## 2. Daftar periksa T10 (deploy akhir)

- [ ] Semua migrasi tercatat di `schema_migrations` QA **dan** produksi (jumlah sama).
- [ ] QA = produksi: jumlah baris/tabel, kebijakan RLS, fungsi, matriks EXECUTE, migrasi SEMUA SAMA.
- [ ] Penanda **bulan berjalan** diset eksplisit lewat `set_bulan_berjalan` (bukan turunan) di produksi.
- [ ] **Hari Efektif bulan 8-12 dan bulan 0 diisi Mudir lewat layar T8a**, bukan data dummy.
- [ ] Suite penuh hijau di QA + sidik jari QA SAMA; sidik jari produksi tidak berubah.
- [ ] Hapus akun/data dummy (`DUMMY`), ganti `users.prod.csv` dengan akun asli (buang kata sandi dummy).
- [ ] **Repo dijadikan PRIVAT** sebelum data asli santri dimuat
      (`gh repo edit --visibility private --accept-visibility-change-consequences`).
- [ ] Rotasi kunci service-role yang pernah tersentuh pengembangan (keamanan).
- [ ] Frontend produksi build ulang (`npm run build` → `dist/`), lalu **`npm run build:periksa`**
      (wajib: `dist/` hanya ref produksi, TIDAK boleh ref QA), baru deploy ke Vercel.
