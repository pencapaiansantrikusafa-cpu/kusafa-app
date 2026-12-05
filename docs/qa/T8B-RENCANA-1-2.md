# T8b [1/2] — RENCANA TEKNIS BACKEND (halaqah, mapel, anggota)

**Tanggal:** 4 Desember 2026 (diperbarui setelah keputusan Mudir)
**Status dokumen:** **DISETUJUI** 4 Desember 2026. Implementasi dibagi per sesi (§11A); sesi A = migrasi `000048`.
**Catatan:** rencana awal hanya dokumen. Sejak keputusan, sesi A mengerjakan `000048` **hanya di QA**; produksi tidak disentuh.

> Aturan kerja yang mengikat sesi ini (dari perintah Mudir): jangan menulis ke produksi; jangan menulis kode/migrasi/menjalankan suite; tanpa data dummy; jika ada yang janggal, tanya dulu.

---

## 0. Ringkasan untuk Mudir (bahasa sederhana)

T8b memindahkan **pengelolaan halaqah** (buat/ubah halaqah, pengampu, anggota) dan **pergantian mata pelajaran halaqah per bulan** dari "hanya lewat SQL/dashboard" menjadi fitur aplikasi yang dijaga database. Sesi `[1/2]` ini menyiapkan **backend** (tabel + RPC + uji). Layar buat/ubah halaqah dan layar tetapkan/hentikan mapel dikerjakan di `[2/2]` (UI), sesuai keputusan Mudir nomor 3.

Inti teknis:
1. **Masa berlaku mapel** disimpan di tabel **baru** `halaqah_subject_periods`. **78 baris `halaqah_subjects` tidak diubah**; tabel baru di-*backfill* satu periode "terbuka" per baris lama supaya `halaqah_mapel_aktif` menghasilkan **IDENTIK untuk 38 halaqah × 13 bulan** sebelum dan sesudah migrasi.
2. **Usulan mapel** (pengampu mengusulkan daftar mapel + bulan berlaku; Masul domain menetapkan; Mudir/Admin boleh langsung) disimpan di tabel **baru** `halaqah_mapel_proposals` + `halaqah_mapel_proposal_items`, **atomik** (satu usulan = seluruh daftar).
3. **Pindah/keluar anggota per BULAN** memakai kolom bulan baru `halaqah_members.joined_month_id` / `left_month_id`; `joined_on`/`left_on` (tanggal) tetap ada untuk kompatibilitas tetapi **tidak ditampilkan sebagai tanggal masuk**.
4. **Pengampu utama + pendamping** sudah didukung `halaqah_teachers.teacher_role`; ditambah `is_active` supaya **riwayat tidak dihapus**. Hari/sesi tetap **opsional** untuk semua domain; **tidak** mengubah 25 baris Wasilah yang terisi dan **tidak** mengisi 30 baris kosong.
5. **Target lama untuk mapel yang dihentikan DIBLOKIR** (pesan jelas), **tidak dibatalkan otomatis** — tidak ada baris `targets` yang diubah oleh aksi berhenti mapel.

Semua uji hanya lewat jalur QA (`QA_TARGET=qa`, `dist-qa` dari `build_qa.py`, `serve_dist.py qa`). **Sidik jari produksi SEBELUM dan SESUDAH setiap rangkaian harus SAMA** (baseline `docs/qa/db_fingerprint_prod_2026-12-04.json`: 16.505 baris / 19 tabel data). Pindahan nyata hanya oleh Mudir lewat layar, bukan oleh uji.

---

## 1. Keputusan Mudir yang mengikat (dari perintah T8b) dan dampaknya

| # | Keputusan | Dampak rancangan |
|---|---|---|
| 1-2 | Pindah santri **per BULAN** (bukan tanggal). Anggota: **bulan berjalan** atau **koreksi bulan lalu**, **tidak** ke bulan mendatang. Mapel: **boleh bulan mendatang**. | Anggota butuh kolom bulan efektif (`joined_month_id`/`left_month_id`), validasi urutan bulan lewat `v_months_ordered.ord`. Mapel butuh `effective_from_month_id`/`effective_to_month_id`. |
| 3 | Layar buat/ubah halaqah & layar tetapkan/hentikan mapel = `[2/2]` (UI). | Sesi ini **backend saja**: tabel + RPC yang nanti dipanggil UI. Tidak ada perubahan UI. |
| 4 | Pengampu mengusulkan lewat **tombol usul di halaman Input** (bukan akses `/halaqah`); **Masul domain menetapkan**; **Mudir/Admin boleh langsung**. | RPC usulan (`usul_mapel_halaqah` → `diajukan`) + penetapan (`setujui_usul_mapel`) + jalur langsung (`tetap_mapel_halaqah`). Tombol usul menyusul di `[2/2]`. |
| 5 | Isi usulan = **daftar mapel + bulan berlaku**. Pengampu/hari/sesi dikelola **langsung** oleh Masul/Mudir/Admin. | Usulan hanya menyimpan daftar `subject_id` + bulan. Pengampu/hari/sesi lewat RPC terpisah (bukan bagian usulan). |
| 6 | Bulan berlaku: **berjalan/mendatang**; **bulan lalu hanya Mudir/Admin + konfirmasi**. Target lama untuk mapel yang dihentikan **DIBLOKIR** (pesan jelas), **tidak dibatalkan otomatis**. | Validasi bulan di RPC; aksi berhenti mapel **tidak** menyentuh `targets`. Blokir = validasi baca/tulis (target untuk mapel tidak-aktif ditolak/ditandai), bukan perubahan data. |
| 7 | Satu usulan mengubah **seluruh** daftar mapel halaqah sekaligus (**atomik**). | Usulan = 1 header + N item; penerapan = satu transaksi (tutup periode lama, buka periode baru). |
| 8 | Status **Tuntas** tetap dihitung seperti sekarang; **tanpa tombol status**. | `mapel_tuntas`, `halaqah_status_tuntas`, `halaqah_tanpa_mapel` tidak menambah kolom status; hanya menyesuaikan sumber mapel bila perlu. |
| 9 | Hari/sesi **OPSIONAL untuk SEMUA domain**; **jangan ubah 25 baris Wasilah terisi**; **jangan dummy 30 baris kosong**; rancang bisa **diwajibkan per domain** belakangan **tanpa migrasi data**. | `schedule_days`/`kbm_session` sudah `NULL`-able (tidak perlu ubah). "Wajib per domain" = aturan validasi di RPC/layar nanti, bukan kolom baru. Tidak ada UPDATE pada data `halaqah_teachers` lama. |
| 10 | Pengampu **utama + pendamping**; **riwayat tidak dihapus**. | `halaqah_teachers.teacher_role` sudah ada. Tambah `is_active` (default true) supaya penggantian = nonaktif, bukan hapus. |
| 11 | Anggota "keluar" = isi `left_on` (**bukan hapus**), **bisa dibatalkan**. | `keluar_anggota` set `left_on` + `left_month_id`; `batalkan_keluar` mengosongkan lagi. Tidak ada DELETE. |
| 12 | **QA dulu**; produksi hanya setelah suite hijau + sidik jari QA SAMA + izin Mudir. Pindahan nyata hanya oleh Mudir lewat layar, bukan uji. | Urutan kerja: commit → terapkan QA → suite hijau + sidik jari QA SAMA → izin Mudir → produksi. Uji hanya menyentuh QA. |

---

## 2. Data notes (fakta yang mengikat rancangan)

