# STATUS - kondisi nyata proyek KUSAFA

**Sumber kebenaran status.** Diperbarui: **5 Desember 2026, T8b [1/2] SESI D (migrasi 000053: pengampu per
mapel, hari/sesi, halaqah) SELESAI di QA (produksi TIDAK disentuh)**. Migrasi `000053` (kolom
`halaqah_teachers.is_active` untuk riwayat pengampu, filter `is_active` pada fungsi hak pengampu, trigger
audit `catat_perubahan_halaqah`, RPC `buat_halaqah`/`ubah_halaqah` + `tetap_pengampu`/`hentikan_pengampu`)
**hanya diterapkan ke QA** (`schema_migrations` QA kini **53**). Uji per role `test_t8b_pengampu.py` **48/48
LULUS**; bukti identik baseline `t8b_pengampu_baseline_2026-12-05.json` (19 pengampu × 1014 sel, 55 baris,
checksum kolom lama utuh, fungsi baca pengampu sama); guard A3 **LULUS** (`regression_execute.py`);
**suite QA penuh 32/32 LULUS**; sidik jari QA **SAMA 16.512 / 20** dan produksi **SAMA 16.505 / 20**.
Sebelumnya **T8b [1/2] SESI C** (anggota halaqah per bulan, `000052`, QA saja),
lalu pembenahan pasca mati listrik (0A-0E), lalu **T8b [1/2] BAGIAN 2B** (wajib tadabbur, QA saja),
lalu **BAGIAN 2**, **2aq**, **2ap** (SESI B), **2ao** (SESI A), lalu **T9 SELESAI**. Uji per role `test_t8b_wajib_tadabbur.py` **29/29 LULUS**;
uji pembanding `test_t8b_belum_identik.py` **IDENTIK** (494 sel / 39 baris, hash sama, setting NULL)
membuktikan kotak "belum lengkap" & matriks TIDAK berubah saat nonaktif. Guard A3
`regression_execute.py` **10/10**. Suite QA **29/30**: satu **flake timing** `test_t6b_e2e` langkah
"halaman siap" wasilah **2,21 s** vs batas 1,5 s (baseline 1,40 s; bukan regresi; BELUM diverifikasi
hijau). Sidik jari QA **SAMA 16.512 / 20** dan produksi **SAMA 16.505 / 20** (identik baseline
2026-12-04). UI Bagian 2B di cabang lokal `t8b-tadabbur-ui` (commit `c6409ba`), **TIDAK di-push**.
Sebelumnya **T8b [1/2] BAGIAN 2** (bagian **2aq**), lalu **SESI B** (**2ap**), lalu **SESI A** (**2ao**), lalu **T9
SELESAI**. Satu komponen bersama `src/components/DialogDasar.tsx` (portal ke `<body>`, footer
aksi tetap + safe-area, `z-50` di atas bilah bawah `z-30`) dipakai oleh **12 komponen dialog/halaman** — bug
dialog "Ganti bulan berjalan" tertutup bilah menu di HP **DIPERBAIKI**. Uji baru `test_t9_dialog_aman.py`:
**36/36 LULUS** untuk 9 dialog pada 360 px dan 1280 px. **Suite QA 24/24 LULUS**. Sidik jari: produksi
**SAMA 16.505 / 19, change_log 4.063 / maks 6008** dan QA **SAMA 16.512 / 19** sebelum & sesudah seluruh
rangkaian. Koreksi penting: `qa_test.py` kini membandingkan sidik jari **QA** (`--env qa`); sebelumnya tanpa
`--env` ia membandingkan sidik jari **PRODUKSI** (bug pelari, bukan kebocoran data). Rincian bagian 2an.

### 0. Pembenahan pasca mati listrik (5 Desember 2026)

| Butir | Hasil | Bukti |
|---|---|---|
| 0A. ZIP cadangan 2026-12-03 | **DITEMUKAN utuh di OneDrive** (bukan placeholder; sudah terunduh): jalur `~/Library/CloudStorage/OneDrive-Personal/Backup Kusafa-APP/backup-produksi-2026-12-03.zip`, ukuran **443.692 byte** ✓, sha256 **ef7df067...f4b1c** ✓ (cocok nilai acuan). Tidak perlu ZIP pengganti | `shasum -a 256`; `ls -l` |
| 0B. Salinan ke OneDrive | Bundle `t8b-tadabbur-ui-main-2026-12-05.bundle` **DISALIN** (bukan dipindah) ke `Backup Kusafa-APP/`; sha256 salinan **7e7b48b9...68b79** ✓ cocok aslinya. ZIP tidak disalin ulang (sudah ada di sana) | `shasum -a 256` salinan |
| 0C. Baseline sidik jari QA | **DIBUAT ULANG** setelah mati listrik: `docs/qa/db_fingerprint_qa_t8b2b_2026-12-05.json` = **16.512 baris / 19 tabel data** + change_log; migrasi QA = **51**. Catatan: bukti sedikit lebih lemah daripada baseline yang diambil sesaat setelah uji (kondisi QA direkam ulang, bukan dibekukan saat uji) | berkas baseline; `db_fingerprint --env qa` |
| 0D. Commit lepas (git fsck) | `800dbef` (stash "t5c-wip", 24 Nov), `d652676` (stash "t7e-verify", 30 Nov), `7fbd48e` (stash "t7e-wip", 30 Nov) — semuanya **stash WIP lama**; isinya sudah terserap/digantikan evolusi berikutnya di main (file-file itu terus berubah di commit resmi setelah tanggal stash). fsck juga menemukan `32ed8cf` (T7c3b, sudah ada di main) dan `f56fcc4` (commit awal, sudah ada). **Tidak ada pekerjaan yang hilang.** Tidak di-gc, tidak dihapus | `git fsck --lost-found`; `git show --stat`; `git diff <commit> main` |
| 0E. Cabang | Pindah ke `main` (working tree bersih, `up to date with origin/main`); cabang `t8b-tadabbur-ui` tidak diubah | `git switch main` |
| Sidik jari produksi | **SAMA** dengan baseline `db_fingerprint_prod_2026-12-04.json` (16.505 / 19 tabel, change_log 4.065 / maks 6.010) sebelum kerja apa pun | `db_fingerprint --env prod --banding` |

### 2c. T8b [1/2] SESI C: anggota halaqah per bulan (QA saja; produksi tidak disentuh), 5 Desember 2026

| Butir | Hasil | Bukti |
|---|---|---|
| 1. Migrasi `000052` + pemulihan | Ditulis + di-commit **sebelum** diterapkan; diterapkan **hanya QA** (`schema_migrations` QA kini **52**). Kolom `joined_month_id`/`left_month_id`, trigger `halaqah_members_satu_aktif`, helper `anggota_boleh_ubah`, RPC `pindah_santri`/`keluar_anggota`/`batalkan_keluar`/`anggota_bulan`/`riwayat_keanggotaan`, `mapel_tuntas`+`input_alquran_data`+`wasilah_input_form`+`wasilah_simpan_gabungan` sadar bulan | `supabase/migrations/20261205000052_t8b_anggota_bulan.sql`; `scripts/db/fixes/2026-12-05_t8b_pulihkan_anggota_bulan.sql` |
| 2. Baseline pembanding (1B) | **DIBUAT SEBELUM migrasi**: anggota aktif per halaqah (38 halaqah, 324 baris) + `mapel_tuntas` semua halaqah×mapel×bulan (1014 sel, hash `82393a5ba479fc1197c79ddd8921c072`) | `docs/qa/t8b_anggota_baseline_2026-12-05.json` |
| 3. Identik setelah migrasi (1D) | `anggota_bulan(h,m)` == baseline untuk **semua halaqah × 13 bulan**; `mapel_tuntas` hash **SAMA**; 324 baris & checksum kolom lama utuh; backfill no-op (0 riwayat pindah) | uji verifikasi; `--banding` |
| 4. RLS/GRANT/anon/A3 | RLS `halaqah_members` aktif; semua fungsi baru: `anon` EXECUTE **False**, `authenticated`/`service_role` **True**; guard A3 **10/10 PASS** | query katalog; `/tmp/guard_a3.log` |
| 5. Uji per role (1E) | **22/22 LULUS**: Masul domain BOLEH / domain lain DITOLAK; Musyrif/Mudarris/anon DITOLAK; Mudir/Admin BOLEH; bulan lalu hanya Mudir-Admin+konfirmasi; mendatang DITOLAK semua; pindah (baris lama left terisi, baru joined, bulan lama masih di halaqah lama); capaian lama tetap; keluar+batal pulih; trigger duplikat DITOLAK; atomik | `scripts/qa/test_t8b_anggota_bulan.py` |
| 6. Suite QA penuh (1F) | **31/31 LULUS**. Catatan jujur: percobaan pertama **8 E2E GAGAL** karena **server dist-qa `127.0.0.1:4173` mati di tengah suite** (`net::ERR_CONNECTION_REFUSED`; 3 E2E awal LULUS); bukan regresi (migrasi murni DB). Ulang bersih (port kosong) = **31/31**, sidik jari QA **SAMA** | `/tmp/qa_suite_c.log`, `/tmp/qa_suite_c2.log` |
| 7. Sidik jari | QA **SAMA 16.512 / 20** (dibanding pasca-migrasi; selisih vs baseline hanya checksum `halaqah_members` karena 2 kolom baru, baris tetap 324); produksi **SAMA 16.505 / 20** | `--env qa/prod --banding` |
| 8. Perbaikan ditemukan uji | `pindah_santri` mencari keanggotaan di **domain halaqah tujuan** (sebelumnya `order by id limit 1` bisa salah domain) | commit `b216aa4` |

### 2d. T8b [1/2] SESI D: pengampu per mapel, hari/sesi, halaqah (QA saja; produksi tidak disentuh), 5 Desember 2026

| Butir | Hasil | Bukti |
|---|---|---|
| 1. Migrasi `000053` + pemulihan | Ditulis + di-commit **sebelum** diterapkan (commit `7bae077`); diterapkan **hanya QA** (`schema_migrations` QA kini **53**). Kolom `halaqah_teachers.is_active` (default true, 55 baris lama TIDAK berubah), filter `is_active` pada `teaches_halaqah_subject`/`student_in_taught_halaqah`/`student_in_taught_domain`/`pengampu_utama_halaqah`/`wasilah_input_boot`, trigger audit `catat_perubahan_halaqah` (halaqahs/members/teachers/subjects), RPC `buat_halaqah`/`ubah_halaqah`/`pengampu_boleh_ubah`/`tetap_pengampu`/`hentikan_pengampu`/`pengampu_halaqah`; hari/sesi boleh NULL semua domain; tanpa DELETE (nonaktif = `is_active=false`) | `supabase/migrations/20261205000053_t8b_halaqah_pengampu.sql`; `scripts/db/fixes/2026-12-05_t8b_pulihkan_pengampu.sql` (valid: semua statement OK diuji dlm transaksi + rollback) |
| 2. Baseline pembanding | **DIBUAT SEBELUM migrasi**: matriks akses 19 pengampu × 1014 sel mapel + `pengampu_utama_halaqah` + akses santri (hash) + `form_boleh`; 55 baris `halaqah_teachers`, checksum kolom lama `40c27364cf8a...`; `wasilah_input_boot` hash `f9ed0845...`/`ec219e60...` | `docs/qa/t8b_pengampu_baseline_2026-12-05.json` |
| 3. Identik setelah migrasi | **IDENTIK** (19 pengampu, 1014 sel mapel, 55 baris, checksum kolom lama utuh, `wasilah_input_boot` sama); semua baris lama `is_active=true` → keluaran fungsi hak TIDAK berubah | `--banding` (skrip `t8b_pengampu_baseline.py`) |
| 4. RLS/GRANT/anon/A3 | RLS `halaqah_teachers` aktif; 6 RPC baru GRANT `authenticated`+`service_role`, **anon 0**; `regression_execute.py` (guard A3) **LULUS**; RPC baru ditolak anon (uji A8/E5/E17) | query katalog; `/tmp/qa_test_sesiD.log` |
| 5. Uji per role | **48/48 LULUS**: Masul domain BOLEH; Masul domain lain/pengampu/Musyrif/Mudarris/anon DITOLAK; Mudir/Admin BOLEH; utama+pendamping; hari/sesi NULL diterima & nilai tak valid ditolak; ganti utama → baris lama `is_active=false` (riwayat, bukan DELETE) & pengusul ikut utama baru; mapel tak aktif ditolak; buat/ubah halaqah & nonaktif hanya Masul domain+Mudir/Admin; audit `change_log`; atomik; akses input pengampu mengikuti `is_active` | `scripts/qa/test_t8b_pengampu.py` |
| 6. Suite QA penuh | **32/32 LULUS** (31 sesi C + `test_t8b_pengampu`); sidik jari QA sebelum/sesudah **SAMA 16.512 / 20** | `/tmp/qa_test_sesiD.log` |
| 7. Sidik jari | QA **16.512 / 20**; selisih vs baseline t8b2b hanya **checksum** `halaqah_members` (2 kolom 000052) & `halaqah_teachers` (kolom `is_active` 000053); baris tetap 324 & 55. Produksi **SAMA 16.505 / 20** | `--env qa/prod --banding` |
| 8. Pemulihan | Skrip `2026-12-05_t8b_pulihkan_pengampu.sql` (definisi lama diekstrak 000006/000049/000033; idempoten) diuji dalam transaksi QA → SQL OK, rollback OK, QA tidak berubah | `/tmp` (uji transaksi) |

### 2ao. T8b [1/2] SESI A: periode mapel per halaqah (QA saja; produksi tidak disentuh), 4 Desember 2026