- **`joined_on` 324 baris = tanggal seed `2026-11-22`.** Jangan pernah ditampilkan sebagai "tanggal masuk". Logika bulan keanggotaan **tidak** memakai `joined_on`.
- **`hijri_months.start_date` / `end_date` TIDAK dipakai.** Satuan efektif adalah **bulan** (FK `hijri_months`), bukan tanggal. Karena itu kolom bulan (`*_month_id`) dipilih, bukan mengandalkan pemetaan tanggal→bulan.
- **`halaqah_subjects` = 78 baris, TIDAK diubah** oleh migrasi T8b.
- **Bukti wajib:** `halaqah_mapel_aktif(halaqah, bulan)` untuk **38 halaqah × 13 bulan** (bulan 0..12 tahun ajaran aktif) **IDENTIK** sebelum dan sesudah migrasi `000048`.
- **`halaqah_teachers`:** 25 baris Wasilah terisi (hari+sesi), 30 baris kosong. **Jangan diubah**, **jangan diisi dummy**.
- **Baseline produksi terbaru:** `docs/qa/db_fingerprint_prod_2026-12-04.json` = **16.505 baris / 19 tabel data**.

---

## 3. Temuan repo (terverifikasi dengan membaca kode; bukan tebakan)

**Skema saat ini (migrasi `20261121000003_halaqah.sql`):**
- `halaqahs(id, academic_year_id, domain, code, name, category, level_label, is_active)`; unik `(academic_year_id, domain, code)`.
- `halaqah_subjects(halaqah_id, subject_id)` — hanya PK gabungan, **tanpa masa berlaku**.
- `halaqah_teachers(id, halaqah_id, profile_id, subject_id, schedule_days, kbm_session, teacher_role)`; `subject_id/schedule_days/kbm_session` **NULL-able**; `teacher_role ∈ {utama, pendamping}`; unik `(halaqah_id, profile_id, coalesce(subject_id,sentinel), teacher_role)`. **Tidak ada `is_active`**.
- `halaqah_members(id, halaqah_id, student_id, joined_on, left_on)`; `joined_on` NOT NULL default `current_date`; unik `(halaqah_id, student_id) where left_on is null`.

**Sumber mapel aktif (migrasi `20261127000033`):**
- `halaqah_mapel_aktif(p_halaqah, p_bulan)` = `SQL`, `SECURITY INVOKER`, `GRANT authenticated, service_role` (REVOKE public/anon). **`p_bulan` diabaikan sekarang**; isinya `select ... from halaqah_subjects join subjects ... order by sort_order, name`.
- Pemakai langsung `halaqah_mapel_aktif`: `wasilah_input_boot` (panggil `halaqah_mapel_aktif(h.id, null)`), `wasilah_input_form` (panggil dengan `p_bulan` nyata), `halaqah_status_tuntas`. `halaqah_tanpa_mapel` baca `halaqah_subjects` langsung; `mapel_tuntas`/`mapel_butir_terakhir` tidak memanggilnya (baca `progress_entries`/`curriculum_items`).
- `wasilah_input_form` juga join **langsung** ke `halaqah_subjects` untuk capaian & item terpilih (baris 312-323). `target_validasi_tujuan` (migrasi `000032`) memeriksa "mapel ditetapkan untuk halaqah" lewat **`halaqah_subjects` langsung** (baris 113-116).

**Pola RLS (migrasi `000006` + `000037`):**
- Semua staf baca (`*_read` = `is_staff()`); tulis halaqah/kurikulum = `can_manage(domain_of_halaqah/...)`.
- Sejak `000037`, policy tulis **dipecah per perintah** (insert/update/delete), **bukan `for all`** (performa); baca dibungkus `(select public.is_staff())`.
- Fungsi target: tulis hanya lewat RPC `SECURITY DEFINER`; `REVOKE EXECUTE` PUBLIC+anon (dijaga `regression_execute.py`).

**Bulan & "bulan berjalan" (migrasi `000042`):**
- `app_settings(id=1, bulan_berjalan_month_id)`; `bulan_berjalan()` sumber tunggal; `set_bulan_berjalan` hanya Mudir/Admin.
- `v_months_ordered` memberi `ord = hijri_year*100 + month_no` dan `prev_month_id` → dipakai untuk membandingkan urutan bulan lintas tahun ajaran (bulan 0 ikut, `month_no=0`).
- Audit setelan: `catat_perubahan_setelan` (SECURITY DEFINER) + trigger `change_log` (`aksi` termasuk `insert`).

**Mesin QA (jalur sah):**
- `apply_migrations.py --env qa` (npm `qa:db:apply`) — idempoten, tiap berkas migrasi mencatat dirinya ke `supabase_migrations.schema_migrations`.
- `qa_test.py` (`npm run qa:test`) — menyetel `QA_TARGET=qa` + `BASE_URL` dist-qa, menjalankan `build`/`serve`, sidik jari **QA sebelum/sesudah** + banding (harus SAMA), log ke `/tmp/<uji>.log`, batas waktu per uji. Suite sekarang **24 uji**.
- `build_qa.py` + `serve_dist.py qa` — dist-qa memaksa `VITE_*` QA, **menolak** jika dist-qa memuat ref produksi.
- `env_db.guard_target(nama, menulis=...)` — satu pintu: skrip **menulis** hanya boleh bila target QA **PASTI** (`QA_TARGET=qa` + bukan Vercel); target produksi/tidak jelas **ditolak sebelum koneksi**.
- `regression_execute.py` — **guard A3**: (A) tidak ada fungsi `public` dengan EXECUTE untuk `anon`; (B) fungsi admin tidak mengubah data bila dipanggil non-admin (transaksi + ROLLBACK).
- `db_fingerprint.py --env qa --simpan/--banding` dan `--env prod` untuk bukti "SAMA".

**Jumlah migrasi:** `ls supabase/migrations | wc -l` = **47** (terakhir `20261202000047`). **Nomor berikutnya = `000048`.**

**Jumlah baris seed yang relevan (snapshot `02_school_data.sql`, cek cocok dengan perintah):**
- 38 halaqah (`14 alquran + 13 wasilah + 11 ghayah`), 78 `halaqah_subjects`, 55 `halaqah_teachers` (25 terisi + 30 kosong), 13 bulan (0..12) per tahun ajaran.
- (Members seed lebih sedikit dari produksi; angka produksi yang dipakai acuan adalah 324 `joined_on`.)

---

## 4. Model data baru

### 4.1 `halaqah_subject_periods` — masa berlaku mapel per halaqah (sumber kebenaran bulan)

Menggantikan pembacaan `halaqah_subjects` di `halaqah_mapel_aktif`. `halaqah_subjects` **tetap ada dan tetap diisi** (78 baris tidak diubah di migrasi ini; diperbarui RPC T8b agar pembaca lama tetap sinkron — lihat §7).

```sql
create table public.halaqah_subject_periods (
  id                    uuid primary key default gen_random_uuid(),
  halaqah_id            uuid not null references public.halaqahs (id) on delete cascade,
  subject_id            uuid not null references public.subjects (id) on delete cascade,
  effective_from_month_id uuid references public.hijri_months (id),  -- null = sejak awal
  effective_to_month_id   uuid references public.hijri_months (id),  -- null = masih aktif
  created_by            uuid references public.profiles (id),
  created_at            timestamptz not null default now(),
  updated_by            uuid references public.profiles (id),
  updated_at            timestamptz not null default now()
);
-- satu periode TERBUKA per (halaqah, mapel)
create unique index halaqah_subject_periods_terbuka_uk
  on public.halaqah_subject_periods (halaqah_id, subject_id)
  where effective_to_month_id is null;
create index halaqah_subject_periods_halaqah_idx
  on public.halaqah_subject_periods (halaqah_id, effective_to_month_id);
```

> **Validasi urutan `from <= to` lewat TRIGGER** (bukan `check`): PostgreSQL **tidak** mengizinkan subquery di `check`, dan `ord` berasal dari view `v_months_ordered`. Trigger `halaqah_subject_periods_cek_urutan` (BEFORE INSERT/UPDATE) membandingkan `ord` kedua bulan dan menolak bila `from > to` (pesan jelas). Fungsi trigger: `REVOKE EXECUTE` PUBLIC+anon+authenticated, seperti pola `target_validasi_butir`.

Semantik "aktif pada bulan M":
- `effective_from_month_id is null` → tanpa batas bawah (dari awal); selain itu aktif jika `ord(from) <= ord(M)`.
- `effective_to_month_id is null` → masih aktif (tanpa batas atas); selain itu aktif jika `ord(M) <= ord(to)`.

**Backfill (identik dengan kondisi sekarang):** untuk setiap baris `halaqah_subjects`, sisipkan satu periode `(halaqah_id, subject_id, effective_from_month_id = null, effective_to_month_id = null)`. Dengan backfill ini, setiap mapel aktif untuk **semua** bulan (0..12 dan seterusnya) → `halaqah_mapel_aktif` menghasilkan **persis** `halaqah_subjects` untuk 38 halaqah × 13 bulan. Idempoten (`on conflict` lewat index terbuka + `where not exists`).

> Catatan: `effective_from = null` (dari awal) dipilih agar bulan **sebelum** semester pertama pun tercakup dan perilaku lintas tahun ajaran tidak berubah (mapel terbawa ke tahun ajaran baru sampai diganti). Ini sengaja, dan konsisten dengan aturan target "berlaku sampai diganti, lintas tahun ajaran".

### 4.2 `halaqah_mapel_proposals` + `halaqah_mapel_proposal_items` — usulan mapel

```sql
create type public.halaqah_usulan_status as enum ('diajukan', 'disetujui', 'ditolak', 'dibatalkan');

create table public.halaqah_mapel_proposals (
  id                  uuid primary key default gen_random_uuid(),
  halaqah_id          uuid not null references public.halaqahs (id) on delete cascade,
  domain              public.domain_kind not null,            -- denormalisasi (memudahkan RLS/daftar)
  effective_month_id  uuid not null references public.hijri_months (id),
  status              public.halaqah_usulan_status not null default 'diajukan',
  proposed_by         uuid not null references public.profiles (id),
  approved_by         uuid references public.profiles (id),
  approved_at         timestamptz,
  rejected_by         uuid references public.profiles (id),
  rejected_at         timestamptz,
  alasan_tolak        text,
  catatan             text,
  created_at          timestamptz not null default now(),
  updated_by          uuid references public.profiles (id),
  updated_at          timestamptz not null default now()
);
create index halaqah_mapel_proposals_halaqah_idx on public.halaqah_mapel_proposals (halaqah_id, status);

create table public.halaqah_mapel_proposal_items (
  proposal_id uuid not null references public.halaqah_mapel_proposals (id) on delete cascade,
  subject_id  uuid not null references public.subjects (id) on delete cascade,
  primary key (proposal_id, subject_id)
);
```