| Butir | Hasil | Bukti |
|---|---|---|
| 1. Keputusan Mudir Q1-Q6 | **DISETUJUI** (Q1 mapel hanya Wasilah/Ghayah, Al Qur'an 3 bidang baku; Q2/Q3 batas bulan; Q4 target terblokir tanpa batal; Q5 cermin + uji; Q6 pengampu utama mengusulkan). Rencana diperbarui §11 + pembagian sesi §11A | `docs/qa/T8B-RENCANA-1-2.md`; commit `e4f68f6` |
| 2. Migrasi `000048` + pemulihan | Ditulis + di-commit **sebelum** diterapkan (commit `16d0f83`); diterapkan **hanya QA** (`schema_migrations` QA kini **48**) | `supabase/migrations/20261204000048_t8b_mapel_periode.sql`; `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql`; `/tmp/t8b_apply_qa.log` |
| 3. Bukti 38x13 (+NULL) | **532/532 sel IDENTIK** (hash per sel + gabungan); baseline diambil **sebelum** migrasi | `docs/qa/t8b_mapel_baseline_2026-12-04.json`; `test_t8b_mapel_aktif_identik.py` |
| 4. `halaqah_subjects` utuh (Q5) | **78 baris**, checksum **tidak berubah** (`6e10599a...`); cermin == fungsi bulan berjalan **0 selisih** (semua 38 halaqah) | uji identik (LULUS) |
| 5. Backfill periode | **78 baris terbuka**, unik per (halaqah, mapel), ulang backfill **idempoten** | uji identik (LULUS) |
| 6. RLS/GRANT/anon + trigger | RLS aktif; authenticated SELECT, anon **ditolak** (tabel + fungsi); staf **tidak** bisa tulis langsung (RLS); trigger menolak `from > to`. **Guard A3 10/10 PASS** | `test_t8b_mapel_periode_roles.py` (24/24); `regression_execute.py` |
| 7. Suite QA + sidik jari | **26/26 LULUS**; QA **SAMA 16.512 / 19** (banding baseline sebelum migrasi); produksi **SAMA 16.505 / 19** | `/tmp/t8b_qa_test2.log`; `db_fingerprint --env qa/prod --banding` |
| 8. Catatan flaky | Run suite pertama: `test_t7c3_e2e` langkah **8b** gagal sekali (UI timing); **retry tunggal LULUS**; run ulang suite penuh **26/26**. `/target/wasilah` membaca `targets` langsung, tidak menyentuh fungsi yang diubah | `/tmp/test_t7c3_e2e.log`; `/tmp/t8b_t7c3e2e_retry2.log`; `/tmp/t8b_qa_test2.log` |
| 9. Batas sidik jari | `db_fingerprint.py` memakai daftar tabel tetap; `halaqah_subject_periods` **belum** masuk daftar (produksi belum punya tabel). Integritas tabel baru dibuktikan uji khusus (78 baris/checksum). **Saran:** masukkan ke daftar saat migrasi diterapkan ke produksi | `scripts/qa/db_fingerprint.py` |

Catatan: **produksi tidak disentuh** (hanya baca; fingerprint SAMA). Sesi A **tidak** menerapkan ke produksi.
Migrasi `000052`-`000053` belum ditulis (sesi C-D). Bagian 2B wajib tadabbur menulis `000051`.

### 2ap. T8b [1/2] SESI B: usulan & penetapan mapel halaqah (QA saja; produksi tidak disentuh), 4 Desember 2026

| Butir | Hasil | Bukti |
|---|---|---|
| 1. Migrasi `000049` + pemulihan | Ditulis + di-commit **sebelum** diterapkan (commit `c4785bc`); diterapkan **hanya QA** (`schema_migrations` QA kini **49**). Trigger target diperhalus (pesan "dihentikan" vs "tidak ditetapkan") di commit `8387ea5` | `supabase/migrations/20261204000049_t8b_mapel_usulan.sql`; `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_usulan.sql` |
| 2. Uji role & aturan | **48/48 LULUS**: matriks role (pengampu UTAMA+Mudir/Admin mengusulkan; Masul menetapkan/tetap; Masul domain lain & pengampu tidak bisa setujui/tetap; anon ditolak); bulan {berjalan,mendatang} diterima, bulan lalu hanya Mudir/Admin+`p_setuju`; atomik (kegagalan setelah terapkan tidak menyisakan perubahan; setujui ganda tidak dobel); tolak wajib alasan; batal hanya pengusul & `diajukan`; satu usulan `diajukan` per (halaqah,bulan) | `scripts/qa/test_t8b_mapel_usulan.py`; `/tmp/t8b_usulan.log` |
| 3. Sinkron cermin (Q5) | Cermin `halaqah_subjects` == fungsi periode **bulan berjalan** (0 selisih) sebelum & sesudah penetapan; `halaqah_subject_periods` berubah mulai bulan X (X-1 tetap lama) | uji `test_t8b_mapel_usulan.py` |
| 4. Target terblokir (Q4) | Hentikan mapel → **target lama UTUH** (status+butir+halaqah), `target_cek_mapel_aktif`=false, `target_mapel_diblokir`=true, RPC target baru **ditolak jelas**; mapel aktif tetap boleh | uji `test_t8b_mapel_usulan.py` (blok E) |
| 5. `halaqah_mapel_aktif` tak berubah | **532/532 sel IDENTIK** (38×13+NULL) tetap hijau setelah `000049` | `test_t8b_mapel_aktif_identik.py`; `/tmp/t8b_identik.log` |
| 6. Suite QA | **26/27 LULUS**. Satu **flake timing** `test_t6b_e2e` ("halaman siap < 1,5 s", terukur 2,3-3,9 s) yang **juga gagal saat sendiri** (bukan regresi; halaman Input tidak menyentuh RPC baru; `setujui_target_halaqah` hanya UPDATE sehingga tak kena trigger). **BELUM DIVERIFIKASI hijau** di lingkungan hari ini | `/tmp/t8b_suite2.log`, `/tmp/t8b_suite4.log`, `/tmp/t6b_alone.log` |
| 7. Sidik jari | QA **SAMA 16.512 / 19** (baseline sesi `/tmp/qa_awal_sesib.json`); produksi **SAMA 16.505 / 19** (baseline `docs/qa/db_fingerprint_prod_2026-12-04.json`) | `db_fingerprint --env qa/prod --banding` |
| 8. Catatan flake | Run suite: #2 `test_t6b_e2e` timing (wasilah+ghayah), #3 `test_t7c3_e2e` 8c/8d (UI; RPC `setujui_target_halaqah` tak terpengaruh migrasi), #4 `test_t6b_e2e` timing (ghayah). Ketiga kegagalan = flake UI/timing lingkungan, bukan logika. Flake E2E **tidak di-retry diam-diam**; dilaporkan apa adanya | log suite 2/3/4; `qa-output/*.json` |

Catatan: **produksi tidak disentuh** (hanya baca; fingerprint SAMA). Sesi B **tidak** menerapkan ke produksi.
`halaqah_subject_periods`/`halaqah_mapel_proposals` belum masuk daftar tabel tetap `db_fingerprint.py`
(produksi belum punya tabel); integritas dibuktikan uji khusus. Alur **usulan** (pengampu utama mengusulkan,
Masul domain menetapkan) dan **penetapan langsung** Masul via `tetap_mapel_halaqah` sesuai keputusan Q6/Q2;
masul **tidak** memakai `usul_mapel_halaqah` (keputusan dicatat dalam laporan).



### Verifikasi kecil + baseline baru (4 Desember 2026, sore) — BACA SAJA, produksi tidak diubah

| Butir | Hasil | Bukti |
|---|---|---|
| 1. `change_log` 6009 & 6010 | **6009** 4 Des **10:27:49 WIB**: `update` `app_settings`, bulan 7 `bd12b879` → bulan 6 Rabiul Awwal `9f8ecb75`; aktor **Mudir** (`mudir`); sumber `aplikasi`. **6010** 4 Des **10:27:56 WIB**: `update` `app_settings`, `9f8ecb75` → `bd12b879`; aktor **Mudir**; sumber `aplikasi`. Urutan **bulan 7 → bulan 6 → bulan 7** — cocok penjelasan Mudir (mencoba dialog "Ganti bulan berjalan" lalu mengembalikan ke bulan 7) | query `change_log` + `hijri_months` |
| 2. `app_settings` kini | `bulan_berjalan_month_id` = **`bd12b879-0f83-5ac5-b050-e42555236e61`** = **bulan 7, Rabiul Akhir 1447** ✓; `updated_at` = **2026-12-04 10:27:56 WIB**; `updated_by` = **Mudir** (`9706094f-61c4-4578-ad63-37565653c0c2`) — BUKAN bulan lain, tidak diubah | query `app_settings` |
| 3. Sidik jari produksi baru | **16.505 baris / 19 tabel data**; `change_log` **4.065 / maks_id 6.010**. Banding vs `db_fingerprint_t7h_prod_sebelum.json`: hanya **`app_settings`** berbeda (baris 1→1; checksum `9e25f0f5b831dabb73ddc261ba5d25f6` → `ff50eb7df3833e181aaaacbef6830999`); **18 tabel lain identik**; `change_log` hanya tumbuh (baris lama utuh). Perbedaan `app_settings` dijelaskan tindakan sah Mudir (6009-6010); pembersihan residu 05:48 (id 6008, `skrip:postgres`) juga menyentuh baris yang sama (bulan tetap 7) | `docs/qa/db_fingerprint_prod_2026-12-04.json`; `--banding` |
| 4. Pekerjaan 1 (dialog HP) terbit | Vercel menyajikan **`index-CCrVOuMg.js`**; **md5 `39b913b4a0e4cb52382b12a8af5b8332`** = **identik** `dist/` lokal (unduh + `cmp`); memuat kode `DialogDasar` (portal dialog: `rounded-t-2xl`, `aria-modal`, `data-dialog-aksi`, `max-h-[calc(100dvh…` — nama komponen diminifikasi); **tanpa ref QA** (`dist-qa`/`QA_TARGET`/`127.0.0.1:4173` = 0) | curl Vercel + `md5` + `grep` bundel |

Catatan: hanya dokumen + baseline baru (`docs/qa/db_fingerprint_prod_2026-12-04.json`) yang ditulis sesi ini;
tidak ada perubahan kode, tidak ada uji tulis, produksi tidak disentuh. **T8b TIDAK dikerjakan** (sesuai
instruksi); komit + push dokumen+basis hanya, `check_repo_safety.py` lolos.

**Sebelumnya (4 Desember 2026, siang)** — **UJI ISOLASI QA LULUS**: klaim
"QA terpisah dari produksi" kini punya bukti lewat UI, bukan hanya pemindaian bundel. Rincian & berkas
bukti: `docs/qa/isolasi/isolasi-qa-2026-12-04.json`. Hasil per langkah:

| Langkah | Hasil | Bukti |
|---|---|---|
| 1A baseline | Produksi **16.505 baris / 19 tabel data**, `change_log` **4.063 / maks_id 6008**; QA **16.512 / 19**, `change_log` 4.244 / maks_id 6132 | `/tmp/isolasi_prod_sebelum.json`, `/tmp/isolasi_qa_sebelum.json` |
| 1B build & pindai | `npm run qa:build` → dist-qa; `scan_bundle.py dist-qa qa` **LULUS** — hanya ref QA `lleltqtjnwvgqhptnmdh` di `assets/index-CBbV3nKa.js`, **tanpa ref produksi** | `scan_bundle.py` |
| 2A kenari baca-saja | **LULUS**: host unik = `lleltqtjnwvgqhptnmdh.supabase.co` (12 permintaan) + `127.0.0.1` (server dist-qa); **0** ke ref produksi | `scripts/qa/canary_isolasi_host.py` |
| 2B sidik jari prod (sesudah A) | **SAMA** dengan 1A (16.505/19) | `--banding /tmp/isolasi_prod_sebelum.json` |
| 2C uji tulis `test_t8a_ui.py` | **36/36 LULUS, 0 gagal**; pencatat host selama uji: **209** ke ref QA, 93 ke `127.0.0.1`, **0** ke ref produksi | `/tmp/t8a_ui_isolasi.json` |
| 2D sidik jari sesudah uji | Produksi **SAMA** (16.505/19, bukti utama QA terpisah); QA **SAMA** dengan 1A QA (16.512/19, uji memulihkan data) | `--banding` kedua lingkungan |
| 2E jejak tulisan di QA | QA `change_log` tumbuh **16 baris** (id 6148–6163: 13 `month_domain_settings` + 3 `app_settings`; 7 dari UI `aplikasi`, 9 dari pemulihan `skrip:postgres`); produksi `change_log` **tetap 4.063 / maks_id 6008, 0 baris baru** | query `change_log` |

Catatan jujur: uji tulis dijalankan lewat **pembungkus terpisah** (di `/tmp`, bukan di repo) karena
`qa_test.py` dan 4 PNG `docs/qa/t8a/` termasuk 19 berkas pekerjaan 1 yang **tidak boleh dijalankan/diubah/
di-commit sesi ini**; `FOTO`/`HASIL` dialihkan ke `/tmp` agar tidak menyentuh PNG pekerjaan 1. Uji
`test_t8a_ui.py` berjalan terhadap **dist-qa yang dibangun dari `src/` saat ini** (termasuk perubahan
pekerjaan 1 yang belum di-commit) dan tetap **36/36 LULUS**. `test_t9_dialog_aman.py` **tidak dijalankan**.

**Sebelumnya (3 Desember 2026, sore)** — **BUTIR 1 SELESAI: kebocoran uji
yang menulis ke produksi DITUTUP** dengan satu pintu pengaman `env_db.guard_target` (detail bagian 2ai).
Sidik jari produksi **16.530 baris / 20 tabel**; **SAMA** sebelum/sesudah pembuktian. **BUTIR 2 (skrip
pembersihan produksi) BELUM** — menunggu izin Mudir. Sebelumnya 3 Desember 2026: **T8a [2b-2] SELESAI di QA** (lihat bagian 2ag): tanggal
Hijriah hari ini di header semua role + pengingat pergantian bulan di kepala kotak "Data belum lengkap";
satu fungsi `src/lib/hijri.ts`; **tanpa migrasi**; uji baru `test_t8a_pengingat.py` **44/44**, **suite QA
23/23 LULUS**, sidik jari QA **SAMA**; **catatan**: klaim "sidik jari produksi SAMA" di entri itu tidak
dapat dipegang sepenuhnya — penulisan ke produksi (16.505 → 16.530) terjadi di sesi yang sama; lihat
bagian 2ai. Sebelumnya: T7h **SELESAI (QA + PRODUKSI)**:
simpan gabungan saat target bulan depan sudah disetujui — capaian tetap tersimpan, target disetujui tetap
berlaku, perubahan menjadi usulan baru; migrasi `000047` diterapkan ke QA saja (QA **47 migrasi**); uji baru
`test_t7h_target_usulan.py` **10/10**; E2E 1b di `test_t7c3_form_e2e.py`; **suite QA 22/22 LULUS**, sidik
jari QA **SAMA**; `test_t7_target_tulis.py` dipensiunkan setelah 36 pernyataan dipetakan; rincian bagian 2af.
Sebelumnya: T8a **[2b-1] SELESAI**: layar **Pengaturan
kalender** `/pengaturan/kalender/<domain>` — tab domain di atas judul, kartu **bulan berjalan** global,
daftar bulan 0–12 (Hari Efektif, keterangan, status kunci, jumlah data belum lengkap, aksi), isian HE 0–31 +
keterangan, kunci/buka kunci, dan tautan dari kotak "Data belum lengkap". Mudir/Admin semua domain; **Masul
hanya domainnya**; pengampu menu tersembunyi + rute ditolak. **Tanpa migrasi baru.** E2E baru
`test_t8a_ui.py` **36/36**; suite QA **21/21 LULUS + 1 DITUNDA**; sidik jari QA **SAMA**; 8 tangkapan layar
di `docs/qa/t8a/`. Sebelumnya: T8a **[2a-5] SELESAI**: diagnosis kegagalan
`test_t7c3_e2e` = **residu target uji** (bukan 000045/000046, bukan selektor bulan); QA **46 migrasi**,
suite penuh **20/20 LULUS** + 1 DITUNDA, sidik jari QA **SAMA**; **produksi 46 migrasi** (000045+000046
diterapkan lewat jalur resmi), anon REST produksi **401/42501**, hak `anon`+`authenticated` QA vs produksi
**SAMA**, smoke produksi baca saja **42/42**, sidik jari produksi **SAMA**; rincian bagian 2ad.
Sebelumnya: T8a **[2a-2] SELESAI di QA**: migrasi `20261201000045_t8a2_label_bulan_ta` **diterapkan ke QA** (QA kini **45 migrasi**); helper `src/lib/bulan.ts` + 9 berkas UI memakai label seragam `"Rabiul Akhir 1448 H (TA 1447)"` / `"Data Awal (TA 1447)"`; `target_paket_matriks.berlaku_mulai` memakai format yang sama; `npm run typecheck` + `npm run build` hijau; `test_t7d_paket_alquran.py` **18/18**, `test_t8a_kalender.py` **49/49**; **produksi belum** — menunggu suite penuh QA. Sebelumnya: T8a **[2a-1] SELESAI**: migrasi `000043`+`000044`
**diterapkan ke PRODUKSI** lewat jalur resmi (selaras QA; anon tanpa hak SELECT `targets`), **44 migrasi**;
anon REST `targets` kini **401/42501**; hak tabel/kolom `anon`+`authenticated` QA vs produksi **SAMA**;
sidik jari produksi **SAMA**; `rls_matrix` 94/97, smoke produksi **42/42**; guard regresi **A3** ditambah;
keluaran uji pindah ke `qa-output/` (gitignored), 50 berkas keluaran lama dilepas dari pelacakan, 8
tangkapan layar bukti dipertahankan — rincian bagian 2ac.) Sebelumnya: (T7g-B **SELESAI**: pelari uji QA + guard
produksi + suite penuh di QA. Berkas kata sandi dipisah per lingkungan (`users.prod.csv` / `users.qa.csv`,
gitignored), kata sandi produksi **TIDAK direset** — smoke login prod & QA masing-masing **7/7**. Pelari QA
`npm run qa:test` / `qa:prepare` + build `dist-qa` (gitignored); guard `env_db.tolak_prod`/`guard_qa`/
`cocok_target` terbukti menolak skrip penulis ke produksi. 2 migrasi perbaikan lingkungan QA: `000043`
(samakan GRANT bawaan Supabase) + `000044` (pulihkan pengecualian `change_log`/`app_settings`/`targets`),
**44 migrasi** tercatat di QA. Suite penuh di QA: **16/21 LULUS, sidik jari QA SAMA, sidik jari PRODUKSI
SAMA** sebelum-sesudah. 4 kegagalan awal diperbaiki (kebersihan data + hak GRANT); 1 tersisa
(`test_t7_target_tulis`) = **ketidakcocokan uji-vs-aplikasi pra-ada dari T7d** (bukan lingkungan), DITUNDA
dengan alasan — rincian bagian 2ab. Sebelumnya 30 November 2026: T7g **LANGKAH 1-3 SELESAI**: lingkungan QA
terpisah siap — pelari DB per lingkungan `--env qa|prod` + `npm run qa:db:apply`; 42/42 migrasi diterapkan
ke QA, seed Excel + akun dummy + skrip fixes dimuat, **QA = produksi 16.505 baris / 20 tabel / 57 RLS / 75
fungsi / 42 migrasi, SEMUA SAMA**; sidik jari PRODUKSI **SAMA** sebelum-sesudah, rincian bagian 2aa. Sebelumnya
T8a **[1/2] BACKEND SELESAI**: migrasi `20261130000042_t8a_kalender_bulan_berjalan`, commit `d30fb61` + push sebelum diterapkan, tercatat **42 migrasi**; penanda "bulan berjalan" kini **eksplisit** lewat tabel baru `app_settings` + `set_bulan_berjalan`; `target_bulan_berjalan`/`target_info_konfirmasi` membaca penanda itu dengan hasil identik; kolom **`keterangan`** + `kunci_bulan`/`buka_kunci_bulan` + `kalender_matriks` + audit `catat_perubahan_setelan`; uji baru `test_t8a_kalender.py` **49/49**, E2E `test_t7c3_e2e.py` **33/33**, uji lama hijau, sidik jari **SAMA**, 20 tabel; rincian bagian 2z. Sebelumnya KOREKSI PRA-T8a **SELESAI**: dua target Wasilah Sirah Level 1A bulan 2–3 ternyata masih ada dan cocok persis dengan laporan STATUS 2w butir 1c, akun dummy `Ust. Masul Wasilah`, 29 Nov; dihapus lewat skrip idempoten khusus dua ID, di-commit + push sebelum dijalankan, tercatat 2 delete di `change_log`. Total `targets` kini **363**: Al Qur'an **327**, Wasilah **25 DUMMY**, Ghayah **11**. Rincian bagian 2y.) Sebelumnya: T7f **SELESAI**: selidiki 6 kegagalan uji pra-ada — 24 baris wasilah sisa + 10 target sisa dipulihkan/dicatat, HTTP 400 simpan gabungan Masul = penolakan SAH bukan bug, uji E2E dibuat tahan DB tidak bersih; `test_t6b_e2e.py` **16/16**, `test_t6d2_e2e_masul.py` **18/18**, `test_t7c3_e2e.py` **33/33**, sidik jari **SAMA** — rincian bagian 2w). Sebelumnya: T7e **SELESAI**: penyempurnaan tampilan kecil — tab di atas judul, judul Input dinamis per domain, teks UI usang diperbaiki, kotak "data belum lengkap" jadi accordion tertutup dengan lencana berwarna; E2E `test_t7e_ui.py` **35/35**, rangkaian lama hijau, sidik jari **SAMA** — rincian bagian 2v. Sebelumnya: 29 November 2026 (T7d **[2/2] UI selesai**: halaman `/target/alquran` SATU baris per santri + notifikasi per paket; E2E `test_t7d_paket_ui_e2e.py` **11/11**, `test_t7_target_ui.py` **37/37**, sidik jari **SAMA**. Sebelumnya T7d **[1/2] BACKEND selesai**: kolom `targets.pengajuan_id` + RPC paket + matriks baca; uji `test_t7d_paket_alquran.py` **18/18 LULUS**). Sebelumnya: T7c **[3c] SELESAI**: notifikasi "belum punya target" per role, **E2E penuh 33/33 LULUS**, tangkapan layar desktop+HP. Temuan 25-vs-24 **terpecah menjadi dua penyebab nyata**: (1) **sisi uji** — `buka_target_wasilah` memeriksa `#input-wasilah-bulan` segera setelah `load`; React belum me-mount → pemilihan bulan 6 dilewati diam-diam → kotak memakai bulan default 7 (menghitung "belum" untuk bulan 8 = 25) sedangkan cermin uji memakai bulan 6 (24); (2) **sisi database** — setelah pemilihan bulan benar, RPC `target_belum_domain` kena `57014 canceling statement due to statement timeout` (batas `authenticated` 8 dtk) karena policy RLS: policy tulis `for all` ikut dievaluasi untuk SELECT (`can_manage(domain_of_book(...))` per baris) dan `is_staff()` dipanggil per baris. Migrasi `20261129000037` memecah policy tulis menjadi insert/update/delete dan membungkus syarat baca dengan subselect → RPC **3,56 s → 0,11-0,14 s**. Semantik bisnis & hak akses **tidak berubah**. Rincian: bagian 2s.
Setiap sub-tugas selesai wajib memperbarui berkas ini bersama `docs/HANDOVER.md`.

| | |
|---|---|
| Repo | `https://github.com/pencapaiansantrikusafa-cpu/kusafa-app` (PUBLIK) |
| Branch | `main` — branch `chore/react-router-fix` **sudah di-merge** 24 Nov 2026 (react-router 7.18.6) |
| Commit terakhir | lihat `git log -1` (dokumen ini ikut di-commit) |
| Keadaan Git saat pembaruan | bersih, sinkron `origin/main` setelah commit dokumentasi |
| Situs produksi | `https://kusafa-app.vercel.app` |
| Migrasi terakhir | QA **46** & PRODUKSI **46** (`20261202000046_t8a4_anon_grants_revoke.sql`). `000045`+`000046` di-commit (`cb40009`, `d205ca6`, `ea0d05d`) + push sebelum diterapkan; produksi diterapkan 1 Desember 2026 lewat `apply_migrations.py --env prod`. |

### Hasil uji terakhir (T8a [2a-1], 1 Desember 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t6b_e2e.py` (**dibuat tahan DB tidak bersih**: pilih halaqah x bulan yang KOSONG lewat UI, hitung baris per halaqah+bulan, pilih ulang halaqah setelah muat ulang) | **16/16 LULUS**; sidik jari **SAMA** |
| `test_t6d2_e2e_masul.py` (**isi butir target saat simpan pertama** + **simpan ulang tanpa target = koreksi capaian**; `targets` ikut dipulihkan) | **18/18 LULUS**; sidik jari **SAMA** |
| `test_t7c3_e2e.py` (33 uji, termasuk 13b-13i notifikasi per role) | **33/33 LULUS** (berbasis cermin database, bukan data bersih) |
| `npm run typecheck` | hijau |
| Sidik jari DB vs `/tmp/fp_pra.json` (awal sesi) | **SAMA** (16.514 baris, 19 tabel; `change_log` bertambah 8 baris karena penghapusan sisa uji) |
| `python scripts/check_repo_safety.py` | lolos |

### Hasil uji terakhir (T7e, 30 November 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t7e_ui.py` (**E2E baru, 35 uji**: urutan tab→judul→teks→kotak di 5 halaman, judul Input dinamis per domain, teks usang hilang, accordion tertutup→klik/Enter→`aria-expanded=true`, lencana amber "⚠ Data belum lengkap — N hal" vs hijau "✓ Lengkap", angka lencana = jumlah butir daftar, 360 & 1280 px, konsol bersih) | **35/35 LULUS**; sidik jari **SAMA** (16.538 baris, 19 tabel) |
| `test_t7_target_ui.py` / `test_t7c3_e2e.py` / `test_t7d_paket_ui_e2e.py` | **38/38** / **33/33** / **13/13 LULUS** (semua disesuaikan membuka accordion lebih dulu) |
| `test_t6d_tab_capaian.py` / `test_input_dropdown_e2e.py` / `test_t6e_e2e_hapus.py` / `test_t7c3_form_e2e.py` | **28/28** / **10/10** / **16/16** / **4/4 LULUS** |
| `npm run typecheck` / `npm run build` / `npm run test` | hijau / berhasil / **fail 0** |
| Waktu siap halaman (judul → kotak selesai) | /capaian/alquran **0,26 s → 2,13 s**; /input/alquran **0,14 s → 1,44 s**; /target/alquran **0,16 s → 1,38 s** |
| Sidik jari DB vs `/tmp/t7e_batch_awal.json` (sesudah pembersihan sisa debug) | **SAMA** (16.538 baris, 19 tabel) |
| Smoke produksi Vercel (baca saja, `DATA_UJI=0`, 7 role) | **42/42 PASS** — `docs/qa/smoke_e2e_2026-11-30_prod.json` (membuka accordion lebih dulu) |
| `python scripts/check_repo_safety.py` | lolos |

### Hasil uji terakhir (T7d [2/2] UI, 29 November 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t7d_paket_ui_e2e.py` (**E2E tulis lewat UI**, 13 uji: ajukan paket 3 bidang → satu baris; atomik; paket parsial; notifikasi per paket; setujui → nilai berlaku; tolak beralasan; batalkan; massal + kecualikan + "Setujui semua"; HP 360 px; konsol bersih) | **13/13 LULUS**; sidik jari **SAMA** |
| `test_t7_target_ui.py` (tab & URL, riwayat, form paket, filter, HP 360) | **37/37 LULUS** |
| `test_t7d_paket_alquran.py` (RPC) / `test_targets_t7.py` | **18/18** / **34/34 LULUS** |
| `test_t7c3_e2e.py` / `test_t7c3_form_e2e.py` (tidak berubah) | **33/33** / **4/4 LULUS** |
| `test_t7c_simpan_gabungan.py` / `test_t7c3_kewajiban_target.py` / `test_t7c_target_tujuan.py` | **19/19** / **13/13** / **48/48 LULUS** |
| `regression_execute.py` / `rls_matrix.py` | **8/8 PASS** / **94/97 OK, 3 SKIP, 0 GAGAL** |
| `npm run typecheck` / `npm run build` | hijau / berhasil |
| Sidik jari DB vs `db_fingerprint_t7d_awal.json` | **SAMA** (16.504 baris, 19 tabel) |
| `python scripts/check_repo_safety.py` | lolos |

### Hasil uji terakhir (T7d [1/2] BACKEND, 29 November 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t7d_paket_alquran.py` (18 uji: atomik, bidang kosong, paket sebagian, setuju/tolak/batal, pengganti, massal, setujui_semua, matriks baca, hak role, bulan lewat) | **18/18 LULUS**; sidik jari **SAMA** setelah uji (16.504 baris) |
| Sidik jari vs baseline lama (`t7c3c_sebelum`) | **BERBEDA hanya `targets`** (363 → 363 baris, checksum berubah) = **kolom baru `pengajuan_id` + backfill**, sesuai perintah |
| `v_monthly_report` Al Qur'an | **2.036 baris**, checksum `bc9756357f3232df1e66d4b4a3caa587`; view **tidak** merujuk `pengajuan_id` → identik sebelum/sesudah |
| `npm run typecheck` | hijau |
| Waktu baca matriks `target_paket_matriks` (7 anggota) | **0,07 s** (satu query, tanpa fungsi per baris) |
| `python scripts/check_repo_safety.py` | lolos |

### Hasil uji terakhir (T7c [3c], 29 November 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t7c3_e2e.py` (E2E penuh **33 uji**, termasuk 13b-13i notifikasi per role: Masul Wasilah, Mudir, Admin lihat; Mudarris/ah, Masul Al Quran, Musyrif/ah tidak lihat; "Tuntas"; "Setujui semua") | **33/33 LULUS**; sidik jari **SAMA** (16.504 baris, 19 tabel) |
| `npm run typecheck` / `npm run build` / `npm test` | hijau / berhasil / **14/14** |
| Smoke produksi Vercel (baca saja, `DATA_UJI=0`) | **42/42 PASS** — `docs/qa/smoke_e2e_2026-11-29_prod.json` |
| Waktu RPC `target_belum_domain('wasilah', bulan 6)` sebagai Masul Wasilah | **0,135 s** (sebelum migrasi `000037`: 3,56 s; batas `authenticated` = 8 s) |
| `count(*) curriculum_items` sebagai `authenticated` | **0,083 s** (sebelum: 3,48 s; sebagai `postgres` 0,11 s) |
| `python scripts/check_repo_safety.py` | lolos |

### Hasil uji terakhir (T7c [3b], 28 November 2026)

| Rangkaian | Hasil |
|---|---|
| `test_t7c3_e2e.py` (E2E penuh, 24 uji: pengampu tanpa tombol Setujui/Tolak; Masul domain "Setujui semua" + tolak beralasan tampil ke pengaju; lintas domain; **bulan terkunci: Masul diblokir, Mudir konfirmasi eksplisit**; Level 6; tab & URL 360/1280 px; ambang median 5 putaran; pulihkan data) | **24/24 LULUS**; sidik jari **SAMA** (16.504 baris, 19 tabel) |
| `test_t7c_form_e2e.py` / `test_t7c_simpan_gabungan.py` / `test_t7c3_kewajiban_target.py` | **4/4 / 19/19 / 13/13 LULUS** |
| T6a / T6b (DB) / T6b (E2E) / T6d2 / T6e | **14 / 29 / 14 / 68 / 35 LULUS** |
| `test_targets_t7` / `test_t7_target_tulis` / `test_t7c_target_tujuan` / `regression_execute` / `rls_matrix` | **34/34 / 38/38 / 48/48 / 8/8 / 94/97 (3 SKIP) LULUS** |
| `npm run typecheck` / `npm run build` / `npm test` | hijau / berhasil / 14/14 |
| Ambang beban halaman Input (5 putaran) | median **1,382 s**, maksimum **2,394 s** (< 1,5 s median → tidak perlu optimasi) |
| Smoke produksi Vercel (baca saja) | **42/42 PASS** setelah deploy form T7c (27 Nov) — diulang setelah merge [3b] |

**Data sekarang:** capaian **2.036** (jumlah seed), kehadiran **599 / 756 / 749**, `monthly_notes` 0,
`change_log` bertambah (append-only; baris lama utuh), `targets` **363** (327 Al Qur'an setelah R5 dihapus + 25 DUMMY Wasilah + 11 DUMMY Ghayah; DUMMY berbentuk TUJUAN AKHIR tanpa amount). Migrasi **37**.

Semua angka di bawah diperiksa langsung pada 23-26 November 2026 (perintah dan hasilnya dicatat di bagian terkait).
Sesuatu yang belum dijalankan atau belum diuji ditulis **BELUM DIVERIFIKASI**, bukan SELESAI.

---

## 1. Status tiap tahap

Urutan tugas mengikuti `prompts/OPENCODE.md` dan **tidak boleh diubah**.

| Tahap | Nama | Status | Bukti | Catatan |
|---|---|---|---|---|
| **A-G** | Alat, proyek, Git, Supabase, seed, uji lokal, Vercel | **SELESAI** | `README.md`, `.env.example`, `supabase/config.toml`, `vercel.json` | Lihat CHANGELOG 22 Nov 2026 bagian A-G |
| **T0** | Orientasi dan sambungan | **SELESAI** | `data/source/` (5 file Excel, tidak di-commit), `docs/DATA-NOTES.md` | Excel sudah dipetakan; temuan terbuka di DATA-NOTES |
| **T1** | Database dan seed | **SELESAI** | 6 migrasi diterapkan (bagian 3), `scripts/seed/build_seed.py`, `scripts/db/run_sql.py` | Seed dummy sudah dimuat; destruktif, jangan diulang tanpa izin |
| **T2** | Login, kerangka, menu per role | **SELESAI** | `src/pages/LoginPage.tsx`, `src/components/AuthProvider.tsx`, `AppLayout.tsx`, `NavLinks.tsx`, `src/lib/roles.ts` | Login diuji ulang 23 Nov 2026 sebagai Mudir dan Musyrif/ah (lokal dan produksi) |
| **T3** | Tabel capaian halaqah Al Qur'an | **SELESAI** | `src/pages/CapaianPage.tsx`, `TabelCapaian.tsx`, `TabelAlQuran.tsx`, `src/lib/laporan.ts` | Wasilah/Ghayah dilengkapi di T6a |
| **T4** | Halaman satu santri | **SELESAI** | `src/pages/SantriPage.tsx`, `src/components/GrafikGaris.tsx`, `GrafikGabungan.tsx` | Tilawah/Tahfidz/Kitabah satu kotak; kehadiran kotak terpisah |
| **T5** | Input capaian Al Qur'an | **SELESAI** | `src/pages/InputPage.tsx`, `FormInputAlQuran.tsx`, `src/lib/putaran.ts`, `posisi.ts`, `KonfirmasiPutaran.tsx`, `KotakBelumLengkap.tsx`, `tests/putaran.test.mjs` | Termasuk T5b dan perbaikan 23 Nov. **Kekurangan yang disengaja:** layar Hari Efektif belum ada (T8). Lihat bagian 6 |
| **Pra-T6 [1-5/5]** | Audit, hardening, perbaikan data, notifikasi, audit & dokumentasi | **SELESAI untuk langkah [1]-[5]** | `docs/qa/rls_matrix_2026-11-24.json`, `scripts/qa/rls_matrix.py`, `tests/audit-rules.test.mjs` | Hasil di bagian 2a/2b/2c |
| **T5c** | Percepat halaman Input (pencarian item di server) | **SELESAI** (lihat 2e) | `src/pages/InputPage.tsx`, `DropdownCari.tsx`, migrasi `000011`, bagian 2e |
| **T5c-2** | Satu permintaan per tahap (boot + isi form) | **SELESAI** — 0,97 s median produksi (lihat 2f) | migrasi `000012`, `InputPage.tsx`, bagian 2f |
| **T5c-3** | Perbaikan bug label dropdown Input ("— belum diisi —") | **SELESAI** — uji E2E 9/9, data utuh (lihat 2g) | `DropdownCari.tsx`, `FormInputAlQuran.tsx`, `InputPage.tsx`, bagian 2g |
| **Pra-T6 [6]** | Jawaban Mudir + verifikasi & penutupan celah | **SELESAI** | bagian 2d: `scripts/qa/test_auth_signup_closed.py`, `regression_execute.py`, `smoke_e2e.py`, `test_data_awal_tahun_kedua.py`, migrasi `000010` | Urutan berikutnya: merge react-router (**sudah**), T5c percepat input, lalu T6 |
| **T6a** | Tabel capaian Wasilah & Ghayah | **SELESAI** (lihat 2h) | `src/pages/TabelWasilah.tsx`, `TabelCapaian.tsx`; uji `scripts/qa/test_t6a_tabel.py` 14/14 | — |
| **T6b** | Input Wasilah & Ghayah | **SELESAI** (lihat 2i) | migrasi `000013`-`000016`, `InputWasilahPage.tsx`, `FormInputWasilah.tsx`; uji DB 29/29, E2E 14/14 | — |
| **T6c** | "Bulan lalu" tampil sejak awal (laporan Mudir) | **SELESAI** | `FormInputAlQuran.tsx`; E2E 10/10 | — |
| **T6d** | Tab domain di halaman Capaian (seperti halaman Input) | **SELESAI** (lihat 2j) | `TabDomain.tsx`, `CapaianPage.tsx`, `InputPage.tsx`; E2E 28/28 lokal & produksi | Menu Capaian lama dihapus |
| **T6d2** | Ketiga Masul boleh input di semua halaqah domainnya + jejak pengisi | **SELESAI** (lihat 2k) | migrasi `000017`-`000018`; uji DB 68/68, E2E 14/14, RLS 67/75 | Menggantikan keputusan T6b soal cakupan Masul |
| **T6d3** | Pembersihan data + disiplin uji (sidik jari, seed bersih, banding Excel penuh) | **SELESAI** (lihat 2l) | `scripts/qa/db_fingerprint.py`, `pulihkan_data.py`, `test_seed_bersih.py`, `scripts/db/fixes/` | Aturan mengikat semua tahap |
| **T6e** | Hapus capaian (Mudir/Admin) + log perubahan | **SELESAI** (lihat 2m) | migrasi `000019`-`000020`, `hapus_capaian*`, `change_log`, `DialogHapusCapaian.tsx`; uji 35/35, 16/16, 15/15, 12/12 | Bulan terkunci & bulan sesudahnya wajib konfirmasi |
| **T7** | Target dinamis (ajukan/setujui) | **SELESAI** (lihat 2n, 2o, 2p); uji tulis 38/38 & E2E ulang hijau | migrasi `000021`-`000031`, RPC lengkap, `src/pages/Target*` + `FormTarget` dkk, `test_targets_t7.py` 34/34, `test_t7_target_ui.py` 36/36 (baca saja), `test_t7_target_tulis.py` 38/38 (menulis) | Uji UI yang menulis (item 4) & E2E lama (item 5) **LULUS**; sidik jari SAMA |
| **T7c [1/3]** | Target Wasilah/Ghayah = TUJUAN AKHIR (database, RPC, DUMMY, uji) | **SELESAI** (lihat 2q); BACKEND [2/3] **SELESAI**, UI [3/3] menyusul | migrasi `000032`, `test_t7c_target_tujuan.py` 48/48, `regression_execute.py` 8/8, sidik jari SAMA | Form UI Wasilah/Ghayah **belum** mengirim butir; pengajuan dari UI ditolak sampai [3/3] |
| **T7c [2/3]** | **BACKEND**: simpan gabungan capaian + target bulan depan, `halaqah_mapel_aktif`, tuntas & Level 6, laporan Wasilah/Ghayah = butir/posisi target | **SELESAI** (lihat 2r) | migrasi `000033`-`000035`, `test_t7c_simpan_gabungan.py` 18/18, regresi penuh hijau, sidik jari SAMA | Kewajiban target = mapel aktif yang **boleh ditulis pemanggil**; dikonfirmasi Mudir sebagai **keputusan ⓐ** (jawaban §5.13) |
| **T7c [3/3] form** | **UI butir 1-2**: form Input Wasilah/Ghayah = capaian + **target bulan depan** (butir kurikulum via `DropdownCari`), simpan gabungan `wasilah_simpan_gabungan`, kewajiban target keputusan ⓐ, peringatan + konfirmasi target di bawah capaian, "Tuntas, target tidak wajib", Level 6 | **SELESAI** (butir 1-2); **[3b] & [3c] belum** | migrasi `000036`, `FormInputWasilah.tsx`, `InputWasilahPage.tsx`, `DropdownCari.tsx`, `test_t7c_form_e2e.py` 4/4 (sidik jari SAMA), banner sukses dipindah ke induk agar tampil | Jalur simpan lama `wasilah_input_save` **ditutup** (melempar galat); produksi kembali konsisten setelah UI baru di-push. [3b]=tab `/target` massal; [3c]=notifikasi, E2E penuh, tangkapan layar |
| **T7c [3b]** | **UI tab `/target` + tabel Capaian**: satu baris per halaqah, kolom = mapel aktif bulan itu (label butir target), tombol **"Setujui semua target halaqah ini"** (`setujui_target_halaqah`, Masul domain/Mudir/Admin), tolak beralasan wajib, bulan terkunci/lewat hanya Mudir/Admin + dialog konfirmasi, `FormTarget` Ubah memakai `DropdownCari`; tabel Capaian menampilkan `target_label` + "Tercapai"/"Kurang N butir"/"–"; HP 360 px kartu per halaqah tanpa geser samping | **SELESAI** | `TabelTargetHalaqah.tsx` (baru), `TargetDomainPage.tsx`, `TabelWasilah.tsx`, `TabelCapaian.tsx`, `laporan.ts`, `target.ts`, `FormTarget.tsx`, `test_t7c3_e2e.py` 24/24 (sidik jari SAMA) | **[3c] belum** (notifikasi `target_belum_domain`, tangkapan layar tambahan). Ambang halaman Input: median 5 putaran **1,382 s** (maks 2,394 s) → tidak perlu optimasi |
| **T7c [3c]** | **Notifikasi "belum punya target" per role** + E2E penuh + tangkapan layar | **SELESAI** | `KotakBelumLengkap.tsx` (`target_belum_domain`), migrasi `000036` + `000037` (performa RLS); `test_t7c3_e2e.py` 13a-13i + perbaikan `buka_target_wasilah` (`wait_for_selector`) + `serve_dist.py` (threaded); tangkapan `docs/qa/t7c3/*notif*.png` (desktop+HP) | **Dua penyebab temuan 25-vs-24 DIPERBAIKI** (lihat 2s): (1) uji — `buka_target_wasilah` melewatkan pemilihan bulan karena `count()` dicek sebelum React me-mount (kini `wait_for_selector`); (2) database — RPC bulan 6 kena `57014 statement timeout` (policy RLS `for all` + `is_staff()` per baris) → migrasi `000037` (RPC 3,56 s → 0,11 s). E2E penuh **33/33 LULUS**, sidik jari SAMA, smoke produksi **42/42**. **Tidak ada pertanyaan terbuka**: semantik `target_belum_domain` sudah benar (mapel yang untuk bulan depan SUDAH punya target hidup `diajukan`/`disetujui` TIDAK dihitung "belum") |
| **PRA-T8a** | **Bersihkan targets percobaan sisa uji (izin khusus Mudir)** | **SELESAI 10/10 ditemukan & dihapus** (lihat 2x + 2y) | Skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_8_target_percobaan.sql` (8 baris) + koreksi `2026-11-30_pra_t8a_hapus_2_target_sirah.sql` (2 baris Sirah), keduanya di-commit lebih dulu; 10 delete tercatat di `change_log`; `targets` 373→**363** (Al Qur'an 333→327, Wasilah 29→25, Ghayah 11) | Dua baris Wasilah Sirah Level 1A bulan 2–3 sebelumnya dilaporkan "tidak ditemukan" (keliru); dikoreksi. Baseline T8a **16.504 baris, 19 tabel** (`/tmp/t8a_awal.json`). Tidak ada uji tambahan |
| **T8** | Kurikulum, halaqah, santri, kalender, Hari Efektif & kunci bulan | **SEBAGIAN — T8a [1/2] BACKEND SELESAI** | Migrasi `000042` (bulan berjalan eksplisit `app_settings`, kolom `keterangan`, `kunci_bulan`/`buka_kunci_bulan`, `kalender_matriks`, audit); uji `test_t8a_kalender.py` 49/49. Rute `/kurikulum`, `/halaqah`, `/pengaturan` masih `PlaceholderPage` | Berikutnya T8a [2/2] UI (layar kalender/HE/kunci/bulan berjalan + isi HE bulan 8–12). Konflik SPEC bagian 3 soal hak Masul menunggu konfirmasi Mudir || **T9** | Pengujian & QA | **SEBAGIAN** | Panggung otomatis luas: `tests/` 14 uji, `scripts/qa/` ± 20 rangkaian (DB, E2E, RLS, banding Excel, sidik jari) | Masih ada 8 sel RLS SKIP dan belum ada proyek QA terpisah |
| **T10** | Deploy akhir (hapus data dummy, repo privat) | **BELUM** | - | Repo masih publik, data dummy masih ada |

Catatan kejujuran status:
- T5 ditutup atas permintaan Mudir pada 22-23 November 2026. Yang **belum** di T5 bukan cacat tersembunyi, melainkan bagian yang memang milik T8 (layar Hari Efektif).
- T9 baru **SEBAGIAN**: uji otomatis sudah banyak dan hijau (termasuk sidik jari database dan banding Excel penuh), tetapi belum ada proyek Supabase QA terpisah dan 3 sel matriks RLS masih SKIP (menunggu profil wali + target `diajukan`).

---

## 2. Hasil pemeriksaan kode (23 November 2026)

| Pemeriksaan | Perintah | Hasil |
|---|---|---|
| TypeScript | `npx tsc --noEmit` | **LULUS**, 0 galat (kode keluar 0) |
| Build | `npm run build` | **BERHASIL**. 102 modul. `dist/index.html` 0,42 kB; CSS 18,11 kB (gzip 4,34 kB); JS 475,43 kB (gzip 136,20 kB) |
| Uji unit | `npm run test` | **LULUS 14/14** (`tests/putaran.test.mjs` 6 + `tests/audit-rules.test.mjs` 8: lintas buku, target×Hadir, mundur, khatam, bulan terkunci) |
| Lint | `npm run lint` | **TIDAK ADA** perintahnya di `package.json`. Tidak ada ESLint di repo. Jadi tidak ada hasil lint |
| Audit dependensi | `npm audit --omit=dev` | **react-router BERSIH** (6→7.18.6 sudah di-merge 24 Nov 2026). Sisa **2**: `vite` (high) + `esbuild` (moderate) — hanya **dev server**, tidak ikut bundel produksi; perbaikan menuntut `vite@8` (breaking). Belum dijalankan. |
| Pemeriksaan keamanan repo | `python scripts/check_repo_safety.py` | **LOLOS** |

---

## 2a. Hasil pra-T6 langkah [3/5] (24 November 2026)

| Butir | Hasil | Bukti |
|---|---|---|
| Hari Efektif Rabiul Awwal 3 hari | **BENAR** (koreksi Mudir 24 Nov 2026: libur ~2 pekan lebih). Perubahan 3→19 **dibatalkan**, dipulihkan ke 3; Hadir **1–3** untuk 109 santri. Cocok 100% dengan Excel | `scripts/db/fixes/2026-11-24_rabiul_awwal_revert_to_3.sql`, `scripts/qa/compare_rabiul_awwal_excel.py` (7/7), `docs/DATA-NOTES.md` 3a |
| Aturan bulan 0 (Data Awal) | **SELESAI**. Bulan 0 bukan bulan efektif/target dan bukan bulan input staf; `month_is_open(bulan 0, domain) = false`; Syawwal 1448 (uji transaksi) membandingkan dengan Ramadhan 1447 | `docs/SPEC.md` bagian 4a, migrasi `20261121000008_month_zero_not_open.sql`, `docs/DATA-NOTES.md` bagian 6 |
| Santri tanpa halaqah (NIS 023/024) | **SELESAI**. Dibesarkan sebagai kasus uji resmi; di domain yang tidak diikuti santri tidak ditampilkan dan tidak ada galat; RLS menolak pengampu menulis domain itu | `scripts/qa/test_no_halaqah.py` — **9/9 PASS**, `docs/qa/no_halaqah_2026-11-24.json` |
| Uji DB pra-T6 | **14/14 PASS** | `scripts/qa/run_pre_t6_db_tests.py`, `docs/qa/db_tests_2026-11-24.json` |
| Uji unit frontend | **6/6 PASS** (`npm test`) | `tests/putaran.test.mjs` |

Catatan kejujuran: seluruh uji tulis di atas berjalan dalam transaksi lalu `ROLLBACK`; tidak ada baris data yang ditambah atau diubah.

## 2b. Hasil pra-T6 langkah [4/5] — notifikasi santri belum punya halaqah (24 November 2026)

| Butir | Hasil | Bukti |
|---|---|---|
| Halaman/komponen | Notifikasi "santri belum punya halaqah" ditambahkan sebagai perluasan kotak "data belum lengkap" (`KotakBelumLengkap.tsx`), bukan sistem baru | `src/components/KotakBelumLengkap.tsx` (memanggil `rpc("students_without_halaqah")`) |
| Implementasi database | Dua fungsi `security definer` `students_without_halaqah()` dan `students_without_halaqah_count()`, memeriksa `can_manage(domain)` di dalam fungsi; tanpa tabel baru; `revoke from public, anon` | migrasi `20261121000009_students_without_halaqah.sql` |
| Hitung data dummy | Al Qur'an 0; Wasilah 1 (`...024`); Ghayah 2 (`...023`, `...024`) — sesuai kebutuhan minimal, jauh di bawah 30% | diukur langsung dari DB; `docs/DATA-NOTES.md` bagian 8 |
| Uji otomatis peran | **13/13 PASS** (Mudir/Admin semua domain; Masul per domain; Musyrif/Mudarris 0 baris; diberi halaqah → hilang; anon ditolak; ROLLBACK mengembalikan) | `scripts/qa/test_students_without_halaqah.py`, `docs/qa/students_without_halaqah_2026-11-24.json` |
| Frontend | `tsc`, `build`, `npm test` hijau | bagian 2 |

Catatan: prompt menulis "Migrasi 000008", tetapi nomor itu sudah dipakai langkah [3/5] untuk `month_zero_not_open`, sehingga migrasi notifikasi ini memakai nomor berikutnya `20261121000009`.

---

## 2c. Audit pra-T6 langkah [5/5] — hasil dan keterbatasan (24 November 2026)

### Matriks RLS otomatis (item 1) — `scripts/qa/rls_matrix.py`, `docs/qa/rls_matrix_2026-11-24.json`
**38/46 OK • 8 SKIP (BELUM DIUJI) • 0 GAGAL.** Semua probe di dalam transaksi lalu `ROLLBACK`.
- SKIP = wali (3, role belum aktif, tidak ada profil wali) dan penyetujuan target (5, tidak ada target berstatus `diajukan` di data dummy) → **BELUM DIUJI**, bukan lolos.
- Yang terbukti: semua 7 staf membaca; Musyrif menulis hanya halaqah diampu; Admin/Mudir menulis di mana pun; bulan terkunci menolak Musyrif/Masul dan menerima Admin; Hari Efektif hanya Admin/Mudir; profil hanya Admin/Mudir; anon disembunyikan RLS untuk semua tabel yang diuji.
- Catatan pengukuran: UPDATE/DELETE yang disembunyikan RLS berhasil "tanpa galat" tapi 0 baris; matriks menilai 0 baris sebagai ditolak. Kalau tidak, hasil palsu "DITERIMA".

### Uji otomatis frontend (item 2) — `tests/audit-rules.test.mjs`
`npm test` kini **14/14** (6 lama + 8 baru). Yang ditambahkan (cermin rumus `docs/SPEC.md` §5, dijalankan tanpa DB): selisih lintas buku memakai `item_position`, target bulanan = target harian × Hadir (boleh pecahan), capaian mundur/pengulangan tetap selisih negatif, khatam = putaran + 1, bulan terkunci (bulan 0 tutup, bulan efektif ikut `is_locked`, hanya Admin/Mudir yang lolos).

### Kinerja muat item (item 3) — **SELESAI di T5c (Opsi A)**

**Masalah awal:** halaman Input Al Qur'an (`InputPage.tsx`) memuat **semua** `curriculum_items` aktif
domain itu (128 buku, **9.177 item**). Dropdown hanya menampilkan 60, tetapi 9.177 baris diunduh dulu
lewat **129 permintaan** (+783,9 KB) → halaman input butuh beberapa detik.

**Perbaikan (Opsi A — pencarian di server):** migrasi `20261124000011_curriculum_search.sql` menambah
RPC `curriculum_items_search(subject, q, limit 60)` dan `curriculum_items_by_ids(ids)`. Halaman hanya
meminta 60 hasil yang cocok saat kotak dibuka/diketik; item yang sudah tersimpan diambil by-id.
`DropdownCari` mendapat mode `diServer` (bertunda 200 ms, urutan skor sama dengan versi klien).
Notifikasi "data belum lengkap" kini memakai data halaqah & pengampu dari halaman induk (tidak unduh ulang).

Rincian hasil dan angka: bagian **2e**. Opsi B/C (lazy per buku, cache klien) tidak diperlukan lagi.

### react-router (item 4) — **SUDAH DI-MERGE ke `main` (24 Nov 2026)**
- Dulu terpasang 6.30.6; kini **`react-router`/`react-router-dom` 7.18.6**.
- **GHSA-wrjc-x8rr-h8h6 (CVE-2026-53669)** *open redirect* dan **GHSA-337j-9hxr-rhxg (CVE-2026-53666)** *deserializeErrors*: keduanya tertambal di **7.18.0**; naik 6→7 adalah satu-satunya jalan (tidak ada patch mayor 6).
- **Alasan merge:** Mudir mengizinkan merge **hanya bila smoke E2E semua role lulus** di branch itu. Terbukti: `tsc` + `build` + `npm test 14/14` hijau, dan smoke E2E **29/29 PASS** di branch `test/react-router-7-smoke` (= `main` + react-router 7), lalu di-merge ke `main`.
- `npm audit`: react-router **tidak lagi** dilaporkan.

### Rencana ESLint (item 5) — **ditunda ke T9** (keputusan Mudir 24 Nov 2026)
Tidak ada `lint` di `package.json`. Rencana (tanpa mengubah kode sekarang): pasang `eslint` + `@typescript-eslint/*` + `eslint-plugin-react-hooks`; skrip `lint`; mulai dari aturan error ringan (hooks, unused, `any`), lalu tingkatkan. Dikerjakan di **T9**.

### Secret-scan & gitleaks (item 6)
`gitleaks` **tidak terpasang** (tidak bisa dipasang tanpa mengubah sistem). Karena itu pola ditambahkan ke `scripts/check_repo_safety.py`: `VERCEL_OIDC_TOKEN` (penugasan/issuer OIDC Vercel), `sb_secret_`, `service_role` mentah, dan `postgres://` (sudah ada, dipertegas). Diverifikasi: string tiruan terdeteksi; penyebutan nama tanpa nilai **tidak** salah-positif; `check_repo_safety.py` **LULUS** (rc 0).

### Kebugaran artefak QA (item 7)
`grep` pada `docs/qa/` dan `scripts/qa/` hanya menemukan penyebutan pola (metadata audit), **tanpa nilai rahasia nyata**. Semua berkas QA berisi data dummy NIS/nama.

---

## 2d. Hasil pra-T6 langkah [6] — jawaban Mudir + penutupan celah (24 November 2026)

Semua butir dikerjakan; T6 **belum** dimulai (urutan: [6] → merge react-router → T5c percepat input → T6).

| Butir | Hasil | Bukti |
|---|---|---|
| 1. Signup tertutup, login tetap jalan | **LULUS 9/9**. **Celah ditemukan & ditutup:** sebelumnya signup hanya tertutup karena seluruh provider email dimatikan (`external.email=false`) — itu **ikut mematikan login** (semua role 422 "Email logins are disabled"); dengan domain email valid signup justru **berhasil**. Kini `disable_signup=true`, provider email **aktif**: signup ditolak `422 signup_disabled`, login 7 role berhasil | `scripts/qa/test_auth_signup_closed.py`, `docs/qa/auth_signup_closed_2026-11-24.json`; diubah lewat Management API Supabase |
| 2. `students_without_halaqah()/_count()` | **LULUS 6/7 (1 SKIP: tidak ada profil wali)**. Jawaban: fungsi mengembalikan **SEMUA domain tanpa cek role** hanya bila `current_app_role() IS NULL` **dan** `session_user` = `postgres`/`service_role`/`supabase_admin` — yaitu koneksi admin/skrip lokal & PostgREST service_role, **bukan** pengguna aplikasi. authenticated tanpa profil (diuji lewat REST dengan token sungguhan) → **0 baris**; musyrif/mudarris → **0 baris**; anon ditolak 42501. Karena jalur itu **dipakai skrip QA lokal**, fungsi **tidak dihapus** | `scripts/qa/test_students_without_halaqah_p6.py`, `docs/qa/students_without_halaqah_p6_2026-11-24.json` |
| 3. `attendance_guard_override()` | **SELESAI**. EXECUTE dicabut dari `authenticated`, `public`, `anon`; trigger **tetap jalan** (fungsi `SECURITY DEFINER` → dijalankan sebagai pemilik). Uji B2 (musyrif ditolak, admin diterima) tetap lulus | migrasi `20261124000010_attendance_guard_revoke.sql` |
| 4. Uji regresi `scripts/qa/` | **LULUS 7/7**. (A) loop `pg_proc`: **20 fungsi** public, **0** punya EXECUTE untuk anon. (B) musyrif memanggil `create_academic_year`/`reorder_items`/`resequence_subject` **tidak mengubah data** (RLS INVOKER: 0 baris berubah; `create_academic_year` ditolak 42501) | `scripts/qa/regression_execute.py`, `docs/qa/regression_execute_2026-11-24.json` |
| 5. Uji DB pra-T6 16 → 14 | **SELESAI 16/16 PASS**. Penjelasan: tidak pernah ada "16" di repo; yang ada `run_pre_t6_db_tests.py` 14 uji (11-23) → 15 (11-24, +`B4_item_position_function_exists`), tanpa ada yang hilang. Uji **`E_hari_efektif_rabiul_awwal_3`** mengharapkan **3** (nilai benar) + uji Hari Efektif mustahil (di luar 1..31). Total **16/16** | `docs/qa/db_tests_2026-11-24.json` |
| 6. Smoke E2E per role | **LULUS 29/29 di `main`**, **29/29 di react-router 7**, **28/28 di produksi** (tanpa tulis data). Per role: login, halaman utama, kotak notifikasi, halaman Capaian, konsol bersih. Mudir juga **menyimpan satu capaian lewat UI** lalu menghapus **hanya** baris uji itu (data kembali bersih) | `scripts/qa/smoke_e2e.py`, `docs/qa/smoke_e2e_2026-11-24.json`, `..._prod.json` |
| 7. DATA-NOTES rentang Excel | **SELESAI**. `BZ5:B113` → **`BZ5:BZ113`** (dua tempat; lihat `DATA-NOTES.md` 3a) | `docs/DATA-NOTES.md` bagian 3a |
| Jawaban: Bulan 0 | **SESUAI, tanpa ubah kode**. Tahun kedua tanpa bulan 0; Syawwal 1448 memakai Ramadhan 1447; `create_academic_year(...,false)` tidak membuat/meminta Data Awal. Ditulis di SPEC 4a-1 | `scripts/qa/test_data_awal_tahun_kedua.py` — **5/5 PASS** |

Temuan data: **Hari Efektif Syawwal 1447 = 4 hari dan Rabiul Awwal = 3 hari adalah SAH** (bulan pembuka & libur ~2 pekan lebih), bukan kesalahan — lihat `docs/SPEC.md` 4a-2. Tidak ada lagi butir "janggal" untuk Hari Efektif.

## 2e. Hasil T5c — percepat halaman Input Al Qur'an (24 November 2026)

**Cara ukur:** `scripts/qa/measure_input_perf.py` (Playwright + Chrome). Halaman Input dibuka dari
jendela bersih, waktu dihitung dari navigasi sampai tombol **Simpan** muncul (form siap dipakai).
Baseline memakai build dari commit `6a97eed` di worktree terpisah (port berbeda), sesudah memakai build
commit ini. Semua di komputer & jaringan yang sama.

| Ukuran | Baseline (sebelum) | Sesudah (T5c) |
|---|---|---|
| Halaman siap (desktop) | **3,0–4,0 s** (3 putaran) | **1,44–1,95 s** (3 putaran) |
| Halaman siap (HP 360 px) | tidak diukur sebelum | **1,44 s** (3 putaran) |
| Permintaan `curriculum_items` | **128** permintaan | **2** (kosong, `by_ids` tanpa item) |
| Byte data item | **783,9 KB** | **≈0 KB** |
| Payload REST halaman ini | ~1,34–1,50 MB | **≈0,55 MB** (atau ~1,0 MB bila cache kosong) |
| Geser horizontal HP 360 px | - | **tidak ada** (`scrollWidth` 360 = lebar layar) |
| **Produksi (Vercel)** | **3,0–3,9 s**, 129 permintaan item (bundel lama) | **1,51–2,04 s**, **2** permintaan item; HP 360: 1,51–2,63 s; smoke produksi 28/28 |

- **Target "di bawah 1 detik" BELUM tercapai.** Sisa waktu ±1,4 s berasal dari penundaan jaringan ke
  database (`ap-southeast-1`): round-trip REST dari mesin ini **0,24–1,3 s** (median ≈0,4 s), dan halaman
  masih menjalankan **±20 permintaan berurutan** ke database. Query sendiri cepat (0,1–0,2 s). Hal ini
  dicatat sebagai keterbatasan jaringan, bukan rumus/daftar item.
- **Perhitungan tidak berubah:** dibandingkan 114 baris `v_monthly_report` (3 halaqah × 2 bulan) —
  identik sebelum/sesudah untuk label item, putaran, posisi, selisih, Hadir, Hari Efektif, target bulanan,
  `below_target`, dan `attendance_short`.
- **Uji:** `npm test` 14/14; `tsc` & `build` lulus; DB 16/16; regresi 7/7; banding Excel 7/7; data awal 5/5;
  no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP wali); matriks RLS 38/46 OK, 8 SKIP, 0 GAGAL;
  smoke E2E **29/29** (termasuk Mudir menyimpan satu capaian lewat UI lalu dikembalikan bersih).
- **Keamanan:** fungsi baru `SECURITY INVOKER` + cek `is_staff()`; EXECUTE hanya untuk authenticated &
  service_role; anon ditolak 42501. `pg_trgm` dipasang di skema **`extensions`** — saat sempat di `public`,
  uji regresi menangkap **31 fungsi ekstensi terbuka ke anon**; kini **0** fungsi public terbuka ke anon.

## 2f. Hasil T5c-2 — satu permintaan per tahap halaman Input (25 November 2026)

**Yang diubah:** `InputPage` tidak lagi menjalankan ±20 permintaan berurutan ke database.
Sekarang ada **2 RPC**:
- `input_alquran_boot()` → halaqah, bulan, pengampu (pembukaan halaman);
- `input_alquran_data(halaqah, bulan, bulan_lalu)` → bidang, Hari Efektif/kunci, santri, capaian,
  item terpilih, buku, kehadiran, catatan, pos/putaran/teks bulan lalu, pos/selisih bulan ini,
  dan bulan sesudahnya — **satu baris JSON**.

Migrasi `20261124000012_input_alquran_data.sql`; `SECURITY INVOKER` + cek `is_staff()` (pola koneksi
admin tanpa JWT seperti 000009/000011); EXECUTE hanya authenticated & service_role; **anon ditolak**.
Posisi, selisih, putaran, target bulanan, dan Hadir **tetap dibaca dari view**, bukan dihitung ulang.

| Ukuran | T5c (sebelum T5c-2) | T5c-2 (lokal, build) | T5c-2 (produksi) |
|---|---|---|---|
| Halaman siap, desktop | 1,44–1,95 s | **0,93–0,99 s** (5 putaran; 1 putaran 1,45 s) | **0,97–1,19 s** (5 putaran; 1 putaran 1,79 s) |
| Halaman siap, HP 360 px | 1,44 s | 0,93–1,44 s | **0,95–1,05 s** |
| Permintaan data (REST) | ±20 | **3** (boot, isi form, notifikasi) | **3** |
| Permintaan `curriculum_items` | 2 | **0** | **0** |
| Payload halaman | ~0,55 MB | ~0,54 MB | ~0,54 MB |

- **Target < 1 detik tercapai pada kondisi jaringan normal** (median ±0,97 s lokal & produksi).
  Sebagian pengukuran tertinggal di atas 1 s karena penundaan jaringan ke database (`ap-southeast-1`)
  yang tidak stabil — dicatat apa adanya, bukan diabaikan.
- **Perhitungan identik:** 114 baris `v_monthly_report` (3 halaqah × 2 bulan) sama persis sebelum/sesudah,
  dan setiap baris paket RPC dibandingkan langsung dengan view (`pos`, `putaran`, `item_label`,
  `prev_item_label`, `selisih`): **0 beda**.
- **Uji:** `npm test` 14/14; `tsc` & `build` lulus; DB 16/16; regresi 7/7; banding Excel 7/7; data awal 5/5;
  no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP wali); matriks RLS 38/46 OK, 8 SKIP, 0 GAGAL;
  smoke E2E **29/29** lokal (Mudir menyimpan satu capaian lewat UI lalu dikembalikan) & **28/28** produksi.

## 2g. Perbaikan bug label dropdown Input (T5c-3, 25 November 2026)

**Laporan Mudir:** di halaman Input (produksi, role Mudir), setelah memilih item, tombol dropdown
tetap menulis "— belum diisi —".

**Reproduksi** (`scripts/qa/repro_input_dropdown.py`, build lokal 4173, role Mudir, bulan Rabiul Awwal):

| Langkah | Sebelum perbaikan | Setelah perbaikan |
|---|---|---|
| a. Buka santri yang sudah punya nilai | label tampil (benar) | label tampil |
| b. Pilih item dari daftar | **"— belum diisi —"** | label pilihan tampil |
| c. Pilih lewat pencarian (mis. `quraisy` / `351`) | **"— belum diisi —"** | label pilihan tampil |
| d. Centang/batalkan "khatam, mulai putaran baru" | **centang tidak muncul** (item baru tak dikenali sebagai buku siklik) | centang muncul, bisa dicentang & dibatalkan |
| e. Muat ulang halaman | label tersimpan tampil | label tersimpan tampil |

Sapuan dropdown per role: Mudir, Admin, dan Musyrif/ah memiliki form Al Qur'an dan **0 placeholder
yang salah**. Masul Al Quran, Masul Wasilah, Masul Ghayah, dan Mudarris/ah tidak memiliki halaqah
Al Qur'an pada data dummy (penugasan mereka di Wasilah/Ghayah), sehingga halaman Input tidak
menampilkan form item — bukan kegagalan dropdown; form Wasilah/Ghayah memang milik T6.

**Akar masalah:** sejak T5c pencarian item dilakukan di server, daftar `opsi` dropdown hanya memuat
item yang **sudah tersimpan** (`item_terpilih` dari RPC). `DropdownCari` mencari label terpilih hanya
di daftar itu; item yang baru dipilih dari hasil pencarian tidak pernah masuk daftar, sehingga
`terpilih` tidak ditemukan dan tombol memakai teks kosong. Akibat turunan: `petaItem` di
`FormInputAlQuran` juga tidak mengenal item baru, sehingga keterangan "Bulan lalu" dan centang
"khatam" (yang membaca `siklik`) tidak tampil.

**Perbaikan (tanpa mengubah rumus):**
- `DropdownCari`: objek pilihan yang diklik (nilai + label + `siklik`) disimpan di state komponen;
  `onChange` meneruskan objek itu. Label benar walau item tidak ada di hasil pencarian terakhir.
- `FormInputAlQuran`: item baru disimpan beserta label & `siklik`, sehingga keterangan bulan lalu,
  centang khatam, dan nilai yang ditulis ke database memakai data yang benar.
- `InputPage`: hasil pencarian menyertakan `siklik`; `itemTambahan` (duplikat `items` sejak T5c-2) dibuang.
- Posisi, selisih, putaran, target, dan Hadir **tetap dibaca dari view database**.

**Dampak data:** sebelum dan sesudah perbaikan, `progress_entries` tetap **2.036 baris** dan
**0 baris** `entered_at` hari ini (baris seed bertanggal 22 Nov 2026, `entered_by` kosong). Uji E2E
menyimpan satu capaian dummy untuk membuktikan tulisan database, lalu **mengembalikan baris itu
persis** (item, putaran, entered_by, entered_at) — sudah diverifikasi; tidak ada baris yang dihapus.

**Celah uji lama:** `smoke_e2e.py` hanya memeriksa halaman termuat, simpan berhasil, dan konsol bersih;
ia tidak pernah memeriksa **teks tombol dropdown** setelah memilih. Uji baru
`scripts/qa/test_input_dropdown_e2e.py` menutup celah itu: pilih dari daftar, pilih lewat pencarian,
centang/batalkan khatam, simpan → periksa isi database → muat ulang → label harus tetap tampil.
Hasil: **9/9 LULUS** lokal dan **9/9 LULUS** di produksi; data uji pulih (2.036 baris).

**Uji lain:** `npm test` 14/14, `tsc` & `build` lulus, DB 16/16, regresi 7/7, banding Excel 7/7,
data awal 5/5, no-halaqah 9/9, tanpa-halaqah 13/13 (+6/7, 1 SKIP), signup tertutup 9/9,
matriks RLS 38/46 OK (8 SKIP, 0 GAGAL), smoke E2E **29/29** lokal & **28/28** produksi.

## 2h. T6a - Tabel capaian Ilmu Wasilah & Ilmu Ghayah (25 November 2026)

**Aba-aba Mudir:** T6 boleh dimulai, dipecah T6a (tabel) lalu T6b (input).

**Yang diubah**
- `src/pages/TabelWasilah.tsx` (baru): per mata pelajaran **Capaian bulan lalu / bulan ini / selisih / target**,
  lalu tabel anggota **Nama Santri, Hadir/HE, Izin, Sakit, Alpha, Catatan** (bentuk `docs/SPEC.md` 5.6).
- `TabelCapaian.tsx`: tulisan "dikerjakan pada T6" dihapus; Wasilah/Ghayah memakai `TabelWasilah`.
  Anggota kini hanya dari `halaqah_members` dengan `left_on is null`; mata pelajaran dari `halaqah_subjects`.
- `PemilihTahunBulan.tsx`: notifikasi "data belum lengkap" kini **per domain** (sebelumnya selalu menulis
  "capaian Al Qur'an" walau halaman Wasilah/Ghayah). Yang dihitung hanya santri yang punya halaqah di domain itu
  dan hanya mata pelajaran yang ditetapkan halaqahnya.

**Tidak ada perhitungan di React.** Posisi, selisih, Hadir, Hari Efektif, dan target dibaca dari
`v_monthly_report` / `v_attendance`. Bulan kosong = "belum diisi", bukan 0.

**Data DUMMY (izin khusus Mudir)**
- `scripts/db/fixes/2026-11-25_he_wasilah_ghayah_dummy.sql`: Hari Efektif **Wasilah & Ghayah = Al Qur'an**
  untuk bulan 1-7, plus kehadiran **0/0/0** untuk tiap anggota (dipilih Mudir, karena tanpa baris kehadiran
  Hadir tetap kosong). Skrip aman dijalankan ulang dan **tidak menimpa** nilai yang sudah ada.
- Alasan: Excel Wasilah/Ghayah **tidak punya** kolom HE/Hadir/izin/sakit/alpha.
- Hasil: 14 baris `month_domain_settings` Wasilah/Ghayah (HE 3-21), 756 baris kehadiran Wasilah,
  749 baris kehadiran Ghayah, total absen 0. **Wajib diganti data asli di T8/T10** (DATA-NOTES butir 3).
- **Tidak** dibuat `progress_entries` (capaian), target, atau catatan: itu tugas T6b/T7 dan tidak boleh dikarang.

**Uji `scripts/qa/test_t6a_tabel.py`: 14/14 LULUS** — baris view selalu punya entri asli; posisi = `item_position`;
Hadir = HE − (izin+sakit+alpha); santri tanpa halaqah tidak muncul (023/024); tidak ada posisi 0 palsu;
0 baris capaian Wasilah/Ghayah (belum dikarang); halaqah tanpa mata pelajaran dikenali (Level 6);
HE DUMMY = Al Qur'an bulan 1-7 dan tidak melebar ke bulan 8-12; kehadiran DUMMY 0/0/0 tanpa override;
tiap anggota punya kehadiran 7 bulan; anon 0 baris (RLS); authenticated boleh membaca `halaqah_subjects`.

**Tampilan diuji (Playwright, role Mudir):** halaman Capaian Ilmu Wasilah dan Ilmu Ghayah termuat tanpa galat
konsol, tulisan "dikerjakan pada T6" hilang, tabel anggota tampil (6 santri Level 1A, 13 santri Kelompok 1),
notifikasi menulis "capaian Ilmu Wasilah"/"capaian Ilmu Ghayah" (bukan Al Qur'an).

---

## 2i. T6b/T6c - Input Ilmu Wasilah & Ilmu Ghayah (25 November 2026)

**Aturan yang dilaksanakan:** input **sekali per halaqah x mata pelajaran**, disalin database ke
**semua anggota aktif** dalam **satu transaksi**; bulan 0 dan bulan terkunci ditolak oleh fungsi.

**Migrasi**
| Nomor | Isi |
|---|---|
| `20261125000013_wasilah_input.sql` | `wasilah_input_boot`, `wasilah_input_form`, `wasilah_input_save`, `wasilah_can_write`. SECURITY INVOKER, cek staf di dalam fungsi, anon tanpa EXECUTE. |
| `20261125000014_wasilah_input_hadir.sql` | Form memuat `hadir` & `effective_days` dari `v_attendance`; sebelumnya form menghitungnya di React (dilarang). |
| `20261125000015_masul_domain_write.sql` | **Keputusan Mudir:** Masul Wasilah/Masul Ghayah = penanggung jawab domain; policy tulis tambahan. |
| `20261125000016_masul_domain_scope_fix.sql` | **Koreksi temuan uji:** policy 000015 ikut memberi Masul Al Quran akses semua halaqah Al Qur'an. Dibatasi ke `wasilah`/`ghayah`; Al Qur'an tidak berubah. |

**Halaman**
- `/input` tetap Al Qur'an; `/input/alquran`, `/input/wasilah`, `/input/ghayah`.
  Domain yang ditawarkan mengikuti role (`domainInputUntuk`): Mudir/Admin tiga domain, Masul satu
  domain, Musyrif/ah Al Qur'an, Mudarris/ah Wasilah+Ghayah. Database tetap penjaga terakhir.
- **Satu permintaan per tahap** + **pencarian item di server**: halaman siap **0,86–0,87 s lokal**
  dan **median 0,95 s produksi** (5 putaran per domain). Target <1,5 s tercapai. Satu putaran
  produksi sempat 1,55 s karena jaringan ke database `ap-southeast-1`.
- Satu dropdown item **per mata pelajaran** (bukan per santri), memakai `DropdownCari` yang
  menyimpan objek pilihan + labelnya — pelajaran bug T5c-3. Nilai tersimpan tampil saat dibuka.
- Hanya mata pelajaran yang **ditetapkan halaqah** (`halaqah_subjects`) yang tampil. Level 6
  Wasilah (belum punya mapel) menampilkan pesan, bukan form kosong — penetapannya T8.
- Anggota yang tidak ikut halaqah domain itu tidak ditampilkan (023/024 tetap kasus uji).

**T6c (laporan Mudir saat T6):** keterangan "Bulan lalu" dulu baru muncul setelah item dipilih.
Kini tampil **sejak awal** (termasuk saat dropdown masih "— belum diisi —"), datanya dari view
(teks + putaran), bukan hitungan React. Bukti: bulan Jumadal Akhir — 3 dropdown kosong,
3 baris "Bulan lalu" berisi ("Karima - 1 (putaran 2)" dan seterusnya).

**Uji**
- `test_t6b_input_wasilah.py` **29/29**: salinan ke semua anggota; santri luar halaqah tidak
  tersentuh; anggota keluar tidak diubah; simpan ulang tidak menggandakan; dua mapel sekaligus;
  bulan 0 ditolak; item/mapel salah ditolak; RLS per role (14-22e); Masul tetap ditolak pada bulan
  terkunci dan pada Al Qur'an; anon ditolak; rollback bersih.
- `test_t6b_e2e.py` **14/14 lokal** dan **13/14 produksi** (satu putaran 1,55 s > batas 1,5 s pada
  pengukuran pertama; pengukuran 5 putaran terpisah memberi median 0,95 s): pilih → label tampil;
  simpan → database untuk semua anggota dengan item sama; muat ulang → label tetap tampil;
  konsol bersih; data uji dipulihkan.
- `test_t6a_tabel.py` **14/14**; E2E dropdown Al Qur'an **10/10** (termasuk langkah a2 baru).
- Matriks RLS **44/52 OK, 8 SKIP, 0 GAGAL** (6 sel baru untuk Masul per domain).
- Smoke per role **43/43** lokal dan **42/42** produksi (naik dari 29: tiap role kini juga memeriksa
  `/input/wasilah` dan `/input/ghayah`, termasuk bahwa role yang tidak berhak **dialihkan**).
- `npm test` 14/14, `tsc` & `build` lulus, DB 16/16, regresi 7/7, Excel 7/7, data awal 5/5,
  no-halaqah 9/9, tanpa-halaqah 13/13 (+6/7, 1 SKIP), signup tertutup 9/9.

---

## 2j. T6d - Tab domain di halaman Capaian (25 November 2026)

**Permintaan Mudir:** sub-menu Capaian dibuat seperti halaman Input — tab Al Qur'an / Ilmu Wasilah /
Ilmu Ghayah di bagian atas, di HP maupun desktop.

- **Komponen bersama `src/components/TabDomain.tsx`** (baru). Tab lama di `InputPage` (fungsi
  `PemilihDomain`) **dihapus** dan digantikan komponen ini; kedua halaman kini memakai satu kode.
- Tab memakai `<Link>` ke `${dasar}/${domain}`, jadi **tab aktif tercermin di URL**:
  `/capaian/wasilah`, `/input/wasilah`. Muat ulang dan tombol kembali bekerja tanpa keadaan di memori.
- **Halaman Capaian**: tab di atas judul-bagian, isi di `role="tabpanel"`. Rute tidak dikenal atau
  tidak boleh dilihat dialihkan ke domain pertama yang boleh (`domainCapaianUntuk`).
- **Visibilitas:** semua staf (Mudir, Admin, Masul Al Quran, Masul Wasilah, Masul Ghayah, Musyrif/ah,
  Mudarris/ah) melihat ketiga tab — sama persis dengan hak lihat yang SUDAH ada (`progress_read`,
  `halaqahs_read`, `students_read` memakai `is_staff()`; menu Capaian sejak awal menampilkan tiga
  submenu untuk semua role). Fungsi `domainCapaianUntuk` hanya **memusatkan** aturan itu.
  **RLS, view, dan perhitungan tidak berubah.**
- **Menu lama dihapus:** entri `children` pada menu Capaian di `roles.ts` dihapus, sehingga menu
  samping dan bilah bawah tidak lagi membuka submenu Capaian (digantikan tab).
- **Responsif:** HP 360 px — tiga tab dibagi rata (grid 3 kolom), tinggi sentuh **44 px**, tanpa
  geseran horizontal; desktop — tombol sebaris dengan lebar sesuai isi.

**Uji `scripts/qa/test_t6d_tab_capaian.py`: 28/28 LULUS lokal dan 28/28 produksi**
- desktop 1280 px: 3 tab terlihat, tab aktif awal Al Qur'an, klik tab mengganti URL dan isi tabel,
  muat ulang tetap di tab Wasilah, tombol kembali mengembalikan tab Al Qur'an, tab Ghayah bekerja;
- HP 360 px: lebar dokumen = lebar layar (tidak bergeser samping) di ketiga domain, 3 tab muat,
  tinggi tab >= 44 px, klik tab bekerja;
- 7 role: masing-masing melihat 3 tab (sesuai hak lihat yang ada);
- menu samping Capaian bukan lagi submenu; halaman Input memakai tab yang sama; konsol bersih.

**Uji lain:** `npm test` 14/14; `tsc` & `build` lulus; DB 16/16; regresi 7/7; Excel 7/7; data awal 5/5;
no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP); signup 9/9; matriks RLS 44 OK/8 SKIP/0 GAGAL;
T6a 14/14; T6b DB 29/29; E2E T6b 14/14; E2E input 10/10; smoke per role **43/43 lokal & 42/42 produksi**.

Tangkapan layar: `docs/qa/t6d/` (`hp360_capaian_*.png`, `desktop_0*_capaian_*.png`, `desktop_04_input_tab.png`).

---

## 2k. T6d2 - Masul boleh input di semua halaqah domainnya + jejak pengisi (25 November 2026)

**Keputusan Mudir (25 November 2026, menggantikan keputusan 3d):** **seragamkan** hak input ketiga Masul.
Masul Al Quran, Masul Wasilah, dan Masul Ghayah boleh **input capaian + catatan + kehadiran di SEMUA
halaqah domainnya** (walau tidak tercatat di `halaqah_teachers`). **Tetap ditolak:** domain lain, bulan
terkunci, bulan 0, dan menghapus. Pengampu (Musyrif/ah, Mudarris/ah) **tetap hanya halaqahnya sendiri**.
Rumus Hadir dan view **tidak berubah**. Jejak siapa mengisi/mengubah wajib tercatat.

- **Migrasi `20261125000017_masul_input_domain.sql`** (sudah dijalankan di produksi):
  - menulis ulang `progress_insert` / `progress_update`, `attendance_insert` / `attendance_update`,
    `notes_insert` / `notes_update` menjadi **satu aturan seragam untuk ketiga domain**:
    `is_full_access()` ATAU `month_is_open(...)` dan (`is_masul_of(domain)` ATAU pengampu halaqah itu);
  - **hak hapus tidak berubah** (`progress_delete`, `attendance_delete`, `notes_delete` tetap hanya
    `is_full_access()` = Mudir/Admin);
  - menghapus policy lama `progress_insert_masul_domain` / `progress_update_masul_domain` (khusus
    Wasilah/Ghayah) karena sudah tercakup aturan baru;
  - menambah kolom **`updated_by`** + **`updated_at`** pada `progress_entries`, `attendance`, dan
    `monthly_notes`, serta trigger **`catat_jejak`** (satu fungsi untuk tiga tabel).
- **Migrasi `20261125000018_catat_jejak_tanpa_jwt.sql`** (sudah dijalankan di produksi): koreksi
  trigger. Versi pertama memakai `is distinct from` sehingga pada koneksi **tanpa JWT** (seed/skrip
  `service_role`) `null is distinct from null` = FALSE dan jejak baris seed ikut tertimpa.
  Sekarang: bila `auth.uid()` NULL trigger **tidak menyentuh** baris yang sudah ada.
- **Arti jejak:** `entered_by`/`entered_at` = **pengisi terakhir**; `updated_by`/`updated_at` =
  **pengubah terakhir** (pengisi lama dipindahkan ke sini saat orang lain menimpa). Menyunting isian
  sendiri tidak menghapus jejak.
- **Kode**:
  - `src/lib/roles.ts` — `hanyaHalaqahDiampu()` kini **hanya** `musyrif`/`mudarris`; fungsi baru
    `bolehInputDomain(role, domain)` (Mudir/Admin semua domain, tiap Masul domainnya).
  - `InputAlQuranPage.tsx` & `InputWasilahPage.tsx` — daftar halaqah memakai `bolehInputDomain`,
    jadi Masul melihat **semua** halaqah domainnya dan pengampu tetap satu halaqah.
  - `TabelCapaian.tsx` — `.limit(2000)` (terpotong diam-diam di 1.000 baris) diganti `ambilSemua`
    + saringan domain, untuk menentukan bulan awal yang benar.
- **Uji baru**:
  - `scripts/qa/test_t6d2_masul_input.py` **68/68 LULUS** — matriks role x domain x tabel
    (capaian, kehadiran, catatan) untuk INSERT & UPDATE, tolak domain lain/bulan terkunci/bulan 0,
    tolak hapus untuk Masul & pengampu, terima hapus untuk Mudir, anon ditolak, dan uji jejak
    (`entered_by` terisi, `updated_by` mencatat pengubah). Semua penulisan di-ROLLBACK; jumlah baris
    **per domain** dibandingkan sebelum/sesudah.
  - `scripts/qa/test_t6d2_e2e_masul.py` **14/14 LULUS** — lewat UI: ketiga Masul ditawari semua
    halaqah domainnya, domain lain dialihkan, tombol **Simpan** benar-benar menulis capaian
    (`entered_by` tercatat), Musyrif tetap hanya halaqahnya, konsol bersih, data dipulihkan
    (jumlah & jejak sama).
  - `scripts/qa/rls_matrix.py` diperluas: **67 OK / 8 SKIP / 0 GAGAL** (sebelumnya 44 OK).
- **Pembersihan data (temuan saat menguji)**: dua uji sempat meninggalkan jejak di database produksi
  dan sudah dibersihkan/diperbaiki:
  - **1 baris capaian Wasilah** (`Santriwan fulan 51`, Shafar) tertinggal dari uji hapus matriks RLS
    yang me-COMMIT baris sasaran → dihapus; matriks kini menyiapkan baris **di dalam transaksi** lalu
    ROLLBACK.
  - **1 baris kehadiran Ghayah** (bulan Dzul Hijjah) hilang karena uji T6d2 menghapus baris kehadiran
    lama → dipulihkan (0/0/0); uji tidak lagi menghapus data lama dan kini memeriksa hitungan
    **per domain**.
- **Keadaan data setelah T6d2**: `progress_entries` 2.038 (2.035 seed + 3 baris uji Mudir bulan
  Jumadal Ula), capaian Wasilah/Ghayah **0**; `attendance` alquran 613 (606 + 7 baris uji Mudir
  bulan Jumadal Ula), Wasilah 756, Ghayah 749; `monthly_notes` 0.
- **Uji lain tetap hijau:** `npm test` 14/14; `tsc` & `build` lulus; DB 16/16; regresi 7/7; Excel 7/7;
  data awal 5/5; no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP); signup 9/9; T6a 14/14; T6b DB 29/29.
- **Produksi (25 November 2026)**: bundel `index-1de03EWI.js` **sama persis** dengan build lokal dari
  commit `fb95727`; smoke produksi **43/43 PASS**; pemeriksaan baca-saja sebagai ketiga Masul **7/7**
  (semua halaqah domainnya ditawarkan, domain lain dialihkan, Musyrif tetap satu halaqah).
- **Jejak uji smoke dipulihkan**: langkah "Mudir simpan" pada smoke kini ikut mengembalikan
  `entered_by`/`entered_at` baris lama (sebelumnya jejak 18 baris Rabiul Akhir berubah menjadi
  `entered_by = Mudir` tanpa perubahan nilai). Jejak produksi sudah dipulihkan: hanya 3 baris
  `entered_by = Admin` (uji Mudir) yang tersisa.
- Tangkapan layar: `docs/qa/t6d2/` (`masul_alquran_simpan.png`, `masul_wasilah_simpan.png`,
  `masul_ghayah_simpan.png`).

## 2l. T6d3 - Pembersihan data dan disiplin uji (25 November 2026)

**Perintah kerja Mudir:** hapus lagi 7 baris kehadiran Ramadhan + cari penyebabnya; pulihkan
nilai Shafar sesuai seed/Excel + laporkan penyebab perbedaannya; rekonsiliasi 2.039 vs 2.038;
ubah uji banding Excel menjadi penuh; tegakkan disiplin sidik jari database.

### 1. 7 baris kehadiran Ramadhan - DIHAPUS lagi, penyebab ditemukan
- **Penyebab:** penghapusan 23 Nov 2026 **tidak pernah dibuat sebagai skrip** (hanya dicatat di
  DATA-NOTES/CHANGELOG). Saat penyiapan sesi 24 Nov (sebelum commit pertama pukul 10:04), seed
  dijalankan ulang: `02_school_data.sql` membuka dengan `truncate public.attendance ...` lalu mengisi
  semua baris yang ada di Excel, termasuk 7 baris Ramadhan. Tidak ada uji yang menulis ke tabel
  `attendance` (diperiksa satu per satu di `scripts/qa`), jadi bukan uji.
- **Perbaikan permanen:** `scripts/db/fixes/2026-11-25_hapus_kehadiran_ramadhan.sql` (aman dijalankan
  ulang; hanya menghapus baris Ramadhan Al Qur'an **tanpa capaian**) + uji penjaga
  `scripts/qa/test_seed_bersih.py` (gagal bila baris itu muncul lagi). Dijalankan: 7 baris terhapus,
  kehadiran Al Qur'an **613 → 606**.

### 2. Nilai Shafar (izin/sakit/alpha) - DIPULIHKAN sesuai seed/Excel
- **Yang terbukti:** Excel dan seed sama (36 baris > 0; total S 24, I 43, A 6). Di database ke-36
  baris itu 0/0/0. **Tidak ada skrip/uji di repo yang menulis ke `attendance`** (semua hanya membaca).
  Tidak ada jejak perubahan: `updated_by`/`updated_at` baru ada sejak migrasi T6d2, dan koneksi tanpa
  JWT tidak mengisi `entered_by`. Semua baris Shafar bertanggal seed (22 Nov 04:10, `entered_by` NULL):
  baris tidak dibuat ulang, **nilainya** yang diubah. **Kesimpulan: perubahan manual di luar repo
  sebelum T6d2; sebab pastinya tidak dapat dibuktikan dari data yang tersedia.**
- **Tindakan:** `scripts/db/fixes/2026-11-25_pulihkan_shafar.sql` mengubah **hanya 37 baris** yang
  berbeda (36 bernilai > 0 + 1 bernilai 0); seed penuh tidak dijalankan. Diverifikasi oleh uji banding
  Excel penuh (semua 599 pasangan santri-bulan lolos) dan uji `--bulan 5` (93 santri, 0 berbeda).

### 3. Rekonsiliasi 2.039 vs 2.038 - SELISIH 1 BARIS DITEMUKAN
- Selisihnya **tepat satu baris**: `1443.dummy-nis.024`, **Kitabah Dzul Qa'dah (bulan 2)**, item
  **"Menyalin - 25"** (id seed `6352df74-...`). Baris itu ada di seed **dan** di Excel, tetapi tidak ada
  di DB. Seluruh baris seed lain (termasuk tetangga 024 di bulan 0/3/4/5/6/7) utuh.
- **Bukti waktu:** laporan `docs/qa/e2e_input_dropdown.json` (25 Nov 11:08) mencatat 2.039 baris;
  pada akhir T6d2 menjadi 2.038. Kolom jejak belum ada saat itu, jadi tidak ada catatan siapa/kapan.
  Kemungkinan paling masuk akal: SQL ad-hoc saat penyelidikan T6d2 menghapus baris berdasarkan kunci
  alami di luar transaksi. **Tidak dikarang:** baris dipulihkan dengan nilai seed asli
  (`scripts/db/fixes/2026-11-25_pulihkan_capaian_024.sql`), bukan dibuat baru.
- **Tambahan temuan T6d3:** versi lama `test_input_dropdown_e2e.py` menghapus semua baris dengan
  `entered_at >= mulai`; saat dijalankan hari ini ia menghapus **20 baris** seed (19 baris Rabiul Awwal
  + 1 baru) → 2.019. Skrip diuji ulang setelah diperbaiki, dan 20 baris dipulihkan dengan
  `scripts/db/fixes/2026-11-25_pulihkan_data_seed.py`. Capaian kembali **2.039**.
- **Rekap:** 2.036 seed + 3 baris Jumadal Ula (percobaan Mudir, tidak disentuh) = **2.039**.

### 4. Uji banding Excel menjadi PENUH
`scripts/qa/compare_alquran_full_excel.py` **7/7 PASS** — 109 santri, **599 pasangan santri-bulan**
(Data Awal + Syawwal..Rabiul Akhir), **1.673 sel capaian**:
1. kelengkapan (tidak ada santri-bulan Excel yang terlewat);
2. Hari Efektif sama;
3. Hadir DB = HE - (izin+sakit+alpha);
4. izin/sakit/alpha sama dengan Excel (semua bulan);
5. label capaian sama + posisi DB = `item_position` (+ putaran; `value_offset` buku dihormati);
6. ringkasan per bulan (jumlah santri/sel capaian).
Dua hal DICATAT, bukan galat (di luar T6d3): kolom H Excel tidak selalu = HE-(S+I+A) (aplikasi memang
mengabaikan kolom H, 10 sel berbeda); angka manual Excel sering beda dari posisi kumulatif (1.482 sel).

### 5. Disiplin uji & sidik jari database
- **`scripts/qa/db_fingerprint.py`** (baru): jumlah baris + checksum md5 seluruh isi **18 tabel**.
  Dipakai `--simpan` sebelum dan `--banding` sesudah setiap rangkaian uji; hasil wajib **SAMA**.
- **`scripts/qa/pulihkan_data.py`** (baru): menyimpan salinan penuh tiga tabel uji lalu memulihkan
  **persis** (hapus baris baru, kembalikan nilai + `entered_by`/`entered_at`/`updated_by`/`updated_at`).
- Uji yang menulis sudah memakainya: `test_t6d2_e2e_masul.py`, `test_t6b_e2e.py`,
  `test_input_dropdown_e2e.py`, `smoke_e2e.py`. **Smoke produksi kini HANYA MEMBACA**
  (`DATA_UJI` default 0 bila BASE_URL Vercel).
- Bukti: sidik jari identik (16.478 baris, 18 tabel) sebelum/sesudah E2E T6d2, T6b, dropdown,
  smoke lokal, dan smoke produksi.
- `AGENTS.md` bagian "Disiplin data dan uji" ditambahkan.

### 6. Hasil uji T6d3
`npm test` 14/14; `tsc` & `build` lulus; DB 16/16; regresi 7/7; Excel penuh **7/7**; Excel Rabiul
Awwal 7/7; data awal 5/5; no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP); signup 9/9; T6a 14/14;
T6b DB 29/29; T6b E2E 14/14; T6d2 DB 68/68; T6d2 E2E 14/14; dropdown E2E 10/10; matriks RLS 67/75
(8 SKIP); seed bersih 5/5; smoke lokal 43/43; smoke produksi 42/42 (baca saja).

### 7. Usulan (BELUM dibuat, menunggu persetujuan Mudir): Supabase khusus QA sebelum T9/T10
**Masalah:** database lokal = produksi, jadi satu uji yang salah bisa merusak data dummy (atau nanti
data asli). **Usulan:** buat **satu proyek Supabase kedua** (`kusafa-qa`) khusus uji.
- Langkah: (1) buat proyek baru region Singapore; (2) terapkan semua migrasi + seed dummy; (3) buat
  akun dummy (`npm run seed:users`) di proyek itu; (4) `.env.qa` berisi URL/anon key QA — **jangan
  pernah** di-commit; (5) skrip uji menerima `QA_DATABASE_URL`; (6) Vercel preview (opsional) memakai
  QA env; (7) jalankan seluruh rangkaian uji di QA + sidik jari di sana; produksi hanya smoke baca.
- Dampak: biaya satu proyek Supabase (free tier cukup untuk 109 santri dummy); data produksi tidak
  pernah ditulis uji; perlu disiplin `.env.qa` (rahasia tidak boleh masuk repo); perlu satu kali
  penyiapan ±1 jam.
- **Belum dibuat** — perintah kerja T6d3 melarang membuatnya sekarang.

## 2m. T6e - Hapus capaian + log perubahan (25 November 2026)

**Perintah Mudir:** Admin/Mudir dapat menghapus capaian yang salah input (Al Qur'an, Wasilah, Ghayah);
Masul & pengampu tetap hanya input/menimpa. Satu mekanisme log perubahan untuk UPDATE+DELETE pada tiga
tabel. Bulan terkunci boleh dengan konfirmasi eksplisit. Cakupan satu capaian + massal. Lewat RPC.

### Langkah 0 - E2E pengampu yang belum pernah diuji lewat UI
`scripts/qa/test_t6e_langkah0_pengampu.py` **12/12 LULUS**, sidik jari **SAMA**:
- **Mudarris/ah** (Ilmu Wasilah): hanya halaqah yang diampu, Simpan menulis ke semua anggota,
  label tampil lagi setelah muat ulang.
- **Musyrif/ah** (Al Qur'an): hanya halaqah yang diampu, Simpan menulis capaian, konsol bersih.
- **Halaqah Level 6 (Ilmu Wasilah):** 4 anggota, 0 mata pelajaran, 0 pengampu → halaman terbuka tanpa
  galat, **tidak menawarkan mata pelajaran**, dan **tidak menulis apa pun** (capaian Level 6 = 0).

### Migrasi (2 berkas)
- **`20261125000019_hapus_capaian_log.sql`**: tabel `change_log` + trigger `catat_perubahan` (UPDATE/DELETE
  pada `progress_entries`, `attendance`, `monthly_notes`) + 4 RPC: `hapus_capaian_info`,
  `hapus_capaian`, `hapus_capaian_massal_info`, `hapus_capaian_massal`. Cek `is_full_access()` di dalam
  fungsi; `EXECUTE` hanya authenticated (anon dicabut). Log: RLS SELECT hanya `is_full_access()`,
  INSERT/UPDATE/DELETE/TRUNCATE dicabut dari authenticated, anon tanpa akses.
- **`20261125000020_log_abaikan_update_kosong.sql`**: UPDATE dengan `to_jsonb(new) = to_jsonb(old)`
  **tidak** dicatat. Tanpa ini, `pulihkan_data` menghasilkan 2.111 baris log palsu dalam satu uji.

### Aturan hapus (yang dipilih dan dijelaskan)
- **Bulan terkunci:** boleh untuk Mudir/Admin, **wajib** `p_setuju_terkunci = true`; tanpa itu ditolak.
- **Bulan sesudahnya terisi:** pembanding bulan sesudahnya akan berubah → **ditolak** dengan pesan
  "hapus mulai dari bulan terakhir, atau beri konfirmasi eksplisit"; dengan `p_setuju_lanjutan = true`
  diizinkan. Bila capaian itu **khatam/putaran baru** (`putaran > putaran bulan lalu`), pratinjau
  melaporkan `mulai_putaran_baru` dan dialog memperingatkan.
- **Bulan 0 (Data Awal):** ditolak (bukan bulan input staf).
- **Massal** (halaqah × mapel × bulan): pratinjau mengembalikan **jumlah santri + daftar nilai**;
  hapus massal juga menghormati konfirmasi terkunci/lanjutan.

### UI
- `src/components/DialogHapusCapaian.tsx` (baru): dialog menyebut **santri/nama (atau jumlah santri),
  bidang, bulan, nilai + posisi**, peringatan putaran, dan pilihan konfirmasi (terkunci / bulan
  sesudahnya). Tombol Hapus **nonaktif** sampai konfirmasi dicentang.
- `TabelCapaian.tsx`: tombol **"Hapus capaian <bidang>"** per santri (tabel Al Qur'an desktop + dialog
  detail HP + tabel Wasilah/Ghayah) dan baris tombol **"Hapus semua <mapel>"** (massal). Hanya tampil
  untuk Mudir/Admin (`profile.role`), dan RPC tetap penjaga akhir.
- Setelah hapus, tabel dimuat ulang → sel kembali **“belum diisi”** (bukan 0), dan pesan hasil tampil.

### DATA UJI MUDIR (jawaban T6d3) - dijalankan sebagai uji penerimaan
- **(a) 3 baris capaian Jumadal Ula** dihapus **lewat fitur baru** (UI, bukan SQL):
  `scripts/qa/test_t6e_uji_penerimaan.py` **15/15 LULUS**. Isi log (tabel `change_log`):
  tiga baris `progress_entries`/`delete`/`aktor_role = mudir`/`sumber = aplikasi`, dengan `nilai_lama`
  memuat `item_id` dan `putaran` (Kitabah `IBQ PAUD - 1` putaran 1, Tahfidz `Al Fatihah - 1` putaran 1,
  Tilawah `Karima - 1` putaran 2). Sidik jari berubah **tepat −3 capaian** dan **+3 baris log**;
  tidak ada tabel lain yang berubah. Capaian sekarang **2.036** (kembali ke jumlah seed).
- **(b) 7 baris kehadiran Jumadal Ula** isinya: `izin/sakit/alpha = 0/0/0`, override NULL,
  `entered_by = Admin`, `25 Nov 2026 02:14` (detik yang sama dengan capaian percobaan), halaqah
  HLQ-PA-1. Bulan 8 belum punya Hari Efektif. **Jelas percobaan** → dihapus lewat
  `scripts/db/fixes/2026-11-25_hapus_kehadiran_jumadal_ula.sql` (7 baris, tercatat di log sebagai
  `skrip:postgres`). Kehadiran Al Qur'an **606 → 599** (sama dengan jumlah baris seed). Total
  kehadiran 2.104.

### Uji
- `test_t6e_hapus_capaian.py` **35/35** (DB, transaksi + ROLLBACK): role (3 Masul + pengampu + anon
  ditolak; Mudir/Admin diterima), pratinjau, hapus satu, massal, bulan terkunci (tolak/terima),
  bulan sesudahnya terisi (tolak/terima), bulan 0, putaran, log DELETE & UPDATE di tiga tabel,
  UPDATE tanpa perubahan tidak dicatat, log tanpa JWT `skrip:postgres`, log tidak bisa
  diubah/dihapus/ditulis dari aplikasi, Masul tidak bisa membacanya, anon ditolak.
- `test_t6e_e2e_hapus.py` **16/16** (UI): Masul tidak melihat tombol; dialog menyebut
  santri/bulan/nilai; hapus satu & massal; bulan terkunci minta centang (tombol nonaktif sebelum
  dicentang); data dipulihkan persis; log bertambah.
- `test_t6e_uji_penerimaan.py` **15/15** (permanen, tidak dipulihkan — perintah Mudir).
- `test_t6e_langkah0_pengampu.py` **12/12**.
- Uji lama hijau: `npm test` 14/14; `tsc` & `build`; DB 16/16; regresi 7/7; Excel penuh 7/7; Excel
  Rabiul Awwal 7/7; data awal 5/5; no-halaqah 9/9; tanpa-halaqah 13/13 (+6/7, 1 SKIP); signup 9/9;
  T6a 14/14; T6b 29/29 & E2E 14/14; T6d2 68/68 & E2E 14/14; dropdown 10/10; matriks RLS 67/75;
  seed bersih **6/6**.
- **Sidik jari:** SAMA (16.468 baris, 19 tabel) untuk semua rangkaian uji T6e, kecuali uji penerimaan
  yang memang menghapus 3 capaian + 7 kehadiran (perubahan dilaporkan tepat).

### Catatan penting
- **Log bersifat append-only.** Uji yang menulis MEMANG menambah baris log; `db_fingerprint.py` kini
  memeriksa log **terpisah** (boleh tumbuh, baris lama wajib utuh — dibuktikan dengan checksum
  potongan lama, dan alat ini terbukti menangkap baris log lama yang diubah). `pulihkan_data.py`
  sengaja tidak menyentuh log.
- **Seed ulang (TRUNCATE)** tidak memicu trigger baris → tidak tercatat di log; penjaga tetap
  `test_seed_bersih.py` + sidik jari.
- Semua penulisan uji T6e memakai `pulihkan_data.py` yang kini **memasukkan kembali baris yang dihapus**
  (bukan hanya memperbaiki baris yang masih ada).

### Catatan data yang perlu keputusan Mudir (bukan bagian T6d2)

1. **7 baris `attendance` Ramadhan (Al Qur'an) tanpa capaian** masih ada di database, padahal
   `docs/DATA-NOTES.md` butir 3 mencatat penghapusannya (606 → 599) sudah disetujui 23 November 2026.
   Baris ini bertanggal seed (22 November) dan tidak tersentuh T6d2. Perlu keputusan: dihapus lagi
   atau dipertahankan.
2. **Nilai izin/sakit/alpha Shafar (bulan 5) di database berbeda dari berkas seed** (36 baris di seed
   bernilai > 0, di database 0). Tidak ada uji yang memeriksa bulan itu dan tidak ada jejak perubahan
   (kolom jejak baru ada sejak T6d2). Perlu keputusan: ikuti seed atau pertahankan database.

---

## 2n. T7 [1b/2] - fondasi target dinamis (26 November 2026)

**Cakupan sesi ini:** database + RPC + uji + dokumen. **UI `/target` belum dikerjakan** (T7 [2/2]).

### effective_month_id 327 target lama: SEBELUM vs SESUDAH (tidak berubah)

| Waktu | Nilai | Jumlah |
|---|---|---|
| SEBELUM T7 (seed `20261121000004` + `supabase/seed/02_school_data.sql`) | `52c4961d-6f33-5abc-bcc8-89b3e94c8cf7` = Data Awal 1447, `month_no=0` | **327** |
| SESUDAH migrasi `000021`-`000031` (query langsung 26 Nov 2026) | `52c4961d-...` = Data Awal 1447, `month_no=0` | **327** |

**Tidak ada perubahan.** Berkas migrasi final `000021` **tidak** memuat backfill `effective_month_id`;
kolom itu sudah ada sejak `20261121000004` dan tidak pernah diubah oleh T7. Karena data lama tidak
berubah, tidak ada persetujuan Mudir yang diperlukan untuk butir ini. Bulan 0 tetap sah sebagai titik
mulai target ("berlaku dari Data Awal") dan tidak menghasilkan `target_monthly` di bulan 0.

### Yang ditambahkan
- **Kolom `targets`:** `alasan_tolak`, `rejected_by`, `rejected_at`, `entered_by`, `entered_at`,
  `updated_by`, `updated_at`; enum `target_status` + `dibatalkan`.
- **RPC:** `ajukan_target`, `setujui_target`, `tolak_target` (alasan wajib), `ubah_target` (baris baru),
  `ajukan_target_massal_alquran` (per santri), `riwayat_target`, `batalkan_target` (hanya pengaju,
  hanya status `diajukan`), plus helper `target_*`.
- **Kunci tulis:** policy INSERT/UPDATE/DELETE `targets` **dihapus**; privilege tulis dicabut dari
  `anon`/`authenticated`; `SELECT` tetap untuk staf. Seluruh perubahan hanya lewat RPC.
- **Audit:** trigger `catat_jejak_targets` (BEFORE INSERT/UPDATE) mengisi `entered_*`/`updated_*`;
  trigger `catat_perubahan_targets` (AFTER UPDATE/DELETE) menulis `change_log` nilai lama + baru.
- **View:** `target_monthly` = NULL bila tidak ada target / Hari Efektif belum diatur / bulan 0;
  = 0 hanya bila target harian ada dan Hadir = 0; target bulanan (Wasilah/Ghayah) = `amount` tanpa
  dikali Hadir. Individu didahulukan dari halaqah; tiebreak `created_at desc, id desc`.

### Bukti uji
- `scripts/qa/test_targets_t7.py`: **34/34 LULUS**, semua tulis di transaksi `ROLLBACK`, sidik jari SAMA.
  Mencakup: pengampu ajukan/tidak setujui; Masul domain sendiri vs lintas domain; Mudir/Admin; anon;
  target `diajukan`/`ditolak` tidak dipakai laporan; tolak wajib alasan; `ubah_target` baris baru;
  massal Al Qur'an; riwayat; bulan 0; bulan lewat/terkunci hanya Mudir/Admin + konfirmasi; kasus (f)
  kosong vs 0 vs bulan 0 NULL; individu vs halaqah; tiebreak; Wasilah/Ghayah bulanan tidak dikali
  Hadir; tulis langsung ditolak; anon tanpa EXECUTE untuk 13 fungsi target.
- `scripts/qa/verify_t7_report_unchanged.sql`: rumus laporan **sebelum** vs **sesudah** pada seluruh
  **2.036 baris Al Qur'an** → `beda_lama_baru = 0`, `beda_baru_lama = 0` untuk pos, selisih, hadir,
  effective_days, target_amount, target_period, target_monthly, below_target, attendance_short.
- `rls_matrix.py`: **94/97 OK, 3 SKIP, 0 GAGAL**. Semua tulis langsung `targets` ditolak untuk semua
  role (termasuk Mudir/Admin); SELECT staf diterima, anon ditolak. 3 SKIP tetap wali/target `diajukan`.
- Uji lama dijalankan ulang: `run_pre_t6_db_tests.py` 16/16, `regression_execute.py` 7/7,
  `compare_alquran_full_excel.py` 7/7, `compare_rabiul_awwal_excel.py` 7/7, `test_t6e_hapus_capaian.py`
  35/35 (dengan prasyarat bulan 8 sementara, dipulihkan + sidik jari SAMA), `test_t6a_tabel.py` 14/14,
  `test_t6b_input_wasilah.py` 29/29, `test_t6d2_masul_input.py` 68/68, `test_seed_bersih.py` 6/6,
  `test_data_awal_tahun_kedua.py` 5/5, `test_no_halaqah.py` 9/9, `test_students_without_halaqah.py`
  13/13, `test_students_without_halaqah_p6.py` 6/7 (1 SKIP wali), `test_auth_signup_closed.py` 9/9,
  `npm test` 14/14. `typecheck` hijau; `build` berhasil.
- **Sidik jari:** 16.504 baris, 19 tabel, **SAMA** sebelum/sesudah rangkaian uji T7. Perubahan skema
  (`+36` target DUMMY dan kolom baru) sudah terjadi **sebelum** sidik jari pembanding di sesi ini;
  kolom baru tidak mengubah baris lama.

### DUMMY yang harus diganti
- **25 target Wasilah + 11 target Ghayah** = DUMMY, `amount=1`, `bulanan`, berlaku Syawwal 1447,
  catatan `DUMMY - target sementara Wasilah/Ghayah...`. Skrip: `scripts/db/fixes/2026-11-26_t7b_target_dummy_wasilah_ghayah.sql`.
  Wajib diganti data asli di T8/T10. Sudah dicatat di `docs/DATA-NOTES.md`.

### Belum selesai (T7 [2/2])
- Halaman `/target`: daftar target, form ajukan/ubah, persetujuan Masul, penolakan dengan alasan,
  pembatalan, riwayat, dan konfirmasi bulan lewat/terkunci.
- Uji E2E UI T7.
- Verifikasi produksi/smoke setelah UI selesai.

---

## 3. Status Supabase

Project `kusafa`, ref `vcmamapzkhzgikpsvcdo`, region `ap-southeast-1` (Singapore).

### Migrasi
42 berkas migrasi, **keempatpuluh duanya tercatat sudah dijalankan** di `supabase_migrations.schema_migrations`:

| Versi | Nama |
|---|---|
| 20261121000001 | core_calendar |
| 20261121000002 | students_curriculum |
| 20261121000003 | halaqah |
| 20261121000004 | targets_progress |
| 20261121000005 | functions_views |
| 20261121000006 | rls |
| 20261121000007 | harden_function_grants |
| 20261121000008 | month_zero_not_open |
| 20261121000009 | students_without_halaqah |
| 20261124000010 | attendance_guard_revoke |
| 20261124000011 | curriculum_search (T5c) |
| 20261124000012 | input_alquran_data (T5c-2) |
| 20261125000013 | wasilah_input (T6b) |
| 20261125000014 | wasilah_input_hadir (T6b) |
| 20261125000015 | masul_domain_write (T6b) |
| 20261125000016 | masul_domain_scope_fix (T6b) |
| 20261125000017 | masul_input_domain (T6d2 - seragamkan hak Masul + kolom jejak) |
| 20261125000018 | catat_jejak_tanpa_jwt (T6d2 - koreksi trigger tanpa JWT) |
| 20261125000019 | hapus_capaian_log (T6e - RPC hapus capaian + tabel change_log) |
| 20261125000020 | log_abaikan_update_kosong (T6e - jangan catat UPDATE tanpa perubahan) |
| 20261126000021 | targets_dinamis (T7a - view target bulan 0/kasus f, helper) |
| 20261126000022 | targets_rpc (T7a - ajukan/setujui/tolak) |
| 20261126000023 | targets_rpc2 (T7a - ubah/massal/riwayat) |
| 20261126000024 | targets_grants (T7a - EXECUTE hanya authenticated) |
| 20261126000025 | targets_rpc_fix_volatile (T7a) |
| 20261126000026 | targets_view_f_fix (T7a - kasus f) |
| 20261126000027 | targets_view_tiebreak (T7a - deterministik) |
| 20261126000028 | targets_status_cancel (T7a - enum dibatalkan) |
| 20261126000029 | targets_rpc_only_audit_cancel (T7a - kunci tulis + RPC batalkan) |
| 20261126000030 | targets_massal_xor_fix (T7a - massal per santri) |
| 20261126000031 | targets_audit_semantics (T7a - jejak pengubah) |
| 20261126000032 | targets_tujuan_akhir (T7c - butir tujuan akhir Wasilah/Ghayah, constraint, unique index, REVOKE PUBLIC/anon) |
| 20261127000033 | halaqah_mapel_aktif (T7c [2/3] - mapel aktif halaqah per bulan) |
| 20261127000034 | wasilah_simpan_gabungan (T7c [2/3] - simpan capaian + target bulan depan) |
| 20261127000035 | v_monthly_report_tujuan_akhir (T7c [2/3] - laporan Wasilah/Ghayah = butir/posisi target) |
| 20261128000036 | kewajiban_target_gabungan (T7c [2/3] - keputusan ⓐ + tutup jalur simpan lama) |
| 20261129000037 | rls_select_performa (pecah policy tulis jadi insert/update/delete + subselect baca) |
| 20261129000038 | targets_paket_alquran (T7d [1/2] - pengajuan_id + RPC paket) |
| 20261129000039 | targets_paket_matriks_baca (T7d [1/2] - matriks baca per santri) |
| 20261129000040 | targets_paket_ui_baca (T7d [2/2] - data UI paket) |
| 20261129000041 | targets_paket_matriks_grants (T7d [2/2] - kembalikan GRANT/REVOKE target_paket_matriks) |
| 20261130000042 | t8a_kalender_bulan_berjalan (T8a [1/2] - app_settings + set_bulan_berjalan, kolom keterangan, kunci_bulan/buka_kunci_bulan, kalender_matriks, audit catat_perubahan_setelan) |

Migrasi berikutnya wajib memakai nomor `20261126000033_...` dan **tidak boleh** mengubah berkas lama.

### RLS (Row Level Security)
- **19 dari 19 tabel** memiliki `relrowsecurity = true` (termasuk `change_log`, hanya SELECT).
- **42 kebijakan** tersebar di **19 tabel** (diperiksa langsung 26 Nov 2026): `attendance`, `monthly_notes`,
  `progress_entries` masing-masing 4; `targets` **hanya 1 (SELECT)**; `change_log` 1 (hanya SELECT); sisanya 2.
- `targets` sejak T7 **tidak punya policy INSERT/UPDATE/DELETE** dan privilege tulis dicabut dari
  `anon`/`authenticated`; seluruh perubahan target lewat RPC (`SECURITY DEFINER`, cek hak di dalam).
- `targets_read` tetap `is_staff()`: semua staf membaca, anon tidak.

### Fungsi dan view
- **50 fungsi** di skema `public` (diperiksa langsung 26 Nov 2026). Tambahan T7: `target_bulan_berjalan`,
  `target_info_konfirmasi`, `target_cek_konfirmasi`, `target_boleh_ajukan`, `target_validasi_bentuk`,
  `ajukan_target`, `setujui_target`, `tolak_target`, `ubah_target`, `ajukan_target_massal_alquran`,
  `riwayat_target`, `batalkan_target`, `catat_jejak_target`.
- **4 view**: `v_monthly_report`, `v_monthly_report_base`, `v_attendance`, `v_months_ordered`.

### Isi seed (data dummy, hasil hitung langsung)

| Tabel | Baris |
|---|---|
| `academic_years` | 1 |
| `hijri_months` | 13 |
| `subjects` | 9 |
| `books` | 158 |
| `curriculum_items` | 10.954 |
| `students` | 109 |
| `guardians` | **0** |
| `student_levels` | 217 |
| `halaqahs` | 38 |
| `halaqah_members` | 324 |
| `halaqah_teachers` | 55 |
| `halaqah_subjects` | 78 |
| `targets` | **364** (328 Al Qur'an + 25 DUMMY Wasilah + 11 DUMMY Ghayah bentuk tujuan akhir) |
| `progress_entries` | 2.036 |
| `attendance` | 599 (berkas seed; DB produksi 613 - lihat 2k) |
| `monthly_notes` | **0** |
| `month_domain_settings` | 7 |
| `profiles` | 24 |

Catatan:
- `month_domain_settings` **hanya berisi domain `alquran`** untuk bulan 1-7 (Syawwal s.d. Rabiul Akhir), `is_locked` semuanya `false`. Belum ada baris Wasilah maupun Ghayah, dan bulan 8-12 belum punya Hari Efektif.
- `guardians` dan `monthly_notes` kosong: fitur wali belum aktif, catatan bulanan belum pernah diisi pada data uji.

---

## 4. Status Vercel

| Hal | Hasil |
|---|---|
| Project | `kusafa-app` (akun `pencapaiansantrikusafa`), terhubung ke repo GitHub |
| Deploy terakhir | status **Ready** (Production) |
| Halaman utama | `HTTP 200`, judul "KUSAFA - Evaluasi dan Capaian Santri" |
| Bundel yang disajikan | `/assets/index-BR2k_-OJ.js` (react-router 7.18.6) — **sama persis** dengan hasil `npm run build` lokal dari commit `0378f87` |
| Sambungan Supabase | **TERBUKTI 24 Nov 2026**: smoke E2E produksi **28/28 PASS** (7 role login, halaman utama, kotak notifikasi, halaman Capaian, konsol bersih) tanpa menulis data |
| Environment | hanya `VITE_SUPABASE_URL` dan `VITE_SUPABASE_ANON_KEY` (menurut catatan setup; isi nilainya tidak diperiksa ulang dan tidak boleh ditulis di repo) |

Catatan: teks "Tersambung ke Supabase." yang dulu dipakai pada tahap F **sudah tidak ada** di kode sumber (itu halaman uji sementara). Halaman pertama sekarang adalah formulir login. Jadi pertanyaan "apakah situs menampilkan 'Tersambung ke Supabase.'" jawabannya: tidak lagi, dan itu wajar - bukti sambungan sekarang adalah login berhasil.

---

## 5. Rute dan halaman yang benar-benar ada

Dari `src/App.tsx`:

| Rute | Komponen | Keadaan |
|---|---|---|
| `/` | `Beranda` | Mengalihkan ke menu pertama sesuai role |
| `/capaian` | pengalihan | ke `/capaian/alquran` |
| `/capaian/:domain` | `CapaianPage` | Berfungsi untuk ketiga domain (tab Al Qur'an / Ilmu Wasilah / Ilmu Ghayah); tombol hapus capaian untuk Mudir/Admin (T6e) |
| `/santri/:id` | `SantriPage` | Berfungsi |
| `/input` | `InputPage` | Berfungsi (tab Al Qur'an / Ilmu Wasilah / Ilmu Ghayah) |
| `/target`, `/target/:domain` | `TargetPage` | Berfungsi (T7 [2/2]); form Wasilah/Ghayah mengirim `amount` sampai T7c [3/3] |
| `/kurikulum` | `PlaceholderPage` | Belum diisi (T8) |
| `/halaqah` | `PlaceholderPage` | Belum diisi (T8) |
| `/pengaturan` | `PlaceholderPage` | Belum diisi (T8) |
| `*` | `Beranda` | Rute tak dikenal dialihkan |

---

## 6. Bug dan galat yang diketahui

**Tidak ada galat build, tsc, atau uji.** Yang berikut ini adalah keterbatasan yang diketahui, bukan galat yang menggantung:

1. **Dropdown item dibatasi 60 hasil pertama** (`batasTampil`). Sudah diringankan: pencarian bisa memakai nomor ("88" atau "menyalin 88") dan panel menulis "Menampilkan 60 dari N". Item ke-61 dan seterusnya tetap harus lewat pencarian yang lebih spesifik.
2. **Label item bisa sama antar mata pelajaran** karena buku yang sama dipakai lebih dari satu bidang (mis. Juz 'Amma di Tilawah dan Kitabah). Sudah diatasi dengan awalan nama mata pelajaran ("Tahfidz · An Naba' - 40"). Label di database tidak diubah.
3. **69 capaian pada data dummy lebih kecil dari bulan sebelumnya** (Tahfidz 27, Kitabah 26, Tilawah 16; menyentuh 49 santri). Keputusan Mudir: dibiarkan karena dummy dan akan dihapus di T10. Di aplikasi, bidang seperti ini tampil dengan penanda ⚠ dan tidak ditanyakan bila tidak diubah.
4. **Hari Efektif belum bisa diisi dari aplikasi** (T8). Akibatnya bulan 8-12 tidak diperiksa oleh notifikasi "data belum lengkap" selama `month_domain_settings` belum punya barisnya. Ini disengaja dan sudah disepakati (opsi B, 23 Nov 2026).
5. **Kinerja memuat daftar item**: catatan sesi sebelumnya menyebut sekitar 4,7 detik untuk ±1.000 baris karena diambil per buku. **BELUM DIVERIFIKASI ulang** pada sesi ini.
6. ~~Kerentanan `react-router` 6.x~~ **SELESAI**: naik ke react-router 7.18.6 (branch `chore/react-router-fix` sudah di-merge 24 Nov 2026). Bila `npm audit` masih menyebut 2 kerentanan, periksa ulang dengan `npm audit --omit=dev` sebelum menyimpulkan.
7. **Level 6 belum punya pengampu dan jadwal** (4 santri). Ini data, bukan kode; menunggu keputusan Mudir.
8. ~~**Hari Efektif Rabiul Awwal hanya 3 hari** sedangkan bulan lain 15-21.~~ **BUKAN MASALAH (koreksi Mudir 24 Nov 2026):** 3 hari **BENAR** karena libur ~2 pekan lebih. Nilai 19 dibatalkan dan dipulihkan ke 3. Excel sumber tidak perlu diubah.
9. ~~Pendaftaran (signup) publik masih aktif~~ **SELESAI (24 Nov 2026)**: `disable_signup = true` lewat Management API; signup ditolak `422 signup_disabled` (diuji `test_auth_signup_closed.py` 9/9). Akun baru hanya dibuat Admin.
10. **Log `change_log` tumbuh terus (append-only)**: 96 baris saat penutupan sesi T6e. Belum ada pemangkasan/retensi; bila perlu, keputusan Mudir (T9/T10).
11. **8 sel matriks RLS masih SKIP**: menunggu profil `wali` dan contoh target berstatus `diajukan` (T9).

## 2o. T7 [2/2] - UI `/target` + notifikasi target (26 November 2026)

**Cakupan sesi ini:** UI target, notifikasi target, tampilan kolom target, dan uji baca-saja.
Uji UI yang **menulis** diselesaikan pada bagian **2p** (38/38, sidik jari SAMA); peragaan ulang E2E lama
dan smoke produksi juga sudah dijalankan di 2p.

### Berkas baru/diubah

- `src/pages/TargetPage.tsx` (tab 3 domain), `src/pages/TargetDomainPage.tsx` (daftar, saringan, aksi,
  kartu HP), `src/components/FormTarget.tsx` (ajukan/ubah + massal Al Qur'an + konfirmasi bulan),
  `src/components/DialogAksiTarget.tsx` (setujui/tolak wajib alasan/batalkan),
  `src/components/DialogRiwayatTarget.tsx`, `src/lib/target.ts` (pembungkus RPC + label status).
- `src/components/KotakBelumLengkap.tsx`: bagian **Target** (menunggu persetujuan, DUMMY, belum punya target).
- `src/pages/TabelAlQuran.tsx`, `TabelWasilah.tsx`, `TabelCapaian.tsx`, `SantriPage.tsx`: target kosong
  ditampilkan `–`, angka 0 tetap `0`; semua angka dari `v_monthly_report`.
- `src/components/PemilihHalaqah.tsx`: dukungan `opsiKosong` untuk saringan "Semua halaqah".
- `scripts/qa/pulihkan_data.py`: `targets` ikut disimpan/dipulihkan PERSIS (seluruh kolom).
- `scripts/qa/test_t7_target_ui.py`: uji E2E **baca-saja** 36/36.

### Hasil yang sudah dijalankan

| Pemeriksaan | Hasil |
|---|---|
| `npm run typecheck` | **HIJAU** |
| `npm run build` | **BERHASIL** |
| `npm run test` | **14/14** |
| `test_t7_target_ui.py` (E2E baca-saja, 1280 px + 360 px) | **36/36 LULUS** |
| Waktu siap halaman `/target` (buka rute -> baris target tampil) | **847 ms** (< 1,5 detik) |
| Console browser | bersih (0 error) |
| `check_repo_safety.py` | **LOLOS** |

### Catatan teknis

- Nama sasaran, mata pelajaran, bulan, dan pengaju/penyetuju diambil **satu query dengan embed PostgREST**
  (`students`, `halaqahs`, `subjects`, `hijri_months`, `profiles!targets_*_fkey`), bukan mengunduh seluruh
  daftar santri/profil. Saringan halaqah Al Qur'an memakai `halaqah_members` karena target Al Qur'an
  menyimpan `student_id` (bukan `halaqah_id`).
- Semua tulis `targets` tetap lewat RPC; tidak ada INSERT/UPDATE/DELETE langsung dari UI.
- Target DUMMY dikenali dari `note like 'DUMMY - target sementara Wasilah/Ghayah%'`.
- Capaian Wasilah/Ghayah 0 baris adalah BENAR (Excel tidak punya kolom capaian); lihat `docs/DATA-NOTES.md` bagian 12.

---

## 2p. T7 [2/2] - uji UI target yang MENULIS + E2E ulang (26 November 2026)

**Perintah kerja:** uji tulis lewat RPC (bukan SQL) per role sambil memeriksa tampilan; jalankan ulang E2E
T6a/T6b/T6d2/T6e + dropdown + smoke produksi; pulihkan data PERSIS; jangan menghapus baris target baru
buatan Mudir; berhenti sebelum T8.

### Berkas
- `scripts/qa/test_t7_target_tulis.py` (baru): E2E yang menulis lewat UI (RPC), **38 uji**.
- `scripts/qa/pulihkan_data.py`: `pulihkan(db, asli, urus=...)`. `urus` membatasi baris yang boleh
  disentuh uji; baris baru milik orang lain (mis. Mudir mencoba `/target`) **tidak dihapus/ ditimpa**.
  Tanpa `urus`, perilaku lama dipertahankan (dipakai uji-uji T6).
- `scripts/qa/test_input_dropdown_e2e.py`: langkah a2 memakai bulan **Jumadal Ula** (sebelumnya
  Jumadal Akhir). Alasannya di bawah.

### Hasil `test_t7_target_tulis.py` - 38/38 LULUS (sidik jari SAMA)
Konteks run: HLQ-PA-1, pengampu Ust. Fulan 1, santri Santriwan fulan 7, Hadir bulan 7 = 18.

| Alur | Bukti di tampilan & database |
|---|---|
| Pengampu mengajukan | 3 target (Tilawah 3, Tahfidz 2, Kitabah 1) berstatus **Diajukan**; pengampu **tidak** melihat tombol Setujui/Tolak; bulan default = bulan berjalan (Rabiul Akhir) |
| Masul Al Quran menyetujui | Tilawah **disetujui**, `approved_by` = Masul Al Quran; `v_monthly_report` `target_amount` 3, `target_monthly` 54 (=3×18); halaman Capaian menampilkan target baru |
| Tolak dengan alasan | Tahfidz **ditolak**, `alasan_tolak` tersimpan; pengampu melihat status **Ditolak** + alasannya |
| Pengaju membatalkan | Kitabah **dibatalkan** (baris tetap tersimpan sebagai riwayat) |
| Masul lintas domain | Masul Wasilah dialihkan dari `/target/alquran` ke `/target/wasilah`; target uji tetap `diajukan` (tidak disetujui) |
| Bulan lewat (pengampu) | Peringatan "SUDAH LEWAT"; Simpan **nonaktif**; hanya Mudir/Admin yang boleh |
| Bulan lewat (Mudir) | Centang "Saya (Mudir/Admin) tetap ingin melanjutkan" muncul; Simpan aktif setelah dicentang; target bulan Rabiul Awwal tersimpan & disetujui |
| Bulan terkunci | Dengan `is_locked=true` sementara, Mudir/Admin melihat peringatan "SUDAH DIKUNCI" + centang konfirmasi (lalu `is_locked` dipulihkan) |
| Tab & URL | 1280 px: `/target` → `/target/alquran`, 3 tab, klik tab mengganti URL. 360 px: ketiga domain, 3 tab ≥44 px, tanpa geseran samping |
| Konsol | bersih (0 error) |

**Disiplin data:** salinan penuh di awal, semua target uji ditandai `note` `UJI-T7-TULIS-<waktu>`;
pemulihan hanya menghapus baris bertanda itu. Diverifikasi: tidak ada baris target lama yang hilang,
nilai baris lama tidak berubah, tidak ada baris uji tertinggal, `targets` kembali **363**, sidik jari
**SAMA** (16.504 baris, 19 tabel). `change_log` bertambah (append-only, baris lama utuh) - itu bukti.
Pada run ini **0 baris target baru milik Mudir** ditemukan; bila ada, skrip melaporkan jumlah & isinya
dan sengaja **tidak menghapusnya** (bukan kegagalan sidik jari).

### E2E ulang + smoke produksi
| Rangkaian | Hasil |
|---|---|
| `test_t6a_tabel.py` | **14/14** |
| `test_t6b_e2e.py` | **14/14** (data dipulihkan persis, sidik jari sama) |
| `test_t6d2_e2e_masul.py` | **14/14** (data & jejak dipulihkan) |
| `test_t6e_e2e_hapus.py` | **16/16** (data dipulihkan, log bertambah) |
| `test_input_dropdown_e2e.py` | **10/10** (capaian 2.036 → 2.036) |
| `smoke_e2e.py` produksi (`https://kusafa-app.vercel.app`) | **42/42 PASS** (baca saja) |

**Perbaikan uji dropdown:** langkah a2 memilih "Jumadal Akhir" dan mengharapkan "Bulan lalu" berisi dari
"Jumadal Ula". Namun data seed berhenti di **Rabiul Akhir (bulan 7)**; bulan 8-9 kosong, sehingga
"belum diisi" **benar**. Uji kini memakai **Jumadal Ula (bulan 8)** yang bulan sebelumnya (Rabiul Akhir)
terisi: dropdown kosong tetapi "Bulan lalu" berisi. Ini memperbaiki uji yang bergantung data, bukan
mengubah logika aplikasi.

### Keadaan data akhir
`targets` **363** (327 Al Qur'an + 36 DUMMY), `progress_entries` **2.036**, kehadiran **599 / 756 / 749**,
`monthly_notes` 0, `month_domain_settings` 21, `change_log` **305**. Tidak ada baris target uji tersisa;
`is_locked` bulan 7 kembali `false`.

---

## 2q. T7c [1/3] - target Wasilah/Ghayah = TUJUAN AKHIR (database + RPC + uji, 26 November 2026)

**Cakupan sesi ini:** database, RPC, DUMMY, uji, dokumen. **UI belum diubah** (itu T7c [2/3]).
Sesi sebelumnya terputus (galat 413) setelah migrasi `000032` diterapkan langsung lewat `db:sql`;
sesi ini **melanjutkan**, bukan mengulang.

### Kondisi awal yang ditemukan (audit baca-saja)

| Yang diperiksa | Temuan |
|---|---|
| Migrasi | Berkas `20261126000032_targets_tujuan_akhir.sql` ada, tetapi **belum tercatat** di `supabase_migrations.schema_migrations` (terakhir 000031) |
| Objek database | Kolom `targets.target_item_id`, constraint `targets_bentuk_check`, index `targets_satu_diajukan_uk`, trigger `target_validasi_butir_trg`, dan RPC baru **sudah ada** (diterapkan sesi lalu) |
| Overload fungsi | **Tidak ada** (satu signature per nama; 9-arg/5-arg sudah di-DROP) |
| Hak EXECUTE | `ajukan_target` dan `ubah_target` **masih terbuka ke PUBLIC/anon** (berkas yang diterapkan sesi lalu belum memuat REVOKE untuk keduanya) |
| DUMMY | 36 baris lama (`amount=1`) **sudah dihapus** (change_log 11:26 UTC, 25 Wasilah + 11 Ghayah); 36 baris bentuk baru (butir) **sudah dibuat** |
| Target Al Qur'an hari ini | **1 baris**: Tahfidz, Santriwan fulan 26, Rabiul Akhir, amount 2, `disetujui`, `proposed_by` = Ust. Fulan 1 (musyrif), 26 Nov 09:27 UTC. **Tidak dihapus** (perintah kerja); lihat DATA-NOTES 0b |
| Sidik jari | `docs/qa/db_fingerprint_t7c_sebelum.json` (sesi lalu) vs sekarang: **hanya `targets`** yang berubah (364 -> 364 baris, checksum berubah) = perubahan DUMMY yang diperintahkan; tabel lain SAMA |

### Yang dikerjakan

1. **Constraint bentuk diperbaiki**: `targets_bentuk_check` semula melarang target Al Qur'an per HALAQAH.
   Aturan (c) T7 tetap "individu didahulukan dari halaqah", jadi Al Qur'an **kembali** boleh per santri
   ATAU per halaqah (tetap `amount` + `harian`, `target_item_id` kosong). Wasilah/Ghayah: halaqah +
   butir, `amount` kosong. Berkas `000032` = berkas final yang diterapkan.
2. **REVOKE EXECUTE dari PUBLIC + anon untuk SELURUH keluarga fungsi target** lewat DO-block idempoten
   di migrasi `000032` (bukan hanya 7 nama). Diverifikasi: 15 fungsi target, `anon=0`, `PUBLIC=0`,
   `authenticated=1` untuk RPC.
3. **Migrasi `000032` dicatat** di `supabase_migrations.schema_migrations` (idempoten, hanya bila belum ada).
4. **Skrip DUMMY lama diperbaiki**: `2026-11-26_t7c_hapus_target_dummy_lama.sql` semula memakai
   `note like 'DUMMY%'` sehingga **ikut menghapus DUMMY bentuk baru** bila dijalankan ulang. Kini hanya
   bentuk lama (`amount = 1`, `target_item_id` kosong, catatan berpola koma). Diverifikasi: 0 baris cocok.
5. **Skrip DUMMY T7b ditandai DIGANTIKAN** (tidak boleh dijalankan lagi; database akan menolaknya).
6. **Uji baru `scripts/qa/test_t7c_target_tujuan.py` - 48/48 LULUS**, semuanya transaksi + ROLLBACK.
7. **Uji lama disesuaikan** ke bentuk baru (dua tempat di `test_targets_t7.py`; satu di antaranya
   menguji prioritas individu vs halaqah yang kini memakai target halaqah Wasilah berbentuk butir).
8. **`regression_execute.py` diperluas** dengan pemeriksaan **PUBLIC** EXECUTE (bukan hanya anon): **8/8 PASS**.

### Hasil uji

| Rangkaian | Hasil |
|---|---|
| `test_t7c_target_tujuan.py` (baru, 48 uji) | **48/48 LULUS** |
| `test_targets_t7.py` (lama, 34 uji) | **34/34 LULUS** |
| `regression_execute.py` | **8/8 PASS** (A2 baru: 0 fungsi public ber-EXECUTE PUBLIC) |
| `rls_matrix.py` | **94/97 OK, 3 SKIP, 0 GAGAL** |
| `test_t7_target_ui.py` (E2E baca-saja) | **36/36 LULUS** |
| `test_t7_target_tulis.py` (E2E menulis lewat UI/RPC) | **38/38 LULUS** |
| `npm run typecheck` / `npm run build` | hijau / berhasil |
| Sidik jari sesudah seluruh uji | **SAMA** (16.505 baris, 19 tabel) |

Cakupan uji baru (per butir perintah kerja):

- **Bentuk**: panggilan LAMA Al Qur'an 9 argumen sukses (frontend produksi tetap jalan); Wasilah bentuk
  lama (`amount`, tanpa butir) ditolak **"wajib memilih butir kurikulum"**; amount + butir ditolak;
  butir mapel lain / nonaktif / mapel tak ditetapkan halaqah ditolak; Wasilah per santri ditolak;
  INSERT langsung bentuk lama & bentuk campuran ditolak constraint; `.amount` tersimpan KOSONG.
- **Satu target menunggu** per (halaqah, mapel, bulan): pengajuan baru -> lama `dibatalkan`, hanya 1
  `diajukan`; unique index menolak dua baris `diajukan` dengan kunci sama.
- **Hak & lintas domain**: pengampu mengajukan (`diajukan`) & tidak menyetujui; Masul Wasilah menyetujui,
  Masul Ghayah/Al Quran ditolak; Masul Wasilah mengajukan -> otomatis disetujui; Masul lintas domain
  ditolak; pengampu halaqah lain ditolak; anon ditolak (`42501`).
- **Bulk `setujui_target_halaqah`**: menyetujui semua yang menunggu untuk halaqah x bulan; bulan lain
  tidak ikut; Masul domain lain & pengampu ditolak; bulan terkunci: Masul ditolak, Mudir dengan
  konfirmasi diterima.
- **Pengganti & ubah**: `ubah_target` membuat baris baru (butir baru, amount kosong), lama utuh;
  panggilan LAMA `ubah_target` 5 argumen Al Qur'an tetap jalan; hanya pengaju dapat membatalkan.
- **Laporan**: checksum `v_monthly_report` **Al Qur'an identik** sebelum/di dalam/sesudah perubahan
  Wasilah; Al Qur'an `target_monthly` = jumlah x Hadir (2,5 x 18 = 45); target Wasilah dikenali
  (`target_id` ada) tetapi **tanpa angka** (`target_monthly` NULL, bukan 0) - lihat "Belum" di bawah.
- **DUMMY**: 25 Wasilah + 11 Ghayah bentuk baru, 0 baris bentuk lama, semua butir milik buku mapelnya & aktif.
- **Overload**: 1 signature per RPC; `riwayat_target` menyertakan butir & buku.

### Keadaan data akhir

`targets` **364** (327 seed + 1 baris sisa uji T7 [2/2] + 25 DUMMY Wasilah + 11 DUMMY Ghayah),
`progress_entries` 2.036, kehadiran 599 / 756 / 749, `monthly_notes` 0, `month_domain_settings` 21,
`change_log` bertambah (append-only; baris lama utuh). Tidak ada baris uji T7c yang tertinggal.

### Belum - BACKEND [2/3] dan UI [3/3]

- **BACKEND [2/3]**: `halaqah_mapel_aktif`, RPC simpan gabungan capaian + target bulan depan, tuntas/Level 6,
  dan kolom target butir untuk Wasilah/Ghayah di `v_monthly_report` (angka targetnya kini NULL —
  jujur: tidak ada angka; tampilan "target = posisi/butir" menyusul di [2/3]).
- **UI [3/3]**: halaman `/target` belum mengenal `target_item_id`: form Wasilah/Ghayah masih mengirim
  `amount`, sehingga **pengajuan Wasilah/Ghayah dari UI akan ditolak database** sampai [3/3] selesai.
  Daftar/riwayat juga belum menampilkan butir tujuan akhir.
- Notifikasi "target DUMMY" masih mengenali catatan DUMMY (pola lama tetap cocok).

### Uji lama yang dijalankan ulang setelah T7c [1/3]

| Rangkaian | Hasil |
|---|---|
| `test_t6a_tabel.py` | **14/14** |
| `test_t6b_input_wasilah.py` | **29/29** |
| `test_t6d2_masul_input.py` | **68/68** |
| `test_no_halaqah.py` / `test_students_without_halaqah.py` | **9/9** / **13/13** |
| `test_seed_bersih.py` | **6/6** |
| `compare_alquran_full_excel.py` (penuh) | **7/7** |
| `compare_rabiul_awwal_excel.py` | **7/7** |
| `test_data_awal_tahun_kedua.py` | **5/5** |

Keduanya kini **SUDAH dijalankan ulang 27 November 2026** (lihat 2r): `test_t6e_hapus_capaian.py`
**35/35** (dengan baris capaian bulan 8 sementara, sidik jari SAMA) dan smoke produksi Vercel
**42/42 PASS** (baca saja).

---

## 2r. T7c [2/3] BACKEND - simpan gabungan capaian + target bulan depan (27 November 2026)

**Perintah Mudir 27 November 2026.** Penamaan dikoreksi: **[2/3] = BACKEND, [3/3] = UI** (sebelumnya
tertukar di dokumen). Tidak menyentuh UI dan tidak memulai T8.

### Migrasi baru (3 berkas, tercatat; total kini 35)

| Nomor | Isi |
|---|---|
| `20261127000033_halaqah_mapel_aktif.sql` | `halaqah_mapel_aktif(halaqah, bulan)` sebagai **sumber tunggal** mapel aktif (kini `halaqah_subjects`; T8 tinggal menambah masa berlaku di dalam fungsi tanpa mengubah pemanggil); `bulan_berikutnya(bulan)`; helper tuntas `mapel_butir_terakhir`, `mapel_tuntas`, `halaqah_tanpa_mapel`. Dipakai di `wasilah_input_boot` & `wasilah_input_form` (menggantikan baca `halaqah_subjects` langsung). |
| `20261127000034_wasilah_simpan_gabungan.sql` | RPC **`wasilah_simpan_gabungan(halaqah, bulan, capaian, target, konfirmasi)`** — capaian bulan ini (alur T6b: sekali per halaqah x mapel, disalin ke anggota) + target bulan depan, **satu transaksi** (gagal satu, batal semua). Menolak bila ada mapel aktif (yang boleh ditulis pemanggil) tanpa target, **kecuali tuntas**; tanpa bulan berikutnya = target tidak diminta. Pengampu → `diajukan`; Masul domain/Mudir/Admin → `disetujui` (via **`wasilah_target_bulan_depan`** SECURITY DEFINER). Target di bawah capaian diterima + dilaporkan di `di_bawah_capaian`. Level 6 = "Tuntas, belum ada pelajaran lanjutan". Juga `halaqah_status_tuntas(halaqah, bulan)` untuk notifikasi Masul. |
| `20261127000035_v_monthly_report_tujuan_akhir.sql` | **`v_monthly_report`** (dan base) menambah kolom `target_item_id, target_label, target_pos, target_tercapai, target_kurang, target_status` untuk Wasilah/Ghayah: status `'Tercapai'` / `'Kurang N butir'` (lintas buku lewat `item_position`), NULL bila tak ada target disetujui. Al Qur'an **identik** (butir target NULL; hash baris Al Qur'an tak berubah). Hanya menambah kolom di akhir; `security_invoker` dipertahankan. |

### Yang diuji — `test_t7c_simpan_gabungan.py` **18/18 LULUS**, sidik jari **SAMA**

- Mudir menyimpan gabungan: capaian tersalin ke semua anggota + target bulan depan `disetujui`.
- **Ditolak** bila mapel aktif (yang boleh ditulis) tanpa target; capaian **tidak** tersimpan.
- Mapel **tuntas** (butir terakhir buku terakhir) **dikecualikan** dari kewajiban target.
- Bulan **terakhir** (Ramadhan): target tidak diminta; mengirim target ditolak jelas.
- **Hak per role**: pengampu mapelnya → `diajukan`; Masul Wasilah/Mudir/Admin → `disetujui`;
  Masul Ghayah & Masul Al Quran di halaqah Wasilah → **ditolak**; **anon → ditolak**.
- **Target di bawah capaian diterima** + dilaporkan di `di_bawah_capaian`.
- **Level 6** → "Tuntas, belum ada pelajaran lanjutan", tidak menulis apa pun.
- **Lintas buku** (Hisab): capaian *Anak Islam Pandai Berhitung 4* (pos 175) → target *Matematika
  Jilid 1* (pos 176) = **`Kurang 1 butir`**; capaian maju (pos 177) = **`Tercapai`**; mapel tanpa
  target = kolom target **kosong (null), bukan 0**.
- **`v_monthly_report` Al Qur'an sebelum vs sesudah simpan gabungan identik.**

### Regresi penuh (semua hijau)

`regression_execute.py` 8/8; `test_targets_t7.py` 34/34; `test_t7c_target_tujuan.py` 48/48;
`rls_matrix.py` 94/97 (3 SKIP, 0 GAGAL); `test_t6a_tabel.py` 14/14; `test_t6b_input_wasilah.py`
29/29; `test_t6e_hapus_capaian.py` 35/35; `npm run typecheck` hijau; `npm run build` berhasil;
`npm test` 14/14. Smoke produksi (baca saja) **42/42 PASS**.

### Catatan penting / jujur

- **Asumsi (HANDOVER §5.13, mohon konfirmasi Mudir):** keputusan 3.2a "target wajib tiap mapel
  aktif" bila harfiah membuat pengampu 1-mapel dari halaqah 2-mapel **tidak bisa** menyimpan.
  Diimplementasikan: kewajiban target hanya untuk **mapel aktif yang boleh ditulis pemanggil**.
- **Tulis langsung `targets` tetap tertutup**: RPC gabungan (INVOKER) menulis target lewat
  `wasilah_target_bulan_depan` (DEFINER). Tidak ada policy tulis `targets` baru.
- **Tidak ada penggantian fungsi lama** kecuali `wasilah_input_boot`/`form` (create or replace,
  kini memakai `halaqah_mapel_aktif`; perilaku form/boot sama — T6a/T6b tetap hijau).
- **UI belum diubah** (itu [3/3]). T8 **belum** dimulai.

## 2r. T7c [3c] - E2E notifikasi: penyebab menggantung ditemukan & diperbaiki (28-29 Nov 2026)

**Perintah Mudir (28 Nov 2026, sesi lanjutan):** selesaikan [3c] - debug menggantungnya 13b,
verifikasi notifikasi per role, tangkapan layar HP/desktop.

### 1. Penyebab menggantung - DUA sebab, DUA-duanya diperbaiki

| Sebab | Bukti | Perbaikan |
|---|---|---|
| **A. `serve_dist.py` kelaparan** | Server memakai `socketserver.TCPServer` (**satu koneksi dalam satu waktu**). Chrome membuka soket *preconnect* tanpa langsung mengirim permintaan; server menunggu baris permintaan selamanya di `readline()` → **semua permintaan lain kelaparan**, `curl` timeout 8 dtk. | Jadikan **`ThreadingMixIn`** (`daemon_threads=True`) + **timeout soket 30 dtk**; abaikan `TimeoutError` di log. `serve_dist.py`. |
| **B. `page.wait_for_timeout` di loop notifikasi** | Loop tunggu kotak (`buka_target_wasilah` / `tunggu_notifikasi_selesai`) memanggil `page.wait_for_timeout(400)` — **panggilan Playwright TANPA batas waktu**. Bila koneksi driver↔Chrome tersendat, timer tak pernah kembali → menggantung selamanya (jejak `faulthandler` membuktikan utas utama diam di `select()`). | Ganti loop polling memakai **`locator.wait_for`** (satu panggilan di driver, berbatas waktu) + `time.sleep`; setiap panggilan Playwright kini berbatas waktu, jadi **tidak bisa menggantung tanpa akhir**. `test_t7c3_e2e.py`. |

- Pengerasan uji lain: **`signal.alarm`** (pengawas keras, memastikan blok `finally` pemulihan jalan),
  **`faulthandler.dump_traceback_later`** (jejak tumpukan saat macet), **halaman baru per peran**
  (`halaman_baru`), log progres tiap langkah (`_progres`), **timeout** + keluaran ke `/tmp/*.log`
  (aturan AGENTS.md).
- Bukti perbaikan: E2E **tidak menggantung lagi** — jalan sampai langkah 14 (finally) dalam ±3 menit,
  **29 LULUS / 4 GAGAL**. Pemulihan data **SAMA** (16.504 baris) setelah setiap jalan.

## 2s. T7c [3c] SELESAI - temuan 25-vs-24 terpecah: sisi UJI + timeout RPC (29 November 2026)

### 1. Penyebab 1: sisi UJI (pemilihan bulan dilewati)

`buka_target_wasilah()` di `scripts/qa/test_t7c3_e2e.py` memeriksa `p.locator("#input-wasilah-bulan").count()`
segera setelah `goto(..., wait_until="load")`. Bila React belum me-mount halaman, `count()` = 0 → pemilihan
"Rabiul Awwal" (bulan 6) **dilewati diam-diam** → kotak memakai bulan default (bulan 7) dan menghitung "belum"
untuk **bulan 8 = 25**, sedangkan cermin uji menghitung dari bulan 6 → bulan depan 7 = **24**. Selisih 1 bukan
kejanggalan data, melainkan **bulan yang dipakai berbeda**. **Perbaikan:** `p.wait_for_selector("#input-wasilah-bulan")`
sebelum pemeriksaan `count()`. Log `[DIAG-REQ] p_bulan=...` sementara (kini dihapus dari repo) membuktikan RPC
memang dipanggil untuk bulan 6 setelah perbaikan.

### 2. Penyebab 2: sisi DATABASE (57014 canceling statement due to statement timeout)

Setelah pemilihan bulan benar, keempat panggilan RPC bulan 6 dari browser gagal **HTTP 500**:
`{"code":"57014","message":"canceling statement due to statement timeout"}` (batas `authenticated` = 8 detik).
Diukur sebagai Masul Wasilah (klaim JWT disimulasikan; semua dalam transaksi + rollback → tanpa jejak):

| Pengukuran | Sebelum | Sesudah migrasi `000037` |
|---|---|---|
| `count(*) curriculum_items` | 3,48 s (sebagai `postgres` 0,11 s) | 0,083 s |
| `mapel_tuntas` 25 kali (baris RPC) | 3,63 s | 0,097 s |
| RPC `target_belum_domain('wasilah', bulan 6)` | 3,56 s | 0,11-0,14 s |

Dua penyebab di policy RLS (semantik bisnis TIDAK diubah):
- Policy tulis dibuat **`for all`** (`items_write`, `books_write`, `halaqahs_write`, `halaqah_subjects_write`,
  `halaqah_teachers_write`, `halaqah_members_write`, `subjects_write`). Policy `for all` **juga dipakai untuk
  SELECT**, sehingga tiap baris `curriculum_items` (10.954 baris) mengevaluasi
  `can_manage(domain_of_book(book_id))`: subquery ke `books`+`subjects` **per baris**.
- Policy baca memakai `using (public.is_staff())`, dipanggil **per baris** (~80 mikrodetik/panggilan; 10.954 baris
  ≈ 0,85 s) meski tanpa policy tulis di atas.

**Migrasi `20261129000037_rls_select_performa.sql`:** (a) policy tulis `for all` dipecah menjadi
`insert` / `update` / `delete` dengan syarat yang sama persis; (b) syarat baca dibungkus subselect
`using ((select public.is_staff()))` agar dievaluasi **sekali per perintah** (InitPlan). Hak akses tidak berubah
(karena `can_manage(d)` hanya benar untuk role yang juga lolos `is_staff()`, dan hak SELECT tetap dari policy
`*_read`). Protokol migrasi dipatuhi: berkas di-commit + push **dulu** (commit `cef9b87`), baru diterapkan, lalu
tercatat di `supabase_migrations.schema_migrations` versi `20261129000037`.

### 3. Tangkapan layar per role

`docs/qa/t7c3/`: `desktop_notif_{masul_wasilah,mudir,admin}.png` + `mobile_notif_{masul_wasilah,mudir,admin}.png`
(360 px) + `desktop_notif_tuntas_1280.png` — 7 berkas, diambil dari jalan E2E terakhir (33/33 hijau).

### 4. Hasil uji [3c]

`npm run typecheck` hijau; `npm run build` berhasil (tanpa jejak DIAG); `npm test` **14/14**;
`test_t7c3_e2e.py` **33 LULUS / 0 GAGAL** (semua 24 langkah [3b] tetap hijau); smoke produksi
`https://kusafa-app.vercel.app` **42/42 PASS** (baca saja, `docs/qa/smoke_e2e_2026-11-29_prod.json`);
`check_repo_safety.py` **LOLOS**; sidik jari **SAMA** (16.504 baris) sebelum dan sesudah seluruh rangkaian uji.

### 5. Keputusan semantik (Mudir) — TIDAK ada perubahan logika

Keputusan Mudir atas pertanyaan 25-vs-24: halaqah × mapel yang untuk bulan depan **sudah punya target hidup
(`diajukan`/`disetujui`) TIDAK dihitung "belum punya target"**; hanya yang belum ada target sama sekali. Fungsi
`target_belum_domain` (migrasi `000036`) **sudah mengikuti aturan itu** (`ada_diajukan`/`ada_disetujui` dihitung
untuk bulan depan). Jadi selisih 25-vs-24 murni akibat bulan berbeda pada penyebab 1, dan 500/timeout pada
penyebab 2 — keduanya kini diperbaiki. Tidak ada pertanyaan terbuka untuk [3c].

---

## 2t. T7d [1/2] BACKEND - target Al Qur'an SATU PAKET per santri (29 November 2026)

### 1. Kebutuhan Mudir

Tampilan target Al Qur'an **satu baris per santri** dengan kolom **Tilawah** (halaman/hari),
**Tahfidz** (baris/hari), **Kitabah** (halaman/hari), **Berlaku mulai**, **Status**, **Pengaju/penyetuju**,
**Aksi**. Di database tiga bidang itu tetap **satu baris per (santri, bidang)**; yang baru: ketiga baris
pengajuan berbagi **satu `pengajuan_id`** sehingga tampilan bisa mengelompokkannya menjadi satu paket.

### 2. Migrasi `20261129000038_targets_paket_alquran.sql`

- Kolom `targets.pengajuan_id uuid` (NULL untuk baris lama) + `comment`.
- **Backfill baris lama**: satu UUID deterministik per (santri, bulan berlaku, status, waktu dibuat),
  hanya mengisi baris yang `pengajuan_id` masih NULL (idempoten). Hasil: **327 baris Al Qur'an → 109 paket**.
- Index `targets_pengajuan_idx` dan `targets_santri_bulan_status_idx` (parsial, hanya baris per santri).
- Helper `santri_halaqah_alquran(student)` dan `pengampu_halaqah_alquran(halaqah)`.
- RPC tulis (peran dicek DI DALAM fungsi, tanpa EXECUTE anon):
  - `ajukan_target_paket(santri, bulan, tilawah, tahfidz, kitabah, konfirmasi)` — hanya bidang yang diisi
    menjadi baris (kosong = tidak berubah, bukan nol); satu `pengajuan_id`; bulan sama; **ATOMIK**
    (minimal satu bidang; satu bidang gagal → semua batal). Pengampu → `diajukan`;
    Masul Al Quran/Mudir/Admin → `disetujui`. Bulan lewat/terkunci hanya Mudir/Admin + konfirmasi.
    Paket baru menggantikan paket masih `diajukan` untuk (santri, bulan) itu.
  - `setujui_paket`, `tolak_paket` (alasan wajib), `batalkan_paket` (hanya pengaju, status `diajukan`).
  - `ajukan_target_massal_alquran_paket(halaqah, bulan, tilawah, tahfidz, kitabah, kecuali[], konfirmasi)`
    — satu paket per santri anggota; santri tertentu bisa dikecualikan.
  - `setujui_semua_alquran_halaqah(halaqah, bulan, konfirmasi)` — semua paket menunggu untuk santri di
    halaqah itu (hak: Masul Al Quran/Mudir/Admin; aturan bulan sama).

### 3. Migrasi `20261129000039_targets_paket_matriks_baca.sql`

- RPC baca `target_paket_matriks(halaqah, bulan)` → **matriks satu baris per santri**: nilai berlaku per
  bidang (target `disetujui` terbaru yang berlaku ≤ bulan), nilai menunggu per bidang bila ada paket
  `diajukan`, `berlaku_mulai`, `status` ringkas (Menunggu/Disetujui/Belum ada target), pengaju, penyetuju.
- **Satu query `targets` + agregat bersyarat (`FILTER`)**, TANPA pemanggilan fungsi per baris
  (pelajaran `000037`). Terukur **0,07 s** untuk satu halaqah (7 anggota). Hak di dalam fungsi:
  staf; pengampu dibatasi halaqah yang diampu; domain lain 0 baris.

### 4. Yang TIDAK berubah

- `v_monthly_report` Al Qur'an **identik** (2.036 baris; view tidak merujuk `pengajuan_id`).
- Aturan individu didahulukan dari halaqah, `effective_month_id`, target harian × Hadir.
- Bentuk baris Al Qur'an per santri tetap `halaqah_id = NULL` (sesuai `targets_bentuk_check`).

### 5. Hasil uji

`test_t7d_paket_alquran.py` **18/18 LULUS** (satu transaksi + rollback; sidik jari **SAMA**).
Rincian butir 1-11 di JSON `docs/qa/t7d_paket_alquran.json`. **UI adalah T7d [2/2] — BELUM dimulai.**

## 2u. T7d [2/2] UI - halaman `/target/alquran` SATU baris per santri (29 November 2026)

**Tujuan.** Al Qur'an kini **SATU baris per santri** di tab `/target/alquran` — tiga bidang (Tilawah/Tahfidz/Kitabah) dianggap **satu paket** pengajuan, sesuai keputusan T7d.

**Yang dibuat/diubah.**
- `src/pages/AlquranPaketPage.tsx` (baru): halaman paket; filter halaqah (default per amanah)/bulan berlaku/status; satu panggilan `target_paket_matriks` per halaqah; aksi per paket + "Setujui semua target halaqah ini".
- `src/pages/TargetPage.tsx`: rute `domain=alquran` → `AlquranPaketPage`. Tab **Wasilah/Ghayah tetap** `TargetDomainPage.tsx` (tidak disentuh).
- `src/components/TabelTargetPaket.tsx` (baru): tabel desktop (Sasaran | Tilawah | Tahfidz | Kitabah | Berlaku mulai | Status | Pengaju/penyetuju | Aksi) + **kartu HP 360 px** (tiga nilai berjajar, tanpa geser samping). Sel kosong = "–"; nilai menunggu tampil **"berlaku → menunggu"**.
- `src/components/FormTargetPaket.tsx` (baru): 3 isian angka (**kosong = tidak berubah**, tolak 0/negatif dengan pesan jelas); bulan default = bulan berjalan; mode massal per halaqah dengan kotak **kecualikan santri**; bulan lewat/terkunci hanya Mudir/Admin + dialog konfirmasi.
- `src/components/DialogAksiPaket.tsx` (baru): setujui; tolak (**alasan wajib**, ditampilkan ke pengaju); batalkan (pengaju, status `diajukan`).
- `src/components/DialogRiwayatSantri.tsx` (baru): riwayat per santri, dikelompokkan **per bidang** dan **per paket** (`riwayat_target` per bidang).
- `src/components/KotakBelumLengkap.tsx`: notifikasi "target menunggu persetujuan" dihitung **per PAKET** (satu per santri, `ringkasBidang` mis. "paket: Tilawah 2, Tahfidz 10, Kitabah 1"); Wasilah/Ghayah tidak berubah.
- `src/lib/target.ts`: pembungkus RPC paket (baca matriks + tulis paket/massal/setujui semua).
- Migrasi `20261129000041_targets_paket_matriks_grants.sql`: mengembalikan `REVOKE/GRANT` `target_paket_matriks` (terhapus saat `000040` recreate) — ditemukan uji `test_targets_t7` (EXECUTE anon). Tercatat di `supabase_migrations` (**41**).

**Semua tulis lewat RPC yang sudah ada** (`ajukan_target_paket`, `setujui_paket`, `tolak_paket`, `batalkan_paket`, `ajukan_target_massal_alquran_paket`, `setujui_semua_alquran_halaqah`); tidak ada aturan baru di React.

**Uji.** E2E `scripts/qa/test_t7d_paket_ui_e2e.py` **13/13 LULUS** (menulis lewat UI: ajukan 3 bidang→satu baris "Menunggu"; paket parsial; notifikasi per paket; setujui→nilai berlaku; tolak beralasan; batalkan; massal+kecualikan+"Setujui semua"; HP 360 px + konsol bersih). Rangkaian lama tetap hijau (lihat tabel atas). Sidik jari DB **SAMA**.

**Catatan kecil.** Baris `targets` lama menyimpan `halaqah_id` NULL (327 dari 363) — pengelompokan per halaqah memakai keanggotaan `halaqah_members`, bukan kolom `halaqah_id`.

## 2v. T7e - Penyempurnaan tampilan kecil (30 November 2026)

**Tujuan.** Empat perbaikan tampilan kecil sepanjang tiga halaman (Capaian/Input/Target) tiga domain,
tanpa mengubah URL, hak role, atau aturan data.

**Yang diubah (semua `src/`, tanpa migrasi).**
1. **Urutan header** — tab domain kini **DI ATAS** judul di `CapaianPage.tsx` dan `TargetPage.tsx`;
   urutan final setiap halaman bertab: **tab → judul → teks pengantar → kotak "data belum lengkap"**.
2. **Judul Input dinamis** — `InputPage.tsx` memakai judul per domain: **"Input Al Qur'an" /
   "Input Ilmu Wasilah" / "Input Ilmu Ghayah"** + teks pengantar per domain; judul lama yang duplikat
   di `InputAlQuranPage.tsx` / `InputWasilahPage.tsx` dihapus (judul diangkat ke `InputPage`).
   Capaian tetap "Capaian …", Target tetap "Target …".
3. **Teks usang diperbaiki** — sisa teks yang menyebut fitur "belum dibuat"/"di T8/T10"/"menyusul"
   diganti ("menu Halaqah (T8)" → "oleh Admin/Mudir"; kartu notifikasi tidak lagi menyebut T8/T10).
4. **`KotakBelumLengkap` jadi accordion** — **TERTUTUP secara default**, terbuka lewat klik/keyboard
   (`Enter`) dengan `aria-expanded` + `aria-controls="kotak-belum-lengkap-isi"`. **Lencana** menampilkan
   ikon + teks + angka: **amber "⚠ Data belum lengkap — N hal"** (N = jumlah butir kekurangan) atau
   **hijau "✓ Lengkap"**. Saat terbuka: butir dikelompokkan per jenis dengan jumlah + daftar rinci.
   Tampil di **Capaian, Input, dan Target**, **ketiga domain**, paling atas konten (setelah submenu+judul).
   - `KotakBelumLengkap` menerima `bulanId` opsional; bila tidak diberi (Capaian/Target) ia memakai
     RPC `target_bulan_berjalan(p_domain)` untuk bulan berjalan. Jangkauan = bulan 1 tahun ajaran s.d.
     bulan berjalan. Aturan tampil & isi per role **tidak berubah**. Respons usang diabaikan saat
     ganti tab/bulan.

**Penyimpangan yang disengaja (TANPA RPC/migrasi baru).** Lencana dan rincian dihitung dari **satu**
pemuatan asinkron yang sudah ada (bukan RPC hitung cepat baru): lencana dijamin sama dengan daftar
(bukan duplikat query), halaman tetap terpakai < 0,3 s (judul), lencana selesai ±1,4-2,1 s. Halaman
siap < 1,5 s **terpenuhi** untuk judul; lencana menyusul sesudahnya (bukan pemblokir).

**Uji.** E2E baru `scripts/qa/test_t7e_ui.py` **35/35 LULUS**; tangkapan layar (6 PNG) di
`docs/qa/t7e/`, laporan `docs/qa/t7e_e2e.json`. Rangkaian lama yang membaca isi kotak disesuaikan
membuka accordion lebih dulu: `test_t7_target_ui.py` **38/38** (tambahan butir 9b: mencari bulan yang
punya target — bulan berjalan bisa kosong), `test_t7c3_e2e.py` **33/33**, `test_t6d2_e2e_masul.py`
selector tombol usang `name="Simpan"` diperbaiki ke `name="Simpan capaian & target"`.

**Sisa GAGAL yang sudah ada SEBELUM T7e (dibuktikan dengan menjalankan build HEAD):**
- `test_t6b_e2e.py` **11 LULUS, 3 GAGAL** (wasilah: jumlah baris 30 vs 6 anggota, 4 butir berbeda,
  placeholder) — penyebab: baris `progress_entries` wasilah sisa (30 baris) pada basis data.
- `test_t6d2_e2e_masul.py` simpan Masul Wasilah/Ghayah **HTTP 400** (tidak ada baris tertulis; konsol
  "Failed to load resource: 400") — aliran simpan gabungan T7c. Masuk `test_t7c3_e2e.py` 5 GAGAL
  (13b/13c/13d/13h/13i notifikasi target). **Bukan disebabkan T7e**; usulan tindak lanjut: periksa
  aliran simpan gabungan + bersihkan baris sisa (butuh persetujuan Mudir).

**Drift basis data pra-ada.** vs baseline `docs/qa/db_fingerprint_t7d_awal.json` (16.504 baris):
`progress_entries` 2.036 → 2.060, `targets` 363 → 373 (total 16.504 → 16.538) — **bukan dari T7e**.
Seluruh percobaan debug T7e (7 kehadiran + 7 capaian + 1 target) sudah DIHAPUS; sidik jari kembali
**SAMA** terhadap `/tmp/t7e_batch_awal.json` (16.538 baris, 19 tabel).

**Smoke produksi (30 November 2026).** `smoke_e2e.py` kini membuka accordion "data belum lengkap"
sebelum mencari teks "belum punya halaqah" (kotak tertutup default tidak merender isinya) — pemilih
`main button[aria-controls="kotak-belum-lengkap-isi"]`, hanya diklik bila `aria-expanded=false`.
Hasil terhadap `https://kusafa-app.vercel.app` (baca saja, `DATA_UJI=0`, 7 role): **42/42 PASS**
(`docs/qa/smoke_e2e_2026-11-30_prod.json`). Bundle produksi memuat build T7e (teks "T8" tidak ada lagi).

## 2x. PRA-T8a - Hapus target percobaan yang disetujui Mudir (30 November 2026)

**Perintah kerja:** hapus 10 ID target sisa uji yang sebelumnya dilaporkan di 2w butir 1c, lewat skrip idempoten di `scripts/db/fixes/`, commit skrip sebelum dijalankan, verifikasi efek laporan/target dan `change_log`, ambil baseline baru, lalu perbarui dokumen.

### Temuan sebelum perubahan

- Repo bersih dan sinkron `origin/main`; sidik jari awal **16.514 baris, 19 tabel** disimpan di `/tmp/pra_t8a_awal.json`.
- Pemeriksaan langsung atas `targets` menemukan **8 dari 10** target yang dimaksud: 6 Al Qur'an bulan 7 oleh Ust. Fulan 1 (3 `disetujui`, 3 `ditolak`), serta 2 Wasilah Hisab Level 1A bulan 2–3 oleh Ust. Masul Wasilah. **Dua Sirah bulan 2–3 tidak ada.** Setelah ditanya, Mudir menyetujui hanya 8 yang ditemukan. Tidak ada pencarian/penghapusan berdasarkan jendela waktu.
- Sebelum penghapusan, baris Al Qur'an yang disetujui untuk Santriwan fulan 7 bulan 7: Hadir 18; Tilawah 1,3×18=23,4; Tahfidz 1×18=18; Kitabah 5,5×18=99. Santriwan fulan 16 punya tiga target berstatus ditolak, sehingga tidak mempengaruhi laporan.
- Target DUMMY Wasilah Hisab Level 1A yang berlaku sebelum T7f: bulan 1/Syawwal, item "Anak Islam Pandai Berhitung 1 - Halaman 1". Target aktif yang ada saat pemeriksaan: target uji bulan 2 dan 3; tidak ada target Sirah.

### Perubahan dan verifikasi

- Skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_8_target_percobaan.sql` memuat hanya 8 UUID eksplisit. Di-commit dulu sebagai `e734b64`, lalu dijalankan lewat `scripts/db/run_sql.py`; berhasil. DELETE idempoten; trigger target mencatat penghapusan ke `change_log`.
- Hasil hitung: targets **373→365**; Al Qur'an **333→327**, Wasilah **29→27**, Ghayah **11→11**. `change_log` berisi **8** delete baru pada saat eksekusi.
- Setelahnya, laporan bulan 7 Santriwan fulan 7 kembali ke Data Awal (Hadir 18): Tilawah **18**, Tahfidz **9**, Kitabah **90**. Target ditolak Santriwan fulan 16 tidak mengubah laporan; Data Awal-nya Tilawah 18, Tahfidz 18, Kitabah 9.
- DUMMY Hisab Level 1A bulan 1 kembali berlaku. Tidak ada data lain dihapus. Sidik jari baseline baru **16.506 baris, 19 tabel**, `/tmp/t8a_awal.json`. `python3 scripts/check_repo_safety.py` lolos.

### Selisih yang perlu ditindaklanjuti

Dua target Sirah Level 1A bulan 2–3 yang disebut di STATUS 2w tidak ditemukan di database saat pemeriksaan. Tidak dihapus, tidak diasumsikan telah pulih. Cari tahu sumber perbedaan sebelum pekerjaan yang mengubah target berikutnya; jangan jalankan pembersihan berdasar waktu.

### Langkah berikutnya

1. Mudir memutuskan apakah perlu menyelidiki dua target Sirah yang tidak ditemukan atau menutup temuan dengan catatan.
2. Tugas PRA-T8a selesai. Jangan mulai T8 sampai Mudir memberi perintah terpisah.
3. Jika melanjutkan T8, ikuti 12 pertanyaan dan rencana di bagian 3/STATUS; jangan mengubah keputusan final tanpa persetujuan.

## 2y. KOREKSI PRA-T8a - dua target Sirah yang "hilang" ternyata masih ada (30 November 2026)

**Perintah kerja (Mudir):** laporkan target Wasilah non-DUMMY, cocokkan dengan laporan 2w butir 1c,
hapus bila identik, lalu ambil baseline baru dan koreksi STATUS/HANDOVER. Laporan 4 baris.

**Temuan (query `targets` domain Wasilah di luar 25 baris DUMMY T7c):** tepat **2 baris**, keduanya
identik dengan uraian 2w butir 1c (Level 1A, Sirah, bulan 2 & 3, pengaju/penyetuju `Ust. Masul
Wasilah`, dibuat 29 Nov 2026 07:50/07:52 UTC, status `disetujui`, tanpa `note`):

| id | halaqah | mapel | bulan berlaku | status | catatan | pengaju/penyetuju | dibuat (UTC) |
|---|---|---|---|---|---|---|---|
| `160eb4e2-f90c-4001-8e89-eb86110db98c` | Level 1A | Sirah | 2 (Dzul Qa'dah) | disetujui | – | Ust. Masul Wasilah / Ust. Masul Wasilah | 29 Nov 07:50:19 |
| `b2573366-30e6-40bf-8c55-7e2cec19795f` | Level 1A | Sirah | 3 (Dzul Hijjah) | disetujui | – | Ust. Masul Wasilah / Ust. Masul Wasilah | 29 Nov 07:52:53 |

Butir target: "Sirah Nabawiyah 1 - Pelajaran 2 : Sumur Zamzam" (bulan 2) dan "Sirah Nabawiyah 1 -
Pelajaran 3 : Abdullah Wafat" (bulan 3). Keduanya **target percobaan akun dummy** = dua baris yang
dilaporkan hilang di 2x; **cocok** dengan uraian 2w butir 1c → masuk izin hapus 10 baris percobaan.

**Perubahan dan verifikasi:**

- Skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql` hanya 2 UUID eksplisit,
  idempoten, di-commit (`e33259c`) **dan di-push** SEBELUM dijalankan; tiap DELETE dicatat trigger
  `catat_perubahan_targets` ke `change_log`. Dijalankan lewat `scripts/db/run_sql.py`; berhasil.
- `targets` **365→363**: Al Qur'an **327**, Wasilah **29→25** (semuanya DUMMY T7c, non-DUMMY = 0),
  Ghayah **11**. Dua ID Sirah itu kini 0 baris. Laporan Level 1A kembali ke target DUMMY.
- Tidak ada baris lain yang berubah; sidik jari hanya `targets` -2. Baseline baru T8a:
  **16.504 baris, 19 tabel** (`/tmp/t8a_awal.json`). Keamanan repo lolos. Status laporan "dua
  target Sirah tidak ada" di 2x/2w adalah **klaim keliru**; sudah dikoreksi di sini.




**Perintah kerja.** (0) baca HANDOVER + STATUS 2v, cek git bersih, sidik jari; (1) kenali data
pra-ada & "30 baris wasilah sisa", rekonsiliasi 24 vs 30, JANGAN hapus tanpa izin; (2) tangkap
kode + pesan galat HTTP 400 `wasilah_simpan_gabungan`, putuskan (a) penolakan sah atau (b) bug;
uji skenario realistis yang wajib berhasil; (3) buat E2E tak bergantung DB bersih; (4) semua hijau
+ sidik jari SAMA + dokumen + commit/push.

**LANGKAH 0.** Git bersih & sinkron `origin/main` (`269f0a3`). Sidik jari awal sesi **16.514 baris,
19 tabel** (`progress_entries` **2.036**, `attendance` **2.104**, `targets` **373**). Catatan: berkas
`/tmp/t7e_batch_awal.json` (16.538) memuat **2.060** `progress_entries`, jadi 24 baris sudah terhapus
SEBELUM sesi ini (lihat butir 1) — sidik jari sekarang lebih kecil 24 dari berkas itu, dan itu benar.

### 1. Data "pra-ada" dan rekonsiliasi 24 vs 30 (TIDAK ada yang dihapus sesi ini)

**a) 24 baris `progress_entries` wasilah sisa** — sudah terhapus **30 Nov 05:30 UTC** oleh aktor
`mudir` (tercatat `change_log`, 24 aksi `delete`). Asal baris (dari `change_log.nilai_lama`):

| domain | halaqah | mapel | bulan | pengisi (akun) | diisi (UTC) | n |
|---|---|---|---|---|---|---|
| wasilah | Level 1A | Hisab | 1 | Ust. Masul Wasilah | 29 Nov 07:50 | 6 |
| wasilah | Level 1A | Hisab | 2 | Ust. Masul Wasilah | 29 Nov 07:52 | 6 |
| wasilah | Level 1A | Sirah | 1 | Ust. Masul Wasilah | 29 Nov 07:50 | 6 |
| wasilah | Level 1A | Sirah | 2 | Ust. Masul Wasilah | 29 Nov 07:52 | 6 |

Semua 24 baris = 2 mapel x 2 bulan x 6 anggota, akun **dummy uji** `Ust. Masul Wasilah`, status
capaian (bukan target). Ini sisa uji E2E T7c/T6d2 yang blok `finally`-nya tak sempat jalan (sesi
28 Nov menggantung, lihat `HANDOVER` §2 "Bug yang diketahui" butir 9).

**b) Rekonsiliasi "30 baris" vs 24.** `test_t6b_e2e.py` lama membandingkan **jumlah baris wasilah di
SELURUH domain** dengan **jumlah anggota halaqah Level 1A** (6). Saat uji lama jalan: 24 baris
pra-ada + 6 baris yang BARU ditulis uji itu sendiri (Level 1A, bulan 1) = **30**; 30 ≠ 6 → 3 uji
GAGAL ("4 butir berbeda" = butir Sirah/Hisab bulan 1 & 2 milik pra-ada + 1 butir pilihan uji).
Jadi **24 = pra-ada, 30 = 24 pra-ada + 6 buatan uji saat itu**. Bukan dua masalah berbeda.

**c) 10 baris `targets` sisa (363 → 373)** — masih ada (tidak disentuh):

| domain | halaqah | mapel | bulan | status | pengaju (akun) | dibuat (UTC) | n |
|---|---|---|---|---|---|---|---|
| alquran | – | Tilawah/Tahfidz/Kitabah | 7 | 3 ditolak + 3 disetujui | Ust. Fulan 1 | 29 Nov 07:57-07:58 | 6 |
| wasilah | Level 1A | Sirah & Hisab | 2 & 3 | disetujui | Ust. Masul Wasilah | 29 Nov 07:50-07:52 | 4 |

Sisa uji paket Al Qur'an (T7d) + uji simpan gabungan Wasilah. Tidak terpulihkan karena sesi yang
membuatnya terputus. **Menunggu persetujuan Mudir** untuk dihapus (usulan: perluas
`scripts/db/fixes/` dengan skrip idempoten seperti butir 2e di bawah).

**d) Sisa 8 baris uji milik sesi ini** — satu kali menjalankan `test_t6d2_e2e_masul.py` dipaksa
berhenti oleh batas waktu shell, blok `finally` tak sempat jalan → sisa **1 `progress_entries`
(Tilawah, HLQ-PA-1, Ramadhan, putaran 1)** + **7 `attendance` (alquran)** oleh akun dummy
`Ust. Masul Al Quran 1` (30 Nov 05:39 UTC). Sesi ini **menghapusnya** lewat skrip idempoten
`scripts/db/fixes/2026-11-30_t7f_bersihkan_sisa_uji_masul.sql` (hanya baris akun dummy itu,
jendela waktu 30 Nov 05:00-06:00 UTC), di-commit lebih dulu, lalu sidik jari kembali **SAMA**.

### 2. HTTP 400 simpan gabungan Masul Wasilah/Ghayah = PENOLAKAN SAH, BUKAN BUG

- **Pesan server** (direproduksi langsung, tanpa UI): `Target bulan depan belum diisi untuk mata
  pelajaran: Sirah (kecuali yang sudah tuntas atau sudah punya target).` — dilempar
  `wasilah_simpan_gabungan` migrasi `000036`, pemeriksaan kewajiban target keputusan ⓐ.
- **Penyebab:** uji lama mengisi **capaian saja** dan menekan "Simpan capaian & target" tanpa
  memilih butir target bulan depan, pada halaqah x mapel x bulan yang **belum punya target hidup
  bulan depan**. Menurut keputusan ⓐ itu memang wajib → ditolak. Bukan cacat.
- **Skenario realistis yang wajib berhasil** (Level 1A, bulan 7, mapel Hisab, masuk sebagai Masul
  Wasilah; semua di dalam savepoint lalu di-rollback, tidak menulis apa pun):
  | Skenario | Hasil |
  |---|---|
  | A. simpan pertama capaian + target bulan depan | **OK** (`target: 1`) |
  | B. simpan ulang di bulan yang sama TANPA mengisi ulang target (koreksi capaian) | **OK** (`target: 0`) |
  | C. simpan ulang dengan butir target BERBEDA saat sudah ada target disetujui (Masul) | **OK** (mengganti) |
- **Kesimpulan: (a) penolakan sah.** Tidak ada bug, **tidak ada migrasi baru**. Perbaikannya di sisi
  uji: `test_t6d2_e2e_masul.py` kini memilih butir target pada simpan pertama, lalu menguji simpan
  ulang tanpa target (koreksi capaian) yang wajib berhasil — keduanya hijau (18/18).
- Pesan penolakan untuk pengampu yang mengganti target yang sudah disetujui ("Target bulan depan
  sudah disetujui. Untuk mengusulkan butir lain, gunakan halaman Target (tombol Ubah).") tetap
  ditampilkan apa adanya di kartu galat merah form — pesan jelas, bukan 400 tak terjelaskan.

### 3. Ketahanan uji (tidak lagi bergantung DB bersih)

- **`test_t6b_e2e.py`**: fungsi baru `kombinasi_kosong(db, domain)` memilih **halaqah x bulan yang
  KOSONG** (aktif, punya anggota & mapel aktif, tanpa capaian bulan itu dan tanpa target hidup bulan
  depan); `pilih_halaqah()` memilihnya lewat UI; hitungan baris & butir kini **per halaqah + bulan**
  (bukan per domain), dan halaqah dipilih ulang setelah muat ulang. 14 → **16 uji**.
- **`test_t6d2_e2e_masul.py`**: `TABEL_UJI` ditambah **`targets`** (penyebab drift 363 → 373: target
  buatan uji tidak pernah dipulihkan); fungsi `pilih_target_mapel()`; uji baru "simpan ulang tanpa
  target (koreksi capaian) berhasil". 14 → **18 uji**.
- **`test_t7c3_e2e.py`**: tidak diubah — notifikasi 13b-13i dibandingkan dengan **cermin database**
  (`target_belum_domain` tanpa RLS), jadi tidak tergantung data bersih. 33/33 hijau setelah sisa
  24 baris pra-ada terhapus.
- **Usulan pemisahan DB QA (menunggu Mudir).** Semua uji menulis masih memakai SATU database yang
  sama dengan produksi. Usulan: siapkan **proyek Supabase kedua khusus QA** (skema + seed dummy),
  lalu jalankan `scripts/qa/*` dengan `DATABASE_URL` menunjuk proyek QA. Dampak: uji boleh menulis
  bebas tanpa sidik jari ketat, dan risiko meninggalkan sisa di produksi hilang. Estimasi kerja:
  duplikat skema (dump/restore), seed dummy, variabel lingkungan `DATABASE_URL_QA`.

### 4. Bukti dan langkah berikutnya

- **Bukti**: `docs/qa/t6b_e2e.json` (16/16), `docs/qa/t6d2_e2e_masul.json` (18/18),
  `docs/qa/t7c3_e2e.json` (33/33); sidik jari `SAMA` sebelum/sesudah setiap rangkaian.
- **Langkah berikutnya**: T7f selesai. PRA-T8a **sudah dilakukan terpisah**: 8/10 target ditemukan, dengan 8 dihapus atas izin Mudir (lihat STATUS 2x); dua target Sirah bulan 2–3 tidak ditemukan dan menjadi temuan terbuka. Jangan mulai T8 sampai ada perintah Mudir; langkah pertama setelah izin T8 ialah keputusan atas temuan Sirah dan rencana T8a.
- **DB QA terpisah**: keputusan Mudir masih terbuka (usulan 3).

## 2z. T8a [1/2] BACKEND - kalender, "bulan berjalan" eksplisit, Hari Efektif + keterangan, kunci bulan (30 November 2026)

### Apa yang berubah (migrasi `20261130000042`, commit `d30fb61`)

- **"Bulan berjalan" jadi penanda eksplisit.** Tabel baru `app_settings` (1 baris: `bulan_berjalan_month_id`,
  `updated_by`, `updated_at`) + RPC `set_bulan_berjalan(month_id)` (hanya Mudir/Admin). Nilai awal = bulan 7
  (Rabiul Akhir). `target_bulan_berjalan` dan `target_info_konfirmasi` kini membaca penanda ini, bukan
  "bulan terbesar yang punya HE". Hasil identik dengan semula, jadi gating input/notifikasi/target tidak berubah.
- **Kolom `keterangan`** di `month_domain_settings`; `simpan_hari_efektif` menerimanya. HE kecil sah + alasan.
- **`kunci_bulan(month, domain)` / `buka_kunci_bulan(month, domain)`**: Masul boleh kunci domain sendiri;
  hanya Mudir/Admin boleh buka (diaudit); keduanya mengembalikan `jumlah_belum_lengkap`.
- **`kalender_matriks()`**: satu panggilan 39 baris (bulan 0–12 × 3 domain) = HE, keterangan, status kunci,
  penanda `bulan_berjalan`, label tahun (1–3 = TA, 4–12 = TA+1, bulan 0 = "Data Awal (TA)").
- **Audit**: trigger `catat_perubahan_setelan` mencatat `app_settings` + `month_domain_settings`; check
  `change_log.aksi` diperluas ke `('insert','update','delete')`. Semua fungsi baru hanya `authenticated`.

### Uji dan verifikasi

- Uji baru `scripts/qa/test_t8a_kalender.py`: **49/49 LULUS** (transaksi ROLLBACK; termasuk uji positif
  `authenticated` punya EXECUTE, dan `anon`/`PUBLIC` tidak).
- Uji lama tetap hijau: `regression_execute` 8/8, `rls_matrix` 94 OK / 3 SKIP / 0 GAGAL, `test_targets_t7`
  34/34, `test_t7c_target_tujuan` 48/48, `test_t7c_simpan_gabungan` 19/19, `test_t7d_paket_alquran` 18/18,
  E2E `test_t7c3_e2e` **33/33**. `typecheck` + `build` hijau.
- Audit logging diverifikasi terisolasi (ROLLBACK): `set_bulan_berjalan` mencatat `app_settings/update`;
  `kunci_bulan`/`buka_kunci_bulan` mencatat `month_domain_settings/update`.
- Sidik jari **SAMA**; baseline T8a pasca-migrasi **16.505 baris, 20 tabel**.
- **Pemulihan:** satu E2E dipaksa berhenti di tengah menyisakan 20 `progress_entries` + 6 `targets` pada
  halaqah uji; dibersihkan, dan **3 target DUMMY seed** yang ikut tercecer dikembalikan persis dari
  `change_log`. E2E diulang bersih **33/33**, sidik jari SAMA.

### Keputusan Mudir yang diikuti (rincian HANDOVER 3.6)

Bulan berjalan manual global eksplisit; kunci per bulan/domain (Masul kunci domain sendiri, hanya Mudir/Admin
buka); bulan 0 tanpa HE; HE kecil sah + keterangan; HE bulan 8–12 diisi Mudir lewat layar baru (bukan dummy);
label tahun 1–3 = TA, 4–12 = TA+1, bulan 0 = "Data Awal (TA)"; Wali ditunda setelah T10.

### Yang belum (T8a [2/2] UI)

- Layar Admin/Mudir untuk kalender: isi HE + keterangan per bulan per domain, centang kunci, tandai bulan
  berjalan, dan pengisian HE bulan 8–12. Frontend **belum disentuh** di sub-tugas ini.
- **Konflik SPEC bagian 3** soal hak Masul atas HE/kunci bulan — menunggu konfirmasi Mudir (HANDOVER 5 butir 15).

## 2aa. T7g LANGKAH 1-3 - lingkungan QA terpisah: pelari DB, seed QA, verifikasi QA=produksi (30 November 2026)

### Hasil (LULUS)

| Butir | Hasil |
|---|---|
| Pelari DB per lingkungan (`--env qa|prod`) | **LULUS** — `run_sql.py`, `db_fingerprint.py`, `create_auth_users.py` terima `--env` (bawaan prod). Skrip yang menulis menolak produksi (`tolak_prod` / guard seed-fixes). |
| `npm run qa:db:apply` | **LULUS** — **42/42 migrasi** ke QA, 0 gagal, idempoten, tercatat di `schema_migrations` (**42** = produksi). |
| Pengaman produksi | **LULUS** — host/ref QA (`aws-1-...:6543`) ≠ produksi (`aws-0-...:5432`); `.env.local` tidak diubah; `QA_DATABASE_URL` hanya di proses. |
| Seed QA | **LULUS** — 24 akun auth dummy (`create_auth_users.py --env qa`, kata sandi acak tidak dicetak), `01_curriculum.sql` + `02_school_data.sql` + 9 skrip fixes urutan produksi. |
| Sidik jari QA vs produksi | **LULUS** — **16.505 baris, 20 tabel, semua jumlah baris SAMA.** |
| Skema QA vs produksi | **LULUS** — 20 tabel, 57 kebijakan RLS, 75 fungsi, tanda tangan fungsi & matriks EXECUTE (public/anon/authenticated/service_role), 4 view, **42 migrasi — SEMUA SAMA.** |
| Sidik jari PRODUKSI | **LULUS** — **SAMA (16.505 baris, 20 tabel)** sebelum dan sesudah seluruh pekerjaan. |

### Perbedaan yang SAH (bukan penyimpangan)

- **`change_log`:** QA **22** vs produksi **3.943** — append-only; QA baru berisi jejak 9 skrip fixes. Wajar.
- **Checksum 7 tabel berbeda** (`app_settings`, `attendance`, `halaqah_members`, `halaqah_teachers`,
  `profiles`, `progress_entries`, `targets`) padahal jumlah baris sama — berasal dari **ID surrogate (UUID)**
  dan **tanggal** (`created_at`/`entered_at`/`joined_on`) yang memang berbeda antar dua proyek.
- **Perbandingan kunci bisnis identik SAMA:** nama+role 24 pengguna; target per domain/mapel/status;
  jumlah izin/sakit/alpha per domain; peran pengampu; anggota per halaqah.

### Catatan teknis

- `supabase_migrations.schema_migrations` QA di-bootstrap meniru struktur produksi (kolom `version`,
  `statements`, `name`; PK `version`). Migrasi lama tidak memuat insert pencatatan sendiri (mengandalkan CLI
  Supabase), sehingga `apply_migrations.py` kini mencatat setiap versi setelah menjalankannya, dan
  `--rekam-saja` mengisi-mundur versi yang skemanya sudah diverifikasi.
- Penanda "bulan berjalan" (`app_settings`) diisi ulang di QA: insert migrasi `000042` membaca
  `month_domain_settings` yang waktu migrasi dijalankan masih kosong (seed belum masuk). Hasil = Rabiul Akhir
  (bulan 7), sama dengan produksi. Ini ketergantungan urutan seed→migrasi yang perlu diingat bila QA di-seed
  ulang dari nol.
- Koneksi QA memakai pgbouncer mode transaksi (port 6543): psycopg prepared statement bentrok, jadi pelari
  mematikan prepare (`prepared_statement_name_func=None, prepare_threshold=None`). Prod tetap aman.

### Yang belum (T7g LANGKAH 4-7)

- Pelari uji QA + guard produksi; aturan AGENTS.md untuk QA; menjalankan suite uji di QA; pembaruan
  dokumen lanjutan. **Belum dikerjakan** (berhenti sesuai aturan sesi pendek).

## 2ab. T7g-B - pelari uji QA + guard produksi + suite penuh di QA (1 Desember 2026)

### Hasil per butir

| Butir | Hasil |
|---|---|
| 0a. Tentukan lingkungan berkas `users.csv` (tanpa cetak kata sandi) | **LULUS** — isi berkas = kata sandi **produksi**; login 7/7 role **LULUS di PRODUKSI dan QA** (identik). Tidak ada kata sandi yang direset. |
| 0b. Pecah `users.prod.csv` / `users.qa.csv` (gitignored) | **LULUS** — `env_db.users_csv()` / `users_csv_untuk_target()`; `create_auth_users.py` baca berkas sesuai `--env` + `cocok_target`; semua skrip uji/smoke baca berkas sesuai target. Keduanya tertutup `.gitignore` (`scripts/seed/output/`) + `check_repo_safety`. |
| 0c. Smoke produksi | **LULUS** (bukan DITUNDA) — `smoke_login.py --env prod` **7/7**, `--env qa` **7/7**. |
| 1. Pelari uji QA | **LULUS** — `vite build --mode qa` → `dist-qa` (gitignored); `serve_dist.py qa [port]`; `npm run qa:prepare` (`qa_prepare.py`); `npm run qa:test` (`qa_test.py`: batas waktu per uji, log `/tmp/<uji>.log`, sidik jari QA sebelum/sesudah, pembersih residu otomatis). |
| 2. Guard produksi | **LULUS** — `create_auth_users.py` (bawaan prod) **DITOLAK**; `run_sql.py seed` ke prod **DITOLAK**; `env_db.guard_qa` cek host/ref QA ≠ produksi; label `LINGKUNGAN: QA` tanpa rahasia. |
| 3. Dependen urutan migrasi `000042` | **LULUS** — `docs/DEPLOY.md` baru (urutan seed→migrasi, peringatan ketergantungan `app_settings` pada `month_domain_settings`, set ulang `set_bulan_berjalan`, daftar periksa T10). |
| 4. Aturan AGENTS.md | **LULUS** — bagian "Disiplin lingkungan QA (T7g)": migrasi QA dulu → suite QA hijau → baru produksi; uji penulis tak pernah ke produksi; tak ada pembersihan berbasis jendela waktu di produksi; sidik jari QA wajib SAMA; berkas kata sandi per lingkungan. |
| 5. Suite penuh di QA | **LULUS sebagian** — **16/21 LULUS**, sidik jari QA **SAMA** (16.505 baris/20 tabel) sebelum-sesudah; sidik jari **PRODUKSI SAMA**. 4 kegagalan diperbaiki (lihat bawah); 1 DITUNDA. |
| 6. Dokumen + keamanan | **LULUS** — STATUS/HANDOVER/CHANGELOG/FILE-MAP diperbarui; `check_repo_safety.py` lolos. |

### Migrasi perbaikan lingkungan QA (di-commit sebelum diterapkan)

- `20261201000043_qa_grant_samakan_bawaan_supabase.sql` (commit `3256d18`): seed QA tidak menjalankan GRANT
  bawaan Supabase, jadi `anon`/`authenticated` hanya punya REFERENCES/TRIGGER/TRUNCATE → uji lewat koneksi
  `authenticated` gagal "permission denied for table books". Migrasi memberi `GRANT ALL` (RLS tetap penjaga).
- `20261201000044_qa_grant_pulihkan_pengecualian.sql` (commit `c30352b`): `GRANT ALL` menghidupkan kembali hak
  tulis pada **3 tabel yang sengaja SELECT-only**, jadi dipulihkan ke keadaan produksi: `change_log`,
  `app_settings`, `targets` (SELECT untuk `authenticated`, anon tanpa hak). QA kini **44 migrasi** tercatat.
- **KOREKSI (T8a [2a], 1 Des 2026): klaim "no-op di produksi" KELIRU.** Bukti ACL di produksi (transaksi
  ROLLBACK, `scripts/qa/acl_diff_rollback.py`) menunjukkan 000043+000044 menimbulkan selisih **24** hak:
  **produksi memberi `anon` SELECT pada `targets`**, sedangkan QA (sesudah 000044) tidak. Menjalankan 000044 di
  produksi akan **mencabut** SELECT `anon` itu (perubahan ACL nyata; **tanpa dampak fungsional** karena policy
  `targets_read` hanya `authenticated`). Migrasi **BELUM** diterapkan ke produksi (tetap **42**); menunggu
  keputusan Mudir (terima migrasi vs tulis ulang 000044). Lihat HANDOVER 2 "Langkah berikutnya 0a".

### Kegagalan suite yang DIPERBAIKI (perbedaan kebersihan data / hak lingkungan)

| Uji | Penyebab | Perbaikan |
|---|---|---|
| `test_t7d_paket_alquran` kasus 11 (targets harus 363) | QA = 365 (2 baris sisa uji dari putaran yang dibatasi waktu) | skrip `fixes/2026-12-01_t7gb_qa_hapus_2_target_sisa_uji.sql` + `..._kembalikan_1_target_wasilah.sql` (idempoten, kunci eksplisit) → targets QA **363** (Al Qur'an 327 / Wasilah 25 / Ghayah 11) |
| `test_t6a_tabel` kasus 7 (capaian Wasilah/Ghayah harus 0 baris) | QA punya **15 baris residu** (produksi 0) | `scripts/qa/bersihkan_residu_qa.py` (idempoten, menolak produksi) → 0 baris; kini dijalankan otomatis `qa_test.py` sebelum tiap suite |
| `test_t6e_hapus_capaian` (hak `change_log`) | GRANT `change_log` kebuka ulang oleh 000043 | migrasi **000044** memulihkan pengecualian → **35/35 LULUS** |
| `test_t6d2_e2e_masul` (17/18) & `DuplicatePreparedStatement` | pgbouncer QA mode transaksi + prepared statement psycopg | monkeypatch `psycopg.connect` di bootstrap QA (matikan prepare hanya port 6543) + baseline dibersihkan → **18/18 LULUS** |

### Yang DITUNDA (bukan lingkungan): `test_t7_target_tulis.py`

- **Akar**: uji ini (38 kasus, dari T7 2/2) menggerakkan **formulir target per mapel** Al Qur'an
  (`FormTarget`, `judul-form-target`, `target-santri`/`target-mapel`/`target-nilai`, tombol `"Ajukan target"`).
- T7d (commit `49c8a46`) mengganti `/target/alquran` menjadi **halaman paket** (`AlquranPaketPage` →
  `FormTargetPaket`, tombol `"Ajukan target santri"`, dialog `judul-form-paket`). Formulir per mapel Al Qur'an
  **tidak ada lagi**; alur itu kini hanya tersisa di Wasilah/Ghayah (`TargetDomainPage`).
- Jadi uji timeout di klik pertama `"Ajukan target"` — **bukan galat lingkungan** dan **bukan regresi kerjaan
  T7g-B**. Ini **ketidakcocokan uji-vs-aplikasi pra-ada** sejak T7d. Uji UI paket Al Qur'an sendiri sudah
  tercakup `test_t7d_paket_ui_e2e.py` **13/13** + `test_t7d_paket_alquran.py` **18/18** (keduanya hijau).
- **Tidak diperbaiki di sesi ini** karena butuh **menulis ulang 38 kasus** ke alur paket (bukan sekadar
  selektor) — risiko melonggarkan/mengubah makna uji. Per AGENTS.md ("jangan berasumsi, tanya bila tidak
  sinkron") ini perlu keputusan Mudir: (a) tulis ulang `test_t7_target_tulis.py` ke alur paket Al Qur'an, atau
  (b) arahkan alur per-mapelnya ke Wasilah/Ghayah, atau (c) pensiunkan dan andalkan uji paket. **DITUNDA.**

### Keputusan / catatan

- Kata sandi QA saat ini **identik** dengan produksi (berkas sumber = kata sandi produksi). Format kolom
  `users.prod.csv`: `email,full_name,role,password` (7 baris, satu per role: Mudir, Admin, Masul Al Quran,
  Masul Wasilah, Masul Ghayah, musyrif, mudarris). Bila nanti kata sandi QA mau dibedakan, isi
  `users.qa.csv` terpisah — `create_auth_users.py --env qa` otomatis memakainya.
- Produksi **hanya** disentuh smoke baca + sidik jari; **tidak ada** uji penulis, **tidak ada** reset kata
  sandi, **tidak ada** perubahan data produksi. Sidik jari produksi **SAMA** sebelum-sesudah.

## 2ac. T8a [2a-1] - terapkan 000043-000044 ke produksi + kebersihan keluaran uji (1 Desember 2026)

Keputusan Mudir butir A = **(a) TERIMA**: produksi diselaraskan dengan QA ("anon tanpa hak SELECT" pada
`targets`). **000043-000044 DITERAPKAN ke PRODUKSI** lewat jalur resmi `apply_migrations.py --env prod`
(berkas sudah di-commit `3256d18` + `c30352b`), idempoten, tercatat di `schema_migrations` → **44**.

### Hasil per butir

| Butir | Hasil |
|---|---|
| LANGKAH 0. Dokumen + Git + sidik jari + `qa:test` | **LULUS dengan catatan** - dokumen terbaca; Git **sinkron** `origin/main` (`176ef34`) tetapi **tidak bersih** (55 M + 3 untracked keluaran lama di `docs/qa/`) - ini yang dibereskan di butir B. Sidik jari awal: PRODUKSI **16.505/20**, QA **16.505/20**. `qa:test`: **20/21 LULUS**, sidik jari QA **SAMA**; satu-satunya GAGAL `test_t7_target_tulis.py` = uji yang **sudah diputuskan pensiun di T7h** (HANDOVER 3.8) → laporan sah "20/21, 1 DITUNDA". |
| A0(1). `rg` dependensi anon SELECT `targets` | **LULUS** - tidak ada. Satu-satunya baca langsung `targets` di `src/` = `KotakBelumLengkap.tsx` (hanya role staf); teks "Tersambung ke Supabase." tidak ada di repo. |
| A0(2). Selisih ACL di PRODUKSI (transaksi ROLLBACK) | **LULUS** - **tepat 24**: 1 table grant + 23 column grant, **semuanya `anon` SELECT pada `targets`**; tidak ada perubahan lain (`/tmp/acl_diff_prod_t8a2a1.json`). 000044 **mencabut** hak itu (bukan no-op). |
| A0(3). QA hijau dengan kedua migrasi | **LULUS** - QA **44** migrasi; `qa:test` **20/21** (1 DITUNDA), sidik jari QA SAMA. |
| A1. Terapkan ke produksi + verifikasi | **LULUS** - `di jalankan=2, dilewati=42`; `schema_migrations` **44**. Anon REST `targets` kini **401 / 42501** (sebelum 200 + `[]`); `change_log` juga 42501. Guard regresi baru `regression_execute.py` **A3**: `has_table_privilege('anon', …)` = false untuk `change_log`/`app_settings`/`targets` (menegaskan "tanpa data", bukan melonggarkan) → **11/11**. `rls_matrix` produksi **94/97 OK, 3 SKIP, 0 GAGAL**. Smoke produksi baca saja **42/42**. Hak tabel/kolom `anon`+`authenticated` QA vs produksi **SAMA** (297 table / 1541 column). Sidik jari produksi **SAMA** (16.505/20). |
| A2. Data hak anon (HANYA MENDATA, tanpa mengubah) | **LULUS** - lihat tabel di bawah. Usulan ditulis sebagai keputusan untuk Mudir. |
| B. Kebersihan keluaran uji | **LULUS** - semua skrip uji menulis ke `qa-output/` (gitignored); 50 berkas keluaran lama di `docs/qa/` **dilepas dari pelacakan**; 8 tangkapan layar bukti **dipertahankan**; suite tidak lagi mengotori Git (subset uji ulang: status tidak berubah); pembersih residu hanya QA (`tolak_prod`). |

### A2 - hak `anon` di schema `public` PRODUKSI (historis: sesudah 000044; **DISELESAIKAN 000046**)

> **Status akhir (1 Desember 2026, T8a [2a-5]):** 000046 sudah diterapkan ke produksi: **seluruh** hak
> table/column/sequence `anon` dicabut, default privilege `postgres` tidak lagi memberi anon. Tabel di bawah
> adalah keadaan **sebelum** 000046 dan dipertahankan sebagai bukti. Risiko yang tersisa: default privilege
> `supabase_admin` (lihat 2ad).

Sumber: `information_schema.role_table_grants` + `role_column_grants`, grantee `anon`. **21 objek** masih
memberi anon **GRANT level-tabel ALL** (DELETE, INSERT, REFERENCES, SELECT, TRIGGER, TRUNCATE, UPDATE).
`change_log`, `app_settings`, `targets` **sudah tanpa hak anon** (000044). RLS-lah satu-satunya penjaga.

| Tabel/view | Hak anon (level tabel) | Kolom ber-hak |
|---|---|---|
| academic_years, attendance, books, curriculum_items, guardians, halaqah_members, halaqah_subjects, halaqah_teachers, halaqahs, hijri_months, month_domain_settings, monthly_notes, profiles, progress_entries, student_levels, students, subjects | ALL (7) | seluruh kolom: INSERT/REFERENCES/SELECT/UPDATE |
| v_attendance, v_monthly_report, v_monthly_report_base, v_months_ordered | ALL (7) | seluruh kolom: INSERT/REFERENCES/SELECT/UPDATE |
| targets, change_log, app_settings | **tidak ada** (dicabut 000044) | tidak ada |

Sequence `change_log_id_seq` masih memberi `USAGE` ke anon. **Default privilege** untuk tabel baru di
`public` (owner `postgres`, hasil 000043) masih **memberi `anon` ALL** - jadi tabel baru otomatis terbuka
sampai dicabut. RLS menahan akses baris, tetapi hak GRANT-nya ada.

**Usulan (untuk keputusan Mudir; urutan wajib: uji di QA dulu, baru produksi):**
1. Cabut seluruh hak `anon` pada **SEMUA** tabel/view `public` (bukan hanya mengandalkan RLS), lalu beri
   SELECT hanya bila memang dibutuhkan. `authenticated` tidak berubah (RLS tetap penjaga).
2. `ALTER DEFAULT PRIVILEGES` agar tabel/sequence baru **tidak** otomatis memberi hak ke `anon`
   (batalkan efek 000043 untuk `anon`; pertahankan untuk `authenticated` bila perlu).
3. Uji di QA: `rls_matrix` + `regression_execute` (guard A3 diperluas ke semua tabel) + `qa:test`;
   sidik jari QA SAMA; baru terapkan ke produksi dan ulangi smoke baca + matriks.
   **BELUM dikerjakan** - menunggu keputusan Mudir.

### B - kebersihan keluaran uji

- `.gitignore` + `qa-output/` (gitignored). Semua `OUT`/`HASIL`/`FOTO` skrip `scripts/qa/` dialihkan ke
  `qa-output/` (bukan `docs/qa/`). Bukti sengaja: `docs/qa/t8a/BUKTI.md` + 8 tangkapan layar notifikasi
  di `docs/qa/t7/` dan `docs/qa/t7c3/` (dipertahankan karena dirujuk dokumen).
- **Dilepas dari pelacakan (50 berkas)**: keluaran "hidup" yang ditimpa tiap suite (JSON + PNG di
  `bug_dropdown/`, `t6b_e2e/`, `t6d/`, `t6d2/`, `t6e/`, `t7/` (kecuali 1 bukti), `t7c3/` (kecuali 4 bukti
  desktop + 3 bukti HP), `t7d/`, `t7e/`, dan JSON di akar `docs/qa/`). **Dipertahankan**: 8 tangkapan
  layar bukti + laporan bertanggal historis yang tidak lagi ditimpa suite.
- 3 JSON untracked `*_2026-12-01.json` (sesi lalu) dihapus; versi barunya ditulis ke `qa-output/`.
- Verifikasi: subset `qa:test` (`test_t6a_tabel`, `rls_matrix`, `regression_execute`) LULUS dan
  `git status` **tidak berubah** sesudahnya (keluaran masuk `qa-output/`).

---

## 2ad. T8a [2a-5] - diagnosis test_t7c3_e2e, suite penuh QA, produksi 46 migrasi (1 Desember 2026)

### Diagnosis: penyebab per faktor

| Faktor | Diuji | Hasil |
|---|---|---|
| (d) **Residu data uji QA** | 5 baris `targets` Wasilah sisa putaran 13:29 (satu `disetujui`) + 0 capaian | **PENYEBAB**. Simpan gabungan ditolak **HTTP 400 P0001**: `"Target bulan depan sudah disetujui. Untuk mengusulkan butir lain, gunakan halaman Target (tombol Ubah)."`; capaian ikut batal (`baris=0`). Setelah residu dibersihkan: langkah 2 **LULUS** (`baris=10`, satu target `diajukan`) dan 13h **LULUS**. |
| (a) **Selektor/label bulan** | Log pemilihan: `Rabiul Awwal 1448 H (TA 1447)` (bulan 6) dan label bulan 7 terpilih tepat | **BUKAN penyebab**, tetapi pencocokan longgar (`exact=False`/`re.compile` nama saja) **diperketat**: semua pemilihan bulan kini memakai **label penuh yang di-anchor** (`^…$`) di 5 berkas uji. |
| (b) **000046 (hak anon)** | GRANT anon dipulihkan **sementara** di QA (`scripts/db/fixes/2026-12-02_qa_pulihkan_hak_anon_sementara.sql`; anon REST `targets` 401 → 200), `test_t7c3_e2e` diulang | **BUKAN penyebab**: hasil sama, **LULUS** (195 s). Hak anon dicabut lagi (000046 dijalankan ulang; anon REST 401). |
| (c) **000045 (label `target_paket_matriks`)** | Suite penuh + `test_t8a2_label_konsisten`/`test_t7d_paket_alquran` | **BUKAN penyebab**: semua hijau; 000045 hanya mengubah format `berlaku_mulai`. |

Bukti tersimpan: `qa-output/diag_t7c3/` (layar sebelum/sesudah + JSON respons), `/tmp/diag_t7c3.log`.

### Akar masalah dan perbaikan
- **Akar:** `bersihkan_residu_qa.py` hanya membersihkan `progress_entries`, tidak `targets`. Putaran E2E yang
  dipaksa berhenti (SIGKILL) meninggalkan target non-DUMMY; baseline QA seharusnya = produksi (Wasilah/Ghayah
  **hanya DUMMY**). Perbaikan: pembersih kini menghapus **target Wasilah/Ghayah non-DUMMY** (idempoten, QA saja),
  plus skrip bukti 5 ID eksplisit `scripts/db/fixes/2026-12-02_t7c3_qa_hapus_sisa_target_uji.sql`.
- Uji `test_t6a_tabel` butir 13 diperbarui: anon kini **ditolak GRANT** (000046), bukan "0 baris RLS".
- **Tidak ada uji yang dilonggarkan**; satu-satunya perubahan ekspektasi adalah menegaskan penolakan.

### Hasil suite penuh QA (46 migrasi)
`npm run qa:test` → **20/20 LULUS**, **1 DITUNDA** (`test_t7_target_tulis.py`), sidik jari QA **SAMA**
(16.505 baris, 20 tabel). Rincian waktu ada di `/tmp/qa_full2.log`; lulus termasuk `test_t8a_kalender`,
`test_t7c3_e2e` (33/33), `test_t6a_tabel`, `rls_matrix`, `regression_execute`, `test_auth_signup_closed`.

### Produksi (hanya setelah langkah 3 hijau)
- **000045**: bukti ROLLBACK — hanya definisi `target_paket_matriks` berubah; ACL/objek tetap; 44→45 di
  transaksi lalu kembali. **000046**: bukti ROLLBACK — **147** table grant + **752** column grant + **1**
  sequence grant hilang, **semuanya `anon`**; `default_acl` role `postgres` tidak lagi memberi anon;
  jumlah objek tetap; 0 grant `authenticated`/`service_role` berubah.
- Diterapkan `apply_migrations.py --env prod`: **46 migrasi** = 46 (QA juga 46).
- Verifikasi: anon REST produksi `targets` **401/42501**; hak `anon`+`authenticated` QA vs produksi
  **SAMA** (table 150/150, column 789/789, sequence 1/1, routine 70/70); smoke baca saja **42/42**;
  guard A3/A3b produksi **10/10 PASS** (25 objek public, 0 hak anon); sidik jari produksi **SAMA**
  (16.505/20) sebelum–sesudah.
- **Kode label di `main`** sudah ada sejak `cb40009` (sebelum 000045 di produksi). Keadaan sementara saat itu:
  UI sudah memakai label `"… H (TA …)"` sedangkan `target_paket_matriks.berlaku_mulai` masih format lama;
  sekarang **selaras** setelah 000045 diterapkan.

### Risiko (dicatat, belum selesai)
- **Default privilege `supabase_admin`** untuk schema `public` masih memberi `anon` (tabel + fungsi) dan
  **tidak dapat diubah oleh role `postgres`** (bukan pemilik). Mitigasi: 000046 mencabut hak objek yang ada
  + default privilege role `postgres`; objek baru buatan `supabase_admin` masih bisa terbuka. Guard **A3**
  (`regression_execute.py`) memeriksa 25 objek public dan **wajib dijalankan setelah setiap migrasi**.
- **Rencana mundur 000046** (belum dijalankan): jalankan `GRANT ALL ON ALL TABLES/SEQUENCES IN SCHEMA public
  TO anon` + pulihkan default privilege anon (sama seperti `2026-12-02_qa_pulihkan_hak_anon_sementara.sql`),
  lalu ulangi `rls_matrix` + smoke baca. Tidak ada perubahan data; hanya hak.



## 2ae. T8a [2b-1] - layar Pengaturan kalender (2 Desember 2026)

### Yang dikerjakan (UI saja, tanpa migrasi baru)
- Menu **Pengaturan** kini membuka `/pengaturan/kalender/<domain>` (bukan placeholder). Tab domain
  memakai komponen bersama `TabDomain` **di atas judul**; judul `"Pengaturan kalender - <domain>"`.
- **Hak per role** (helper baru di `src/lib/roles.ts`): `domainKalenderUntuk`, `bolehKelolaKalender`,
  `bolehGantiBulanBerjalan`, `bolehBukaKunci`.
  - Mudir/Admin: semua tab.
  - Masul Al Quran / Masul Wasilah / Masul Ghayah: **hanya tab domainnya**; akses langsung domain lain
    dialihkan ke domainnya; tombol "Ganti bulan berjalan" dan "Buka kunci" **tidak tampil**.
  - Musyrif/ah, Mudarris/ah: **menu Pengaturan tidak tampil**, rute langsung dialihkan (tidak dirender).
- **Kartu bulan berjalan** (global, semua domain) memakai label seragam `labelBulan`; tombol
  "Ganti bulan berjalan" hanya Mudir/Admin, dengan dialog yang menjelaskan akibat (bulan sebelumnya
  "lewat", bulan baru menjadi pilihan default, batas kotak "Data belum lengkap"). Bulan 0 tidak ditawarkan.
- **Daftar bulan 0–12** satu panggilan `kalender_matriks` per tab: Bulan (label) | Hari Efektif |
  Keterangan | Status kunci | Data belum lengkap | Aksi. Bulan 0 = "Data Awal (TA 1447)" tanpa isian/kunci;
  bulan tanpa HE tampil "⚠ belum diatur" (teks + ikon, bukan warna saja).
- **Dialog HE** (`DialogHariEfektif`): angka bulat 0–31 + keterangan ≤120 karakter; galat server
  (HE < izin+sakit+alpha) tampil di bawah isian; bila `simpan_hari_efektif` melaporkan santri terdampak,
  dialog konfirmasi berisi jumlahnya muncul sebelum menyimpan (`p_setuju=true`).
- **Dialog kunci** (`DialogKunciBulan`): menampilkan jumlah "data belum lengkap" untuk bulan+domain;
  "Buka kunci" hanya Mudir/Admin (Masul melihat teks "Buka kunci hanya Mudir/Admin").
- **Tautan** dari kotak "Data belum lengkap" (item "Hari Efektif belum diatur") ke halaman ini untuk
  role yang berhak (`domainKalenderUntuk`); role lain melihat ajakan menghubungi Mudir/Masul.
- **Respons usang diabaikan** saat berganti tab (penanda urutan `useRef`); halaman siap < 1,5 detik.
- **HP 360 px**: kartu per bulan (bukan tabel lebar), tanpa geser samping, tombol aksi ≥44 px.
  **Desktop 1280 px**: tabel rapi (kolom teks membungkus).

### Berkas
- Baru: `src/lib/kalender.ts`, `src/components/DialogHariEfektif.tsx`, `DialogKunciBulan.tsx`,
  `DialogGantiBulanBerjalan.tsx`, `KalenderList.tsx`, `src/pages/PengaturanKalenderPage.tsx`,
  `scripts/qa/test_t8a_ui.py`.
- Diubah: `src/lib/roles.ts` (helper + menu Masul), `src/App.tsx` (rute), `src/components/TabDomain.tsx`
  (`dasar`), `src/components/KotakBelumLengkap.tsx` (tautan), `scripts/qa/qa_test.py` (suite).

### Hasil uji
- `npm run typecheck` **hijau**; `npm run build` **berhasil** (133 modul, 630 kB / 172 kB gzip).
- E2E baru `test_t8a_ui.py`: **36/36 LULUS** (Mudir/Admin, Masul Wasilah, Musyrif, Mudarris; HE validasi,
  dialog terdampak, kunci/buka kunci, ganti bulan berjalan 7→8→7, 360/1280 px, waktu siap, tab cepat).
- Uji backend `test_t8a_kalender.py`: **49/49 LULUS** (tidak berubah).
- **Suite penuh QA**: **21/21 LULUS + 1 DITUNDA** (`test_t7_target_tulis.py` pensiun); sidik jari QA **SAMA**
  (16.505 baris, 20 tabel) sebelum/sesudah — semua perubahan uji (bulan 7/8, `app_settings`, kunci) dipulihkan.
- Tangkapan layar: **8 berkas** di `docs/qa/t8a/` (desktop 1280, HP 360, Masul, input terkunci, menu Musyrif).
- **Sidik jari produksi SAMA** (16.505/20) sebelum/sesudah pekerjaan; tidak ada migrasi baru.
- **Terbit**: commit `ac0824a` + push ke `main`; Vercel menyajikan bundel `index-BTd236U4.js` yang **identik
  byte-per-byte** dengan `dist/` lokal (md5 sama). Smoke produksi **baca saja** (`DATA_UJI=0`) ke
  `https://kusafa-app.vercel.app`: **42/42 PASS** (`qa-output/smoke_e2e_2026-12-02_prod.json`), sidik jari
  produksi **SAMA** (16.505/20) sesudah smoke.

## 2af. T7h - simpan gabungan saat target bulan depan sudah disetujui (2 Desember 2026)

- **Keputusan Mudir (tetap):** (1a) target belum disetujui → perilaku lama, usulan; (1b) target sudah
  disetujui + pengampu memilih butir berbeda → capaian TETAP tersimpan, target disetujui TETAP berlaku,
  perubahan menjadi usulan baru; (2) Masul domain/Mudir/Admin mengganti langsung; (3) pengampu tidak boleh
  mengosongkan target; (4) bulan terkunci tetap T8a; (5) pesan pengampu menyebut capaian tersimpan dan
  target masih usulan (bukan "berhasil" polos).
- **A. Diagnosis pra-perubahan:** logika kasus 1b ada di **fungsi server** `wasilah_target_bulan_depan`
  (migrasi `000036`), bukan di UI. Sebelumnya melempar exception → seluruh transaksi (termasuk capaian)
  batal. UI hanya menampilkan galat dari database.
- **B. Migrasi `20261202000047_t7h_target_usulan_gabungan.sql`** (create or replace dua fungsi; tanpa
  perubahan skema tabel): di-commit SEBELUM diterapkan (`a0afa67`, koreksi tanda tangan grant `844146c`),
  lalu diterapkan **ke QA saja** (QA **47 migrasi**). Produksi belum disentuh.
- **Implementasi:** `wasilah_target_bulan_depan` menahan target `disetujui` dan menyisipkan usulan baru
  `diajukan` (usulan lama dibatalkan, usulan identik tidak digandakan); `wasilah_simpan_gabungan`
  mengembalikan `target_diajukan` + `target_disetujui_tetap`; pesan sukses UI dibedakan.
- **Uji backend baru** `scripts/qa/test_t7h_target_usulan.py`: **10/10 LULUS** (1a, 1b ×3 pernyataan,
  kosongkan target ditolak, bulan terkunci ditolak, ganti langsung masul_wasilah/mudir/admin, Masul domain
  lain ditolak). Sidik jari QA sebelum/sesudah uji: **SAMA** (16.505 baris, 20 tabel).
- **E2E UI 1b** ditambahkan ke `test_t7c3_form_e2e.py` (pesan "masih berstatus usulan" + "tetap berlaku").
- `npm run typecheck` + `npm run build` **hijau**. **Suite penuh QA: 22/22 LULUS** (uji pensiun tidak
  dihitung lagi); sidik jari QA **SAMA** (16.505 baris, 20 tabel). Dua flake E2E muncul pada putaran
  sebelumnya (10a Level 6; skenario 2 form); skenario 2 diberi tunggu eksplisit 10 dtk, 10a lulus tanpa
  perubahan kode pada putaran berikutnya. Keduanya lulus pada putaran final. **PENGAMATAN (bukan tuntas):
  kedua flake tidak dijelaskan penyebabnya**; kalau muncul lagi, selidiki jeda muat dropdown di lingkungan QA.
- **UTANG pemetaan T7h (2 butir, dinyatakan terbuka):** (1) teks dialog setujui kata per kata tidak
  diuji eksplisit (paket-ui 5 hanya memeriksa hasil setuju); (2) sentuh >=44 px khusus halaman target
  tidak ada penggantinya (`test_t7e_ui.py` menguji lintas halaman, bukan spesifik). Keduanya tercatat
  di `docs/qa/T7H-PEMETAAN-UJI.md`.
- **Uji lama dipensiunkan** `test_t7_target_tulis.py`: 36 pernyataan dipetakan ke uji pengganti di
  `docs/qa/T7H-PEMETAAN-UJI.md`; berkas dihapus. Tidak tercakup 1:1 (jujur): teks dialog setujui kata per
  kata, dan sentuh >=44 px khusus halaman target.
- **Produksi (SELESAI, izin Mudir 2 Des 2026):** definisi lama 000036 disimpan sebagai skrip pemulihan
  `scripts/db/fixes/2026-12-02_t7h_rollback_000047.sql` + sidik jari sebelum
  `docs/qa/db_fingerprint_t7h_prod_sebelum.json`; migrasi `000047` **satu-satunya** yang diterapkan
  (`apply_migrations.py --env prod`), `schema_migrations` **47**; `pg_get_functiondef` kedua fungsi
  QA vs produksi **md5 IDENTIK** (`c21e46d9...`, `2fdaf6b2...`); smoke produksi **baca saja 42/42 PASS**;
  sidik jari produksi sesudah **SAMA** (16.505/20); **tidak ada uji 1b menulis di produksi**.
  Deploy Vercel untuk commit `c138741`: bundel aktif `index-lyOSJmaa.js` **md5 identik** dengan
  `dist/` lokal (`221f948a...`, 631.550 byte) = frontend T7h sudah tayang. Guard penolakan
  `fixes` ke produksi terbukti bekerja (perlu `--ya-saya-yakin-prod`).

## 2ag. T8a [2b-2] - tanggal Hijriah header + pengingat pergantian bulan (3 Desember 2026)

### Yang dikerjakan (tanpa migrasi)
- **Berkas baru `src/lib/hijri.ts`** = satu sumber hitung: `hitungTanggalHijriah(jam)`, `jamSekarangUji()`
  (jam bisa disuntik lewat `window.__KUSAFA_JAM_UJI__`), `teksTanggalHijriah()`, `bulanGlobalDariApp()`.
  Zona waktu **selalu `Asia/Jakarta`**; nama bulan ejaan aplikasi dari nomor Hijriah global 1-12
  (`month_no` TA tidak dipakai langsung); Intl `islamic-umalqura` tidak tersedia -> `null`, tanpa galat.
- **Header (`AppLayout.tsx`)**: tanggal Hijriah untuk **semua role** di samping **Keluar**, hanya teks.
  Desktop `23 Jumadal Akhir 1448 H` + label kecil `Umm al-Qura`; HP 360 px `23 Jum. Akhir 1448 H` tanpa
  label. Tombol Keluar `min-h-11` (44 px); tanpa geser samping.
- **Pengingat (`KotakBelumLengkap.tsx`)**: strip di kepala kotak (`data-pengingat="kalender"`), tidak bisa
  ditutup, tanpa tautan untuk pengampu. Pemicu D: tanggal sudah melewati bulan penanda **atau** HE bulan
  sesudah penanda terisi **atau** HE bulan penanda kosong; hanya bulan yang dibandingkan. Tidak menambah
  angka "N hal"; lencana amber "Data belum lengkap" tanpa N; pengampu tidak melihat "Lengkap" saat HE
  bulan berjalan kosong. Daftar HE: bulan berjalan dulu, lalu `+N bulan sebelumnya`.

### Berkas
- Baru: `src/lib/hijri.ts`, `scripts/qa/test_t8a_pengingat.py`.
- Diubah: `src/components/AppLayout.tsx`, `src/components/KotakBelumLengkap.tsx`,
  `scripts/qa/test_t7e_ui.py` (jam palsu bulan penanda), `scripts/qa/qa_test.py`
  (suite), `scripts/check_repo_safety.py` (tolak `qa-output/*` & `dist-qa/*`), dokumen.

### Hasil uji
- `npm run typecheck` **hijau**; `npm run build` **berhasil**.
- Uji baru `test_t8a_pengingat.py`: **44/44 LULUS** — penanda tertinggal 2 bulan, bulan sama, penanda
  lebih baru, HE bulan sesudah terisi, HE bulan berjalan kosong (pengampu), Intl tidak tersedia, zona
  perangkat `America/New_York` tetap menghasilkan tanggal Jakarta; header 7 role di 1280/360 px; Keluar
  44 px; tanpa geser samping; sidik jari QA **SAMA**.
- **Suite penuh QA: 23/23 LULUS**, sidik jari QA **SAMA** (16.505 baris, 20 tabel). Catatan: putaran
  pertama terganggu DNS sementara (14 uji gagal resolve host); setelah jaringan normal, 19/23 lulus dan
  4 sisa (termasuk uji baru) lulus saat dijalankan ulang — bukan kegagalan logika.
- **Tidak ada migrasi**; penanda `app_settings` tidak diubah. Temuan butir 6: nilai awal = INSERT migrasi
  `000042` (bukan tindakan pengguna); `change_log` `app_settings` produksi **0 baris**.
- **Produksi (tanpa migrasi):** commit `3ada2b0` + push; Vercel menyajikan bundel
  `index-BYORANY6.js` yang **md5 identik** dengan `dist/` lokal (`d8830d4d4e9db71979a5c62526e4c942`);
  `schema_migrations` tetap **47** (tidak ada migrasi baru); smoke produksi **baca saja 42/42 PASS**
  (`qa-output/smoke_e2e_2026-12-03_prod.json`); sidik jari produksi **SAMA** (16.505 baris, 20 tabel)
  sebelum/sesudah smoke.

## 2ai. Butir 1 - tutup kebocoran uji yang menulis ke produksi (3 Desember 2026, sore)

**Masalah (laporan Mudir):** uji otomatis ternyata bisa menulis ke produksi; `change_log` produksi
5544-5595 mencatat 52 penulisan pada 3 Des 12:27-13:19 WIB (`sumber='aplikasi'`, aktor `mudir`/
`masul_wasilah`): 21 `progress_entries` UPDATE + 10 DELETE, 7 `attendance` UPDATE, 5
`month_domain_settings` UPDATE + 2 INSERT, 4 `app_settings` UPDATE, 1 `targets` UPDATE. Sidik jari
produksi naik 16.505 → **16.530**.

**Akar masalah (baca kode):** target database uji ditentukan `QA_TARGET`/`BASE_URL` dengan **bawaan
`.env.local` = PRODUKSI** (`scripts/db/env_db.py`: `TARGET`, `env_path_override()`, `kunci_env()`,
`ambil_env()`). Pelari `qa_test.py` menyetel `QA_TARGET=qa` hanya untuk proses anak. Uji yang dijalankan
**langsung** (tanpa pelari, atau dengan `BASE_URL=https://…vercel.app` sebagaimana tertulis di banyak
docstring) membaca `.env.local` = produksi; uji browser menulis ke produksi lewat UI. Penjaga lama
`guard_qa()` **tidak berbuat apa-apa** saat `QA_TARGET` kosong; dari ±45 skrip hanya 4 yang memanggil
`tolak_prod`/`guard_qa`, sebagian besar skrip penulis **tanpa penjaga**.

**Uji yang menulis (dipetakan dari isi `change_log` + stempel tangkapan layar `docs/qa/t8a/`):**
`test_t8a_ui.py` (setelan kalender → `month_domain_settings`/`app_settings`, 12:27 & 13:19);
`test_t7c3_form_e2e.py`/`test_t7h_target_usulan.py` (`targets`, 12:38); `test_t6e_e2e_hapus.py`
(DELETE capaian, 13:02); uji input (`progress_entries`/`attendance`, 13:05).

**Perbaikan (satu pintu pengaman bersama):** `env_db.guard_target(nama_skrip, menulis)`.
`BASE_URL` memuat `vercel` → produksi; `QA_TARGET=qa` + bukan vercel → QA; selain itu **tidak jelas**.
Skrip **MENULIS** hanya boleh bila target QA **pasti** (dan host/ref QA ≠ produksi); target produksi
atau tidak jelas → **ditolak di awal**. Skrip **BACA** selalu boleh (termasuk smoke produksi) tetapi
selalu mencetak label target. Dipanggil di **45 skrip uji** (32 menulis, 12 baca; `smoke_e2e.py`
bersyarat `menulis=DATA_UJI`). `db_fingerprint.py`, `qa_test.py`, `qa_prepare.py`, `serve_dist.py`,
`pulihkan_data.py` tidak dipanggil (alat sidik jari/pelari/modul; tidak menulis). **17 berkas pekerjaan 1
(dialog HP) dan `test_t9_dialog_aman.py` tidak disentuh.**

**Bukti:**
- Uji menulis → produksi DITOLAK sebelum koneksi: `test_t8a_kalender.py` & `test_t7c3_e2e.py` dengan
  `BASE_URL=https://kusafa-app.vercel.app` → `MENULIS KE PRODUKSI DITOLAK` (exit 1); `test_t8a_ui.py`
  tanpa `QA_TARGET`/`BASE_URL` → `target TIDAK JELAS, ditolak` (exit 1).
- Uji baca-saja produksi tetap boleh: `smoke_e2e.py` (`BASE_URL=…vercel.app`, `DATA_UJI=0`, role mudir)
  → `LINGKUNGAN: PRODUKSI (baca; host aws-0-…:5432)`, **6/6 PASS**.
- Jalur QA sah tetap jalan: `test_t8a_kalender.py` (`QA_TARGET=qa`) → `LINGKUNGAN: QA (menulis
  diizinkan; host aws-1-…:6543)`, **49/49 LULUS** (tulis dalam transaksi, ROLLBACK).
- **Sidik jari produksi sebelum & sesudah pembuktian: SAMA — 16.530 baris / 20 tabel**
  (`/tmp/prod_fp_before.json` ↔ `/tmp/prod_fp_after.json`).
- `python scripts/check_repo_safety.py` → **lolos**. `py_compile` semua skrip → OK.

**Catatan & aturan baru:**
- Klaim "sidik jari produksi SAMA" pada T8a [2b-2] (2ag) **tidak dapat dipegang sepenuhnya**: penulisan
  terjadi di sesi yang sama (12:27-13:19), sidik jari acuan (16.505) diambil sebelum pekerjaan, keadaan
  sesudahnya (16.530) tidak dibandingkan dengan sidik jari yang diambil **setelah** uji berakhir.
- **Mulai sekarang**: setiap klaim "produksi tidak tersentuh" wajib disertai sidik jari yang diambil
  **SESUDAH** uji berakhir (banding dengan sidik jari sebelum uji).
- **Sudah di-commit & di-push** (commit `6f6f404`): 48 berkas pengaman (`scripts/db/env_db.py` + 45 skrip
  `scripts/qa/*.py` + `docs/STATUS.md` + `docs/HANDOVER.md`); `check_repo_safety.py` lolos; 17 berkas
  pekerjaan 1 tidak tersentuh.
- **Butir 1 Langkah 2 (celah `serve_dist.py`) DITUTUP:** `serve_dist.py` kini **menolak** menyajikan
  `dist/` (produksi) dan menolak target produksi/tidak jelas untuk uji tulis; hanya `serve_dist.py qa
  <port>` (dist-qa/) yang berjalan. Bukti: (1) `QA_TARGET=qa` tanpa arg `qa` → `DITOLAK` (exit 2);
  (2) `serve_dist.py qa <port>` → HTTP 200, md5 `index.html` identik `dist-qa/` (bukan `dist/`). Sidik
  jari produksi sesudah pembuktian **SAMA: 16.530 baris / 20 tabel**, `change_log` 3.999 / maks_id 5595.
- **Butir 2 Langkah 0 & 3 SELESAI (belum diterapkan):** hitungan `guard_target` dikoreksi (45 skrip:
  32 menulis, 12 baca, 1 bersyarat) dan skrip pembersihan residu uji 3 Des disusun + diuji pratinjau
  (lihat **2aj**). Menunggu izin Mudir untuk **menerapkan** ke produksi.

## 2aj. Butir 2 Langkah 3 - skrip pembersihan residu uji 3 Des 2026 dari PRODUKSI (3 Desember 2026, malam)

**Status: SKRIP SIAP + PRATINJAU LULUS; BELUM diterapkan** (menunggu izin Mudir).

**Sumber residu:** uji yang menulis ke produksi pada 3 Des 12:27-13:19 WIB (05:27-06:19 UTC) —
`test_t8a_ui.py` (setelan kalender), `test_t7c3_form_e2e.py`/`test_t7h_target_usulan.py` (targets),
`test_t6e_e2e_hapus.py` (DELETE capaian), uji input (`progress_entries`/`attendance`).

**Identifikasi residu (52 penulisan di `change_log` id 5544-5595 + pemeriksaan tabel):**

- **A. Baris residu yang dihapus** (dibuat saat uji): `progress_entries` **21** (20 di "Level Dasar A"
  bulan 6 = 10 Baca + 10 Tulis; 1 di HLQ-PA-1 bulan 12), `targets` **5** (Tilawah 159488be, Kitabah
  26ee69c1, Tahfidz fc313ab6, wasilah Baca 386eca42, wasilah Tulis c404dcf9), `attendance` **7**
  (HLQ-PA-1, bulan 12), `month_domain_settings` **2** (bulan 8 Jumadal Ula: alquran + wasilah).
- **B. Baris seed yang hilang → dipulihkan:** `progress_entries` **10** (HLQ-PA-3 21cd1dcf, bulan 6,
  9 Tilawah + 1 Tahfidz, `entered_at` 2026-11-22, `entered_by` NULL).
- **C. Baris yang hanya di-update → dikembalikan ke nilai asli:** `progress_entries` **21**,
  `attendance` **7** (dikembalikan SEMUA kolom, termasuk `entered_at`/`entered_by`/`updated_at`).
  Satu `targets` UPDATE (change_log 5551) terjadi pada target uji `c404dcf9` → ikut dihapus di A.
- **D. `app_settings`:** pulihkan `updated_at`/`updated_by` asli; `bulan_berjalan_month_id`
  (bd12b879) **tidak diubah**.

**Koreksi atas perintah Mudir:** yang tersentuh adalah **bulan 8 (Jumadal Ula, id d61b265d)**,
**bukan** bulan 4; dan jumlah penulisan **52** (bukan 50): 21 UPDATE + 10 DELETE + 21 INSERT
`progress_entries`, 7 UPDATE + 7 INSERT `attendance`, 7 UPDATE + 2 INSERT `month_domain_settings`,
4 UPDATE `app_settings`, 1 UPDATE `targets`. (INSERT tidak tercatat di `change_log` karena trigger
hanya mencatat UPDATE/DELETE.)

**Skrip (belum diterapkan):**
- `scripts/db/fixes/2026-12-03_t8a_bersihkan_residu_produksi.py` — pembersihan; **satu transaksi**,
  verifikasi jumlah baris = daftar (batal jika beda), guard `--ya-saya-yakin-prod`, sidik jari
  sesudah == baseline `docs/qa/db_fingerprint_t7h_prod_sebelum.json` (16.505/19 tabel data);
  pratinjau (tanpa `--terapkan`) = ROLLBACK.
- `scripts/db/fixes/2026-12-03_t8a_kembalikan_residu_produksi.py` — kebalikan (mengembalikan residu
  bila pembersihan keliru).

**Bukti pratinjau (3 Des, malam):** pembersihan → **16.505 baris / 19 tabel data COCOK baseline**;
**ROLLBACK** → produksi tetap **16.530 / 20 tabel**, `change_log` **3.999 / maks_id 5595** (SAMA
dengan sidik jari sesudah uji). `py_compile` kedua skrip OK. **Berkas migrasi/tabel dan baris lama
`change_log` 5544-5595 TIDAK dihapus/diubah**; penerapan akan menambah baris audit baru
(sumber `skrip:postgres`) — tak bisa dihindari karena trigger.

**Backup/PITR:** **TIDAK DAPAT DIPASTIKAN dari lingkungan ini** — tidak ada token Management API
Supabase di `.env.local` (hanya `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY` + `VERCEL_OIDC_TOKEN`),
dan status backup/PITR hanya bisa dibaca dari Dashboard Supabase (Database → Backups). Perlu dicek
Mudir sebelum pembersihan diterapkan.

**Yang belum / menunggu:**
- Izin Mudir untuk menerapkan skrip pembersihan ke produksi (`--ya-saya-yakin-prod --terapkan`).
- Pembersihan **belum diterapkan**; produksi masih 16.530/20 dengan residu.
- Pekerjaan 1 (dialog HP) dan `test_t9_dialog_aman.py` tidak disentuh; `docs/STATUS.md`/`docs/HANDOVER.md`
  diperbarui saja.

---

## 2ak. T8a - jaring pengaman sebelum pembersihan (ekspor manual, 3 Desember 2026)

**Keputusan Mudir (Langkah 0 dan 3):** backup Supabase produksi **TIDAK ADA** (paket Free/Nano).
Karena itu, sebelum pembersihan diterapkan dibuat **jaring pengaman manual**: salinan lengkap data
produksi (baca-saja) ke folder lokal yang **diabaikan git**.

**Verifikasi target (Langkah 1):**
- Kode proyek produksi: `vcmamapzkhzgikpsvcdo` (host `vcmamapzkhzgikpsvcdo.supabase.co`; DB pooler
  `aws-0-ap-southeast-1.pooler.supabase.com:5432`). Sama dengan bundel situs produksi `dist/` dan
  `DATABASE_URL` di `.env.local` (dipakai skrip pembersihan via `env_db.database_url("prod")`).
  **BERBEDA** dari QA (`lleltqtjnwvgqhptnmdh`; host `lleltqtjnwvgqhptnmdh.supabase.co`).
- Target produksi **terkonfirmasi benar**: ref skrip pembersihan = ref situs produksi ≠ ref QA.

**Ekspor baca-saja (Langkah 2A-C):** snapshot konsisten (REPEATABLE READ, READ ONLY, ROLLBACK);
satu berkas JSON per tabel + `manifest.json` (waktu ekspor, kode proyek, jumlah baris, sha256), di
`backup-produksi/2026-12-03/` (gitignored). ZIP:
`backup-produksi/backup-produksi-2026-12-03.zip` (443.692 byte; sha256
`ef7df067fa8000a9b31ba70a4735efd729d712c75d85c591f6ea7362285f4b1c`).
- Tabel tersentuh (5): `progress_entries` 2.047, `targets` 368, `attendance` 2.111,
  `month_domain_settings` 23, `app_settings` 1 (total 4.550).
- Konteks (6): `change_log` 3.999, `halaqah_subjects` 78, `halaqah_members` 324,
  `halaqah_teachers` 55, `halaqahs` 38, `students` 109.

**Verifikasi (Langkah 2D):** jumlah baris tiap tabel == hitungan langsung di produksi (assert) dan
== sidik jari. Konvensi hitungan: **"19 tabel data tanpa change_log" = 16.530** (baseline 16.505 +
residu neto +25); **"20 tabel dengan change_log" = 16.530 + 3.999 = 20.529**. `change_log` 3.999 /
maks_id 5595.

**Skrip kebalikan (Langkah 2E):** pratinjau ROLLBACK **tanpa galat**; produksi tidak berubah.
Perbandingan **semua kolom** setiap baris DATA vs ekspor: **0 perbedaan nilai**; 1 perbedaan format
timestamp (nilai sama). **Perbaikan disetujui:** `is_locked` baris residu `month_domain_settings`
bulan 8 `d61b265d` (domain wasilah) di DATA skrip kebalikan `false`→`true` agar sesuai produksi.
Skrip pembersihan **tidak diubah**; pratinjau pembersihan tetap **16.505 / 19 tabel data COCOK
baseline** (ROLLBACK).

**Sidik jari sesudah (Langkah 2F):** tetap **16.530 / 20 tabel**, `change_log` **3.999 / maks_id 5595**.

**Catatan keamanan repo:** ekspor berisi data santri; `backup-produksi/` ditambahkan ke `.gitignore`.
Hanya dokumen + `.gitignore` + perbaikan `is_locked` skrip kebalikan yang di-commit (bukan datanya).
19 berkas pekerjaan 1 (dialog HP) dan `test_t9_dialog_aman.py` tidak disentuh / tidak ikut commit.
`check_repo_safety.py` lolos.

**Status akhir:** pembersihan **BELUM diterapkan**; produksi masih 16.530/20 dengan residu. Menunggu
izin terpisah Mudir setelah ZIP disalin ke tempat aman di luar komputer ini.

## 2al. Akar masalah dist-qa memuat ref PRODUKSI + pengaman bangun/saji (3 Desember 2026, malam)

**Temuan (Langkah 1, baca saja):**
- `dist-qa/` (bundel QA) ternyata memuat ref PRODUKSI `vcmamapzkhzgikpsvcdo` dan **TIDAK** memuat
  ref QA `lleltqtjnwvgqhptnmdh`; `dist/` (produksi) memuat ref produksi dan tidak memuat ref QA.
  Jadi klaim "uji QA tidak menyentuh produksi" **tidak berlaku untuk jalur UI**: uji E2E yang
  diarahkan ke `serve_dist.py qa` (satu-satunya jalur sah menurut pengaman Butir 1) tetap menulis
  ke produksi bila `dist-qa/` berisi bundel produksi.
- **Akar masalah (kode):** `npm run qa:build` dulu = `vite build --mode qa` **tanpa menyetel**
  `VITE_SUPABASE_URL`/`VITE_SUPABASE_ANON_KEY`. Vite memuat `.env.local` (produksi) karena
  `.env.qa.local` hanya memuat `QA_*` (bukan `VITE_*`). `qa_prepare.py` memang menyetel `VITE_*`
  lewat lingkungan proses (Vite 5 memberi prioritas tertinggi pada `process.env`), tetapi perintah
  resmi yang didokumentasikan (`npm run qa:build`) tidak. Dibuktikan build uji ke folder sementara:
  tanpa injeksi → ref produksi; dengan injeksi `VITE_*` QA → hanya ref QA.
- **Kapan mulai salah:** `dist-qa/` gitignored (tidak ada riwayat git). Bundel 3 Des (dibangun dari
  working tree) sudah berisi ref produksi; `npm run qa:build` ada sejak T7g-B (1 Des) dan tidak
  pernah menyetel `VITE_*`, jadi kemungkinan `dist-qa/` selalu salah sejak itu; `qa_prepare.py`
  menyetel `VITE_*` (benar), sehingga hasil bergantung pada jalur mana yang dipakai.
- **Jalur lain yang bisa menulis ke produksi lewat UI (Langkah 1D):** `serve_dist.py` menolak
  `dist/` (sejak Butir 1) tetapi **tidak memindai isi `dist-qa/`**; `qa_test.py` menjalankan
  `serve_dist.py qa` (`BASE_URL=http://127.0.0.1:4173`). Uji langsung dengan `BASE_URL=…vercel.app`
  sudah ditutup `guard_target`. Sisa celah = `serve_dist.py qa` tanpa pemindaian isi bundel.
- **Cocokkan 52 baris `change_log` 5544-5595 (Langkah 1E):** 52 penulisan 3 Des 12:27-13:19 WIB
  (UTC 05:27-06:19), SEMUA `sumber='aplikasi'`: `progress_entries` 21 UPDATE + 10 DELETE,
  `attendance` 7 UPDATE, `month_domain_settings` 7 UPDATE + 2 INSERT, `app_settings` 4 UPDATE,
  `targets` 1 UPDATE. Tidak ada tulisan 3 Des di luar id 5544-5595 dan tidak ada `sumber` lain.
  Seluruhnya konsisten dengan jalur UI→aplikasi. `change_log` tidak dapat memisahkan "uji ke Vercel"
  vs "uji ke dist-qa lokal" (keduanya lewat aplikasi). Karena `dist-qa/` berisi bundel produksi,
  jalur server QA lokal (yang disetujui) juga menulis ke produksi — jadi jalur dist-qa→produksi
  menjelaskan tulisan bila uji dijalankan lewat server QA lokal; tidak bisa dibedakan dari jalur
  Vercel lewat `change_log` saja (dilaporkan apa adanya).

**Perbaikan & pengaman (Langkah 2, hanya kode/skrip):**
- `scripts/qa/build_qa.py` (baru): menyetel paksa `VITE_SUPABASE_URL`/`VITE_SUPABASE_ANON_KEY` dari
  `QA_SUPABASE_*` (menimpa `.env.local`), `vite build --mode qa`, lalu **memindai** `dist-qa/`;
  bila ada ref produksi ATAU ref QA tidak ada → build **GAGAL** dan `dist-qa/` dipindahkan ke
  `dist-qa.TIDAK-LAYAK`.
- `scripts/qa/scan_bundle.py` (baru): pemindai murni (stdlib); hanya mencetak ref/nama berkas
  (tanpa kunci). `periksa(folder, qa|prod)`.
- `scripts/qa/qa_prepare.py`: memakai `build_qa.bangun_qa()` (satu pintu bangun).
- `scripts/qa/serve_dist.py`: **sebelum menyajikan**, memindai folder (bawaan `dist-qa/`; argumen
  ke-3 opsional untuk uji penolakan); bila berisi ref produksi / tanpa ref QA → **DITOLAK (exit 3)**.
  Berlaku juga untuk `qa_test.py` (memakai server ini).
- `package.json`: `qa:build` → `python scripts/qa/build_qa.py`; tambah `build:periksa` (pindai
  `dist/` produksi; GAGAL bila ada ref QA).
- `docs/DEPLOY.md`: perintah QA + langkah `npm run build:periksa` sebelum deploy.

**Bukti (Langkah 2E-2F):**
- Bangun ulang `npm run qa:build` → `dist-qa` kini **hanya ref QA**, tanpa ref produksi
  (`index-CBbV3nKa.js`; kunci anon QA `sb_publishable_…`, tanpa JWT produksi). Bundel lokal memuat
  perubahan `src/` pekerjaan 1 (boleh untuk build lokal; dilaporkan).
- Penolakan: salinan `dist-qa` benar disisipi ref produksi → `serve_dist.py qa` **DITOLAK (exit 3)**.
- `dist-qa` benar → `serve_dist.py qa` **HTTP 200** (menyajikan `index-CBbV3nKa.js`).
- `npm run build:periksa` → `dist/` hanya ref produksi (lulus).

**Sidik jari produksi SESUDAH semua langkah (Langkah 3A):** **16.530 / 20 tabel**, `change_log`
**3.999 / maks_id 5595** — tidak berubah (banding `/tmp/prod_fp_before_fix.json` ↔ sesudah).
Tidak ada penulisan ke produksi pada sesi ini.

**Status akhir:** pengaman terpasang; `dist-qa/` benar. **Pembersihan produksi (Butir 2) BELUM
diterapkan** — menunggu izin Mudir (ZIP ekspor sudah disalin ke tempat aman). 19 berkas pekerjaan 1
dan `test_t9_dialog_aman.py` tidak disentuh / tidak ikut commit.

## 2am. T8a - pembersihan residu DITERAPKAN ke produksi (4 Desember 2026)

**Izin Mudir:** diberikan. Diterapkan SATU kali:
`python scripts/db/fixes/2026-12-03_t8a_bersihkan_residu_produksi.py --ya-saya-yakin-prod --terapkan`
pada **4 Desember 2026 05.48:50 WIB** (UTC 3 Des 22:48:50). Skrip berjalan dalam SATU transaksi dan
membatalkan diri bila jumlah baris tidak cocok. **Tidak ada galat; COMMIT.**

**Syarat sebelum penerapan (semua terpenuhi):**
- Sidik jari produksi sekarang **16.530 baris / 20 tabel**, `change_log` **3.999 / maks_id 5595** (tepat).
- Skrip pembersihan tidak berubah sejak pratinjau (`git status/diff` kosong; tanpa diff `ebd2246..HEAD`).
  Skrip kebalikan tertib di commit `ebd2246` + `8481910`, berkas bersih di git.
- ZIP backup `backup-produksi/backup-produksi-2026-12-03.zip` **443.692 byte**, sha256 `ef7df067…4b1c`
  (COCOK); salinan aman di OneDrive, folder `backup-produksi/` lokal tidak dihapus.
- Pratinjau ulang (ROLLBACK) satu kali: **16.505**, kelompok 21 progress / 5 targets / 7 attendance /
  2 month_domain_settings dihapus, 10 seed dipulihkan, 21 progress + 7 attendance + app_settings
  dikembalikan. Sama dengan pratinjau sebelumnya; produksi tetap 16.530 (SAMA).

**Hasil:** produksi kini **19 tabel data = 16.505 baris**, `change_log` **4.063 / maks_id 6008**
(3.999 lama utuh + **64 baris audit baru**, semua `sumber='skrip:postgres'`, id 5945..6008).
Konvensi hitungan: **"19 tabel data tanpa change_log" = 16.505**; **"20 tabel dengan change_log" =
16.505 + 4.063 = 20.568** (sebelum pembersihan: 16.530 dan 20.529). Sidik jari 19 tabel data sesudah
pembersihan **identik** dengan baseline `docs/qa/db_fingerprint_t7h_prod_sebelum.json` (baris +
checksum sama), jadi baseline produksi terbaru tetap berkas itu.

**Verifikasi (3B/3C, baca saja, dibanding dengan ekspor ZIP):**
- 35 baris residu sudah tidak ada: 21 progress_entries, 5 targets, 7 attendance, 2 month_domain_settings
  (sesuai daftar ID/kunci di skrip).
- 10 seed `HLQ-PA-3` bulan 6 (Rabiul Awwal) kembali dengan nilai persis (diperiksa per kolom terhadap
  nilai asli di DATA skrip, yang bersumber dari change_log; ekspor ZIP diambil saat residu sehingga
  10 baris itu memang tidak ada di ekspor).
- 21 progress_entries dan 7 attendance dikembalikan ke nilai asli.
- `app_settings`: updated_at/updated_by dipulihkan, `bulan_berjalan_month_id` **tetap** `bd12b879`
  (bulan 7).
- Selisih ekspor ZIP vs produksi sekarang = **persis daftar perubahan skrip**, tidak ada selisih lain
  (baris yang sama persis antara ekspor dan produksi: progress 2.005, targets 363, attendance 2.097,
  month_domain_settings 21).
- Halaqah **"Level Dasar A"** (wasilah) **masih ada** (aktif) dan masih punya data: 10 anggota,
  3 pengampu, 3 halaqah_subjects, 3 targets, 0 progress_entries, 185 kehadiran. Tidak dihapus.

**change_log (3D):** baris lama id 1..5595 utuh (jumlah 3.999, checksum sama). Baris baru 64
(id 5945..6008, sumber `skrip:postgres`). Lonjakan maks_id 5595 ke 6008 karena nomor seri yang terpakai
saat pratinjau (ROLLBACK) ikut terkonsumsi.

**Smoke baca saja produksi (3E, DATA_UJI=0):** **42/42 PASS** (mudir, admin, masul_alquran,
masul_wasilah, masul_ghayah, musyrif, mudarris). Sidik jari sesudah smoke **SAMA** 16.505/20.

**Skrip kebalikan:** tersedia (`2026-12-03_t8a_kembalikan_residu_produksi.py`) tetapi **TIDAK dijalankan**.

**Status akhir:** pembersihan **DITERAPKAN**. Produksi **16.505 / 19 tabel data** (20.568 dengan
change_log). Pertanyaan terbuka berikutnya: uji UI di QA sebagai uji pertama bahwa QA benar-benar
terpisah dari produksi.

## 2an. T9 - semua dialog aman dari bilah menu bawah HP (4 Desember 2026)

**Bug (dilaporkan Mudir):** dialog **"Ganti bulan berjalan"** di HP tertutup bilah menu bawah — tombol
**Batal / Ganti bulan berjalan** tidak bisa ditekan. Penyebab: dialog dirender di dalam `<div class="isolate">`
milik AppLayout. `isolate` membentuk stacking context baru, sehingga `z-50` dialog TIDAK bisa menimpa
bilah menu bawah (`z-30`) yang berada di konteks akar — meskipun angkanya lebih besar.

**Perbaikan:** satu komponen bersama **`src/components/DialogDasar.tsx`**:

- **Portal ke `<body>`** (`createPortal`) — keluar dari konteks `isolate`, `z-50` kembali berlaku untuk
  seluruh halaman, jadi dialog selalu di atas bilah menu bawah (`z-30`).
- **Footer aksi tetap** (`data-dialog-aksi`, `shrink-0`) — tombol aksi tidak ikut tergulir; hanya
  isian yang bisa digulir (`overflow-y-auto`), jadi dialog lebih tinggi dari layar tetap punya tombol
  aksi yang selalu terlihat.
- **Safe-area** — `max-h-[calc(100dvh_-_env(safe-area-inset-bottom))]` dan
  `pb-[max(0.75rem,env(safe-area-inset-bottom))]`, jadi aman di HP berponi/notch.
- **Lapisan** — dialog `z-50`, panel dropdown `z-60` (`LAPISAN_DROPDOWN`): dropdown di dalam dialog
  tetap tampil di atas dialog.
- Aksesibilitas: `role="dialog"`, `aria-modal="true"`, `aria-labelledby`/`aria-label`.

**12 komponen yang kini memakai DialogDasar** (dulu masing-masing menyusun overlay `fixed inset-0`
sendiri): `DialogAksiPaket`, `DialogAksiTarget`, `DialogGantiBulanBerjalan`, `DialogHapusCapaian`,
`DialogHariEfektif`, `DialogKunciBulan`, `DialogRiwayatSantri`, `DialogRiwayatTarget`, `FormTarget`,
`FormTargetPaket`, `KonfirmasiPutaran`, dan `TabelCapaian` (dialog detail capaian). **Pencarian ulang
konfirmasi:** `fixed inset-0` dan `role="dialog"` kini HANYA ada di `DialogDasar.tsx` (satu-satunya
fixed overlay selain bilah menu bawah `AppLayout.tsx` yang `lg:hidden`); panel dropdown tetap
`DropdownCari` (portal `z-60`).

**Uji baru `scripts/qa/test_t9_dialog_aman.py` (36/36 LULUS, 0 gagal):** untuk **9 dialog** —
GantiBulanBerjalan, HariEfektif, KunciBulan, HapusCapaian, RiwayatSantri, FormTargetPaket, FormTarget,
RiwayatTarget, DetailCapaian — pada **360 px (HP)** dan **1280 px (desktop)**:

1. `document.elementFromPoint` di titik tengah SETIAP tombol footer mengembalikan **tombol itu sendiri**
   (bukan bilah menu / elemen lain) — bukti tombol tidak tertutup;
2. tinggi tombol **>= 44 px** dan seluruh kotaknya di dalam layar;
3. **klik sungguhan** tombol tutup (Batal/Tutup) berhasil menutup dialog;
4. pemeriksaan statis: tidak ada `role="dialog"` / `fixed inset-0` di luar `DialogDasar`;
5. konsol browser bersih selama uji.

Tidak menulis data: semua dialog ditutup dengan Batal/Tutup. Dialog HapusCapaian dan DetailCapaian
dibuka pada lebar yang punya pemicunya (desktop / HP) lalu diperiksa ulang di kedua lebar.

**Suite QA penuh: 24/24 LULUS** (24 berkas uji, termasuk `test_t9_dialog_aman.py` yang baru
didaftarkan di `qa_test.py`). **Sidik jari:**

- Produksi: **SAMA 16.505 baris / 19 tabel data**, `change_log` **4.063 / maks_id 6008** — sebelum &
  sesudah seluruh rangkaian (diambil terpisah dengan `--env prod`). **0 perubahan produksi.**
- QA: **SAMA 16.512 baris / 19 tabel data** — sebelum & sesudah suite.

**Koreksi pelari QA (bug, bukan kebocoran):** `qa_test.py` memanggil `db_fingerprint.py` tanpa
`--env`, sedangkan bawaannya `prod` — jadi pesan "Sidik jari QA: SAMA" selama ini sebenarnya
membandingkan sidik jari **PRODUKSI**, bukan QA. Diperbaiki dengan menambah `--env qa` pada tiga
pemanggilan (commit `faa2692`). Ini **tidak** berarti uji menulis ke produksi: uji tulis sudah
dijaga `guard_target` dan server dist-qa sejak T8a; yang keliru hanya TARGET pemeriksaan sidik jari.
Sesudah koreksi, sidik jari QA benar-benar terbaca (16.512/19) dan tetap SAMA sebelum/sesudah suite.
Perbedaan QA vs produksi = **7 baris `attendance`** (QA 2.111 vs produksi 2.104), bagian dari seed
QA, bukan residu uji; **tidak dibersihkan**.

**Bukti tangkapan layar:** `docs/qa/t9/ganti-bulan-berjalan-360.png` — dialog "Ganti bulan berjalan"
pada 360 px: kedua tombol aksi (`Batal`, `Ganti bulan berjalan`) berada di y 724–768 (tinggi 44 px),
`elementFromPoint` = tombol itu sendiri (bukan bilah menu), meskipun bilah menu bawah berada di
y >= 706. Tidak ada tangkapan layar "sebelum" di `docs/qa/t8a/` (yang ada hanya versi desktop 1280),
jadi bukti perbaikan = uji `elementFromPoint` otomatis + tangkapan layar sesudah.

**Docstring uji dirapikan** (commit `6bd47e9`): 5 berkas uji yang masih menulis
`serve_dist.py 4173 &` (tanpa `qa`) dikoreksi menjadi `serve_dist.py qa 4173 &` — sesuai pengaman
`serve_dist.py` yang menolak target selain QA.

**Batas uji:** uji berjalan di Chrome headless (Playwright) pada viewport 360x780 dan 1280x900 —
bukan perangkat HP fisik, bukan iOS Safari, bukan pembaca layar. Klaim "aman di HP" berdasarkan
perilaku portal + z-index + safe-area pada viewport tersebut; perangkat fisik akan diverifikasi
Mudir (lihat HANDOVER).

**Status:** T9 (dialog) **SELESAI di QA + diterapkan ke produksi** (deploy frontend lewat push main,
tanpa migrasi). **T8b TIDAK dikerjakan** di sesi ini (sesuai instruksi).

### 2aq. T8b [1/2] BAGIAN 2: tadabbur Al Qur'an (QA saja; produksi tidak disentuh), 4 Desember 2026

Keputusan Mudir: tadabbur = isian terpisah khusus domain Al Qur'an, per santri per bulan, boleh kosong;
tampil di TabelAlQuran; pengampu boleh mengosongkan (hapus baris nyata hanya Mudir/Admin); Masul domain
boleh menulis. Implementasi: kolom `tadabbur text` (nullable) di `monthly_notes` + CHECK
`monthly_notes_tadabbur_alquran` (tadabbur non-NULL hanya untuk domain `alquran`); pengosongan lewat
pembaruan ke `note=''`, `tadabbur=NULL` (jalur upsert RLS, tanpa RPC baru); `input_alquran_data`
menyertakan kunci `tadabbur` pada objek `catatan`.

| Butir | Hasil | Bukti |
| --- | --- | --- |
| Migrasi `000050` diterapkan QA | OK | `schema_migrations` QA = **50** (maks 20261204000050); kolom `tadabbur text` nullable; CHECK `monthly_notes_tadabbur_alquran` ada; RLS aktif; policies `notes_*` tetap; grants: authenticated semua, service_role TRUNCATE/REFERENCES/TRIGGER, **anon tidak ada**; `monthly_notes` **0 baris** |
| Uji per role `test_t8b_tadabbur.py` | **16/16 LULUS** | pengampu isi & kosongkan (`note=''`, `tadabbur=NULL`) di bulan terbuka, jejak `entered_by` terisi otomatis; bulan terkunci & bulan 0 DITOLAK; halaqah lain DITOLAK; Masul Al Quran DITERIMA & Masul Wasilah DITOLAK; Mudir pada bulan terkunci DITERIMA; anon baca/tulis DITOLAK; CHECK domain wasilah DITOLAK & `tadabbur NULL` dibolehkan; `input_alquran_data` memuat `tadabbur` |
| Suite QA | LULUS | `test_t8b_tadabbur.py` terdaftar di `qa_test.py` (`butuh_server=False`, batas 600s); berjalan **22s**; sidik jari QA SAMA 16.512/20 sebelum & sesudah |
| Sidik jari QA akhir | SAMA | **16.512 baris / 20** (19 tabel data + `_log_change_log`) identik `/tmp/t8b_qa_awal_sesi.json` |
| Sidik jari produksi | SAMA | **16.505 baris / 20** identik `docs/qa/db_fingerprint_prod_2026-12-04.json` (produksi hanya dibaca) |
| Langkah 0 run #2 | LULUS | `test_t6b_e2e` **16/16**; wasilah **1.40s**, ghayah **0.87s** (keduanya < 1.5s); sidik jari QA SAMA |

**Status:** T8b [1/2] **BAGIAN 2 bagian database/QA SELESAI** (migrasi `000050` di QA; uji per role 16/16;
suite; sidik jari SAMA; t6b hijau di run #2). **Bagian 2B (UI: FormInputAlQuran + TabelAlQuran) BELUM
dikerjakan** — wajib di cabang lokal `t8b-tadabbur-ui`, JANGAN push/merge ke main. **Produksi masih
TIDAK memiliki migrasi `000050`** (menunggu seluruh sesi hijau + izin Mudir).

### 2ar. T8b [1/2] BAGIAN 2B: wajib tadabbur (QA saja; produksi tidak disentuh), 5 Desember 2026

Keputusan Mudir: input Al Qur'an mengganti kolom "Catatan" menjadi "Tadabbur" (teks bebas); Wasilah/Ghayah
tetap "Catatan". Tadabbur WAJIB seperti capaian lain saat pengaturan aktif (kosong = "Data belum lengkap").
Wajib mulai TAHUN AJARAN BERIKUTNYA; tahun ini OPSIONAL. Pengaturan `app_settings.wajib_tadabbur_mulai_month_id`
(default NONAKTIF), diubah Mudir/Admin lewat RPC `set_wajib_tadabbur` + kontrol kecil di layar Pengaturan
Kalender. Saat nonaktif, seluruh keluaran HARUS persis seperti sebelumnya (dibuktikan uji pembanding).

| Butir | Hasil | Bukti |
| --- | --- | --- |
| Migrasi `000051` diterapkan QA | OK | `schema_migrations` QA = **51**; kolom `app_settings.wajib_tadabbur_mulai_month_id uuid` nullable; fungsi `tadabbur_wajib` (SECURITY DEFINER, stable) + `set_wajib_tadabbur` ada; trigger `catat_setelan_app`; setting NULL (nonaktif) |
| Uji per role `test_t8b_wajib_tadabbur.py` | **29/29 LULUS** | hitung "belum lengkap" (DB `kunci_bulan`/`kalender_matriks`) sadar wajib per halaqah & per bulan; matriks turun = n_aktif == n_isi + 1; saat NULL identik; RPC Mudir/Admin DITERIMA, pengampu/Masul DITOLAK; bulan 0 & bulan tak dikenal DITOLAK; audit `catat_setelan_app`; monthly_notes kembali 0 baris; setting kembali NULL |
| Uji pembanding `test_t8b_belum_identik.py` | **IDENTIK** | baseline `docs/qa/t8b_belum_baseline_2026-12-05.json` (38 halaqah x 13 bulan = **494 sel**, 39 matriks); `--banding` = IDENTIK (39 baris, 494 sel, hash sama, setting NULL) |
| Guard A3 `regression_execute.py` | **10/10 PASS** | 90 fungsi publik, 0 terbuka ke anon |
| Suite QA | **29/30 LULUS** | 1 GAGAL = flake timing `test_t6b_e2e` "halaman siap" wasilah **2,21 s** vs 1,5 s (baseline 1,40 s; bukan regresi; BELUM diverifikasi hijau) |
| Sidik jari QA akhir | SAMA | **16.512 baris / 20** identik `docs/qa/db_fingerprint_qa_t8b2b_2026-12-05.json` |
| Sidik jari produksi | SAMA | **16.505 baris / 20** identik `docs/qa/db_fingerprint_prod_2026-12-04.json` (produksi hanya dibaca) |
| UI Bagian 2B (cabang lokal) | SELESAI di `t8b-tadabbur-ui` | `FormInputAlQuran` (Catatan→Tadabbur, simpan utamakan `note` lama), `InputAlQuranPage` (peta `tadabbur` + `tadabburWajib`), `TabelAlQuran` (kolom Tadabbur), `TabelCapaian`, `KotakBelumLengkap` (baca `app_settings` sekali, `lengkap()` + tadabbur), `DialogKunciBulan` (teks tadabbur), `PengaturanKalenderPage` (kontrol Mudir/Admin + RPC); `npm run typecheck` bersih; `npm run build` sukses; commit `c6409ba` + perbaikan `45ac783` (nama RPC `set_wajib_tadabbur` dua huruf b; pengosongan tadabbur tetap tersimpan lewat flag `adaCatatan`) + `f13742b` (E2E pulihkan `app_settings` persis), TIDAK di-push |
| E2E UI `test_t8b_wajib_tadabbur_ui.py` | **16/16 LULUS** | dijalankan pada dist-qa cabang (`BASE_URL` 4173): nonaktif = label "Tadabbur" tanpa "(wajib)" + badge terbaca; aktivasi lewat **kontrol UI** (RPC) = setting non-NULL, label "(wajib)", badge "belum lengkap" BERTAMBAH, kartu "Aktif mulai"; matikan = kembali nonaktif; Mudir isi tadabbur tersimpan + `note` lama DIPERTAHANKAN + kosongkan → `tadabbur` NULL; Masul Al Quran menulis tersimpan; laporan ada kolom TADABBUR; elementFromPoint textarea OK (1280 & sanity 360px setelah scroll); konsol bersih; data & setting dipulihkan persis |

**Status:** T8b [1/2] **BAGIAN 2B bagian database/QA SELESAI** (migrasi `000051` di QA; uji per role 29/29;
pembanding IDENTIK; guard A3 10/10; suite 29/30 dengan satu flake timing `test_t6b_e2e`; sidik jari QA &
produksi SAMA). **UI Bagian 2B ada di cabang lokal `t8b-tadabbur-ui` (commit `c6409ba`), JANGAN
push/merge ke main** — menunggu migrasi `000050`+`000051` diterapkan ke produksi (sesi E, izin Mudir).
**Produksi masih TIDAK memiliki migrasi `000050` & `000051`.**