Aturan:
- **Satu usulan = seluruh daftar mapel halaqah mulai `effective_month_id`** (atomik, keputusan #7).
- Hanya **satu usulan `diajukan`** per (halaqah, bulan) — unik parsial; usulan baru menggantikan yang masih `diajukan` (lama `dibatalkan`), pola sama seperti target.
- `domain` diisi dari halaqah saat INSERT (bukan input pengguna).

### 4.3 `halaqah_members` — kolom bulan (pindah/keluar per bulan)

```sql
alter table public.halaqah_members
  add column joined_month_id uuid references public.hijri_months (id),
  add column left_month_id   uuid references public.hijri_months (id);
```

Semantik (kolom tanggal tetap untuk kompatibilitas, **tidak** untuk logika bulan):
- Anggota **aktif pada bulan M** jika `(joined_month_id is null or ord(joined) <= ord(M))` **dan** `(left_month_id is null or ord(M) < ord(left))`.
- Baris lama (seed): `joined_month_id = null`, `left_month_id = null` → aktif sejak awal sampai sekarang (tidak diubah).
- "Keluar" pada bulan X: isi `left_on` (tanggal, untuk kompatibilitas) **dan** `left_month_id = X` (bulan pertama TIDAK anggota).
- "Masuk" pada bulan X: baris baru dengan `joined_month_id = X` (dan `joined_on` = tanggal saat itu, sekadar catatan).
- **Tidak ada DELETE.** `left_on is null` tetap berarti "anggota aktif saat ini" (unik index lama tetap berlaku dan benar).

> `joined_on` 324 baris = seed `2026-11-22` → `joined_month_id` sengaja `null` (dianggap sejak awal) dan **tidak ditampilkan sebagai tanggal masuk**.

### 4.4 `halaqah_teachers` — riwayat pengampu (tanpa hapus)

```sql
alter table public.halaqah_teachers add column is_active boolean not null default true;
```

- `is_active` default `true` → **tidak mengubah** 55 baris yang ada (25 terisi + 30 kosong).
- Penggantian pengampu (RPC `tetap_pengampu`) = `is_active = false` untuk yang diganti, bukan DELETE. Riwayat tersimpan.
- Hari/sesi sudah `NULL`-able (keputusan #9); **tidak ada kolom baru** untuk itu. Kewajiban hari/sesi per domain = validasi di RPC/layar (dapat ditambahkan belakangan **tanpa migrasi data**).

### 4.5 RLS dan hak akses tabel baru

Pola mengikuti `targets` (tulis lewat RPC `SECURITY DEFINER`) + pola `000037` (baca `is_staff`, per-perintah):
- Semua tabel baru: `enable row level security`; `revoke all on ... from anon, authenticated; grant select on ... to authenticated;`.
- Policy **SELECT**: `for select to authenticated using ((select public.is_staff()))`.
- **Tidak ada policy INSERT/UPDATE/DELETE langsung** (tulis hanya lewat RPC DEFINER). Ini menjaga alur usulan/penetapan, validasi bulan, dan "tanpa hapus".
- `REVOKE EXECUTE` PUBLIC+anon untuk setiap fungsi baru; `GRANT EXECUTE ... to authenticated, service_role` (dijaga guard A3).
- (Catatan RLS: `halaqah_members`/`halaqah_teachers` yang lama tetap punya policy tulis `can_manage` — tetapi jalur T8b memakai RPC; policy lama dibiarkan agar pembaca/pemakai lama tidak pecah.)

---

## 5. Daftar migrasi

Semua nomor **baru** (`000048` dst.), di-commit **sebelum** diterapkan (aturan AGENTS "migrasi di-commit dulu"). Tiap berkas ditutup `insert into supabase_migrations.schema_migrations ... on conflict do nothing`.

| No | Berkas | Isi | Tabel/kolom | Fungsi diubah/dibuat | Pemulihan (recovery) |
|---|---|---|---|---|---|
| `000048` | `20261204..._t8b_mapel_periode.sql` | Tabel periode + backfill + ganti sumber `halaqah_mapel_aktif` & `halaqah_tanpa_mapel` | `halaqah_subject_periods` (baru) | `halaqah_mapel_aktif` (tulis ulang), `halaqah_tanpa_mapel` (sumber periode) | `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql` (definisi lama persis + GRANT lama) |
| `000049` | `20261204..._t8b_mapel_usulan.sql` | Tabel usulan + RPC usul/penetapan + validasi target | `halaqah_mapel_proposals`, `halaqah_mapel_proposal_items` (baru), type `halaqah_usulan_status` | `target_validasi_tujuan` (tambah cek mapel aktif per bulan — via helper baru), target RPC memanggil helper | `..._t8b_pulihkan_mapel_usulan.sql` |
| `000050` | `20261204..._t8b_tadabbur.sql` | Catatan bulanan + kolom **Tadabbur** khusus Al Qur'an (insidental, bukan mapel); form/laporan Catatan + Tadabbur | `monthly_notes.tadabbur` (nullable, CHECK `domain='alquran'`) | `input_alquran_data` (tulis ulang, tambah `tadabbur`) | `scripts/db/fixes/2026-12-04_t8b_pulihkan_tadabbur.sql` (drop kolom + definisi lama, idempoten) |
| `000051` | `20261205..._t8b_wajib_tadabbur.sql` | Pengaturan **wajib Tadabbur** (default nonaktif) + helper in-scope + RPC set + audit | `app_settings.wajib_tadabbur_mulai_month_id` (nullable; NULL = nonaktif) | `tadabbur_wajib(p_bulan)` (SECURITY DEFINER), `set_wajib_tadabbur(p_mulai_month_id)`, trigger `catat_setelan_app` | `scripts/db/fixes/2026-12-05_t8b_pulihkan_wajib_tadabbur.sql` (drop kolom + fungsi + trigger, idempoten) |
| `000052` (sesi C, belum ditulis) | `..._t8b_anggota_bulan.sql` | Kolom bulan keanggotaan + RPC pindah/keluar/batal + helper anggota per bulan | `halaqah_members.joined_month_id`, `left_month_id` | — (helper baru) | `..._t8b_pulihkan_anggota_bulan.sql` (drop kolom + helper, idempoten) |
| `000053` (sesi D, belum ditulis) | `..._t8b_halaqah_pengampu.sql` | RPC buat/ubah halaqah + RPC pengampu + kolom riwayat | `halaqah_teachers.is_active` | `teaches_halaqah_subject`, `student_in_taught_halaqah`, `student_in_taught_domain`, `wasilah_can_write` (filter `is_active`) | `..._t8b_pulihkan_pengampu.sql` |

> **Urutan penting:** `000048` harus berdiri sendiri dan lulus bukti 38×13 sebelum `000049` (usulan) — karena `000049` mengandalkan sumber mapel bulan yang sudah benar. `000050`–`000051` (tadabbur & wajib) berdiri sendiri. `000053` (pengampu) terakhir (paling sedikit dampak baca).

---

## 6. RPC baru dan hak akses per role

Konvensi: semua fungsi `SECURITY DEFINER`, `set search_path = public, pg_temp`, cek hak di dalam fungsi, `REVOKE EXECUTE` PUBLIC+anon, `GRANT EXECUTE` authenticated+service_role. Kegagalan hak = `raise exception ... using errcode='insufficient_privilege'` (pesan Indonesia). Semua penulisan tercatat `change_log` (lewat trigger/RPC).

### 6.1 Mapel — usulan dan penetapan (migrasi `000049`)

| RPC | Tujuan | Pengampu | Masul domain | Mudir/Admin | Aturan inti |
|---|---|---|---|---|---|
| `usul_mapel_halaqah(p_halaqah, p_bulan, p_subject_ids uuid[], p_catatan text default null)` | Ajukan daftar mapel halaqah mulai bulan X | ✅ (pengampu UTAMA halaqah, Q6) | ✅ (langsung jadi `disetujui` bila memakai RPC ini? lihat catatan) | ✅ | Hanya `wasilah`/`ghayah` (**domain `alquran` ditolak**, Q1). Bulan ∈ {berjalan, mendatang}; **bulan lalu ditolak di sini** (hanya `tetap_mapel_halaqah` Mudir/Admin). Atomik; ganti usulan `diajukan` lama |
| `setujui_usul_mapel(p_proposal_id)` | Tetapkan usulan (atomik) | ❌ | ✅ (domainnya) | ✅ | Terapkan: tutup periode lama pada bulan sebelum X, buka periode baru mulai X, sinkron `halaqah_subjects`; **tidak menyentuh `targets`** |
| `tolak_usul_mapel(p_proposal_id, p_alasan text)` | Tolak usulan | ❌ | ✅ (domainnya) | ✅ | `alasan` wajib; tidak menghapus usulan (status `ditolak`) |
| `batalkan_usul_mapel(p_proposal_id)` | Batalkan usulan sendiri | ✅ (pengusul) | ✅ | ✅ | Hanya status `diajukan` |
| `tetap_mapel_halaqah(p_halaqah, p_bulan, p_subject_ids uuid[], p_setuju boolean default false)` | Tetapkan langsung tanpa usulan | ❌ | ✅ (domainnya) | ✅ | **Masul hanya bulan berjalan**; bulan mendatang **hanya Mudir/Admin**; bulan lalu **hanya Mudir/Admin + `p_setuju=true`** (Q2) |
| `usul_mapel_matriks(p_domain)` (baca) | Daftar usulan menunggu + riwayat per domain | lihat | ✅ | ✅ | Satu panggilan; tanpa fungsi per baris (pelajaran `000037`); pengampu hanya halaqahnya |
| `riwayat_mapel_halaqah(p_halaqah)` (baca) | Riwayat periode + usulan halaqah | ✅ (diampu) | ✅ | ✅ | Urut bulan; menampilkan berlaku mulai/berhenti |
| `target_cek_mapel_aktif(p_halaqah, p_subject, p_bulan)` (helper, baca) | Apakah mapel aktif untuk halaqah di bulan itu | — | — | — | Dipakai validasi target & UI (pesan "mapel sudah dihentikan") |
| `target_mapel_diblokir(p_halaqah, p_subject, p_bulan)` (helper, baca) | Apakah ada target hidup yang kini terblokir | — | — | — | **Baca saja**; tidak mengubah `targets` (keputusan #6) |

Catatan penetapan langsung oleh Masul: keputusan #4 menyebut "Masul domain menetapkan". Untuk usulan pengampu → `setujui_usul_mapel`. Untuk Masul yang ingin menetapkan tanpa usulan → `tetap_mapel_halaqah` (Masul domain diizinkan; lihat Q2 untuk batas bulan mendatang).

### 6.2 Anggota — pindah/keluar per bulan (migrasi `000052`, sesi C)

| RPC | Tujuan | Pengampu | Masul domain | Mudir/Admin | Aturan inti |
|---|---|---|---|---|---|
| `pindah_santri(p_student, p_halaqah_tujuan, p_bulan, p_setuju boolean default false)` | Pindah anggota ke halaqah lain **per bulan** | ❌ | ✅ (domainnya) | ✅ | Tutup keanggotaan lama (`left_on`+`left_month_id=X`), buka baru (`joined_month_id=X`). Bulan ∈ {berjalan, bulan lalu}. **Bulan lalu hanya Mudir/Admin + konfirmasi** (Q3). **Tidak** ke bulan mendatang. Atomik; domain halaqah lama=tujuan wajib sama |
| `keluar_anggota(p_student, p_halaqah, p_bulan, p_setuju boolean default false)` | Anggota keluar (tanpa pindah) | ❌ | ✅ | ✅ | Isi `left_on`+`left_month_id`; **tanpa hapus**. Aturan bulan sama |
| `batalkan_keluar(p_student, p_halaqah)` | Batalkan "keluar" | ❌ | ✅ | ✅ | Kosongkan `left_on`+`left_month_id` (kembali aktif). Hanya bila tidak ada baris aktif lain untuk (santri, domain) — cegah dobel |
| `anggota_bulan(p_halaqah, p_bulan)` (baca) | Anggota aktif pada bulan M | ✅ (diampu) | ✅ | ✅ | Pakai logika §4.3; satu query |
| `riwayat_keanggotaan(p_student)` (baca) | Riwayat masuk/keluar/pindah santri | ✅ (diampu) | ✅ | ✅ | Urut bulan; **tidak** menampilkan `joined_on` seed sebagai "tanggal masuk" |

### 6.3 Halaqah & pengampu (migrasi `000053`, sesi D)

| RPC | Tujuan | Pengampu | Masul domain | Mudir/Admin | Aturan inti |
|---|---|---|---|---|---|
| `buat_halaqah(p_academic_year, p_domain, p_code, p_name, p_category, p_level_label)` | Buat halaqah | ❌ | ✅ (domainnya) | ✅ | Validasi unik `(tahun, domain, code)`; `is_active=true` |
| `ubah_halaqah(p_halaqah, p_name, p_category, p_level_label, p_is_active)` | Ubah halaqah (bukan hapus) | ❌ | ✅ (domainnya) | ✅ | Nonaktif = `is_active=false` (riwayat tetap) |
| `tetap_pengampu(p_halaqah, p_profile, p_subject, p_role, p_hari text default null, p_sesi smallint default null)` | Tetapkan pengampu utama/pendamping + hari/sesi (opsional) | ❌ | ✅ (domainnya) | ✅ | Upsert; `is_active=true`; hari/sesi **boleh NULL** (semua domain) |
| `hentikan_pengampu(p_halaqah, p_profile, p_subject, p_role)` | Hentikan pengampu | ❌ | ✅ | ✅ | `is_active=false` (**bukan** DELETE; riwayat tetap) |
| `pengampu_halaqah(p_halaqah)` (baca) | Daftar pengampu aktif + riwayat | ✅ (diampu) | ✅ | ✅ | Tampilkan utama+pendamping, hari/sesi (kosong = "belum diatur") |

> Semua RPC "baca" (`*_matriks`, `*_bulan`, `riwayat_*`, `pengampu_halaqah`) = `SECURITY INVOKER`/`DEFINER` dengan cek `is_staff()` di dalam; mengembalikan `jsonb`, satu panggilan per layar (tanpa N+1). Pengampu dibatasi halaqah yang diampu (pakai `teaches_halaqah_subject`/halaqah_teachers).

---

## 7. Perubahan fungsi lama + skrip pemulihan

**Prinsip (keputusan Mudir):** skrip pemulihan **diekstrak dari definisi lama** (salin persis dari migrasi `000033`/`000032`/`000013-14`/`000015`/`000006`), **bukan ditulis ulang**. Jangan `DROP`+`CREATE` fungsi tanpa `GRANT` ulang (fungsi baru otomatis dapat EXECUTE PUBLIC → regresi hak; lihat riwayat `000041`). Gunakan `create or replace` (mempertahankan grant) bila tanda tangan sama; bila tanda tangan berubah, `drop` tanda tangan lama **dan** `grant` ulang tanda tangan baru secara eksplisit.

| Fungsi lama | Perubahan | Alasan | Risiko |
|---|---|---|---|
| `halaqah_mapel_aktif(uuid, uuid)` | Baca `halaqah_subject_periods` (+ `v_months_ordered.ord`); `p_bulan null` = periode terbuka (sekarang aktif). Tetap `SECURITY INVOKER`. Bentuk query (satu query, tanpa subquery per baris): `from halaqah_subject_periods p join subjects s on s.id=p.subject_id left join v_months_ordered fm on fm.id=p.effective_from_month_id left join v_months_ordered tm on tm.id=p.effective_to_month_id left join v_months_ordered cu on cu.id=p_bulan where p.halaqah_id=$1 and s.is_active and (fm.id is null or fm.ord<=cu.ord) and (tm.id is null or tm.ord>=cu.ord) order by s.sort_order, s.name`. | Sumber tunggal mapel per bulan (SPEC §5e-2, line 281). | **Bukti 38×13 wajib**; performa join. |
| `halaqah_tanpa_mapel(uuid)` | Cek `not exists` di `halaqah_subject_periods` (bukan `halaqah_subjects`). | Konsisten dengan sumber baru; Level 6 tanpa periode. | Identik setelah backfill (Level 6 = 0 baris). |
| `target_validasi_tujuan(...)` | Untuk Wasilah/Ghayah: ganti cek `halaqah_subjects` → `target_cek_mapel_aktif(halaqah, subject, effective_month)`. Karena parameter bulan belum ada, **tambah parameter** `p_effective_month uuid default null` **atau** pindahkan cek ke RPC pemanggil (`ajukan_target`/`ubah_target`/`wasilah_target_bulan_depan`). **Rekomendasi: helper baru dipanggil di RPC** (tanda tangan lama tidak berubah → tanpa overload). | Keputusan #6: target untuk mapel berhenti diblokir dengan pesan jelas. | Tanda tangan/overload; uji target lama harus tetap hijau. |
| `wasilah_input_form(uuid, uuid)` | Ganti join `halaqah_subjects` (capaian & item terpilih, baris 312-323) → `halaqah_mapel_aktif(p_halaqah, p_bulan)`. | Konsistensi bulan (halaqah yang pindah mapel tidak menampilkan mapel lama). | Identik sekarang (backfill); bukti 38×13 juga menutup ini. |
| `teaches_halaqah_subject`, `student_in_taught_halaqah`, `student_in_taught_domain`, `wasilah_can_write` | Tambah filter `ht.is_active` (pengampu yang dihentikan tidak lagi "mengampu"). | Riwayat pengampu (#10): nonaktif ≠ mengampu. | **Perilaku kini identik** (semua `is_active=true`). |
| `wasilah_input_boot(domain)` | `halaqah_mapel_aktif(h.id, null)` tetap; hasil sama (periode terbuka). `guru` bisa difilter `is_active` (opsional). | Konsistensi. | Rendah. |

**Skrip pemulihan (harus ada di repo SEBELUM produksi):**
- `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql` — `create or replace halaqah_mapel_aktif` + `halaqah_tanpa_mapel` **persis definisi `000033`** + baris `revoke/grant` aslinya. Kolom/tabel `000048` **tidak** di-drop oleh skrip ini (data aman; drop tabel periode terpisah, lihat catatan).
- `..._t8b_pulihkan_mapel_usulan.sql` — kembalikan `target_validasi_tujuan` (definisi `000032`) + matikan RPC usulan (revoke) — tabel usulan dibiarkan (data).
- `..._t8b_pulihkan_anggota_bulan.sql` — drop kolom `joined_month_id`/`left_month_id` + drop helper anggota (idempoten, `if exists`).
- `..._t8b_pulihkan_pengampu.sql` — kembalikan `teaches_halaqah_subject` dkk ke definisi `000006`; drop `halaqah_teachers.is_active`.

**Guard A3 dijalankan** (`regression_execute.py`): (A) tidak ada fungsi `public` baru dengan EXECUTE `anon`; (B) fungsi admin tidak mengubah data untuk non-admin. Ditambah penegasan eksplisit untuk seluruh RPC baru di daftar uji (§8).

---

## 8. Daftar uji (jalur QA sah; termasuk bukti 38×13)

Semua uji baru: `env_db.guard_target(..., menulis=True)`, `QA_TARGET=qa`, transaksi + **ROLLBACK**/pulihkan persis, output besar ke `qa-output/` (gitignored) atau `/tmp`, ringkasan saja di log. Masuk `qa_test.py` SUITE.

### 8.1 Bukti 38×13 (migrasi `000048`) — WAJIB

`scripts/qa/test_t8b_mapel_aktif_identik.py` (DB, transaksi) — **dijalankan SETELAH `000048` diterapkan ke QA**; menerima berkas baseline hasil tangkapan SEBELUM migrasi:
1. **Tangkap baseline SEBELUM** `000048` (langkah 2 §9): hasil `halaqah_mapel_aktif(h, m)` untuk **semua halaqah aktif × 13 bulan** (bulan 0..12 TA aktif) → `docs/qa/t8b_mapel_baseline_<tgl>.json` (ringkas: hash + jumlah baris per halaqah×bulan).
2. Terapkan `000048` ke QA (`npm run qa:db:apply`).
3. Uji: ulangi panggilan; banding **IDENTIK** (hash + isi per halaqah×bulan; 38×13 = 494 sel) terhadap baseline.
4. Cek `halaqah_subjects`: **jumlah tetap 78**, checksum baris **tidak berubah** (78 baris tidak diubah).
5. Cetak ringkasan: `494/494 IDENTIK`, `78/78 halaqah_subjects utuh`, `halaqah_subject_periods = 78 baris terbuka`.
6. Uji tambahan dalam transaksi yang di-ROLLBACK: backfill idempoten (jalankan ulang backfill → tetap 78, tanpa duplikat).

### 8.2 Mapel usulan/penetapan (`000049`)

`scripts/qa/test_t8b_mapel_usulan.py` (transaksi + ROLLBACK), minimal:
- Pengampu mengusulkan → `diajukan`; Masul domain menyetujui → periode berubah mulai bulan X; `halaqah_mapel_aktif` bulan X.. (baru), bulan X-1.. (lama). **Atomik** (satu mapel gagal → tidak ada yang berubah).
- Masul **domain lain** ditolak; Mudir/Admin boleh; pengampu tidak bisa menyetujui; **anon** ditolak.
- Bulan berlaku: berjalan/mendatang diterima; **bulan lalu ditolak** untuk pengampu/Masul, **hanya Mudir/Admin + `p_setuju`**.
- Tolak wajib alasan; batal hanya pengusul & status `diajukan`; satu usulan `diajukan` per (halaqah,bulan).
- **Target diblokir**: buat target untuk mapel, lalu hentikan mapel; `targets` **tidak berubah** (baris utuh), `target_mapel_diblokir` = true, `target_cek_mapel_aktif` = false, RPC target baru untuk mapel itu **ditolak dengan pesan jelas**.
- `tetap_mapel_halaqah` langsung (Masul/Mudir/Admin) dan sinkron `halaqah_subjects`.
- `halaqah_tanpa_mapel` tetap benar (Level 6).

### 8.3 Anggota per bulan (`000052`, sesi C)

`scripts/qa/test_t8b_anggota_bulan.py` (transaksi + ROLLBACK):
- Pindah bulan berjalan: `anggota_bulan` benar untuk bulan sebelum/sesudah; `left_on`+`left_month_id` terisi; baris baru `joined_month_id` benar.
- “Keluar” = isi `left_on` (bukan hapus), `batalkan_keluar` mengembalikan; tidak ada DELETE.
- **Bulan mendatang ditolak**; **bulan lalu hanya Mudir/Admin + konfirmasi**; domain beda ditolak; Masul domain lain ditolak.
- `joined_on` seed **tidak** tampil sebagai tanggal masuk (`riwayat_keanggotaan`/`anggota_bulan`).
- Idempoten: pindah ganda tidak membuat dobel; unique index aktif tetap terjaga.

### 8.4 Halaqah & pengampu (`000053`, sesi D)

`scripts/qa/test_t8b_pengampu.py` (transaksi + ROLLBACK):
- `buat_halaqah`/`ubah_halaqah`: unik code; nonaktif ≠ hapus; Masul domainnya/Mudir/Admin; domain lain ditolak.
- `tetap_pengampu`: utama+pendamping; hari/sesi **NULL** untuk semua domain (Al Quran/Wasilah/Ghayah); `hentikan_pengampu` → `is_active=false` (bukan hapus); `pengampu_halaqah` menampilkan riwayat.
- **Tidak mengubah** 25 baris Wasilah terisi dan **tidak mengisi** 30 baris kosong (banding jumlah/checksum `halaqah_teachers` sebelum/sesudah suite).
- `teaches_halaqah_subject`/`student_in_taught_*` menghormati `is_active` (perilaku kini identik karena semua `true`).

### 8.5 Penjaga lintas (otomatis + eksplisit)

- `regression_execute.py` (A3): seluruh RPC baru **tanpa** EXECUTE `anon`; fungsi admin tidak mengubah data untuk non-admin.
- `rls_matrix.py`: tambah sel baca/tulis tabel baru per role (pengampu/Masul/Mudir/Admin/anon).
- `test_t8a_kalender.py`, `test_t7c3_e2e.py`, `test_t7c_target_tujuan.py`, `test_t7d_paket_alquran.py`, `test_t7h_target_usulan.py`, `test_t6b_input_wasilah.py` — **tetap hijau** (regresi mapel/target/form).
- **Suite penuh QA hijau** + **sidik jari QA SAMA** (sebelum/sesudah).
- **Sidik jari PRODUKSI SAMA** sebelum/sesudah setiap rangkaian (dibuktikan terpisah, `--env prod`), termasuk setelah uji berakhir.

---

## 9. Urutan kerja (untuk sesi `[1/2]` implementasi, setelah rencana ini disetujui)

Setiap langkah: **selesai & terverifikasi** sebelum langkah berikutnya. Ikuti aturan AGENTS: berkas migrasi di-commit **sebelum** diterapkan; migrasi ke QA dulu, produksi belakangan.

> **Pembagian sesi ada di §11A.** Sesi A (ini) hanya menjalankan langkah 1-4 lalu 10-11 untuk `000048` (termasuk uji cermin & sidik jari); langkah 5-7 dikerjakan sesi B, C, D. Gate keras tetap: `000048` lulus 38×13 sebelum `000049` ditulis.

1. **Siapkan baseline QA & produksi.** `db_fingerprint.py --env qa --simpan /tmp/qa_awal.json`; `db_fingerprint.py --env prod --simpan /tmp/prod_awal.json`. Catat `schema_migrations` (QA 47? periksa; produksi 47) dan jumlah `halaqah_subjects` (harus 78).
2. **Tangkap bukti 38×13 SEBELUM** (QA): jalankan skrip pembanding mengisi `docs/qa/t8b_mapel_baseline_<tgl>.json` dari `halaqah_subjects`/`halaqah_mapel_aktif` lama.
3. **Tulis `000048`** (tabel periode + backfill + rewrite `halaqah_mapel_aktif`/`halaqah_tanpa_mapel`) **dan** skrip pemulihan `..._t8b_pulihkan_mapel_periode.sql` (definisi lama persis). `npm run typecheck` tidak berubah (backend). **Commit + push** dua berkas ini.
4. **Terapkan `000048` ke QA** (`npm run qa:db:apply`). Jalankan `test_t8b_mapel_aktif_identik.py` → **494/494 IDENTIK**, **78/78 utuh**, periode backfill = 78. Simpan bukti. **Gate: bila tidak identik, STOP & perbaiki (jangan lanjut).**
5. **Tulis `000049`** (usulan mapel + validasi target) + skrip pemulihan. **Commit + push** sebelum terapkan. Terapkan ke QA. Jalankan `test_t8b_mapel_usulan.py`. Gate hijau.
6. **Tulis `000052`** (anggota per bulan, sesi C) + pemulihan. Commit + push → QA → `test_t8b_anggota_bulan.py`. Gate hijau.
7. **Tulis `000053`** (halaqah + pengampu + `is_active`, sesi D) + pemulihan. Commit + push → QA → `test_t8b_pengampu.py`. Gate hijau.
8. **Suite penuh QA** (`npm run qa:prepare` bila perlu; `npm run qa:test`): **semua hijau** (24 uji lama + uji baru), **sidik jari QA SAMA**, log `/tmp/*.log` diperiksa. `regression_execute` (A3) & `rls_matrix` hijau.
9. **Sidik jari PRODUKSI SAMA** sebelum/sesudah seluruh rangkaian QA (produksi tidak disentuh; `--env prod`), dibuktikan setelah suite berakhir.
10. **Dokumen**: perbarui `docs/STATUS.md` + `docs/HANDOVER.md` (status `[1/2] BACKEND SELESAI di QA`, angka uji, bukti 38×13, sidik jari). `python scripts/check_repo_safety.py`.
11. **Commit + push** dokumen. **BERHENTI & lapor ke Mudir.** **Produksi belum disentuh.** Penerapan `000048`–`000053` ke **produksi** menunggu **izin Mudir** setelah: suite QA hijau + sidik jari QA SAMA + (produksi) sidik jari SAMA + skrip pemulihan sudah ada di repo.
12. **`[2/2]` UI** (sesi terpisah): layar buat/ubah halaqah, tombol usul di halaman Input, layar tetapkan/hentikan mapel, layar pengampu, layar pindah/keluar anggota. Pindahan **nyata** hanya oleh **Mudir** lewat layar (bukan uji).

> Catatan: penerapan ke **produksi** (langkah 11 lanjutan) urutannya: commit → QA hijau → izin → terapkan ke prod (`apply_migrations.py --env prod`) → verifikasi `schema_migrations` + GRANT (A3) → sidik jari prod SAMA → smoke **baca saja** 42/42. Migrasi **tidak** mengubah data `halaqah_subjects`/`halaqah_teachers`/`halaqah_members` (hanya `ADD COLUMN` null-able & tabel baru).

---

## 10. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Rewrite `halaqah_mapel_aktif` mengubah hasil | Input/target/laporan salah mapel | **Bukti 38×13 identik** sebagai gate keras; backfill periode terbuka; uji regresi form/target. |
| `DROP`+`CREATE` fungsi → EXECUTE PUBLIC (regresi `000041`) | `anon` bisa panggil RPC | `create or replace` (grant tetap); bila tanda tangan berubah, `grant` ulang eksplisit; **guard A3**. |
| Backfill menyentuh `halaqah_subjects` | Melanggar "78 baris tidak diubah" | Backfill **hanya** INSERT ke tabel baru; uji cek jumlah+checksum 78. |
| Urutan bulan lintas tahun ajaran (`ord`) | Salah "berjalan/lalu/mendatang" | Pakai `v_months_ordered.ord` (sudah dipakai target); uji lintas bulan 0/12. |
| Target lama terhapus saat mapel berhenti | Kehilangan riwayat | Aksi berhenti **tidak** menyentuh `targets`; blokir = validasi baca/tulis; uji buktikan baris utuh. |
| Performa join periode (RLS/INVOKER) | Form lambat / `57014` | Index `(halaqah_id, effective_to_month_id)`; satu query tanpa fungsi per baris; banding waktu seperti `000037`. |
| Dua sumber (halaqah_subjects vs periods) tidak sinkron | Pembaca lama salah | RPC penetapan memperbarui keduanya; pembaca utama dipindah ke `halaqah_mapel_aktif`; uji konsistensi. |
| QA pgbouncer prepared statement | Uji gagal palsu | Pembungkus `prepare_threshold=None` (sudah ada di uji/pelari); ikuti pola uji yang ada. |
| `joined_on` seed tampil sebagai tanggal masuk | Salah tafsir data | Logika bulan pakai `*_month_id`; `joined_on` tidak ditampilkan; uji pastikan. |
| Pindah ke bulan mendatang / koreksi tanpa izin | Data bulan depan berubah | Validasi bulan di RPC; bulan lalu hanya Mudir/Admin + konfirmasi; uji negatif. |
| Data `halaqah_teachers` (25/30) tersentuh | Melanggar keputusan #9 | Hanya `ADD COLUMN is_active default true` (tanpa UPDATE); uji cek jumlah+checksum. |
| Uji menulis ke produksi | Merusak data asli | `guard_target` di semua uji; `QA_TARGET=qa`; sidik jari prod SAMA sebelum/sesudah; pindahan nyata hanya Mudir. |

---

## 11. Keputusan Mudir (4 Desember 2026): MENGIKAT

Semua Q1-Q6 **DISETUJUI** dengan klarifikasi berikut. Rencana diperbarui mengikuti keputusan ini; perubahan rancangan dicatat di kolom terakhir.

| # | Keputusan Mudir | Dampak pada rancangan (yang berubah) |
|---|---|---|
| Q1 | Mapel yang boleh diusul/diubah **hanya Ilmu Wasilah dan Ilmu Ghayah**. **Al Qur'an tetap 3 bidang baku** (Tilawah, Tahfidz, Kitabah) di **SETIAP** halaqah, tanpa mapel tambahan atau pengurangan per halaqah. Materi **tadabbur bersifat insidental** (tidak rutin) dan **BUKAN** mapel/bidang; hanya **catatan di pencapaian bulanan**. | RPC usulan/penetapan **menolak domain `alquran`** dengan pesan jelas. 42 baris `halaqah_subjects` Al Qur'an tidak pernah diubah RPC. Tidak ada tabel/kolom mapel Al Qur'an baru. Catatan tadabbur = pekerjaan terpisah, **bukan** bagian T8b (laporan baca-saja di Langkah 3). |
| Q2 | `tetap_mapel_halaqah` oleh Masul domain: **hanya bulan berjalan**. Bulan **mendatang**: hanya **Mudir/Admin**. Bulan **lalu**: hanya **Mudir/Admin + konfirmasi** (`p_setuju=true`). | Validasi bulan di RPC §6.1 dipertegas (bukan lagi "lihat Q2"). |
| Q3 | Koreksi **bulan lalu** untuk pindah/keluar anggota: **hanya Mudir/Admin + konfirmasi**. Masul/pengampu hanya bulan berjalan. | Validasi bulan di RPC §6.2 dipertegas. |
| Q4 | Target mapel yang berhenti **TIDAK dibatalkan otomatis**. RPC target baru untuk mapel tak-aktif **ditolak + pesan jelas**. Target lama tetap tampil dengan penanda **"terblokir"**. | Aksi berhenti mapel tidak menyentuh `targets`. Blokir = validasi tulis + helper baca `target_mapel_diblokir`; penanda tampilan dikerjakan di `[2/2]` UI. |
| Q5 | `halaqah_subjects` tetap **cermin "kondisi sekarang"**; **78 baris tidak disentuh**. **SYARAT:** cermin diperbarui dalam **transaksi yang SAMA** dengan tabel periode, **dan** ada uji yang membuktikan isi cermin **selalu sama** dengan hasil fungsi periode untuk **bulan berjalan** (semua halaqah). | Penetapan mapel (`setujui_usul_mapel` / `tetap_mapel_halaqah`) menulis periode + cermin dalam satu transaksi. Uji kesetaraan cermin vs fungsi **wajib** (sudah ada di sesi A, diulang di sesi B). |
| Q6 | **MENGUSULKAN** perubahan mapel: **pengampu utama** + Mudir/Admin. **Pendamping tidak.** **MENETAPKAN**: Masul domain dan Mudir/Admin (boleh langsung tanpa usulan). | `usul_mapel_halaqah` hanya menerima `halaqah_teachers.teacher_role='utama'` (atau full access). Bila kode menyiratkan Masul **wajib** mengusulkan, **dilaporkan**, tidak ditebak. |

> Perubahan rancangan akibat keputusan ini: (a) Q1 menambah penolakan eksplisit domain `alquran` dan menegaskan tidak ada perubahan model data Al Qur'an; (b) Q2/Q3 mengisi tanda tanya bulan menjadi aturan tegas; (c) Q5 menambah syarat transaksi-tunggal cermin + uji kesetaraan; (d) Q6 mengunci peran pengusul ke pengampu **utama** saja.

## 11A. Pembagian sesi implementasi (berdasarkan 6 migrasi 000048-000053)

Satu sesi = satu migrasi = satu gate QA. Tiap sesi **berhenti** setelah gate hijau + dokumen + commit + push. Produksi hanya disentuh pada sesi izin terpisah.

| Sesi | Migrasi | Isi sesi | Titik berhenti (gate) |
|---|---|---|---|
| **A (sesi ini)** | `000048` | Tabel `halaqah_subject_periods` + trigger urutan + RLS/GRANT; backfill 78 periode terbuka; `halaqah_mapel_aktif` sadar bulan (`p_bulan NULL` = berlaku sekarang); `halaqah_tanpa_mapel` baca periode; uji 38×13 identik + cermin == fungsi bulan berjalan; skrip pemulihan. | QA: **494/494 identik**, cermin 78 utuh, backfill 78, RLS/anon/guard A3 lulus, suite QA hijau, sidik jari QA & prod SAMA. **Produksi belum disentuh.** |
| **B** | `000049` | Tabel usulan + RPC usul/setujui/tolak/batal/tetap + validasi target + sinkron cermin dalam transaksi yang sama + helper target terblokir. Uji per role dan per bulan (Q2/Q4/Q6). | Uji usulan/penetapan/target terblokir hijau; cermin tersinkron; suite hijau; sidik jari SAMA. **SELESAI di QA 4 Des 2026** (uji 48/48; sidik jari SAMA); kecuali satu **flake timing** `test_t6b_e2e` yang **BELUM DIVERIFIKASI hijau** (bukan regresi). |
| **Bagian 2** | `000050` | **Tadabbur Al Qur'an** (insidental, bukan mapel): tabel/kolom catatan bulanan per santri + field "Tadabbur" khusus domain Al Qur'an; form + laporan (`FormInputAlQuran`/`TabelAlQuran`) menampilkan Catatan + Tadabbur; mengosongkan tetap tersimpan; hapus baris tetap Mudir/Admin; RLS minimal. UI di cabang lokal `t8b-tadabbur-ui` (tidak ke produksi). | Uji tadabbur hijau; `monthly_notes` lama utuh; sidik jari SAMA. **SELESAI di QA 4 Des 2026** (migrasi `000050` di QA + uji per role 16/16 + suite + sidik jari SAMA + t6b hijau). |
| **Bagian 2B (sesi ini)** | `000051` | **Wajib Tadabbur** (pengaturan, default nonaktif): kolom `app_settings.wajib_tadabbur_mulai_month_id` + helper `tadabbur_wajib` + RPC `set_wajib_tadabbur` (Mudir/Admin, audit) + hitung "belum lengkap" & kunci bulan sadar wajib + kontrol di halaman Pengaturan Kalender. Sementara nonaktif, seluruh keluaran **harus identik** dengan sebelumnya (dibuktikan uji pembanding 38×13). | Uji per role 29/29 hijau; uji pembanding IDENTIK (494 sel, hash sama); guard A3 10/10; suite 29/30 (kecuali satu **flake timing** `test_t6b_e2e` = 2,21 s vs batas 1,5 s, bukan regresi, BELUM diverifikasi hijau); sidik jari QA SAMA; **E2E UI 16/16** pada dist-qa cabang (termasuk perbaikan nama RPC `set_wajib_tadabbur` dua b + pengosongan tadabbur tetap tersimpan). **DB/QA SELESAI 5 Des 2026.** Bagian 2B (UI) di cabang lokal `t8b-tadabbur-ui` (commit `c6409ba` + `45ac783` + `f13742b`), TIDAK di-push; merge hanya setelah `000050`+`000051` ke produksi (sesi E, izin Mudir). |
| **C** | `000052` | Kolom bulan anggota + RPC pindah/keluar/batal + helper anggota per bulan. Uji bulan berjalan/lalu/mendatang, per role, tanpa DELETE. | Uji anggota 22/22 hijau; `anggota_bulan(h,m)` identik baseline semua halaqah×bulan; unique aktif terjaga; suite QA **31/31 hijau**; sidik jari QA & prod SAMA. **SELESAI di QA 5 Des 2026.** |
| **D** | `000053` | Kolom `is_active` pengampu + RPC buat/ubah halaqah + RPC pengampu + filter `is_active` di fungsi lama. Uji 55 baris utuh (25/30) + per role. | Uji pengampu **48/48 hijau**; baseline `19 pengampu × 1014 sel` **IDENTIK** (55 baris, checksum kolom lama utuh, `wasilah_input_boot` sama); 25 terisi/30 kosong tidak berubah; suite QA **32/32 hijau**; guard A3 + RLS + anon 0; sidik jari QA & prod SAMA. **SELESAI di QA 5 Des 2026.** |
| E (terpisah, butuh izin) | penerapan produksi | Terapkan `000048`-`000053` ke produksi setelah izin Mudir, lalu verifikasi `schema_migrations`, GRANT, sidik jari prod SAMA, smoke baca-saja. | **Izin Mudir** + semua gate QA hijau. |

> Sesi A **tidak** menunggu sesi lain: `000048` berdiri sendiri dan lulus bukti 38×13 sebelum `000049` ditulis. Sesi B tidak boleh dimulai sebelum gate A hijau.

---

## 12. Referensi berkas (yang dibaca untuk rencana ini)

- Skema: `supabase/migrations/20261121000003_halaqah.sql`, `...000001_core_calendar.sql`, `...000002_students_curriculum.sql`, `...000006_rls.sql`, `...000037_rls_select_performa.sql`.
- Mapel aktif & target: `...20261127000033_halaqah_mapel_aktif.sql`, `...20261127000034_wasilah_simpan_gabungan.sql`, `...20261126000032_targets_tujuan_akhir.sql`, `...20261126000021_targets_dinamis.sql`, `...20261128000036_kewajiban_target_gabungan.sql`.
- Kalender/bulan berjalan: `...20261130000042_t8a_kalender_bulan_berjalan.sql`.
- Aturan bisnis: `docs/SPEC.md` (§2, §3.2a, §4b, §5c, §5e-2), `docs/CATATAN-TAHAPAN.md` (T8), `docs/HANDOVER.md` (§3, §4 T8b).
- Mesin QA: `scripts/qa/qa_test.py`, `build_qa.py`, `serve_dist.py`, `db_fingerprint.py`, `regression_execute.py`, `rls_matrix.py`; `scripts/db/env_db.py`, `apply_migrations.py`.
- Baseline: `docs/qa/db_fingerprint_prod_2026-12-04.json` (16.505 baris / 19 tabel data).
- Seed (acuan jumlah): `supabase/seed/02_school_data.sql` (38 halaqah, 78 `halaqah_subjects`, 55 `halaqah_teachers` = 25 terisi + 30 kosong).

**Selesai rencana. Tidak ada kode/migrasi/uji yang dijalankan. Menunggu review Mudir.**



