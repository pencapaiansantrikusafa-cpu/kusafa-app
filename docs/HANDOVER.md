# HANDOVER - serah terima KUSAFA

**T8b [1/2] SESI D (pengampu per mapel, hari/sesi, halaqah) bagian database/QA DIJALANKAN DI QA (5 Desember 2026; produksi TIDAK disentuh).**
- Migrasi **`000053`** (kolom `halaqah_teachers.is_active`; filter `is_active` pada `teaches_halaqah_subject`/
  `student_in_taught_halaqah`/`student_in_taught_domain`/`pengampu_utama_halaqah`/`wasilah_input_boot`; trigger
  audit `catat_perubahan_halaqah`; RPC `buat_halaqah`/`ubah_halaqah`/`pengampu_boleh_ubah`/`tetap_pengampu`/
  `hentikan_pengampu`/`pengampu_halaqah`) diterapkan **hanya ke QA** (`schema_migrations` QA = **53**).
  Skrip pemulihan: `scripts/db/fixes/2026-12-05_t8b_pulihkan_pengampu.sql` (idempoten; diuji dalam transaksi
  + rollback). **Produksi belum punya `000053`** (juga belum `000048`-`000052`).
- Uji **`scripts/qa/test_t8b_pengampu.py` 48/48 LULUS** (masuk suite): hak per role; utama+pendamping;
  hari/sesi NULL (semua domain) & validasi; ganti utama = riwayat (`is_active=false`, bukan DELETE), pengusul
  mapel ikut utama baru; mapel tidak aktif ditolak; buat/ubah halaqah + nonaktif tanpa DELETE; audit
  `change_log`; atomik; akses input pengampu mengikuti `is_active`.
- Bukti identik: `docs/qa/t8b_pengampu_baseline_2026-12-05.json` (19 pengampu × 1014 sel, 55 baris, checksum
  kolom lama `40c27364...`); setelah migrasi **IDENTIK** (keluaran `wasilah_input_boot` sama).
- Guard A3 `regression_execute.py` **LULUS**; RLS `halaqah_teachers` aktif; 6 RPC baru GRANT
  `authenticated`+`service_role`, **anon 0**.
- Sidik jari: QA **16.512 / 20** (checksum `halaqah_members` dari `000052` + `halaqah_teachers` dari kolom
  `is_active`; baris tetap 324 & 55); produksi **SAMA 16.505 / 20** (baseline 2026-12-04).
- **Suite QA penuh 32/32 LULUS**; sidik jari QA sebelum/sesudah **SAMA 16.512 / 20**.
- **BERIKUTNYA:** lapor ke Mudir. Sesi D diikuti **SESI E** (checklist di bagian bawah HANDOVER ini).
  **Produksi belum disentuh.**
- (Bagian 2B wajib-tadabbur tetap di cabang `t8b-tadabbur-ui`, TIDAK di-push; menunggu sesi E.)

**T8b [1/2] SESI C (anggota halaqah per bulan) bagian database/QA DIJALANKAN DI QA (5 Desember 2026; produksi TIDAK disentuh).**
- Migrasi **`000052`** (kolom `halaqah_members.joined_month_id`/`left_month_id`; trigger
  `halaqah_members_satu_aktif`; helper `anggota_boleh_ubah`; RPC `pindah_santri`/`keluar_anggota`/
  `batalkan_keluar`/`anggota_bulan`/`riwayat_keanggotaan`; `mapel_tuntas`+`input_alquran_data`+
  `wasilah_input_form`+`wasilah_simpan_gabungan` sadar bulan) diterapkan **hanya ke QA**
  (`schema_migrations` QA = **52**). Skrip pemulihan: `scripts/db/fixes/2026-12-05_t8b_pulihkan_anggota_bulan.sql`
  (idempoten). **Produksi belum punya `000052`.**
- Uji **`scripts/qa/test_t8b_anggota_bulan.py` 22/22 LULUS** (masuk suite): hak per role, bulan
  berjalan/lalu/mendatang, semantic bulan, trigger satu-aktif, atomik. Data uji dipulihkan (sidik jari
  SAMA, `halaqah_members` tetap 324 baris).
- Bukti identik: `docs/qa/t8b_anggota_baseline_2026-12-05.json` (38 halaqah × 324 anggota; `mapel_tuntas`
  1014 sel hash `82393a5ba479fc1197c79ddd8921c072`); setelah migrasi `anggota_bulan(h,m)` == baseline untuk
  semua halaqah × bulan; `mapel_tuntas` hash SAMA; 324 baris & checksum kolom lama utuh. **0 riwayat pindah
  di produksi** → perilaku fungsi identik.
- Guard A3 **`regression_execute.py` 10/10 PASS** (0 fungsi publik terbuka ke anon; RLS aktif).
- Perbaikan `pindah_santri`: keanggotaan aktif dicari di **domain halaqah tujuan** (ditemukan uji).
- Sidik jari: QA **16.512 / 20** (satu selisih dijelaskan: checksum `halaqah_members` berubah karena 2
  kolom baru, baris tetap 324); produksi **SAMA 16.505 / 20** (baseline 2026-12-04).
- **Suite QA penuh 31/31 LULUS** (percobaan pertama: 8 E2E gagal karena server dist-qa mati di tengah
  suite; ulang bersih 31/31; bukan regresi). Sidik jari QA **SAMA 16.512 / 20**; produksi **SAMA 16.505 / 20**.
- **BERIKUTNYA:** lapor ke Mudir. Sesi C diikuti **SESI D** (`000053` pengampu/halaqah).
  **Produksi belum disentuh.**
- (Bagian 2B wajib-tadabbur tetap di cabang `t8b-tadabbur-ui`, TIDAK di-push; menunggu sesi E.)


- Migrasi **`000051`** (kolom `app_settings.wajib_tadabbur_mulai_month_id uuid` nullable, NULL = nonaktif;
  helper `tadabbur_wajib(p_bulan)` SECURITY DEFINER stable; RPC `set_wajib_tadabbur(p_mulai_month_id)`
  Mudir/Admin; trigger audit `catat_setelan_app`) diterapkan **hanya ke QA** (`schema_migrations` QA = **51**).
  Skrip pemulihan: `scripts/db/fixes/2026-12-05_t8b_pulihkan_wajib_tadabbur.sql` (drop kolom + fungsi + trigger,
  idempoten). **Produksi belum punya `000051`.**
- Uji **`scripts/qa/test_t8b_wajib_tadabbur.py` 29/29 LULUS** (masuk suite): hitung "belum lengkap" DB
  (`kunci_bulan`/`kalender_matriks`) sadar wajib per halaqah & bulan; matriks turun `n_aktif == n_isi + 1`;
  saat NULL identik; RPC hanya Mudir/Admin; bulan 0 & tak dikenal DITOLAK; audit `catat_setelan_app`;
  `monthly_notes` kembali 0 baris; setting kembali NULL.
- Uji pembanding **`scripts/qa/test_t8b_belum_identik.py` IDENTIK** (494 sel / 39 baris, hash sama, setting
  NULL): keluaran "belum lengkap" **TIDAK berubah** saat nonaktif. Baseline
  `docs/qa/t8b_belum_baseline_2026-12-05.json`.
- Guard A3 **`regression_execute.py` 10/10 PASS** (90 fungsi publik, 0 terbuka ke anon).
- **Suite QA 29/30**: satu **flake timing** `test_t6b_e2e` langkah "halaman siap" wasilah **2,21 s** vs batas
  1,5 s (baseline 1,40 s; bukan regresi; **BELUM diverifikasi hijau**). Sidik jari QA **SAMA 16.512 / 20**;
  produksi **SAMA 16.505 / 20**.
- **UI Bagian 2B SELESAI di cabang lokal `t8b-tadabbur-ui` (commit `c6409ba` + perbaikan `45ac783` +
  `f13742b`, TIDAK di-push):**
  `FormInputAlQuran` (Catatan→Tadabbur, simpan utamakan `note` lama), `InputAlQuranPage` (peta `tadabbur` +
  `tadabburWajib`), `TabelAlQuran` (kolom Tadabbur), `TabelCapaian`, `KotakBelumLengkap` (baca `app_settings`
  sekali, `lengkap()` + tadabbur), `DialogKunciBulan` (teks tadabbur), `PengaturanKalenderPage` (kontrol
  Mudir/Admin + RPC `set_wajib_tadabbur`). `npm run typecheck` bersih; `npm run build` sukses.
  Perbaikan `45ac783`: (1) nama RPC diperbaiki `set_wajib_tadabur` → `set_wajib_tadabbur` (dua huruf b,
  sesuai migrasi `000051`; sebelumnya UI memanggil nama salah sehingga kontrol Pengaturan pasti gagal);
  (2) pengosongan tadabbur tetap tersimpan (baris `monthly_notes` lama di-upsert walau tadabbur & note
  kosong, memakai flag `adaCatatan`) — sebelumnya mengosongkan tadabbur saat `note` juga kosong tidak
  menghapus `tadabbur` di DB.
- **E2E UI `test_t8b_wajib_tadabbur_ui.py` 16/16 LULUS** (di cabang, dist-qa cabang): nonaktif = label tanpa
  "(wajib)" + badge terbaca; aktivasi lewat kontrol UI = setting non-NULL, label "(wajib)", badge
  "belum lengkap" BERTAMBAH, kartu "Aktif mulai"; matikan = kembali nonaktif; Mudir isi + `note`
  DIPERTAHANKAN + kosongkan → NULL; Masul Al Quran menulis; laporan kolom TADABBUR; elementFromPoint OK;
  konsol bersih; data & setting dipulihkan persis. Sanity 360px: label "Tadabbur" ada + textarea bisa
  diklik (setelah scroll).
- **BERIKUTNYA: verifikasi flake `test_t6b_e2e`**, lalu lapor ke Mudir untuk
  izin penerapan `000050`+`000051` ke produksi (sesi E). **Produksi belum disentuh.**
- **Urutan merge UI (HANYA setelah izin Mudir):** terapkan migrasi `000050` + `000051` ke produksi
  dulu (sesi E), baru merge cabang `t8b-tadabbur-ui` ke `main` (menggabungkan `c6409ba` + `45ac783`).
  JANGAN merge UI ke `main` sebelum migrasinya ada di produksi.
- **Pertanyaan terbuka untuk Mudir:** apakah "wajib mulai tahun ajaran berikutnya, default nonaktif (NULL)" dan
  UI tetap di cabang sampai izin Mudir sudah sesuai? (Tidak ada rancangan lain yang menunggu selain ini.)

**Sebelumnya: T8b [1/2] BAGIAN 2 bagian database/QA SELESAI (4 Desember 2026; produksi TIDAK disentuh).**
- Migrasi **`000050`** (kolom `tadabbur text` nullable di `monthly_notes` + CHECK
  `monthly_notes_tadabbur_alquran` yang menolak tadabbur non-NULL untuk domain selain `alquran`;
  `input_alquran_data` menyertakan kunci `tadabbur` pada objek `catatan`) diterapkan **hanya ke QA**
  (`schema_migrations` QA = **50**). Skrip pemulihan:
  `scripts/db/fixes/2026-12-04_t8b_pulihkan_tadabbur.sql` (definisi lama `000012` verbatim +
  drop CHECK/kolom + delete schema_migrations 000050). **Produksi belum punya `000050`.**
- Uji baru **`scripts/qa/test_t8b_tadabbur.py` 16/16 LULUS** (masuk suite `qa_test.py`,
  `butuh_server=False`, batas 600s; berjalan 22s): pengampu santri isi & **mengosongkan**
  (`note=''`, `tadabbur=NULL`) di bulan terbuka dengan jejak `entered_by` terisi otomatis (trigger
  `catat_jejak`); pengampu pada bulan **terkunci** dan bulan **0 (Data Awal)** DITOLAK; pengampu halaqah
  **lain** DITOLAK; **Masul Al Quran** menulis domainnya DITERIMA & **Masul Wasilah** DITOLAK; **Mudir**
  pada bulan terkunci DITERIMA (`is_full_access`); **anon** baca/tulis DITOLAK (tak punya GRANT);
  CHECK `monthly_notes_tadabbur_alquran` menolak tadabbur untuk domain `wasilah` & membolehkan `NULL`;
  `input_alquran_data` memuat kunci `tadabbur`.
- **Sidik jari QA SAMA 16.512 / 20** dan **produksi SAMA 16.505 / 20** (baseline 2026-12-04) sebelum/sesudah.
- **Langkah 0 run #2 (`test_t6b_e2e`) LULUS 16/16** di akhir sesi: wasilah **1.40s**, ghayah **0.87s**
  (keduanya < 1.5s) — flake timing sesi B **sudah hijau** pada run ini.
- **Catatan:** run pertama `test_t8b_tadabbur.py` (versi awal skrip) sempat meninggalkan 1 baris
  `monthly_notes` karena `commit` pada blok penyiapan; baris itu **dibersihkan** dan skrip dirombak ke
  pola "satu transaksi: tulis + verifikasi + rollback". QA kembali **0 baris** `monthly_notes`.
- **BERIKUTNYA: Bagian 2B = UI tadabbur** (FormInputAlQuran + TabelAlQuran; isi/kosongkan/bulan tertutup/
  tampil 1280 & 360px/Masul domain) — **wajib di cabang lokal `t8b-tadabbur-ui`**, JANGAN push/merge ke
  main. Setelah UI: jalankan seluruh suite QA, bandingkan sidik jari, lalu laporkan ke Mudir untuk izin
  penerapan `000050` ke **produksi** (sesi E). **Produksi belum disentuh** (menunggu sesi A–E hijau + izin Mudir).
- **Pertanyaan terbuka untuk Mudir:** apakah rancangan ini sudah sesuai — tadabbur disimpan sebagai kolom
  `tadabbur text` di `monthly_notes` (bukan tabel baru), tampil di TabelAlQuran, dan pengosongan dilakukan
  lewat **pembaruan ke kosong** (`note=''`, `tadabbur=NULL`) tanpa RPC baru? (Saat ini tidak ada tafsir
  rancangan yang menunggu selain ini.)

**T8b [1/2] SESI B SELESAI di QA (4 Desember 2026; produksi TIDAK disentuh).**
- Migrasi **`000049`** (tabel `halaqah_mapel_proposals` + `halaqah_mapel_proposal_items` + enum
  `halaqah_usulan_status`; helper `pengampu_utama_halaqah`, `target_cek_mapel_aktif`,
  `target_mapel_diblokir`, `terapkan_mapel_halaqah`; RPC `usul/setujui/tolak/batalkan/tetap_mapel_halaqah`
  + `usul_mapel_matriks`/`riwayat_mapel_halaqah`; trigger `target_cek_mapel_aktif_trg` pada `targets` **hanya
  INSERT**) diterapkan **hanya ke QA** (`schema_migrations` QA = **49**). Skrip pemulihan:
  `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_usulan.sql`. **Produksi belum punya `000049`.**
- Uji baru **`scripts/qa/test_t8b_mapel_usulan.py` 48/48 LULUS**: matriks role usul/setujui/tolak/batal/tetap
  (Q2/Q6), bulan berlaku (berjalan/mendatang/lalu), atomik (kegagalan setelah terapkan tidak menyisakan
  perubahan; setujui dua kali tidak dobel), cermin `halaqah_subjects` == fungsi periode bulan berjalan,
  target lama **utuh** setelah mapel dihentikan + RPC target baru **ditolak jelas** (Q4), `halaqah_tanpa_mapel`
  Level 6 benar. Uji identik **532/532 sel** tetap LULUS.
- **Sidik jari QA SAMA 16.512 / 19** dan **produksi SAMA 16.505 / 19** (baseline 2026-12-04) sebelum/sesudah.
- **Status suite penuh**: **26/27 LULUS**. Satu-satunya kegagalan adalah **flake timing** di
  `test_t6b_e2e.py` (`wasilah/ghayah: halaman siap < 1,5 s`; terukur 2,3-3,9 s) yang **juga gagal saat
  dijalankan sendiri** dan tidak menyentuh kode yang diubah (halaman Input membaca capaian/mapel, bukan
  RPC usulan; `setujui_target_halaqah` yang dipakai 8c/8d hanya UPDATE sehingga tidak kena trigger baru).
  Flake ini **BELUM DIVERIFIKASI hijau** di lingkungan hari ini; perlu run ulang saat mesin/pooler sepi
  sebelum Sesi E. Bukan regresi migrasi `000049`.
- **Berikutnya: Bagian 2 = Tadabbur Al Qur'an** (rencana penomoran ulang: tadabbur `000050`, Sesi C anggota
  `000051`, Sesi D pengampu `000052`). **Produksi belum disentuh** (menunggu sesi A-D hijau + izin Mudir).

**T8b [1/2] SESI A SELESAI di QA (4 Desember 2026, malam; produksi TIDAK disentuh).**
- Migrasi **`000048`** (tabel `halaqah_subject_periods` + trigger urutan + RLS/GRANT; backfill **78 periode
  terbuka**; `halaqah_mapel_aktif` kini sadar bulan, `p_bulan NULL` = berlaku sekarang; `halaqah_tanpa_mapel`
  baca periode) diterapkan **hanya ke QA** (`schema_migrations` QA = **48**). `halaqah_subjects` **78 baris
  utuh** (Q5 cermin); bukti **38 x 13 bulan + NULL = 532/532 sel IDENTIK** dengan baseline sebelum migrasi.
- **Suite QA 26/26 LULUS**; sidik jari QA **SAMA 16.512 / 19** (19 tabel data identik sebelum/sesudah;
  `change_log` hanya tumbuh). **Produksi SAMA 16.505 / 19, change_log 4.065 / maks 6.010** (baseline
  2026-12-04). Guard A3 10/10; RLS/anon per role lulus; trigger urutan lulus.
- Run suite pertama sempat `test_t7c3_e2e` langkah **8b** gagal sekali (flaky UI/timing); retry tunggal
  LULUS dan run ulang suite penuh **26/26** (halaman `/target/wasilah` membaca `targets` langsung, tidak
  menyentuh fungsi yang diubah sesi ini).
- **Keputusan Mudir Q1-Q6 disetujui**; implementasi dibagi sesi A-E (§11A). **Berikutnya: sesi B**
  (migrasi `000049`: usulan/penetapan mapel + validasi target + sinkron cermin satu transaksi + helper
  target terblokir) setelah izin Mudir membuka sesi baru. **Produksi belum disentuh** (menunggu seluruh
  sesi A-D hijau + izin Mudir).

**Verifikasi kecil + baseline baru (4 Desember 2026, sore; BACA SAJA, produksi tidak diubah).**
- `change_log` **6009** (10:27:49 WIB) = `app_settings` bulan 7 `bd12b879` → bulan 6 Rabiul Awwal
  `9f8ecb75`, aktor **Mudir**, sumber `aplikasi`; **6010** (10:27:56 WIB) = `9f8ecb75` → `bd12b879`.
  Urutan **7 → 6 → 7**, cocok penjelasan Mudir (mencoba "Ganti bulan berjalan" lalu mengembalikan ke bulan 7).
- `app_settings` kini: `bulan_berjalan_month_id` = `bd12b879` (**bulan 7, Rabiul Akhir 1447**),
  `updated_at` 2026-12-04 10:27:56 WIB, `updated_by` **Mudir**. Produksi tidak diubah.
- Baseline produksi terbaru: **`docs/qa/db_fingerprint_prod_2026-12-04.json`** = **16.505 baris / 19 tabel
  data**, `change_log` **4.065 / maks_id 6.010**. Banding vs `db_fingerprint_t7h_prod_sebelum.json`: hanya
  `app_settings` berbeda (checksum `9e25f0f5…` → `ff50eb7d…`, baris tetap 1; dijelaskan tindakan sah Mudir
  6009-6010); **18 tabel lain identik**; `change_log` hanya tumbuh, baris lama utuh.
- Pekerjaan 1 (dialog HP) **terbit**: Vercel menyajikan `index-CCrVOuMg.js`, **md5
  `39b913b4a0e4cb52382b12a8af5b8332`** identik `dist/` lokal, memuat `DialogDasar`, tanpa ref QA.
- **T8b TIDAK dikerjakan.**

**Terakhir diperbarui**: 4 Desember 2026 (sore), **PEKERJAAN 1 (T9 dialog) SELESAI** — bug dialog "Ganti
bulan berjalan" tertutup bilah menu bawah di HP **DIPERBAIKI**. Penyebab: dialog dirender di dalam
`<div class="isolate">` milik AppLayout, sehingga `z-50` dialog kalah dari bilah bawah `z-30` yang ada di
konteks akar. Perbaikan: satu komponen bersama **`src/components/DialogDasar.tsx`** (portal ke `<body>`,
footer aksi tetap + safe-area, `z-50`), dipakai **12 komponen dialog/halaman**. `fixed inset-0` &
`role="dialog"` kini HANYA di DialogDasar (dikonfirmasi ulang dengan pencarian). Uji baru
`test_t9_dialog_aman.py` **36/36 LULUS** (9 dialog pada 360 & 1280 px: elementFromPoint = tombol itu,
tinggi >= 44 px, klik sungguhan menutup, konsol bersih). **Suite QA 24/24 LULUS**. Sidik jari: produksi
**SAMA 16.505 / 19, change_log 4.063 / maks 6008** sebelum & sesudah seluruh rangkaian; QA **SAMA
16.512 / 19**. **Koreksi pelari QA:** `qa_test.py` kini membandingkan sidik jari **QA** (`--env qa`);
sebelumnya tanpa `--env` ia membandingkan sidik jari **PRODUKSI** (bug pelari, bukan kebocoran — uji tulis
sudah dijaga `guard_target` + dist-qa sejak T8a). Selisih QA vs produksi = 7 baris `attendance` (bagian
seed QA, bukan residu; tidak dibersihkan). 19 berkas pekerjaan 1 **semua ter-commit**. Deploy frontend
push main; **tanpa migrasi**; produksi tidak berubah. **T8b TIDAK dikerjakan** di sesi ini (sesuai
instruksi). **Berikutnya:** Mudir mencoba dialog di HP sungguhan sebelum sesi berikutnya (lihat bagian 3).

**Sebelumnya (4 Desember 2026 pagi)** — **T8a BUTIR 2 LANGKAH 3 SELESAI, pembersihan residu DITERAPKAN ke PRODUKSI**: dijalankan sekali `2026-12-03_t8a_bersihkan_residu_produksi.py --ya-saya-yakin-prod --terapkan` pada **4 Des 2026 05.48 WIB**, COMMIT tanpa galat. Produksi kini **19 tabel data = 16.505 baris** (identik baseline `db_fingerprint_t7h_prod_sebelum.json`); `change_log` **4.063 / maks_id 6008** = 3.999 lama utuh + 64 audit baru (`skrip:postgres`); **"20 tabel dengan change_log" = 20.568** (sebelum: 16.530 dan 20.529). 35 residu dihapus, 10 seed HLQ-PA-3 bulan 6 kembali, 21 progress + 7 attendance + app_settings dikembalikan; `bulan_berjalan_month_id` tetap bulan 7 (`bd12b879`). Halaqah "Level Dasar A" masih ada dan masih punya data (tidak dihapus). Smoke baca saja **42/42 PASS**; sidik jari sesudah smoke **SAMA**. **Skrip kebalikan tersedia tetapi TIDAK dijalankan.** Rincian: STATUS **2am**. **Sudah terjawab (4 Des 2026 siang):** uji isolasi QA LULUS — UI hanya bicara ke ref QA, sidik jari produksi SAMA (lihat ringkasan di atas).

**Sebelumnya**: 3 Desember 2026 (malam), **BUTIR 2 LANGKAH 0 & 3 SELESAI (belum diterapkan)**:
hitungan `guard_target` dikoreksi (**45 skrip**: 32 menulis, 12 baca, 1 bersyarat) dan skrip pembersihan
residu uji 3 Des dari produksi disusun + **pratinjau LULUS** (pembersihan → **16.505/19 tabel data COCOK
baseline**; ROLLBACK → produksi tetap **16.530/20**, `change_log` 3.999/5595). Produksi **MASIH 16.530**;
residu **belum dibersihkan** — menunggu izin Mudir untuk `--terapkan`. Rincian: STATUS **2aj**; daftar ID
eksplisit ada di dalam kedua skrip `scripts/db/fixes/2026-12-03_t8a_*.py`. Sebelumnya 3 Desember 2026,
**BUTIR 1 SELESAI**: kebocoran uji yang menulis ke produksi ditutup dengan satu pintu pengaman
`env_db.guard_target` (detail + bukti di bagian 2); produksi **16.530 baris**; sidik jari produksi **SAMA**
sebelum/sesudah pembuktian. Sebelumnya 3 Desember 2026, **T8a [2b-2] SELESAI di QA**: tanggal Hijriah hari ini di
header (semua role, samping Keluar; desktop `23 Jumadal Akhir 1448 H` + label `Umm al-Qura`, HP
`23 Jum. Akhir 1448 H`) dan pengingat pergantian bulan di kepala kotak "Data belum lengkap" (pemicu D:
tanggal lewat **atau** HE bulan sesudah terisi **atau** HE bulan berjalan kosong; banding **bulan** saja;
pengampu tanpa tautan, ajakan hubungi Mudir/Admin/Masul domain; tidak menambah "N hal"). Satu fungsi
`src/lib/hijri.ts` untuk header + pengingat, zona `Asia/Jakarta`, Intl hilang = tanpa teks. **Tanpa
migrasi.** Uji baru `test_t8a_pengingat.py` **44/44**; **suite QA 23/23 LULUS**, sidik jari QA **SAMA**
(16.505/20). **Produksi:** commit `3ada2b0` + push, Vercel menyajikan bundel `index-BYORANY6.js`
**md5 identik** dengan `dist/` lokal, `schema_migrations` tetap **47**, smoke **baca saja 42/42 PASS**,
sidik jari produksi **SAMA**. **Berikutnya: T8b** — lihat bagian 4.
Sebelumnya: **T7h SELESAI (QA + PRODUKSI, izin Mudir)**: simpan gabungan saat target bulan depan sudah
disetujui (capaian tetap tersimpan, target disetujui tetap berlaku, perubahan menjadi **usulan baru**).
Migrasi `000047` diterapkan ke QA lalu **PRODUKSI**; md5 definisi fungsi QA = produksi; smoke produksi
**42/42**; sidik jari produksi **SAMA**; Vercel `c138741` aktif. Uji `test_t7h_target_usulan.py` 10/10;
E2E 1b `test_t7c3_form_e2e.py` 5/5; `test_t7_target_tulis.py` **dipensiunkan** (2 pemetaan terbuka,
STATUS 2af).
Sebelumnya: **T8a [2a-5] SELESAI** (commit `a995704`, `c9bb5c1`, `9d405e7`, `f32a194` + push): diagnosis
kegagalan `test_t7c3_e2e` = **residu 5 target uji Wasilah** (bukan 000045/000046/selektor bulan);
pemilihan bulan di 5 berkas uji diperketat ke **label penuh ber-anchor**; `000045` lalu `000046`
**diterapkan ke PRODUKSI** lewat `apply_migrations.py --env prod` → **46 = 46**; anon REST produksi
**401/42501**; smoke produksi baca saja **42/42**; sidik jari produksi **SAMA**. Sebelumnya: **T8a [2a-2] SELESAI di QA** (commit `cb40009` + push): helper
`src/lib/bulan.ts` + 9 berkas UI memakai label seragam `"Rabiul Akhir 1448 H (TA 1447)"` / `"Data Awal (TA 1447)"`;
migrasi `20261201000045` **diterapkan ke QA** (QA **45 migrasi**); `target_paket_matriks.berlaku_mulai` memakai
format yang sama; `typecheck`/`build` hijau; `test_t7d_paket_alquran` **18/18**, `test_t8a_kalender` **49/49**;
**produksi belum** (menunggu suite penuh QA). Sebelumnya: **T8a [2a-1] SELESAI** (commit + push): keputusan Mudir butir A
**(a) TERIMA** → migrasi `000043`+`000044` **diterapkan ke PRODUKSI** lewat jalur resmi (berkas sudah
di-commit), `schema_migrations` **44**; produksi kini **selaras QA**: anon **tanpa hak SELECT** pada
`targets` (REST anon → **401/42501**, sebelumnya 200 + 0 baris). Bukti ROLLBACK sebelum terapkan: selisih
**tepat 24** (1 table + 23 column grant, semuanya anon SELECT `targets`). Guard regresi **A3** ditambah di
`regression_execute.py`; `rls_matrix` produksi **94/97 OK/3 SKIP**, smoke produksi baca saja **42/42**;
hak tabel/kolom `anon`+`authenticated` QA vs produksi **SAMA**; sidik jari produksi **SAMA** (16.505/20).
**Butir B**: keluaran uji pindah ke `qa-output/` (gitignored), 50 berkas keluaran lama **dilepas dari
pelacakan**, 8 tangkapan layar bukti **dipertahankan**, suite tidak lagi mengotori Git. **A2 = hanya mendata**
(21 objek `public` masih memberi anon GRANT ALL; usulan cabut semua + `ALTER DEFAULT PRIVILEGES`, uji di
QA dulu) ditulis sebagai keputusan untuk Mudir (STATUS 2ac). **Berikutnya: T8a [2a-2] label bulan**
(bukan layar Pengaturan kalender, bukan T8a [2/2] UI). **Sebelumnya: T7g-B SELESAI** (commit + push): pelari uji QA + guard produksi +
suite penuh di QA. **Berkas kata sandi dipisah per lingkungan** — `users.prod.csv` (kata sandi produksi,
**TIDAK direset**) / `users.qa.csv`, keduanya gitignored; isi berkas lama = kata sandi **produksi**, login
**7/7** di PRODUKSI **dan** QA (identik). **Pelari QA**: `vite build --mode qa` → `dist-qa` (gitignored),
`serve_dist.py qa`, `npm run qa:prepare`, `npm run qa:test` (batas waktu per uji, log `/tmp/<uji>.log`,
sidik jari QA sebelum/sesudah + pembersih residu otomatis). **Guard produksi terbukti**: `create_auth_users.py`
dan `run_sql.py seed` ke produksi **DITOLAK**. **Aturan baru AGENTS.md** "Disiplin lingkungan QA (T7g)" +
`docs/DEPLOY.md` baru (urutan migrasi/seed + peringatan dependensi `000042` + daftar periksa T10). **2 migrasi
perbaikan lingkungan QA** (di-commit SEBELUM diterapkan, idempoten, no-op di produksi): `000043` samakan GRANT
bawaan Supabase, `000044` pulihkan pengecualian `change_log`/`app_settings`/`targets` → **44 migrasi** tercatat
di QA. **Suite penuh di QA: 16/21 LULUS**, sidik jari QA **SAMA**, sidik jari **PRODUKSI SAMA** sebelum-sesudah.
4 kegagalan diperbaiki (kebersihan data + hak GRANT, bukan bug aplikasi). **1 DITUNDA**: `test_t7_target_tulis.py`
= ketidakcocokan uji-vs-aplikasi **pra-ada sejak T7d** (uji menggerakkan form target per-mapel Al Qur'an yang
sudah diganti halaman paket) — butuh keputusan Mudir, rincian STATUS bagian 2ab. **Berikutnya: T8a [2/2] UI**
(kalender, Hari Efektif, kunci bulan) — diuji di QA. Sebelumnya **T7g LANGKAH 1-3 SELESAI** (rincian STATUS 2aa). Sebelumnya
**T8a [1/2] BACKEND SELESAI** (migrasi `20261130000042_t8a_kalender_bulan_berjalan`, commit `d30fb61` + push SEBELUM diterapkan, tercatat → **42 migrasi**). Penanda "bulan berjalan" kini **eksplisit**: tabel baru `app_settings` (1 baris, `bulan_berjalan_month_id` = bulan 7) + RPC `set_bulan_berjalan` (Mudir/Admin, diaudit). `target_bulan_berjalan`/`target_info_konfirmasi` membaca penanda itu (hasil identik dengan semula: Rabiul Akhir = bulan 7). Kolom **`keterangan`** ditambah ke `month_domain_settings`; `simpan_hari_efektif` menerima keterangan; `kunci_bulan`/`buka_kunci_bulan` (Masul boleh kunci domain sendiri, hanya Mudir/Admin buka, semua diaudit) + hitungan "data belum lengkap"; `kalender_matriks` satu panggilan 39 baris. Trigger `catat_perubahan_setelan` mengaudit `app_settings`/`month_domain_settings` (check `change_log.aksi` diperluas ke `insert`). Keputusan kalender Mudir dicatat di HANDOVER 3.6 + SPEC. Uji baru `test_t8a_kalender.py` **49/49**; E2E `test_t7c3_e2e.py` **33/33**; seluruh uji lama tetap hijau; sidik jari **SAMA** (20 tabel, 16.505 baris). UI T8a [2/2] menyusul. Sebelumnya KOREKSI PRA-T8a SELESAI (dua target Wasilah Sirah Level 1A bulan 2–3 ternyata MASIH ADA dan cocok persis dengan laporan STATUS 2w butir 1c; klaim "tidak ada" pada PRA-T8a adalah keliru dan sudah dikoreksi; skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql` dua ID eksplisit, commit `e33259c` + push SEBELUM dijalankan, idempoten, 2 delete tercatat di `change_log`; targets **365→363** = Al Qur'an 327, Wasilah 25 DUMMY, Ghayah 11; rincian STATUS 2y).
Dokumen ini serah terima tetap. Sumber kebenaran status dan angka: `docs/STATUS.md`. Aturan bisnis: `docs/SPEC.md`.
Jangan menulis rahasia (kata sandi, token, `DATABASE_URL` lengkap) atau data santri asli di sini.

---

## 1. Status per tahap

| Tahap | Nama | Status | File utama yang dibuat/diubah |
|---|---|---|---|
| A-G | Alat, proyek, Git, Supabase, seed, uji lokal, Vercel | **SELESAI** | `README.md`, `.env.example`, `supabase/config.toml`, `vercel.json`, `package.json` |
| T0 | Orientasi dan pemetaan Excel | **SELESAI** | `docs/DATA-NOTES.md`, `data/source/` (tidak di-commit) |
| T1 | Database dan seed dummy | **SELESAI** | `supabase/migrations/20261121000001`-`000009`, `scripts/seed/`, `supabase/seed/*.sql` |
| T2 | Login, kerangka, menu per role | **SELESAI** | `src/App.tsx`, `src/lib/auth.ts`, `src/lib/roles.ts`, `src/components/Menu*.tsx`, `src/pages/LoginPage.tsx` |
| T3 | Tabel capaian halaqah Al Qur'an | **SELESAI** | `src/pages/TabelAlQuran.tsx`, `src/lib/laporan.ts`, `src/components/PemilihHalaqah.tsx` |
| T4 | Halaman satu santri | **SELESAI** | `src/pages/SantriPage.tsx`, `src/components/GrafikGaris.tsx`, `GrafikGabungan.tsx` |
| T5 / T5b / T5c / T5c-2 / T5c-3 | Input capaian Al Qur'an, percepat input, pencarian item di server, perbaikan label dropdown | **SELESAI** | `src/pages/InputPage.tsx`, `FormInputAlQuran.tsx`, `DropdownCari.tsx`, `PemilihTahunBulan.tsx`, migrasi `000011`-`000012`, `scripts/qa/test_input_dropdown_e2e.py` |
| Pra-T6 [1-6] | Audit, hardening, data, notifikasi, verifikasi, signup tertutup | **SELESAI** | `scripts/qa/run_pre_t6_db_tests.py`, `regression_execute.py`, `rls_matrix.py`, migrasi `000008`-`000010` |
| T6a | Tabel Ilmu Wasilah dan Ilmu Ghayah | **SELESAI** | `src/pages/TabelWasilah.tsx`, `src/components/TabDomain.tsx` (dipakai T6d), `scripts/qa/test_t6a_tabel.py` |
| T6b / T6c | Input Wasilah dan Ghayah, "Bulan lalu" tampil sejak awal | **SELESAI** | `src/pages/InputWasilahPage.tsx`, `FormInputWasilah.tsx`, migrasi `000013`-`000016` |
| T6d | Tab domain di Capaian dan Input | **SELESAI** | `src/components/TabDomain.tsx`, `src/App.tsx` |
| T6d2 | Ketiga Masul boleh input semua halaqah domainnya + jejak pengisi | **SELESAI** | migrasi `000017`-`000018`, `scripts/qa/test_t6d2_masul_input.py` (68/68) |
| T6d3 | Pembersihan data + disiplin uji (sidik jari, seed bersih, banding Excel penuh) | **SELESAI** | `scripts/qa/db_fingerprint.py`, `pulihkan_data.py`, `test_seed_bersih.py`, `scripts/db/fixes/` |
| T6e | Hapus capaian (Mudir/Admin) + log perubahan | **SELESAI** | migrasi `000019`-`000020`, `hapus_capaian*`, `change_log`, `DialogHapusCapaian.tsx` |
| T7 [1b/2] | Fondasi target dinamis (database, RPC, uji) | **SELESAI** | migrasi `000021`-`000031`, `scripts/qa/test_targets_t7.py`, `scripts/qa/verify_t7_report_unchanged.sql` |
| T7 [2/2] | UI `/target` (daftar, ajukan, setujui/tolak, ubah, riwayat) + uji tulis | **SELESAI** | `src/pages/TargetPage.tsx`, `TargetDomainPage.tsx`, `FormTarget.tsx`, `DialogAksiTarget.tsx`, `DialogRiwayatTarget.tsx`, `src/lib/target.ts`, `test_t7_target_ui.py` 36/36, `test_t7_target_tulis.py` 38/38 |
| **T7c [1/3]** | **Target Wasilah/Ghayah = TUJUAN AKHIR (butir kurikulum): database, RPC, bulk, DUMMY, uji** | **SELESAI** | migrasi `20261126000032_targets_tujuan_akhir.sql`, `scripts/db/fixes/2026-11-26_t7c_*.sql`, `scripts/qa/test_t7c_target_tujuan.py` (48/48) |
| T7c [2/3] | **BACKEND**: simpan gabungan capaian + target bulan depan (satu transaksi), `halaqah_mapel_aktif`, tuntas & Level 6, laporan Wasilah/Ghayah menampilkan butir/posisi target | **SELESAI** | migrasi `000033`-`000035`, `test_t7c_simpan_gabungan.py` 18/18, sidik jari SAMA |
| T7c [3/3] form | **UI butir 1-2**: form Input Wasilah/Ghayah = capaian + **target bulan depan**, simpan gabungan, kewajiban target ⓐ, peringatan di bawah capaian, Tuntas/Level 6 | **SELESAI (butir 1-2)** | migrasi `000036`, `FormInputWasilah.tsx`, `InputWasilahPage.tsx`, `DropdownCari.tsx`, `test_t7c_form_e2e.py` 4/4, sidik jari SAMA |
| T7c [3b] | **UI tab `/target` Wasilah/Ghayah**: satu baris per halaqah, kolom = mapel aktif bulan itu (label butir target), tombol **"Setujui semua target halaqah ini"** (`setujui_target_halaqah`), tolak beralasan wajib, bulan terkunci/lewat hanya Mudir/Admin + dialog konfirmasi, `FormTarget` Ubah memakai `DropdownCari`; tabel Capaian menampilkan target & Tercapai/Kurang N butir | **SELESAI** | `TabelTargetHalaqah.tsx` (baru), `TargetDomainPage.tsx`, `TabelWasilah.tsx`, `TabelCapaian.tsx`, `laporan.ts`, `target.ts`, `FormTarget.tsx`; `test_t7c3_e2e.py` **24/24** (per role, 360/1280 px, bulan terkunci, sidik jari SAMA) |
| T7c [3c] | **Notifikasi "belum punya target" per role + tangkapan layar HP/desktop** | **SELESAI** | `KotakBelumLengkap.tsx` (`target_belum_domain`), migrasi `000036` + `000037` (performa RLS); `test_t7c3_e2e.py` **33/33** (13a-13i per role), `serve_dist.py` threaded, tangkapan `docs/qa/t7c3/*notif*.png` |
| **T7d [1/2]** | **BACKEND: target Al Qur'an SATU PAKET per santri (DB + RPC)** | **SELESAI** | migrasi `20261129000038_targets_paket_alquran.sql` (kolom `pengajuan_id` + backfill 327→109 paket + RPC paket) dan `20261129000039_targets_paket_matriks_baca.sql` (matriks baca); `scripts/qa/test_t7d_paket_alquran.py` **18/18**, sidik jari SAMA |
| **T7d [2/2]** | **UI: halaman `/target/alquran` SATU baris per santri (paket) + notifikasi per paket** | **SELESAI** | migrasi `20261129000041_targets_paket_matriks_grants.sql` (kembalikan GRANT/REVOKE `target_paket_matriks`); `AlquranPaketPage.tsx`, `TabelTargetPaket.tsx`, `FormTargetPaket.tsx`, `DialogAksiPaket.tsx`, `DialogRiwayatSantri.tsx`, `TargetPage.tsx`, `KotakBelumLengkap.tsx` (hitung per paket), `target.ts`; E2E `test_t7d_paket_ui_e2e.py` **11/11**, `test_t7_target_ui.py` **37/37**, sidik jari SAMA |
| **T7e** | **Penyempurnaan tampilan kecil: urutan tab→judul, judul Input dinamis per domain, teks usang, kotak "data belum lengkap" accordion + lencana amber/hijau** | **SELESAI** | `CapaianPage.tsx`, `TargetPage.tsx` (tab di atas judul), `InputPage.tsx` (judul per domain), `InputAlQuranPage.tsx`/`InputWasilahPage.tsx` (judul lama dihapus, kotak di atas), `TabelCapaian.tsx`/`TargetDomainPage.tsx`/`AlquranPaketPage.tsx` (kotak di atas), `KotakBelumLengkap.tsx` (accordion tertutup, lencana ikon+teks+angka, `bulanId` opsional, perbaikan bug `bulanEfektif`); E2E baru `test_t7e_ui.py` **35/35**, `test_t7_target_ui.py` **38/38**, `test_t7c3_e2e.py` **33/33**, sidik jari SAMA |
| **T7f** | **Selidiki 6 kegagalan uji pra-ada (HTTP 400 simpan gabungan Masul + `test_t6b_e2e`)** | **SELESAI** | `scripts/db/fixes/2026-11-30_t7f_bersihkan_sisa_uji_masul.sql` (sisa 8 baris uji Milik sesi ini), `test_t6b_e2e.py` (pilih halaqah x bulan kosong; 16/16), `test_t6d2_e2e_masul.py` (isi target simpan pertama + pulihkan `targets`; 18/18); `test_t7c3_e2e.py` 33/33; **tanpa migrasi** — HTTP 400 = penolakan sah; sidik jari SAMA |
| **PRA-T8a** | **Bersihkan targets percobaan yang disetujui Mudir (sebelum T8)** | **SELESAI, 10/10 ditemukan & dihapus** | Skrip awal hapus 8 target + koreksi `scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql` (2 ID Sirah, commit+push sebelum eksekusi); total 10 delete di `change_log`; targets **373→363** (Al Qur'an 333→327, Wasilah 29→25 DUMMY, Ghayah 11). Baseline baru `/tmp/t8a_awal.json`: **16.504 baris, 19 tabel** | Klaim sebelumnya "dua Sirah tidak ditemukan" keliru; pemeriksaan ulang menunjukkan keduanya cocok dengan STATUS 2w butir 1c. Koreksi rinci di STATUS 2y |
| **T8** | Kelola kurikulum, halaqah, santri, kalender, **Hari Efektif & kunci bulan**, pergantian mapel halaqah | **SEBAGIAN — T8a [2a-2] label bulan SELESAI di QA** | `src/lib/bulan.ts`, 9 berkas UI, migrasi `000045`; rute `/kurikulum`, `/halaqah`, `/pengaturan` masih `PlaceholderPage` | Produksi belum; suite penuh QA lalu terapkan `000045` ke produksi. T8a [2/2] layar kalender menyusul. |
| T9 | Pengujian & QA penuh | **SEBAGIAN** | ± 27 skrip `scripts/qa/`; belum ada proyek Supabase QA terpisah; 3 sel RLS SKIP |
| T10 | Deploy akhir, hapus dummy, repo privat | **BELUM** | belum ada |

Catatan dua penomoran: **A-G** = setup (bukan tahap kerja). **T0-T10** = tahap kerja (`prompts/OPENCODE.md`). Frasa "T8/T10" di dokumen adalah pengingat pekerjaan berikutnya, bukan tanda selesai.

---

## 2. Tahap yang sedang dikerjakan: BUTIR 1 — tutup kebocoran uji → produksi (3 Desember 2026, sore); berikutnya Butir 2 (pembersihan produksi) menunggu izin Mudir

### BUTIR 1 SELESAI: kebocoran uji menulis ke produksi ditutup (3 Desember 2026)

- **Temuan (baca kode + `change_log` produksi 5544-5595):** pada 3 Des 12:27-13:19 WIB terjadi 52
  penulisan ke **produksi** lewat aplikasi (`sumber='aplikasi'`), semuanya sebagai `mudir`/`masul_wasilah`:
  21 `progress_entries` UPDATE + 10 DELETE, 7 `attendance` UPDATE, 5 `month_domain_settings` UPDATE +
  2 INSERT, 4 `app_settings` UPDATE, 1 `targets` UPDATE. Sidik jari produksi naik 16.505 → **16.530**.
- **Akar masalah (kode):** target database uji ditentukan variabel lingkungan `QA_TARGET`/`BASE_URL`
  dengan **bawaan `.env.local` = PRODUKSI** (`scripts/db/env_db.py` `env_path_override()`/`kunci_env()`/
  `TARGET`). Pelari `qa_test.py` menyetel `QA_TARGET=qa` hanya untuk proses anaknya. Bila uji dijalankan
  **langsung** (tanpa pelari, atau dengan `BASE_URL=https://…vercel.app` sebagaimana tertulis di docstring
  banyak uji), `QA_TARGET` kosong → skrip membaca `.env.local` = produksi; uji browser menulis ke produksi
  melalui UI. Penjaga lama `guard_qa()` **tidak berbuat apa-apa** saat `QA_TARGET` kosong; dari ±45 skrip
  hanya 4 yang memanggil `tolak_prod`/`guard_qa` (sebagian besar skrip penulis **tanpa penjaga sama
  sekali**). Penulisan tanggal 3 Des berasal dari uji E2E terhadap produksi: `test_t8a_ui.py` (setelan
  kalender: `month_domain_settings`/`app_settings`, 12:27 & 13:19 — bukti tangkapan layar `docs/qa/t8a/`
  ber-stempel 12:27 & 13:19), `test_t7c3_form_e2e.py`/`test_t7h_target_usulan.py` (`targets`, 12:38),
  `test_t6e_e2e_hapus.py` (DELETE capaian, 13:02), dan uji input (UPDATE capaian + kehadiran, 13:05).
- **Perbaikan (satu pintu pengaman bersama):** `env_db.guard_target(nama_skrip, menulis)` — SATU-satunya
  penentu target. `BASE_URL` memuat `vercel` → produksi; `QA_TARGET=qa` + bukan vercel → QA; selain itu
  **TIDAK JELAS**. Skrip **MENULIS**: hanya boleh bila target QA **PASTI** (dan host/ref QA ≠ produksi);
  target produksi ATAU tidak jelas → **DITOLAK di awal** (keluar sebelum ada koneksi/penulisan). Skrip
  **BACA**: selalu boleh (termasuk smoke baca-saja produksi), tetapi selalu mencetak label target eksplisit.
  Dipanggil di **43 skrip uji** (33 menulis, 10 baca; `smoke_e2e.py` memakai `menulis=DATA_UJI`).
  `db_fingerprint.py`, `qa_test.py`, `qa_prepare.py`, `serve_dist.py`, `pulihkan_data.py` sengaja tidak
  dipanggil (alat sidik jari/pelari/modul; tidak menulis). **Tidak menyentuh 17 berkas pekerjaan 1
  (dialog HP) dan `test_t9_dialog_aman.py`.**
- **Bukti (3 Des, sore):**
  - Uji menulis diarahkan ke produksi: `test_t8a_kalender.py`, `test_t7c3_e2e.py` dengan
    `BASE_URL=https://kusafa-app.vercel.app` → **DITOLAK** `MENULIS KE PRODUKSI DITOLAK` (exit 1, sebelum
    koneksi). `test_t8a_ui.py` tanpa `QA_TARGET`/`BASE_URL` → **DITOLAK** `target TIDAK JELAS` (exit 1).
  - Uji baca-saja produksi tetap boleh: `smoke_e2e.py` (`BASE_URL=…vercel.app`, `DATA_UJI=0`, role mudir)
    → `LINGKUNGAN: PRODUKSI (baca; host aws-0-…:5432)` lalu **6/6 PASS** (baca saja).
  - Jalur QA sah tetap jalan: `test_t8a_kalender.py` (`QA_TARGET=qa`) → `LINGKUNGAN: QA (menulis
    diizinkan; host aws-1-…:6543)` lalu **49/49 LULUS** (tulis di dalam transaksi, ROLLBACK).
  - **Sidik jari produksi sebelum & sesudah semua pembuktian: SAMA — 16.530 baris, 20 tabel**
    (`/tmp/prod_fp_before.json` ↔ `/tmp/prod_fp_after.json`, `db_fingerprint --banding`).
  - `python scripts/check_repo_safety.py` → **lolos**.
- **Catatan penting untuk klaim "produksi SAMA" T8a [2b-2]:** pernyataan "sidik jari produksi SAMA
  (16.505/20) sebelum/sesudah" di entri T8a [2b-2] di bawah **tidak dapat dipegang sepenuhnya** karena
  penulisan ke produksi terjadi **di sesi yang sama** (12:27-13:19), dan sidik jari acuan diambil sebelum
  pekerjaan (16.505) sedangkan keadaan sesudahnya (16.530) tidak dibandingkan dengan sidik jari yang
  diambil **setelah** uji berakhir. Angka 16.505 adalah keadaan SEBELUM; produksi kini 16.530.
- **Aturan baru (berlaku mulai sekarang):** setiap klaim "produksi tidak tersentuh" wajib disertai sidik
  jari yang diambil **SESUDAH uji berakhir** (banding dengan sidik jari sebelum uji), bukan hanya "sebelum
  pekerjaan". `qa_test.py` sudah merekam sidik jari QA sebelum/sesudah suite; sidik jari **produksi**
  sebelum/sesudah pekerjaan kini wajib dicantumkan terpisah.
- **Sudah di-commit & di-push** (Butir 1, commit `6f6f404`): 48 berkas pengaman (`scripts/db/env_db.py` +
  45 skrip `scripts/qa/*.py` + `docs/STATUS.md` + `docs/HANDOVER.md`), `check_repo_safety.py` lolos.
  17 berkas pekerjaan 1 TIDAK tersentuh. **Butir 2 (skrip pembersihan produksi) BELUM dikerjakan** —
  menunggu izin Mudir setelah Langkah 1-2 diterima.

### BUTIR 1 LANJUTAN: dist-qa/ memuat ref PRODUKSI — ditutup (3 Desember 2026, malam)

- **Temuan (baca saja):** `dist-qa/` berisi ref PRODUKSI `vcmamapzkhzgikpsvcdo` (tanpa ref QA),
  sehingga uji UI yang dijalankan lewat jalur sah `serve_dist.py qa` **tetap menulis ke produksi**.
  Klaim "uji QA tidak menyentuh produksi" karena itu **tidak berlaku untuk jalur UI**. `dist/` benar
  (ref produksi, tanpa ref QA); tidak ada bundel yang memuat keduanya.
- **Akar masalah:** `npm run qa:build` (dulu `vite build --mode qa`) tidak menyetel `VITE_*`; Vite
  memakai `.env.local` (produksi). `qa_prepare.py` menyetel `VITE_*` (benar). `dist-qa/` gitignored
  → tidak ada riwayat; kemungkinan salah sejak T7g-B (1 Des) untuk jalur `qa:build`.
- **Perbaikan:** `scripts/qa/build_qa.py` (paksa `VITE_*` QA + build + pindai, gagal-tertutup),
  `scripts/qa/scan_bundle.py` (pemindai), `serve_dist.py` menolak `dist-qa/` berisi ref produksi
  (exit 3), `qa_prepare.py` memakai `build_qa`, `package.json` (`qa:build` + `build:periksa`),
  `docs/DEPLOY.md` diperbarui.
- **Bukti:** `npm run qa:build` → `dist-qa/` hanya ref QA; salinan berisi ref produksi → DITOLAK
  (exit 3); `dist-qa/` benar → HTTP 200; `npm run build:periksa` → `dist/` hanya ref produksi.
- **52 baris `change_log` 5544-5595:** semua `sumber='aplikasi'`; jalur dist-qa→produksi
  menjelaskannya bila uji lewat server QA lokal, tetapi `change_log` tidak bisa membedakannya dari
  jalur Vercel (dilaporkan apa adanya).
- **Sidik jari produksi sesudah:** 16.530 / 20 tabel, `change_log` 3.999 / maks_id 5595 (tidak
  berubah). Pembersihan produksi **BELUM** diterapkan. 19 berkas pekerjaan 1 tidak disentuh.
  Detail di STATUS **2al**.

### T8a [2b-2] SELESAI di QA + produksi (3 Desember 2026): tanggal Hijriah header + pengingat pergantian bulan

- **Tanggal Hijriah header:** semua role, hanya teks di samping **Keluar**. Desktop `23 Jumadal Akhir
  1448 H` + label kecil `Umm al-Qura`; HP 360 px `23 Jum. Akhir 1448 H` tanpa label. Tombol Keluar
  `min-h-11` (44 px), tanpa geser samping.
- **Satu fungsi hitung:** berkas baru `src/lib/hijri.ts` (`hitungTanggalHijriah`, `jamSekarangUji`,
  `teksTanggalHijriah`, `bulanGlobalDariApp`, `bulanHijriahSudahLewat`) dipakai **header dan pengingat**.
  Zona selalu `Asia/Jakarta`; nama bulan dari nomor global 1–12 (ejaan aplikasi); Intl
  `islamic-umalqura` tidak tersedia → `null` (tanpa teks/galat).
- **Pengingat** di kepala kotak saja (`data-pengingat="kalender"`), tidak bisa ditutup. Aktif bila
  tanggal sudah melewati bulan penanda **atau** HE bulan sesudah penanda terisi **atau** HE bulan
  penanda kosong. Teks tanpa tanggal pasti; pengampu melihat ajakan menghubungi (bukan tautan); lencana
  amber "Data belum lengkap" tanpa angka N; pengampu tidak melihat "Lengkap" saat HE bulan berjalan
  kosong. Daftar HE: bulan berjalan dulu, lalu `+N bulan sebelumnya`.
- **Tanpa migrasi.** `typecheck`/`build` hijau; uji baru `test_t8a_pengingat.py` **44/44** (jam palsu:
  tertinggal 2 bulan, sama, lebih baru, HE sesudah terisi, HE berjalan kosong, Intl hilang, zona New
  York; 7 role; 1280/360 px). **Suite QA 23/23 LULUS**, sidik jari QA **SAMA**. `test_t7e_ui.py` diberi
  jam palsu bulan penanda agar pemeriksaan "Lengkap" lama tetap sah.
- **Catatan:** tanggal Umm al-Qura bisa berbeda ±1 hari dari kalender madrasah/Kemenag; **bukan dasar
  data apa pun** selain pengingat (tertulis di SPEC 5f-1). Penanda `app_settings` tidak diubah; proses
  awalnya = INSERT migrasi `000042` (bukan tindakan pengguna), `change_log app_settings` produksi 0 baris.
- **Produksi (tanpa migrasi):** commit `3ada2b0` + push; Vercel menyajikan `index-BYORANY6.js` **md5
  identik** dengan `dist/` lokal; `schema_migrations` **47**; smoke baca saja **42/42 PASS**; sidik jari
  produksi **SAMA** (16.505/20) sebelum/sesudah.

### T7h SELESAI di QA (2 Desember 2026): simpan gabungan + target sudah disetujui

- **Keputusan Mudir (dipatuhi, tidak diubah):** 1a perilaku lama; 1b capaian tersimpan + target disetujui
  tetap berlaku + usulan baru; Masul domain/Mudir/Admin ganti langsung; pengampu tidak mengosongkan target;
  bulan terkunci T8a; pesan UI menjelaskan status usulan.
- **Migrasi** `20261202000047_t7h_target_usulan_gabungan.sql` (create or replace, tanpa perubahan skema):
  commit `a0afa67` + koreksi `844146c` SEBELUM diterapkan; diterapkan **ke QA** (QA 47; produksi 46).
- **Diagnosis A:** logika 1b sebelumnya di fungsi server `wasilah_target_bulan_depan` (migrasi 000036),
  bukan UI; melempar exception sehingga capaian ikut batal.
- **Uji:** baru `test_t7h_target_usulan.py` 10/10 (SAVEPOINT/ROLLBACK, sidik jari QA SAMA); E2E 1b di
  `test_t7c3_form_e2e.py` 5/5; uji 7a `test_t7c3_kewajiban_target.py` diperbarui ke perilaku baru (13/13).
- **Suite penuh QA: 22/22 LULUS**, sidik jari QA SAMA (16.505/20). Dua flake putaran sebelumnya:
  10a Level 6 (lulus tanpa perubahan) dan skenario 2 form (tunggu eksplisit 10 dtk).
- **Pensiun:** `test_t7_target_tulis.py` dihapus; 36 pernyataan dipetakan di `docs/qa/T7H-PEMETAAN-UJI.md`
  (2 tidak tercakup 1:1, dinyatakan terbuka: teks dialog setujui; sentuh >=44 px halaman target).
- **Produksi SELESAI (izin Mudir 2 Des 2026):** skrip pemulihan 000036 + sidik jari sebelum disimpan di
  repo; `000047` satu-satunya migrasi yang diterapkan (`schema_migrations` **47**); md5
  `pg_get_functiondef` kedua fungsi QA vs produksi **IDENTIK**; smoke baca saja **42/42**; sidik jari
  produksi **SAMA** (16.505/20); Vercel bundel aktif `index-lyOSJmaa.js` md5 identik dengan `dist/`
  (commit `c138741`); tidak ada uji 1b penulisan di produksi.


### T8a [2b-1] SELESAI (2 Desember 2026): layar Pengaturan kalender

- Menu **Pengaturan** → `/pengaturan/kalender/<domain>`. Tab domain (komponen bersama `TabDomain`) di
  **atas** judul; judul `"Pengaturan kalender - <domain>"`. Rute `/pengaturan` dialihkan ke tab pertama.
- **Hak per role:** Mudir/Admin semua tab; Masul Al Quran/Wasilah/Ghayah **hanya tab domainnya** (akses
  langsung domain lain dialihkan); Musyrif/ah dan Mudarris/ah **menu tersembunyi, rute dialihkan**.
- **Kartu bulan berjalan** (global): label seragam `labelBulan`; tombol "Ganti bulan berjalan" hanya
  Mudir/Admin, dialog menjelaskan akibat (bulan lama "lewat", bulan baru jadi default, batas kotak "Data
  belum lengkap"); bulan 0 tidak ditawarkan; tombol tidak tampil untuk Masul.
- **Daftar bulan 0–12** satu panggilan `kalender_matriks` per tab: Bulan | Hari Efektif | Keterangan |
  Status kunci | Data belum lengkap | Aksi. Bulan 0 = "Data Awal (TA 1447)" tanpa isian/kunci; bulan tanpa
  HE menampilkan "⚠ belum diatur".
- **Dialog HE** (`DialogHariEfektif`): angka bulat 0–31 + keterangan ≤120 karakter; galat server (HE <
  izin+sakit+alpha) tampil di bawah isian; bila RPC melaporkan santri terdampak, dialog konfirmasi berisi
  jumlahnya muncul sebelum menyimpan.
- **Dialog kunci** (`DialogKunciBulan`): menampilkan jumlah "data belum lengkap"; "Buka kunci" hanya
  Mudir/Admin (Masul melihat teks "Buka kunci hanya Mudir/Admin"). Input pengampu untuk bulan terkunci
  tetap ditolak (pesan "Bulan ini sudah dikunci" di halaman Input, tombol simpan nonaktif).
- **Tautan** dari kotak "Data belum lengkap" (item "Hari Efektif belum diatur") ke halaman ini untuk role
  berhak; role lain melihat ajakan menghubungi Mudir/Masul.
- **Respons usang diabaikan** saat berganti tab; halaman siap < 1,5 detik. HP 360 px kartu per bulan tanpa
  geser samping, tombol ≥44 px; desktop 1280 px tabel rapi.
- **Berkas baru:** `src/lib/kalender.ts`, `src/components/DialogHariEfektif.tsx`, `DialogKunciBulan.tsx`,
  `DialogGantiBulanBerjalan.tsx`, `KalenderList.tsx`, `src/pages/PengaturanKalenderPage.tsx`,
  `scripts/qa/test_t8a_ui.py`. **Diubah:** `src/lib/roles.ts`, `src/App.tsx`, `src/components/TabDomain.tsx`,
  `src/components/KotakBelumLengkap.tsx`, `scripts/qa/qa_test.py`.
- **Hasil:** `typecheck`/`build` hijau; `test_t8a_ui.py` **36/36**; `test_t8a_kalender.py` **49/49**; suite
  penuh QA **21/21 LULUS + 1 DITUNDA**; sidik jari QA **SAMA**; 8 tangkapan layar `docs/qa/t8a/`; sidik
  jari produksi **SAMA**. **Tanpa migrasi baru.**
- **Tidak dikerjakan (sengaja):** pengingat pergantian bulan + tautannya = **T8a [2b-2]**; T8b belum.

### T8a [2a-2] SELESAI di QA (1 Desember 2026)

- `src/lib/bulan.ts`: helper `hijriEfektif()` (bulan 1-3 = TA, 4-12 = TA+1) dan `labelBulan()`; bulan 0 = `Data Awal (TA <TA>)`; format `"Rabiul Akhir 1448 H (TA 1447)"`.
- 9 berkas UI memakai helper: `PemilihTahunBulan`, `DialogRiwayatTarget`, `DialogRiwayatSantri`, `AlquranPaketPage`, `TargetDomainPage`, `FormInputWasilah`, `InputAlQuranPage`, `InputWasilahPage`, `KotakBelumLengkap`.
- Migrasi `20261201000045_t8a2_label_bulan_ta.sql` (commit `cb40009`, push sebelum diterapkan) membuat ulang `target_paket_matriks` agar `berlaku_mulai` memakai format baru; GRANT/REVOKE dipertahankan.
- Diterapkan ke QA lewat `apply_migrations.py --env qa`: `dijalankan=1, dilewati=44, gagal=0`; QA kini **45 migrasi**. Verifikasi QA: `Data Awal (TA 1447)`, `Rabiul Akhir 1448 H (TA 1447)`, `Muharram 1448 H (TA 1447)` dan `target_paket_matriks.berlaku_mulai` mengembalikan label yang sama.
- Uji: `npm run typecheck` hijau, `npm run build` berhasil (127 modul), `test_t7d_paket_alquran.py` **18/18**, `test_t8a_kalender.py` **49/49**, `check_repo_safety.py` lolos.
- **Produksi belum diterapkan** (masih **44** migrasi). Langkah berikutnya: `npm run qa:test` sampai hijau + sidik jari QA SAMA, lalu `apply_migrations.py --env prod`.

### T8a [1/2] BACKEND SELESAI (30 November 2026)

- Migrasi `supabase/migrations/20261130000042_t8a_kalender_bulan_berjalan.sql`, **commit `d30fb61` + push SEBELUM diterapkan ke database**, tercatat di `schema_migrations` → **42 migrasi**. Tabel **20**, fungsi **75**, policy **57**.
- **"Bulan berjalan" kini eksplisit** (keputusan Mudir): tabel baru `app_settings` (1 baris, `bulan_berjalan_month_id`, `updated_by`, `updated_at`) + RPC `set_bulan_berjalan(month_id)` (hanya Mudir/Admin, mengembalikan bulan berjalan + sebelumnya). Bukan lagi turunan `month_domain_settings`.
- `target_bulan_berjalan` dan `target_info_konfirmasi` kini membaca penanda `app_settings` (bukan bulan terbesar yang punya HE). Hasil **identik dengan semula** (Rabiul Akhir = bulan 7) sehingga tidak ada perubahan perilaku gating.
- **Kolom `keterangan`** ditambah ke `month_domain_settings` (HE kecil sah + alasan, mis. libur panjang). `simpan_hari_efektif` menerima `keterangan`.
- **`kunci_bulan` / `buka_kunci_bulan`**: Masul boleh **mengunci** domainnya sendiri; **hanya Mudir/Admin bisa membuka** (diaudit). Keduanya mengembalikan `jumlah_belum_lengkap` = jumlah halaqah aktif di domain yang masih punya ≥1 anggota aktif tanpa baris kehadiran bulan+domain itu.
- **`kalender_matriks`**: satu panggilan, 39 baris (bulan 0–12 × 3 domain), berisi HE, keterangan, status kunci, penanda `bulan_berjalan`, dan label tahun Hijriyah (bulan 1–3 = TA, 4–12 = TA+1, bulan 0 = "Data Awal (TA)"; diverifikasi cocok `hijri_months`: bulan 7 = Rabiul Akhir 1448 H).
- **Audit**: trigger baru `catat_perubahan_setelan` mencatat `app_settings` + `month_domain_settings` ke `change_log`; check `change_log.aksi` diperluas ke `('insert','update','delete')` (INSERT setelan tercatat `aksi='insert'`, `nilai_lama='{}'`). Semua fungsi baru **tanpa EXECUTE untuk `anon`/`PUBLIC`**, hanya `authenticated` (diverifikasi + uji positif).
- Keputusan kalender Mudir (bulan berjalan manual global, kunci per bulan/domain, bulan 0 tanpa HE, HE kecil sah + keterangan, label tahun, Wali ditunda) dicatat di **HANDOVER 3.6** dan **SPEC**.
- Uji baru `scripts/qa/test_t8a_kalender.py` **49/49**. E2E `test_t7c3_e2e.py` **33/33**. Uji lama tetap hijau: `regression_execute` 8/8, `rls_matrix` 94/97+3 SKIP, `test_targets_t7` 34/34, `test_t7c_target_tujuan` 48/48, `test_t7c_simpan_gabungan` 19/19, `test_t7d_paket_alquran` 18/18. `typecheck` + `build` hijau. Sidik jari **SAMA** (baseline T8a pasca-migrasi: **16.505 baris, 20 tabel**).
- **Catatan pemulihan:** satu uji E2E sempat dipaksa berhenti di tengah (`test_t7c3_e2e`), menyisakan 20 `progress_entries` + 6 `targets` pada halaqah uji "Level Dasar A" (wasilah). Dibersihkan, dan **3 target DUMMY seed** yang ikut tercecer oleh skrip pemulihan (bukan buatan E2E) **dikembalikan persis** dari catatan `change_log`; sidik jari kembali **SAMA**. Skrip pemulihan kasar itu tidak di-commit. E2E diulang bersih **33/33** + sidik jari SAMA.

### KOREKSI PRA-T8a selesai (30 November 2026)

- Pemeriksaan ulang semua `targets` Wasilah **di luar 25 DUMMY T7c** menemukan tepat **2 baris**, bukan 0. Keduanya identik dengan STATUS 2w butir 1c: Level 1A, Sirah, bulan 2/Dzul Qa'dah dan 3/Dzul Hijjah; status `disetujui`; pengaju/penyetuju `Ust. Masul Wasilah`; dibuat 29 Nov 07:50:19 dan 07:52:53 UTC; tanpa catatan. Butirnya: "Sirah Nabawiyah 1 - Pelajaran 2 : Sumur Zamzam" dan "Sirah Nabawiyah 1 - Pelajaran 3 : Abdullah Wafat".
- Ini target percobaan akun dummy yang sama dalam izin Mudir menghapus 10 baris. Skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql` hanya menghapus dua ID itu, idempoten, commit `e33259c` dan push dilakukan sebelum skrip dijalankan; trigger mencatat 2 DELETE di `change_log`.
- Verifikasi: target Wasilah non-DUMMY **0**; `targets` total **363** (Al Qur'an 327, Wasilah 25 DUMMY, Ghayah 11). Kedua ID tidak tersisa. Sidik jari awal koreksi 16.506; baseline baru **16.504 baris, 19 tabel** disimpan sebagai `/tmp/t8a_awal.json`. Klaim "dua Sirah tidak ditemukan" di catatan PRA-T8a sebelumnya adalah keliru dan kini dikoreksi. Tidak mulai T8.

### PRA-T8a SELESAI (30 November 2026): pembersihan targets percobaan yang disetujui Mudir

- Mudir mengizinkan penghapusan 10 baris yang dirangkum di `STATUS.md` 2w butir 1c. Pemeriksaan pertama menemukan 8: 6 Al Qur'an bulan 7 + 2 Wasilah Hisab Level 1A bulan 2–3. Pemeriksaan ulang koreksi menemukan 2 target Wasilah Sirah Level 1A bulan 2–3 yang identik dengan laporan 2w butir 1c; keduanya sebelumnya keliru dilaporkan tidak ada. Total 10 baris ditemukan dan dihapus.
- Skrip pertama `scripts/db/fixes/2026-11-30_pra_t8a_hapus_8_target_percobaan.sql` memuat hanya 8 UUID eksplisit; idempoten, setiap DELETE tercatat trigger `catat_perubahan_targets` di `change_log`. Skrip di-commit lebih dulu (`e734b64`), baru dijalankan.
- Koreksi 2 target Sirah: `scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql`, hanya dua ID eksplisit, idempoten; commit `e33259c` dan push sebelum eksekusi. 2 delete tambahan tercatat di `change_log`.
- Hasil final: `targets` 373→**363** (Al Qur'an 333→327, Wasilah 29→25 DUMMY, Ghayah 11); total 10 delete tercatat. Laporan Al Qur'an bulan 7 untuk Santriwan fulan 7 kembali ke Data Awal (Tilawah 18, Tahfidz 9, Kitabah 90). DUMMY Wasilah Hisab Level 1A bulan 1 kembali berlaku.
- Sidik jari awal sebelum pembersihan 16.514 (`/tmp/pra_t8a_awal.json`); setelah 8 hapus 16.506; **baseline T8a resmi kini 16.504 baris, 19 tabel** (`/tmp/t8a_awal.json`, ditulis ulang setelah koreksi 30 Nov). Pemeriksaan keamanan repo lolos; tidak ada uji tambahan karena tugas perbaikan data.
- STATUS 2y dan DATA-NOTES 0c berisi rincian koreksi. Tidak mulai T8.

### T7f SELESAI (30 November 2026): kegagalan uji pra-ada

- **24 baris `progress_entries` wasilah sisa** (Level 1A, Sirah & Hisab, bulan 1-2, akun uji `Ust. Masul Wasilah`, 29 Nov 07:50-07:52 UTC) sudah **terhapus 30 Nov 05:30 UTC** oleh aktor `mudir`, tercatat di `change_log`. Rekonsiliasi: "30 baris" = 24 pra-ada + 6 baris yang baru ditulis uji saat itu; uji lama membandingkan jumlah baris **domain** (30) dengan jumlah **anggota halaqah** (6).
- **10 baris `targets` sisa** (363 → 373): 6 Al Qur'an (bulan 7, akun `Ust. Fulan 1`) + 4 Wasilah (Level 1A, Sirah & Hisab, bulan 2-3, akun `Ust. Masul Wasilah`). **Belum dihapus — menunggu persetujuan Mudir.**
- **HTTP 400 `wasilah_simpan_gabungan` = penolakan SAH (bukan bug)**: pesan `Target bulan depan belum diisi untuk mata pelajaran: Sirah (kecuali yang sudah tuntas atau sudah punya target).` karena uji mengisi capaian saja tanpa butir target bulan depan pada pasangan yang belum punya target. Skenario wajib terbukti OK (savepoint, tanpa menulis): simpan pertama capaian+target; simpan ulang tanpa target (koreksi capaian); simpan ulang ganti butir target. **Tanpa migrasi.**
- **Ketahanan uji**: `test_t6b_e2e.py` kini memilih **halaqah x bulan kosong** lewat UI dan menghitung per halaqah+bulan (**16/16**); `test_t6d2_e2e_masul.py` mengisi target saat simpan pertama, menguji koreksi capaian, dan memulihkan **`targets`** juga (**18/18**) — ini menutup sumber drift 363 → 373; `test_t7c3_e2e.py` **33/33** (berbasis cermin database).
- **Sisa 8 baris uji milik sesi ini** (1 capaian + 7 kehadiran, akun dummy `Ust. Masul Al Quran 1`, 30 Nov 05:39 UTC, dari satu kali uji yang dipaksa berhenti) **dihapus** lewat `scripts/db/fixes/2026-11-30_t7f_bersihkan_sisa_uji_masul.sql` (commit lebih dulu), sidik jari kembali **SAMA**.
- **Usulan DB QA terpisah** (menunggu keputusan Mudir): proyek Supabase kedua khusus QA agar uji menulis tidak menyentuh produksi.

### T7e SELESAI (30 November 2026): tampilan kecil

- **Urutan header** setiap halaman bertab: **tab domain → judul → teks pengantar → kotak "data belum lengkap"**. Tab dipindah ke atas judul di `CapaianPage.tsx` dan `TargetPage.tsx`; kotak diletakkan sebagai elemen pertama konten di `TabelCapaian.tsx`, `InputAlQuranPage.tsx`, `InputWasilahPage.tsx`, `AlquranPaketPage.tsx`, `TargetDomainPage.tsx`.
- **Judul Input dinamis** per domain di `InputPage.tsx`: "Input Al Qur'an" / "Input Ilmu Wasilah" / "Input Ilmu Ghayah" (+ teks pengantar per domain). Judul duplikat lama di halaman Input domain dihapus. Capaian/Target tetap.
- **Teks usang** ("belum dibuat", "di T8/T10", "menyusul") dibersihkan dari UI.
- **`KotakBelumLengkap`**: **accordion TERTUTUP** default; buka via klik/`Enter` dengan `aria-expanded` + `aria-controls="kotak-belum-lengkap-isi"`. Lencana: **amber "⚠ Data belum lengkap — N hal"** (N = jumlah butir) atau **hijau "✓ Lengkap"**. Terbuka: butir per jenis + jumlah + daftar. Tampil di Capaian/Input/Target, ketiga domain. `bulanId` opsional (Capaian/Target memakai RPC `target_bulan_berjalan`). Jangkauan bulan 1 s.d. bulan berjalan. Hak/aturan tidak berubah; respons usang diabaikan.
- **Tanpa RPC/migrasi baru** (penyimpangan disengaja): lencana + rincian dari **satu** pemuatan asinkron yang sudah ada, jadi angka lencana dijamin sama dengan daftar. Judul siap < 0,3 s; lencana ±1,4-2,1 s.
- **Bug diperbaiki**: `KotakBelumLengkap` mengirim `bulanId` ke `target_belum_domain` padahal harus `bulanEfektif`.
- **Uji**: `test_t7e_ui.py` **35/35** (urutan, judul dinamis, teks usang hilang, tertutup→buka + `aria-expanded`, warna/ikon/angka kekurangan vs lengkap, angka lencana = jumlah daftar, 360 & 1280 px, konsol bersih); `test_t7_target_ui.py` **38/38**, `test_t7c3_e2e.py` **33/33**, `test_t7d_paket_ui_e2e.py` **13/13**, `test_t6d_tab_capaian` 28/28, `test_input_dropdown_e2e` 10/10, `test_t6e_e2e_hapus` 16/16, `test_t7c3_form_e2e` 4/4. Sidik jari **SAMA** (16.538 baris).
- **Sisa GAGAL pra-ada (bukan T7e) — SELESAI diselidiki di T7f (30 Nov 2026)**: `test_t6b_e2e.py` 11/14 (baris `progress_entries` wasilah sisa 24 baris) dan simpan Masul Wasilah/Ghayah **HTTP 400** (`test_t6d2_e2e_masul.py`). Kesimpulan: bukan bug — 400 = penolakan sah "target bulan depan belum diisi", dan 24 baris sisa sudah terpulihkan. Uji kini hijau: `t6b` 16/16, `t6d2` 18/18, `t7c3` 33/33. **Sisa kerja: 10 baris `targets` pra-ada menunggu persetujuan Mudir untuk dihapus.**
- **Drift pra-ada**: `progress_entries` 2.036→2.060 dan `targets` 363→373 vs baseline T7d (16.504→16.538 baris). Sisa debug T7e sudah dihapus. (Catatan: angka 16.504 di sini adalah baseline T7d lama, bukan baseline T8a baru.)
- **Smoke produksi (30 Nov 2026)**: `smoke_e2e.py` membuka accordion sebelum mencari "belum punya halaqah" → **42/42 PASS** terhadap `https://kusafa-app.vercel.app` (baca saja, 7 role); `docs/qa/smoke_e2e_2026-11-30_prod.json`.

### Yang sudah jalan (jangan diulang)

- **T7d [1/2] BACKEND SELESAI (29 November 2026)** — migrasi `000038` + `000039`, tercatat di `supabase_migrations` (kini **39**):
  - `targets.pengajuan_id uuid` (NULL baris lama); backfill deterministik per (santri, bulan, status, dibuat) → **327 baris Al Qur'an jadi 109 paket**; index `targets_pengajuan_idx` + `targets_santri_bulan_status_idx`.
  - RPC tulis paket: `ajukan_target_paket` (atomik; hanya bidang terisi jadi baris, kosong = tidak berubah; minimal satu bidang; pengampu→`diajukan`, Masul Al Quran/Mudir/Admin→`disetujui`; bulan lewat/terkunci hanya Mudir/Admin + konfirmasi; paket baru menggantikan yang masih `diajukan`), `setujui_paket`, `tolak_paket` (alasan wajib), `batalkan_paket` (pengaju, `diajukan` saja), `ajukan_target_massal_alquran_paket` (satu paket/santri, bisa kecualikan), `setujui_semua_alquran_halaqah`.
  - RPC baca `target_paket_matriks(halaqah, bulan)` → satu baris per santri (nilai berlaku per bidang ≤ bulan, nilai menunggu, berlaku_mulai, status ringkas, pengaju/penyetuju). Satu query + agregat `FILTER`; **0,07 s**, tanpa fungsi per baris.
  - Helper `santri_halaqah_alquran` + `pengampu_halaqah_alquran`. `v_monthly_report` Al Qur'an **identik** (view tak merujuk `pengajuan_id`). Uji `test_t7d_paket_alquran.py` **18/18**, sidik jari **SAMA**.

### Yang belum

- **T7d [2/2] UI SELESAI (29 November 2026)**: halaman `/target/alquran` **SATU baris per santri** (tiga bidang = satu paket) membaca RPC `target_paket_matriks`; kolom Tilawah/Tahfidz/Kitabah (sel kosong = "–"; nilai menunggu tampil "berlaku → menunggu"), Berlaku mulai, Status, Pengaju/penyetuju, Aksi. Form ajukan paket (3 isian angka, kosong = tidak berubah, tolak 0/negatif), massal per halaqah + kecualikan santri, setujui/tolak (alasan wajib, tampil ke pengaju)/batalkan (pengaju, `diajukan`) per paket, **"Setujui semua target halaqah ini"**. Notifikasi (`KotakBelumLengkap`) menghitung **per PAKET** (satu per santri) untuk Masul Al Quran/Mudir/Admin; Wasilah/Ghayah tidak berubah. Tab Wasilah/Ghayah (`TargetDomainPage.tsx`/`FormTarget.tsx`) **tidak disentuh**. Riwayat per santri dikelompokkan per bidang dan per paket. Semua tulis lewat RPC yang sudah ada; tidak ada aturan baru di React. E2E `test_t7d_paket_ui_e2e.py` **11/11** (tulis lewat UI, per role, 360/1280 px), sidik jari **SAMA**.
- **Wasilah/Ghayah** (T7c) tidak berubah pada sesi ini.

- Skema target T7: `targets` + `alasan_tolak`, `rejected_by/at`, `entered_by/at`, `updated_by/at`; enum `target_status` termasuk `dibatalkan`.
- RPC T7: `ajukan_target`, `setujui_target`, `tolak_target`, `ubah_target`, `ajukan_target_massal_alquran`, `riwayat_target`, `batalkan_target`, helper `target_*`.
- Tulis langsung `targets` ditutup: policy INSERT/UPDATE/DELETE dihapus, privilege tulis dicabut dari `anon`/`authenticated`; hanya SELECT untuk staf. Semua perubahan lewat RPC.
- Trigger audit `catat_jejak_targets` dan `catat_perubahan_targets`; UPDATE/DELETE `targets` tercatat di `change_log`.
- View `v_monthly_report` (kasus f, bulan 0 NULL, individu didahulukan, tiebreak deterministik); Al Qur'an: `target_monthly` = jumlah x Hadir.
- UI `/target` (T7 [2/2]): daftar + saringan Tahun/Bulan terpisah, halaqah, mapel, status; form ajukan/ubah termasuk massal Al Qur'an; setujui/tolak (alasan wajib)/batalkan; riwayat; konfirmasi bulan lewat/terkunci (hanya Mudir/Admin).
- Notifikasi target di kotak "Data belum lengkap"; kolom target di laporan (kosong `–`, 0 tetap `0`).
- **T7c [1/3] (26 November 2026)**: kolom `targets.target_item_id` (FK `curriculum_items`), `amount` kosong untuk Wasilah/Ghayah, constraint `targets_bentuk_check`, unique index `targets_satu_diajukan_uk`, trigger `target_validasi_butir` (butir milik buku mapel itu dan aktif), `setujui_target_halaqah` (bulk per halaqah x bulan), alur "pengajuan baru menggantikan yang masih `diajukan`", parameter butir `DEFAULT NULL` (panggilan lama Al Qur'an tetap jalan), `riwayat_target` menyertakan butir & buku, `REVOKE EXECUTE` PUBLIC + anon untuk 15 fungsi target.
- DUMMY Wasilah 25 + Ghayah 11 bentuk baru (butir, tanpa amount); 36 baris bentuk lama sudah dihapus; skrip idempoten di `scripts/db/fixes/`.
- **T7c [2/3] BACKEND (27 November 2026)** — migrasi `000033`-`000035`, tercatat di `supabase_migrations` (kini **35**):
  - `halaqah_mapel_aktif(halaqah, bulan)`: **satu-satunya sumber mapel aktif** (kini = `halaqah_subjects`; T8 tinggal menambah masa berlaku di dalam fungsi). Dipakai di `wasilah_input_boot` & `wasilah_input_form`.
  - `bulan_berikutnya(bulan)`: bulan setelah bulan terpilih (menurut `v_months_ordered`); NULL bila bulan terakhir.
  - Helper tuntas: `mapel_butir_terakhir(subject)`, `mapel_tuntas(halaqah,subject,bulan)`, `halaqah_tanpa_mapel(halaqah)` (Level 6), `halaqah_status_tuntas(halaqah,bulan)` (data untuk notifikasi Masul).
  - **RPC `wasilah_simpan_gabungan(halaqah, bulan, capaian, target, konfirmasi)`**: capaian bulan ini (alur T6b, disalin ke anggota) + target bulan depan dalam **satu transaksi**. Menolak bila ada mapel aktif (yang boleh ditulis pemanggil) tanpa target, **kecuali tuntas**; bila tidak ada bulan berikutnya, target tidak diminta. Pengampu → target `diajukan`; Masul domain/Mudir/Admin → `disetujui` (lewat `wasilah_target_bulan_depan`, SECURITY DEFINER). Target di bawah capaian diterima dan dilaporkan di `di_bawah_capaian`. Level 6 = "Tuntas, belum ada pelajaran lanjutan", tidak menulis.
  - **`v_monthly_report` Wasilah/Ghayah** kini punya kolom `target_item_id, target_label, target_pos, target_tercapai, target_kurang, target_status` (`'Tercapai'` / `'Kurang N butir'`, lintas buku lewat `item_position`; NULL bila tak ada target). Kolom lama + Al Qur'an **identik** (bukti: hash baris Al Qur'an tak berubah).
- **T7c [3/3] form UI (27 November 2026, migrasi `000036`)**: form Input Wasilah/Ghayah memilih **butir tujuan akhir** lewat `DropdownCari` (label "Mapel · Buku - nomor"), mengirim `wasilah_simpan_gabungan` (capaian bulan ini + target bulan depan, satu transaksi). Kewajiban target = **keputusan ⓐ**: wajib untuk mapel yang **capaiannya disimpan**, dilewati bila **tuntas** atau sudah ada target hidup bulan berikutnya. Peringatan + centang konfirmasi bila target **di bawah capaian** (pengulangan). "Tuntas, target tidak wajib" di butir terakhir; Level 6 "Tuntas, belum ada pelajaran lanjutan". **Jalur simpan lama `wasilah_input_save` ditutup** (melempar galat jelas). Banner sukses dipindah ke induk (`InputWasilahPage`) agar tetap tampil setelah form dimuat ulang. Bukti: `test_t7c_form_e2e.py` 4/4, sidik jari SAMA.

### Yang belum

- **T7c [3b] SELESAI (28 November 2026)** — tab `/target` Wasilah/Ghayah satu baris per halaqah (kolom mapel aktif bulan itu = label butir target), "Setujui semua target halaqah ini" (RPC `setujui_target_halaqah`) untuk Masul domain/Mudir/Admin, tolak beralasan wajib, bulan terkunci/lewat hanya Mudir/Admin + dialog konfirmasi eksplisit, `FormTarget` Ubah memakai `DropdownCari` (butir mapel itu). Tabel Capaian menampilkan `target_label` + "Tercapai"/"Kurang N butir"/"–". HP 360 px = kartu per halaqah tanpa geser samping. Bukti: `test_t7c3_e2e.py` 24/24, sidik jari SAMA.
- **T7c [3c] SELESAI (29 November 2026)** — notifikasi "belum punya target" per role. Temuan 25-vs-24 **terpecah menjadi dua penyebab nyata**: (1) **sisi uji** — `buka_target_wasilah()` memeriksa `#input-wasilah-bulan` segera setelah `load`; bila React belum me-mount, `count()` = 0 dan pemilihan bulan 6 **dilewati diam-diam** → kotak memakai bulan default 7 (menghitung "belum" untuk bulan 8 = **25**) vs cermin bulan 6 (**24**). Kini `wait_for_selector` sebelum memilih. (2) **sisi database** — setelah pemilihan benar, RPC bulan 6 gagal **HTTP 500 `57014 canceling statement due to statement timeout`** (batas `authenticated` 8 dtk): policy tulis `for all` ikut dievaluasi untuk SELECT (`can_manage(domain_of_book(...))` per baris) dan `is_staff()` dipanggil per baris (terukur: `count(*) curriculum_items` 3,48 s, `mapel_tuntas` 25× 3,63 s, RPC 3,56 s). Diperbaiki migrasi `000037` → RPC **0,11-0,14 s**. Bukti: `test_t7c3_e2e.py` **33/33 LULUS**, sidik jari SAMA; smoke produksi **42/42**. Rincian: `STATUS.md` bagian 2s.
- **T8 belum dimulai** (menunggu perintah): kurikulum, halaqah, santri, kalender, Hari Efektif & kunci bulan, pergantian mapel halaqah, notifikasi kekurangan target bulan depan.
- 3 sel matriks RLS masih SKIP (profil `wali`, target `diajukan` sebagai data tetap).
- Usulan proyek Supabase QA terpisah belum dibuat (T9/T10).

### Bug/error yang diketahui

1. **1 baris target Al Qur'an sisa uji T7 [2/2]** (Tahfidz, Santriwan fulan 26, Rabiul Akhir, amount 2, 26 Nov 09:27 UTC) — **SELESAI dihapus 27 Nov 2026** (percobaan Mudir). Skrip `scripts/db/fixes/2026-11-27_hapus_target_percobaan_r5.sql`; target Al Qur'an 328→327, sidik jari hanya `targets` -1, tercatat `change_log`. Lihat `DATA-NOTES.md` 0b.
2. **`test_t6e_hapus_capaian.py` butuh baris capaian bulan 8.** — **SELESAI diperbaiki & dijalankan 27 Nov 2026: 35/35 LULUS, sidik jari SAMA.** Uji kini membuat SATU baris capaian bulan 8 sementara untuk santri+mapel yang sama (yang punya capaian bulan 6 & 7), membersihkannya di blok `finally` dengan `session_replication_role = replica` agar tidak menulis `change_log`; tidak ada baris yang tertinggal.
3. **3 sel matriks RLS SKIP:** profil `wali` belum ada dan tidak ada target `diajukan` di data dummy.
4. **`change_log`** append-only; sekarang **367** baris (bertambah karena uji yang menulis + R5), baris lama utuh.
5. **Skrip `2026-11-26_t7b_target_dummy_wasilah_ghayah.sql` usang** (DUMMY bentuk lama). Berkop peringatan "JANGAN dijalankan lagi"; database otomatis menolak bentuk `amount`.
6. **Capaian Wasilah/Ghayah = 0 baris memang benar**: Excel tidak punya kolom capaian (lihat `docs/DATA-NOTES.md` bagian 12). Capaian asli diinput lewat aplikasi.
7. **Smoke produksi setelah pergantian skema belum dijalankan** — **SELESAI 27 Nov 2026: 42/42 PASS (baca saja)** pada `https://kusafa-app.vercel.app`, setelah skema T7c. Laporan `docs/qa/smoke_e2e_2026-11-27_prod.json`.
8. **Skrip hapus DUMMY lama pernah berbahaya** (`like 'DUMMY%'` ikut menghapus DUMMY baru). Sudah dipersempit dan diuji; jangan mengembalikan pola lama.
9. **E2E T7c [3c] menggantung di langkah 13b (notifikasi)** — 28 Nov 2026, dua kali (putaran pertama & putaran ulang). Putaran ulang 21:43-21:54 WIB: langkah 1-12 hijau/lancar (`desktop_target.png` 21:44:40 … `mobile_capaian_360.png` 21:45:38), lalu **8 menit tanpa kemajuan** di 13b; dipaksa berhenti pada batas 10 menit. **Akibat**: blok `finally` (pemulihan) tidak sempat jalan → sisa **20 baris `progress_entries` + 5 baris `targets`** di halaqah "Level Dasar A". **Sudah dipulihkan** dengan `scripts/qa/pulihkan_t7c3c.py` (hanya menghapus baris milik uji; memakai `pulihkan_data.pulihkan`), sidik jari kembali **SAMA (16.504 baris)**. **Perbaikan `serve_dist.py`**: menelan `BrokenPipeError`/`ConnectionResetError` dari koneksi yang ditutup browser agar log bersih (itu normal). **Penyebab menggantung 13b belum ditemukan** — bukan `tunggu_notifikasi_selesai`/loop 25 dtk yang berbatas waktu; perlu dicurigai panggilan `target_belum_domain` yang lambat/menggantung atau polling notifikasi. Lanjutkan di sesi baru.

### Langkah berikutnya (berurutan)

0. **BUTIR 2 LANGKAH 0 & 3 SELESAI (3 Desember 2026, malam) — MENUNGGU IZIN MUDIR untuk menerapkan.**
   - Skrip pembersihan residu uji 3 Des disusun + pratinjau LULUS (16.505/19 tabel data COCOK baseline;
     ROLLBACK → produksi tetap 16.530/20, `change_log` 3.999/5595). Produksi **belum** dibersihkan.
   - Berkas: `scripts/db/fixes/2026-12-03_t8a_bersihkan_residu_produksi.py` (+ kebalikan
     `..._kembalikan_residu_produksi.py`). Guard `--ya-saya-yakin-prod`; `--terapkan` untuk commit.
   - **Langkah berikut:** Mudir meninjau daftar ID (di dalam skrip) + memastikan **backup/PITR** di
     Dashboard Supabase (tidak bisa dipastikan dari sini), lalu memberi izin. Sesudah izin:
     `python ...bersihkan... --ya-saya-yakin-prod --terapkan` lalu sidik jari banding baseline.
   - Rincian: STATUS **2aj**. Jangan menerapkan tanpa izin. Jangan lanjut pekerjaan 1 atau T8b di sesi ini.

0a. **T8a [2a-1] SELESAI (1 Desember 2026): terapkan 000043-000044 ke produksi + kebersihan keluaran uji.**
    - **Keputusan Mudir butir A = (a) TERIMA.** Bukti ROLLBACK dulu: selisih ACL produksi **tepat 24** = 1 table
      grant + 23 column grant, **semuanya `anon` SELECT `targets`** (`scripts/qa/acl_diff_rollback.py`).
    - Diterapkan `apply_migrations.py --env prod` (berkas sudah di-commit `3256d18`+`c30352b`): **44** migrasi.
    - Verifikasi: anon REST `targets` -> **401/42501** (dulu 200 + `[]`); guard **A3** baru (`regression_execute.py`)
      menegaskan `has_table_privilege('anon', ...)=false` untuk `change_log`/`app_settings`/`targets` -> **11/11**;
      `rls_matrix` **94/97 OK/3 SKIP/0 GAGAL**; smoke produksi **42/42**; hak tabel/kolom `anon`+`authenticated`
      QA vs produksi **SAMA**; sidik jari produksi **SAMA** (16.505/20). Bukti: `docs/qa/t8a/BUKTI.md`.
    - **Butir B:** keluaran uji -> `qa-output/` (gitignored); 50 berkas keluaran lama di `docs/qa/` **dilepas dari
      pelacakan**; **8 tangkapan layar bukti dipertahankan** (`docs/qa/t7/desktop_08_notifikasi_target.png`,
      `docs/qa/t7c3/desktop_notif_{admin,masul_wasilah,mudir,tuntas_1280}.png`, `.../mobile_notif_{admin,
      masul_wasilah,mudir}.png`); 3 JSON `*_2026-12-01.json` untracked dihapus; suite tidak lagi mengotori Git
      (subset uji ulang: status tidak berubah). Pembersih residu hanya QA (`tolak_prod`).
    - **A2 (hanya mendata):** 21 objek `public` masih memberi `anon` GRANT ALL; sequence `change_log_id_seq`
      USAGE; default privilege tabel baru memberi `anon` ALL. Usulan (cabut semua hak anon + `ALTER DEFAULT
      PRIVILEGES`, uji di QA dulu) ditulis sebagai keputusan untuk Mudir - STATUS bagian 2ac. **Belum dikerjakan.**
    - Sidik jari akhir: produksi **SAMA** (16.505/20). QA **16.505/20** (SAMA, setara produksi).
0a2. **T8a [2a-2] SELESAI**: label bulan (migrasi `000045`), QA hijau, produksi menyusul di 0a3.
0a3. **T8a [2a-5] SELESAI (1 Desember 2026): diagnosis `test_t7c3_e2e` + suite penuh QA + produksi 46 migrasi.**
    - **Diagnosis berbukti**: penyebab = **residu 5 baris `targets` Wasilah** dari putaran E2E yang berhenti keras
      (satu `disetujui`). Gejala: simpan gabungan ditolak **HTTP 400 P0001** "Target bulan depan sudah disetujui…";
      langkah 2 `baris=0`, 13h gagal. **Bukan** 000045, **bukan** 000046 (diuji dengan GRANT anon dipulihkan
      sementara: hasil tetap LULUS), **bukan** selektor bulan (log memilih label tepat).
    - **Perbaikan**: `bersihkan_residu_qa.py` menghapus target Wasilah/Ghayah non-DUMMY (QA saja, idempoten);
      skrip bukti `scripts/db/fixes/2026-12-02_t7c3_qa_hapus_sisa_target_uji.sql`; pemilihan bulan di 5 berkas uji
      diperketat ke **label penuh ber-anchor**. `test_t6a_tabel` menegaskan anon **ditolak GRANT**.
    - **QA**: suite penuh **20/20 LULUS + 1 DITUNDA**, sidik jari QA **SAMA**; `typecheck`/`build` hijau.
    - **Produksi**: `000045` lalu `000046` lewat `apply_migrations.py --env prod` → **46 = 46**; bukti ROLLBACK
      000045 = hanya definisi `target_paket_matriks`; 000046 = 147 table + 752 column + 1 sequence grant hilang,
      **semuanya `anon`**, objek tetap. Verifikasi: anon REST **401/42501**, hak `anon`+`authenticated` QA=produksi,
      smoke baca **42/42**, guard A3 **10/10**, sidik jari produksi **SAMA** (16.505/20).
    - **Rencana mundur 000046** (belum dijalankan) ada di STATUS 2ad: GRANT ulang anon + default privilege,
      lalu `rls_matrix` + smoke baca.
0a4. **T8a [2b-1] SELESAI (2 Desember 2026): layar Pengaturan kalender.** Lihat bagian 2 di atas untuk
    rincian (hak per role, kartu bulan berjalan, daftar bulan 0–12, dialog HE/kunci/ganti bulan, tautan kotak
    "Data belum lengkap", 360/1280 px). **Tanpa migrasi baru.** E2E `test_t8a_ui.py` **36/36**, `test_t8a_kalender`
    **49/49**, suite QA **21/21 LULUS + 1 DITUNDA**, sidik jari QA **SAMA**, sidik jari produksi **SAMA**,
    8 tangkapan layar `docs/qa/t8a/`. Commit + push, Vercel deploy, lalu smoke produksi baca saja.
0a5. **T7h SELESAI (2 Desember 2026): simpan gabungan saat target sudah disetujui, di QA dan produksi.**
0a6. **T8a [2b-2] SELESAI di QA (3 Desember 2026): tanggal Hijriah header + pengingat pergantian bulan.**
    Tanpa migrasi; `test_t8a_pengingat.py` **44/44**; suite QA **23/23 LULUS**; sidik jari QA **SAMA**.
    **Produksi SELESAI:** commit `3ada2b0` + push; Vercel bundel `index-BYORANY6.js` md5 identik
    (`d8830d4d...`); `schema_migrations` tetap **47**; smoke baca saja **42/42**; sidik jari produksi
    **SAMA**. **BERIKUTNYA: T8b.** Jangan mulai T8b di sesi ini (perintah Mudir).
0. **T7g SELESAI (LANGKAH 0-7): 1 Desember 2026.** LANGKAH 0b/1/2/4 = pelari uji QA + guard produksi +
   aturan AGENTS.md + `docs/DEPLOY.md` (rincian STATUS bagian 2ab). LANGKAH 5 = **suite penuh di QA: 16/21
   LULUS**, sidik jari QA SAMA, sidik jari PRODUKSI SAMA; 4 kegagalan diperbaiki (kebersihan data + hak GRANT
   lewat migrasi `000043`+`000044`, QA kini **44 migrasi**). LANGKAH 6 = dokumen diperbarui.
   **1 DITUNDA: `test_t7_target_tulis.py`** = ketidakcocokan uji-vs-aplikasi **pra-ada sejak T7d** (uji
   menggerakkan form target per-mapel Al Qur'an yang sudah diganti halaman paket `FormTargetPaket`); butuh
   keputusan Mudir (tulis ulang ke alur paket / arahkan ke Wasilah-Ghayah / pensiunkan). Rincian STATUS 2ab.
   **Berikutnya: T8a [2/2] UI** — layar Admin/Mudir untuk kalender/Hari Efektif/keterangan/kunci bulan/
   penanda bulan berjalan (diuji di QA sesuai T7g).
0b. **T8a [1/2] BACKEND SELESAI** (30 November 2026): migrasi `000042` tercatat (42 total), uji `test_t8a_kalender.py` 49/49, E2E `test_t7c3_e2e.py` 33/33, seluruh uji lama hijau, sidik jari SAMA (20 tabel, 16.505 baris). **Langkah berikutnya: T8a [2/2] UI** — layar Admin/Mudir untuk kalender/Hari Efektif/keterangan/kunci bulan/penanda bulan berjalan (diuji di QA sesuai T7g).
1. **T7d [1/2] BACKEND SELESAI** (29 November 2026): migrasi `000038` + `000039` tercatat (39 total), uji 18/18, sidik jari SAMA, `v_monthly_report` Al Qur'an identik. Tidak ada pertanyaan terbuka.
2. **T7d [2/2] UI SELESAI** (29 November 2026): halaman `/target/alquran` satu baris per santri + notifikasi per paket; migrasi `000041` (kembalikan GRANT/REVOKE `target_paket_matriks`, tercatat → **41 total**); E2E `test_t7d_paket_ui_e2e.py` 11/11, `test_t7_target_ui.py` 37/37; seluruh rangkaian uji lama tetap hijau (t7d 18/18, targets_t7 34/34, t7c3_e2e 33/33, t7c3_form 4/4, t7c_simpan 19/19, t7c_kewajiban 13/13, t7c_target_tujuan 48/48, regression 8/8, rls 94/97+3 SKIP); sidik jari **SAMA**.
3. **T8 LANGKAH 0 SELESAI (29 November 2026, perencanaan saja: tanpa kode, migrasi, atau perubahan data). Menunggu jawaban Mudir.** Rencana, temuan, dan pertanyaan di bawah.

#### Rencana T8 (maks 25 baris; ukuran K=kecil, S=sedang, B=besar)

1. **T8a Kalender + Hari Efektif + kunci bulan + "bulan berjalan" (S) — [1/2] BACKEND + [2b-1] LAYAR SELESAI; [2b-2] pengingat berikutnya.** Layar `/pengaturan/kalender/<domain>` sudah ada (T8a [2b-1], 2 Desember 2026): isi HE per bulan per domain + **keterangan**, kunci/buka kunci, tandai **bulan berjalan eksplisit**, tautan dari kotak "Data belum lengkap". Backend migrasi `000042`: `app_settings` + `set_bulan_berjalan`, kolom `keterangan`, `kunci_bulan`/`buka_kunci_bulan`, `kalender_matriks`, audit `catat_perubahan_setelan`. Belum: **pengingat pergantian bulan + tautan** (T8a [2b-2]); pengisian HE bulan 8-12 + bulan 0 oleh Mudir lewat layar itu (bukan data dummy) menunggu tindakan Mudir.
2. **T8b Halaqah (B)**. Anggota + **pindah santri** (tanggal efektif), pengampu per mapel (hari/sesi), **masa berlaku mapel** + alur **usulan pengampu lalu penetapan Masul** ("berlaku mulai bulan X", riwayat tetap, satu halaqah pindah serentak), status **Tuntas**. Alasan: `halaqah_mapel_aktif` sumber tunggal input/target/laporan. DB sudah ada: `halaqah_members(joined_on, left_on)`, `halaqah_subjects(halaqah_id, subject_id)`, `halaqah_mapel_aktif(p_bulan)` (parameter sudah ada, masih diabaikan). Belum: kolom masa berlaku, tempat usulan/penetapan, layar.
3. **T8c Santri + tahun ajaran (S)**. Kelola santri, pindah kelompok, tambah tahun ajaran `create_academic_year` (posisi lanjut), HE khusus santri (`attendance.effective_days_override`). DB sudah ada: RPC `create_academic_year`, kolom override (dipakai 24 santri baru). Belum: layar.
4. **T8d Kurikulum (B)**. Bidang/buku/item (tambah/ubah/urut/nonaktif), `resequence_subject` (Wasilah/Ghayah) dan `reorder_items`, kolom `value` Al Qur'an, peringatan selisih lama + catat `change_log`. DB sudah ada: tabel + fungsi. Belum: layar.
5. **T8e Akun dan role (S)**. Kelola pengguna (butuh `service_role`), role **wali** (kapan aktif), aktif/nonaktif akun. DB sudah ada: `profiles.role`. Belum: layar; akun kini dibuat skrip lokal `create_auth_users.py`.

Alasan urutan: (a) kalender dulu karena "bulan berjalan/terkunci" menjaga semua fitur; (b) halaqah-mapel sesudahnya karena menjadi sumber mapel aktif; (c) santri/tahun ajaran; (d) kurikulum; (e) akun. Kurikulum dan akun tidak memblokir data, jadi paling akhir.

#### Temuan pemeriksaan data (29 November 2026, bukan tebakan)

- **Bulan berjalan.** `target_bulan_berjalan` dan `target_info_konfirmasi` mengambil **bulan terbesar yang punya baris `month_domain_settings`** (bukan kalender nyata). Saat ini hanya bulan 1-7 terisi, sehingga aplikasi menganggap **Rabiul Akhir (7)**, padahal tanggal nyata 29 Nov 2026 kira-kira **Jumadal Akhir 1448 (bulan 9)**. Jika T8 mengisi HE 8-12, "bulan berjalan" akan **melompat ke Ramadhan (12)** dan bulan 1-11 langsung jadi "lewat". Karena itu **wajib penanda eksplisit**.
- **Kunci bulan.** `is_locked` sudah ada dan semua `false`. Terkunci = dicentang manual per domain/bulan; "lewat" = `month_no < bulan berjalan`.
- **Hari Efektif.** Hanya bulan 1-7 untuk 3 domain; **bulan 8-12 dan bulan 0 kosong**; **tidak ada kolom keterangan**. HE khusus santri lewat `attendance.effective_days_override` (24 baris, santri baru).
- **Mapel halaqah.** `halaqah_subjects` hanya (halaqah_id, subject_id) tanpa masa berlaku. `halaqah_mapel_aktif(p_bulan)` sudah punya parameter bulan tetapi **masih diabaikan**, jadi siap dipakai T8.
- **Pindah santri.** `halaqah_members` punya `joined_on/left_on`; saat ini **0 pindahan**. Menutup `left_on` mengakhiri keanggotaan; capaian/target lama tetap milik halaqah lama; bulan berjalan sesudah tanggal efektif ikut halaqah baru.
- **Akun.** Dibuat `scripts/seed/create_auth_users.py` lewat Admin API + `service_role` lokal. Opsi: (1) **Edge Function** Supabase (aman, kunci tetap di server Supabase, tetap jalan dari cPanel, usaha sedang) **usul**; (2) Vercel serverless (aman tetapi **mengikat Vercel**, melanggar syarat pindah cPanel); (3) skrip admin lokal (sudah ada, aman, tetapi butuh operator dengan kunci).
- **Kinerja RLS.** Policy memakai `is_staff()` per baris pada `progress_entries` (2.060 baris), `attendance` (2.104), `targets` (373), `halaqah_members`, `monthly_notes`, `subjects`; `curriculum_items` 10.954. Risiko sama seperti migrasi `000037`. Usul uji volume di T9.
- **Regresi hak `000041`.** Penyebabnya migrasi `000040` **DROP lalu CREATE** fungsi (tipe balik berubah); fungsi baru otomatis mendapat **EXECUTE ke PUBLIC** (hak bawaan), jadi bukan "REVOKE terlalu luas". Risiko berulang setiap DROP+CREATE. Usul uji **positif**: `authenticated` punya EXECUTE pada daftar RPC yang dipakai frontend, **plus** uji pencegah: tidak ada RPC sensitif yang ter-GRANT ke PUBLIC/anon.

#### Pertanyaan untuk Mudir (maks 12, dengan usulan jawaban)

1. "Bulan berjalan" ditetapkan **manual** oleh Admin/Mudir, atau otomatis mengikuti kalender? *Usul: manual per domain.*
2. Kapan Admin mengubahnya: awal bulan baru, atau setelah capaian bulan lalu selesai? *Usul: awal bulan baru.*
3. "Terkunci" otomatis saat ganti bulan, atau tetap dicentang manual? *Usul: manual, bisa dibuka untuk koreksi.*
4. HE **Data Awal (bulan 0)** juga diisi? *Usul: ya, sekali.*
5. Satu halaqah boleh punya **lebih dari satu mapel aktif per bidang** pada bulan yang sama? *Usul: hanya satu per bidang per bulan.*
6. Alur mapel: ada tombol **Usulkan** (pengampu) lalu **Setujui** (Masul), atau Masul menetapkan langsung? *Usul: usul lalu setujui; mapel lama tetap sampai disetujui.*
7. Pindah santri: capaian/target bulan **lalu** ikut pindah atau tetap di halaqah lama? *Usul: tetap di halaqah lama; yang baru ikut halaqah baru.*
8. Pembuatan akun: cukup skrip admin, atau perlu **layar kelola pengguna** di aplikasi? *Usul: layar + fungsi server aman; skrip sebagai cadangan.*
9. Kapan role **wali** aktif dan boleh apa? *Usul: setelah T8c; hanya melihat anaknya.*
10. Siapa boleh ubah/nonaktifkan item kurikulum: Mudir/Admin saja, atau juga Masul domain? *Usul: Mudir/Admin penuh; Masul pada domainnya.*
11. Menyisipkan item mengubah selisih lama: cukup peringatan, atau perlu catat `change_log`? *Usul: peringatan + catat log.*
12. Ambang kecepatan uji T9: pertahankan **kurang dari 1,5 detik** per halaman? *Usul: ya.*

4. **T7f SELESAI (30 November 2026)**: 24 baris wasilah sisa terpulihkan (tercatat `change_log`); HTTP 400 simpan gabungan Masul = **penolakan sah**, bukan bug, tanpa migrasi; uji dibuat tahan DB tidak bersih — `t6b` 16/16, `t6d2` 18/18, `t7c3` 33/33, sidik jari SAMA. Sisa 8 baris uji milik sesi ini dihapus lewat skrip `scripts/db/fixes/2026-11-30_t7f_bersihkan_sisa_uji_masul.sql` (di-commit lebih dulu).
5. **Status PRA-T8a:** Mudir mengizinkan penghapusan 10 targets sisa uji. PRA-T8a pertama menghapus 8 baris (`scripts/db/fixes/2026-11-30_pra_t8a_hapus_8_target_percobaan.sql`); koreksi 30 Nov menghapus 2 Sirah Level 1A bulan 2–3 yang ternyata masih ada (`scripts/db/fixes/2026-11-30_pra_t8a_hapus_2_target_sirah.sql`). Total 10 delete; `targets` 373→**363** (Al Qur'an 327, Wasilah 25 DUMMY, Ghayah 11); baseline T8a 16.504 baris. **PRA-T8a selesai 10/10. Jangan mulai T8 sebelum perintah Mudir.**

---

## 3. Keputusan yang sudah final (jangan diubah tanpa persetujuan Mudir)

### 3.1 Role dan hak akses

- Role lengkap: **Mudir**, **Admin**, **Masul Al Quran**, **Masul Wasilah**, **Masul Ghayah**, **Musyrif/ah**, **Mudarris/ah**, `wali` (belum aktif).
- Ketiga **Masul adalah penanggung jawab domain**: boleh input capaian, catatan, kehadiran di **semua halaqah domainnya**, bukan hanya yang tercatat di `halaqah_teachers`.
- Masul tetap **ditolak** di domain lain, bulan terkunci, bulan 0, dan **tidak boleh menghapus** capaian.
- Pengampu (Musyrif/ah, Mudarris/ah) hanya halaqah/mapel yang diampu.
- Hapus capaian dan baca `change_log`: **hanya Mudir/Admin**.
- Hari Efektif, kunci bulan, pengguna: **hanya Mudir/Admin**.
- Target: pengampu mengajukan; **Masul domainnya/Mudir/Admin** menyetujui; pengampu tidak menyetujui. Target yang dibuat langsung Masul/Mudir/Admin otomatis `disetujui`.

### 3.2 Target dinamis T7 (keputusan Mudir 26 November 2026)

- **Pengaju/penyetuju** seperti 3.1. Ubah target = **baris baru** dengan `effective_month_id`; target lama utuh. Bulan lewat/terkunci hanya Mudir/Admin dengan konfirmasi eksplisit. Riwayat wajib tersedia.
- **Bentuk:** Al Qur'an per **santri** per bidang, **harian**; massal per halaqah lalu sesuaikan per santri; individu didahulukan dari halaqah. Wasilah/Ghayah per **halaqah** per mata pelajaran, **bulanan langsung**, **tidak** dikali Hadir (bentuk berlaku sejak T7c: butir tujuan akhir).
- **Bulan berlaku:** dipilih saat mengajukan (default bulan berjalan); berlaku penuh sebulan, tidak dipecah, sampai diganti, lintas tahun ajaran. Bulan 0 tidak boleh menjadi bulan berlaku target.
- **Penolakan:** alasan **wajib**; target tidak dihapus. Pengaju boleh membatalkan target yang masih `diajukan`.
- **`target_monthly`:** NULL bila tidak ada target, Hari Efektif belum diatur, atau bulan 0; **0** hanya bila target harian ada dan Hadir benar-benar 0; bulanan = `amount` (sebelum T7c).
- **Tulis langsung ditutup:** policy INSERT/UPDATE/DELETE `targets` dihapus; privilege tulis dicabut; semua perubahan lewat RPC (SECURITY DEFINER + cek hak internal). Anon tanpa `EXECUTE`.
- **DUMMY:** 25 target Wasilah + 11 Ghayah adalah DUMMY (izin Mudir), wajib diganti data asli T8/T10.

### 3.2a Keputusan T7c: target Wasilah/Ghayah = TUJUAN AKHIR (Mudir, 26 November 2026)

Berlaku di atas 3.2.

- **Pemetaan mapel dari Excel BENAR sebagai kondisi saat ini** (`4-Ilmu Wasilah`, `5-Ilmu Ghayah`). **Tidak ada perubahan data/seed.** Level Dasar B memang sudah tuntas Baca dan Tulis.
- **Pergantian mapel halaqah** = wewenang **Masul domainnya** atas usulan pengampu, "berlaku mulai bulan X", bukan otomatis. Satu halaqah pindah mapel serentak. Layar di **T8**.
- **Level 6 = tuntas semua mapel WASILAH**: tampil "Tuntas, belum ada pelajaran lanjutan", tidak dihitung dalam notifikasi kekurangan.
- **Target Wasilah/Ghayah = TUJUAN AKHIR**: satu butir kurikulum = posisi akhir bulan depan, **bukan jumlah**. Jumlah/angka hanya Al Qur'an.
- **Target bulan depan WAJIB diisi** bersamaan input capaian bulan ini untuk tiap mapel aktif; pengampu tidak boleh mengosongkan. Pengecualian: halaqah sudah di butir terakhir mapel (tuntas), status "Tuntas, menunggu keputusan Masul".
- **Target di bawah capaian boleh** dengan **peringatan** (pengulangan).
- **Persetujuan:** ada **"Setujui semua target halaqah ini"** (bulk per halaqah x bulan). Bulan lewat/terkunci tetap hanya Mudir/Admin + konfirmasi.
- **Satu target menunggu** per (halaqah, mapel, bulan berlaku): pengajuan baru menggantikan yang masih `diajukan` (lama menjadi `dibatalkan`); yang sudah `disetujui` diganti lewat `ubah_target` (baris baru).
- **Penerapan database:** `targets.target_item_id` (FK `curriculum_items`); constraint `targets_bentuk_check` (Al Qur'an: `amount` + `harian`, per santri **atau** halaqah; Wasilah/Ghayah: halaqah + butir, `amount` kosong); unique index `targets_satu_diajukan_uk`; trigger `target_validasi_butir`; parameter butir `DEFAULT NULL`; `setujui_target_halaqah`; `REVOKE EXECUTE` PUBLIC + anon untuk seluruh keluarga fungsi target.
- **DUMMY:** bentuk lama (`amount = 1`) sudah dihapus; bentuk baru (butir) 25 + 11, ditandai `DUMMY` di `note`. Wajib diganti T8/T10.

### 3.3 Struktur tabel dan view yang tidak boleh diubah sembarangan

- `targets`: `id`, `domain`, `subject_id`, `student_id`, `halaqah_id`, `effective_month_id`, `amount`, `amount_period`, `target_item_id`, `status`, `proposed_by`, `approved_by`, `approved_at`, `note`, `created_at`, `alasan_tolak`, `rejected_by`, `rejected_at`, `entered_by`, `entered_at`, `updated_by`, `updated_at`.
- Constraint: `targets_bentuk_check` seperti 3.2a; tepat satu dari `student_id`/`halaqah_id` untuk Al Qur'an; Wasilah/Ghayah wajib `halaqah_id` + `target_item_id`; satu `diajukan` per (halaqah, mapel, bulan).
- View: `v_monthly_report`, `v_monthly_report_base`, `v_attendance`, `v_months_ordered`.
- Rumus di database: posisi (`item_position`), selisih, Hadir, `target_monthly`, `below_target`, `attendance_short`. React **tidak** menghitung ulang.
- Migrasi lama **tidak boleh diubah**; perubahan skema selalu file baru nomor berikutnya (`20261127000033_...` atau lebih baru sesuai tanggal).

### 3.4 Aturan data dan tampilan yang tetap

- **Bulan 0 (Data Awal)** bukan bulan input staf, bukan bulan efektif; `target_monthly` NULL.
- **Hari Efektif kecil SAH**: Syawwal 1447 = 4 hari, Rabiul Awwal 1447 = 3 hari. Jangan diubah tanpa konfirmasi Mudir.
- **Hadir** = Hari Efektif - (izin + sakit + alpha); kolom H Excel diabaikan.
- **Selisih boleh negatif**; jangan dipaksa 0. Bulan belum diinput **kosong**, bukan 0.
- Konfirmasi "pengulangan atau khatam" hanya untuk bidang yang benar-benar diubah; bidang lain cukup penanda (⚠).
- **Nama role lengkap** di kode/UI/dokumen: Masul Al Quran, Masul Wasilah, Masul Ghayah.
- Nama bidang: Tilawah, Tahfidz, Kitabah, Baca, Tulis, Sirah, **Hisab**, Adab dan Iman, Aqidah dan Fiqih.
- **Dropdown:** tahun dan bulan **dua dropdown terpisah** (`PemilihTahunBulan`); halaqah menampilkan pengampu (`PemilihHalaqah`); semua daftar memakai `DropdownCari` dengan `LAPISAN_DROPDOWN = 60`; label item memakai nama mata pelajaran di depan ("Tahfidz · An Naba' - 40").
- Pengampu hanya ditawari halaqah yang diampu (`hanyaHalaqahDiampu` di `src/lib/roles.ts`); Masul melihat semua halaqah domainnya.
- Jangan mengambil daftar panjang tanpa batas; pakai `ambilSemua` atau `range`.
- **Batas keluaran perintah** (AGENTS.md): jangan tampilkan berkas/tabel/JSON besar utuh; pakai `head`/`tail`/`wc -l`/ringkasan; simpan keluaran besar ke `/tmp` lalu ringkas (penyebab galat 413).
- Repo **PUBLIK** selama pengembangan; jangan commit rahasia/data santri asli. Sebelum data asli dimuat, repo wajib **PRIVAT**.

### 3.5 Gaya policy RLS (keputusan teknis, migrasi `000037`, 29 November 2026)

- **Jangan membuat policy tulis dengan `for all`.** Policy `for all` juga dipakai untuk **SELECT**, jadi syarat
  `using` (mis. `can_manage(domain_of_book(book_id))`) dievaluasi **per baris** untuk semua pembacaan → query
  besar jadi sangat lambat (riwayat: `count(*) curriculum_items` 3,48 s → galat `57014 statement timeout`).
- **Pecah per perintah** (`insert` / `update` / `delete`) dengan syarat yang sama persis; policy SELECT tersendiri
  (`*_read` = `is_staff()`).
- **Bungkus syarat baca dengan subselect**: `using ((select public.is_staff()))` (bukan `using (public.is_staff())`)
  agar fungsi hak akses dievaluasi **sekali per perintah**, bukan per baris (hemat ~80 mikrodetik/baris pada
  tabel besar).
- Semantik hak akses **tidak berubah**: `can_manage(d)` hanya benar untuk role yang juga lolos `is_staff()`
  (mudir/admin/masul domain), dan SELECT tetap diatur policy `*_read`.

### 3.6 Kalender, Hari Efektif, dan "bulan berjalan" (keputusan Mudir, 30 November 2026, migrasi `000042`)

- **"Bulan berjalan" = penanda global eksplisit.** Satu untuk semua domain, ditetapkan **manual oleh Mudir/Admin**
  lewat `set_bulan_berjalan`, **bukan** diturunkan dari `month_domain_settings`. Disimpan di tabel baru
  `app_settings` (1 baris, `bulan_berjalan_month_id`). Nilai awal = **bulan 7 (Rabiul Akhir)**.
- **Kunci bulan per bulan/domain.** Masul Al Qur'an/Wasilah/Ghayah boleh **mengunci** domainnya sendiri;
  **hanya Mudir/Admin bisa membuka** (setiap buka kunci diaudit ke `change_log`). `kunci_bulan`/
  `buka_kunci_bulan` mengembalikan hitungan **"data belum lengkap"** (halaqah aktif di domain yang masih punya
  ≥1 anggota aktif tanpa baris kehadiran bulan+domain itu).
- **Bulan 0 (Data Awal) tidak punya Hari Efektif.** HE hanya untuk bulan 1–12.
- **HE kecil adalah SAH** + kolom **`keterangan`** untuk menjelaskan (mis. libur panjang). HE bulan 8–12
  diisi **oleh Mudir lewat layar baru** (T8a [2/2]), **bukan data dummy**.
- **Label tahun Hijriyah** di `kalender_matriks`: bulan 1–3 = TA, bulan 4–12 = TA+1, bulan 0 = "Data Awal (TA)".
  Diverifikasi cocok `hijri_months` (bulan 7 = Rabiul Akhir 1448 H).
- **Wali** (role) ditunda setelah T10. Repo tetap publik.

### 3.7 Pemecahan baris hak akses kalender di SPEC bagian 3 (keputusan Mudir, jawaban butir 15, 30 November 2026)

- Mudir **menyetujui** pembaruan `SPEC.md` bagian 3. Baris ringkas "Hari Efektif, kunci bulan, pengguna"
  dipecah menjadi **tiga**: (1) **Hari Efektif** — Mudir/Admin semua domain, **Masul boleh mengisi HE
  domainnya**; (2) **kunci bulan** — **Masul boleh mengunci domainnya sendiri**, membuka kunci **hanya
  Mudir/Admin**; (3) **kelola pengguna (akun)** — **Mudir/Admin saja**. Ini mengikuti keputusan kalender
  T8a di 3.6 dan migrasi `000042` (yang sudah diimplementasi). Butir 15 kini **ditutup**.

### 3.8 `test_t7_target_tulis.py` DIPENSIUNKAN (keputusan Mudir, 1 Desember 2026) — SELESAI di T7h (2 Desember 2026)

- **Keputusan:** uji `test_t7_target_tulis.py` (T7 2/2) **PENSIUNKAN**, karena usang sejak T7d:
  `/target/alquran` kini memakai halaman paket (`FormTargetPaket`), sedangkan uji ini menggerakkan formulir
  per-mapel Al Qur'an yang sudah tidak ada (timeout di klik "Ajukan target" pertama). Bukan galat lingkungan,
  bukan regresi.
- **Syarat sebelum pensiun — TERPENUHI (T7h, 2 Desember 2026):** ke-36 pernyataan (`catat(...)`)
  dipetakan ke uji pengganti di `docs/qa/T7H-PEMETAAN-UJI.md`; 2 yang tidak tercakup 1:1 (teks dialog
  setujui; sentuh >=44 px khusus halaman target) dinyatakan terbuka, bukan ditutupi. Berkas dihapus dari
  repo; pelari QA tidak lagi menandai DITUNDA.

---

## 4. Status Supabase

- Project `kusafa`, ref `vcmamapzkhzgikpsvcdo`, region `ap-southeast-1` (Singapore).
- **`DATABASE_URL` = pooler Supabase** (host `*.pooler.supabase.com`, port `5432`, user berawalan `postgres`), bukan koneksi langsung. Kata sandi hanya di `.env.local`.
- **QA 47 migrasi = PRODUKSI 47 migrasi** (selaras sejak T7h, 2 Des 2026); terakhir
  **`20261202000047_t7h_target_usulan_gabungan`** di keduanya (`000047` diterapkan ke produksi dengan
  izin Mudir lewat `apply_migrations.py --env prod`). Berikutnya wajib nomor `20261202000048_...`
  (atau lebih baru) dan tidak boleh mengubah berkas lama.
- **Hak `anon` setelah 000046 (produksi = QA):** **tidak ada** hak table/view/column/sequence di schema `public`
  (REST anon → **401/42501** untuk semua objek, termasuk `targets`/`change_log`/`app_settings`); default
  privilege role `postgres` tidak lagi memberi anon. **Risiko tersisa**: default privilege **`supabase_admin`**
  masih memberi anon dan tidak bisa diubah oleh `postgres` (bukan pemilik) - STATUS 2ad; guard **A3** wajib
  dijalankan setelah setiap migrasi.
  - Inti: `000001`-`000009`. Hardening/T5c/T6: `000010`-`000020`. Target T7: `000021`-`000031`. T7c: `000032`-`000037`. T7d: `000038`-`000041`. T8a: `000042`. Daftar lengkap: `docs/STATUS.md` bagian 3.
- **20 tabel**, semuanya RLS aktif; **57 kebijakan**; **75 fungsi** public; **4 view**. (T8a `000042` menambah tabel `app_settings` + fungsi `set_bulan_berjalan`/`kunci_bulan`/`buka_kunci_bulan`/`kalender_matriks` + trigger `catat_perubahan_setelan`.)
- `targets` hanya punya policy SELECT (staf); tulis lewat RPC. Seluruh fungsi target & `wasilah_*` **tanpa `EXECUTE` untuk `anon` maupun `PUBLIC`** (diverifikasi 27 Nov 2026: 23 fungsi target/wasilah semuanya `anon=False`, `public=False`); RPC target & simpan gabungan hanya `authenticated` (dijaga `regression_execute.py`). Jalur simpan lama `wasilah_input_save` kini **melempar galat** (ditutup `000036`).
- `change_log` hanya SELECT untuk Mudir/Admin, append-only.
- **Seed dummy 1447 sudah dimuat** dan **destruktif (TRUNCATE)**. Jangan jalankan ulang tanpa perintah Mudir.
- Data sekarang (diperiksa 27 Nov 2026): santri **109**, capaian **2.036**, kehadiran **599 Al Qur'an / 756 Wasilah / 749 Ghayah** (total 2.104), catatan 0, target **363** (327 Al Qur'an setelah R5 dihapus + 25 DUMMY Wasilah + 11 DUMMY Ghayah bentuk tujuan akhir), `change_log` bertambah (append-only), `month_domain_settings` 21, `profiles` 24.
- `month_domain_settings` hanya bulan 1-7; `is_locked` semua `false`; bulan 8-12 dan pengisian Hari Efektif adalah T8.
- **Matriks RLS:** 94 OK / 3 SKIP / 0 GAGAL. SKIP: profil `wali`, target `diajukan`.
- Situs produksi: `https://kusafa-app.vercel.app` (HTTP 200; **28 Nov 2026** setelah deploy T7c [3b], commit `2c5f77c`: bundel memanggil `wasilah_simpan_gabungan` (form) dan `setujui_target_halaqah` (bulk /target); smoke baca saja **42/42 PASS** — `docs/qa/smoke_e2e_2026-11-28_prod.json`). Deploy 27 Nov (`8275103`, form T7c) juga **42/42**.
- **29 Nov 2026**: migrasi `000037` **diterapkan ke database bersama (lokal = produksi)**; smoke produksi diulang **42/42 PASS** (baca saja, `docs/qa/smoke_e2e_2026-11-29_prod.json`). Frontend produksi belum berubah (deploy menyusul saat T7d/T10); perbaikan performa RLS tetap terasa karena bagian yang diperbaiki ada di database.

---

## 5. Pertanyaan terbuka (menunggu Mudir)

1. **Repo masih PUBLIK.** Harus dijadikan privat sebelum data asli dimuat (`gh repo edit --visibility private --accept-visibility-change-consequences`). Wajib diingatkan lagi di T10.
2. **Data Awal 252 capaian**: dipertahankan atau dikosongkan saat data asli masuk? Keputusan T10.
3. **69 capaian dummy yang "mundur"** (lebih kecil dari bulan lalu): disepakati dibiarkan; konfirmasi ulang sebelum T9.
4. **Halaqah Level 6 (4 santri Wasilah)** belum punya mata pelajaran/pengampu. Data "Tuntas, belum ada pelajaran lanjutan" **sudah disediakan** oleh BACKEND [2/3] (`halaqah_tanpa_mapel`, kembalian `tanpa_mapel`); tampil di form Input ([3/3]) dan di notifikasi ([3c], "1 tuntas (tanpa mapel)"). Isi mapel untuk Level 6 tetap tugas T8.
5. **Hari Efektif bulan 8-12** (semua domain) belum ada; layar pengisiannya T8. Notifikasi "data belum lengkap" karena itu tidak memeriksa bulan-bulan tersebut.
6. **3 sel RLS SKIP**: perlu profil `wali` dan contoh target `diajukan` untuk diuji (T9).
7. **DUMMY Wasilah/Ghayah** (25 + 11): kapan butir asli dimasukkan? Perlu daftar butir tujuan akhir dari Mudir (T8).
8. **Proyek Supabase QA terpisah**: usulan belum dibuat; sekarang uji dan produksi memakai SATU database.
9. **Retensi `change_log`**: belum ada pemangkasan; perlu keputusan bila log dianggap terlalu besar.
10. **1 baris target sisa uji** (STATUS 2q, DATA-NOTES 0b): **DITUTUP 27 Nov 2026** — dihapus lewat skrip idempoten, tercatat `change_log`.
11. **Pemetaan mapel Excel benar** (keputusan 3.2a) dan tidak ada perubahan data. Konfirmasi bahwa layar pergantian mapel halaqah dan kewajiban target bulan depan cukup dikerjakan di T7c [2/3] / T8.
12. **Smoke produksi** — **DITUTUP 27 Nov 2026**, terakhir setelah deploy form T7c [3/3] (commit `8275103`): smoke baca-saja **42/42 PASS**.
13. **ASUMSI kewajiban target [2/3] — SELESAI DIKONFIRMASI (keputusan Mudir 27 November 2026 = keputusan ⓐ).** Target bulan depan **wajib hanya untuk mapel yang capaiannya sedang disimpan**; tidak wajib bila untuk mapel itu di bulan berikutnya **sudah ada target hidup** (`diajukan`/`disetujui`) atau mapel sudah **tuntas**; koreksi capaian tidak memaksa mengisi ulang target. Diimplementasikan di `wasilah_simpan_gabungan` (migrasi `000036`) dan diuji `test_t7c_form_e2e.py`. Mapel lain yang belum punya target dilaporkan lewat notifikasi "belum punya target" ([3c]).
14. **Temuan 25-vs-24 — DITUTUP 29 November 2026.** Bukan kejanggalan data: (a) uji melewatkan pemilihan bulan karena `count()` dicek sebelum React me-mount (kotak memakai bulan default 7 → menghitung bulan 8 = 25, cermin bulan 6 → 24); (b) RPC bulan 6 kena `57014 statement timeout` (policy RLS lambat). Keduanya diperbaiki; E2E **33/33**, sidik jari SAMA, smoke produksi **42/42**. Semantik `target_belum_domain` sudah sesuai keputusan Mudir (target hidup bulan depan tidak dihitung "belum").
15. **DITUTUP (30 November 2026): konfirmasi Mudir diterima — YA.** Baris ringkas `SPEC.md` bagian 3
    *"Hari Efektif, kunci bulan, pengguna"* **sudah dipecah menjadi tiga baris** mengikuti keputusan
    kalender T8a (HANDOVER 3.6): (1) **Hari Efektif** — Mudir/Admin semua domain, Masul domainnya;
    (2) **kunci bulan** — Masul boleh mengunci domainnya sendiri, **membuka kunci hanya Mudir/Admin**;
    (3) **kelola pengguna (akun)** — Mudir/Admin saja. Lihat LANGKAH 0b tugas T7g dan catatan bagian 5f.

16. **`test_t7_target_tulis.py` — SUDAH DIPUTUSKAN Mudir 1 Desember 2026 (lihat 3.8): PENSIUNKAN di T7h
    setelah pemetaan 38 kasus ke uji pengganti.** Rincian lama (sebelum diputuskan) — (T7g-B, 1 Desember 2026). Uji ini
    (38 kasus, dari T7 2/2) menggerakkan **formulir target per-mapel Al Qur'an** (`FormTarget`,
    `judul-form-target`, `target-santri`/`target-mapel`/`target-nilai`, tombol `"Ajukan target"`). Sejak
    T7d (commit `49c8a46`), `/target/alquran` memakai **halaman paket** (`FormTargetPaket`, tombol
    `"Ajukan target santri"`, dialog `judul-form-paket`) — formulir per-mapel Al Qur'an **tidak ada lagi**
    (alur itu kini hanya di Wasilah/Ghayah). Jadi uji timeout di klik pertama. Ini **bukan galat lingkungan
    dan bukan regresi T7g-B**; alur paket Al Qur'an sendiri sudah tercakup `test_t7d_paket_ui_e2e.py`
    **13/13** + `test_t7d_paket_alquran.py` **18/18**. Pilihan: (a) tulis ulang uji ke alur paket Al Qur'an,
    (b) arahkan alur per-mapelnya ke Wasilah/Ghayah, atau (c) pensiunkan uji ini. **Belum dikerjakan** agar
    tidak melonggarkan/mengubah makna uji tanpa persetujuan. (Kata sandi QA saat ini identik dengan
    produksi; bila nanti mau dibedakan, isi `users.qa.csv` terpisah.)

17. **Pengaman uji `env_db.guard_target` — SUDAH DI-COMMIT & DI-PUSH (Butir 1, 3 Des 2026).** Commit
    `6f6f404` "pengaman: skrip uji menolak menulis ke produksi (guard_target)" — 48 berkas:
    `scripts/db/env_db.py` + 45 skrip `scripts/qa/*.py` + `docs/STATUS.md` + `docs/HANDOVER.md`.
    `check_repo_safety.py` lolos; `py_compile` semua skrip OK. 17 berkas pekerjaan 1 (dialog HP) TIDAK
    tersentuh (tetap modified/untracked; termasuk `scripts/qa/qa_test.py` dan
    `scripts/qa/test_t9_dialog_aman.py` yang sengaja TIDAK ikut).
18. **Risiko sisa pengaman `serve_dist.py` — DITUTUP (Butir 1, Langkah 2, 3 Des 2026).** Sebelumnya kasus
    yang bisa lolos: uji menulis dijalankan dengan `QA_TARGET=qa` **tetapi** server lokal (mis. 4173)
    menyajikan build **`dist/` (produksi)** sehingga UI menulis ke produksi. Kini `serve_dist.py`
    **MENOLAK** menyajikan `dist/` dan menolak target produksi/tidak jelas untuk uji tulis; hanya target
    QA eksplisit (`serve_dist.py qa <port>`) yang menyajikan `dist-qa/`. Bukti: (1) `QA_TARGET=qa` tanpa
    arg `qa` (akan menyajikan `dist/`) → `DITOLAK` (exit 2); (2) `serve_dist.py qa <port>` → berjalan
    (HTTP 200; md5 `index.html` identik `dist-qa/`, bukan `dist/`). Pratinjau build produksi lokal
    memakai `npm run preview` (bukan server ini). Sidik jari produksi sesudah pembuktian **SAMA:
    16.530 baris / 20 tabel**, `change_log` 3.999 / maks_id 5595.
19. **Klaim "produksi SAMA" T8a [2b-2] — TIDAK DAPAT DIPEGANG SEPENUHNYA (Butir 1).** Penulisan ke
    produksi terjadi di sesi yang sama (12:27-13:19) dengan sidik jari acuan diambil SEBELUM pekerjaan.
    Aturan baru: klaim "produksi tidak tersentuh" wajib disertai sidik jari yang diambil **SESUDAH** uji
    berakhir. Untuk Butir 1, sidik jari produksi sebelum/sesudah pembuktian sudah dibandingkan dan
    **SAMA (16.530)**; bukti `/tmp/prod_fp_before.json` ↔ `/tmp/prod_fp_after.json`.
20. **Butir 2 LANGKAH 0 & 3 SELESAI (3 Des 2026, malam) — MENUNGGU IZIN MUDIR.** Skrip pembersihan residu
    uji 3 Des dari produksi disusun + pratinjau LULUS (16.505/19 tabel data COCOK baseline; ROLLBACK →
    produksi tetap 16.530/20, `change_log` 3.999/5595). **Backup/PITR produksi TIDAK DAPAT DIPASTIKAN
    dari lingkungan ini** (tidak ada token Management API Supabase di `.env.local`); status backup/PITR
    hanya terbaca dari Dashboard Supabase (Database → Backups) — mohon dicek Mudir **sebelum** pembersihan
    diterapkan. Daftar ID eksplisit (A/B/C/D) ada di dalam kedua skrip
    `scripts/db/fixes/2026-12-03_t8a_*.py`; ringkasan di STATUS **2aj**. Jangan menerapkan tanpa izin.
21. **T8a jaring pengaman (3 Des 2026, Langkah 0/1/2/3) SELESAI — MENUNGGU IZIN TERPISAH.** Menurut
    Mudir, **backup Supabase produksi TIDAK ADA (paket Free/Nano)**; karena itu dibuat **ekspor manual
    baca-saja SEBELUM pembersihan** di `backup-produksi/2026-12-03/` + ZIP
    `backup-produksi/backup-produksi-2026-12-03.zip` (443.692 byte; sha256 `ef7df067...f4b1c`). Target
    terverifikasi: ref skrip pembersihan = situs produksi `vcmamapzkhzgikpsvcdo` ≠ QA
    `lleltqtjnwvgqhptnmdh`. Ekspor diverifikasi: jumlah baris == produksi; **19 tabel data = 16.530**
    (baseline 16.505 + residu neto 25), **20 tabel dengan change_log = 20.529**, `change_log` 3.999 /
    maks_id 5595. Skrip kebalikan lolos pratinjau ROLLBACK; perbandingan semua kolom DATA vs ekspor
    = 0 beda nilai setelah perbaikan `is_locked` (wasilah `d61b265d`) `false`→`true`; skrip pembersihan
    tidak diubah (pratinjau tetap 16.505). Sidik jari produksi sesudah **16.530/20, change_log
    3.999/5595 (tidak berubah)**. Yang di-commit hanya dokumen + `.gitignore` + skrip kebalikan (BUKAN
    data; `backup-produksi/` gitignored). **Pembersihan belum diterapkan**; menunggu izin terpisah
    setelah Mudir menyalin ZIP ke tempat aman. Detail di STATUS **2ak**.
22. **`dist-qa/` memuat ref PRODUKSI — DITUTUP (Butir 1 lanjutan, 3 Des 2026 malam).** Root cause:
    `npm run qa:build` dulu = `vite build --mode qa` tanpa menyetel `VITE_*`, sehingga Vite memakai
    `.env.local` (produksi). Akibatnya `serve_dist.py qa` menyajikan bundel produksi dan uji UI
    menulis ke produksi (klaim "uji QA tidak menyentuh produksi" **tidak berlaku untuk jalur UI**).
    Perbaikan: `scripts/qa/build_qa.py` + `scripts/qa/scan_bundle.py`; `serve_dist.py` menolak
    `dist-qa/` berisi ref produksi (exit 3); `qa_prepare.py` memakai `build_qa`; `package.json`
    (`qa:build`, `build:periksa`); `DEPLOY.md`. `dist-qa/` dibangun ulang → hanya ref QA; penolakan
    & HTTP 200 terbukti; sidik jari produksi sesudah 16.530/20, `change_log` 3.999/5595. Detail di
    STATUS **2al**. **Pembersihan produksi tetap BELUM diterapkan.**
23. **Verifikasi dialog di perangkat HP fisik (T9, 4 Des 2026).** Bug "Ganti bulan berjalan" tertutup
    bilah menu bawah **sudah diperbaiki** dan **teruji otomatis** (`test_t9_dialog_aman.py` 36/36, 9
    dialog pada 360 & 1280 px: tombol aksi tidak tertutup, klik sungguhan menutup). Namun uji berjalan
    di **Chrome headless viewport 360x780**, bukan perangkat fisik. Yang **belum bisa diuji otomatis**:
    perangkat HP/tablet fisik (gesture, keyboard, browser HP asli), **iOS Safari** (perilaku
    `100dvh`/safe-area bisa berbeda), dan **pembaca layar** (fokus/aria-modal). **Mudir diminta mencoba
    dialog di HP sungguhan sebelum sesi berikutnya** — terutama dialog "Ganti bulan berjalan"
    (`/pengaturan/kalender/alquran`) dan dialog panjang (Riwayat/FormTarget) yang bisa digulir dengan
    tombol aksi tetap terlihat. Bila ada masalah, laporkan jenis HP + browser.

---

## 6. Cara menjalankan, menguji, dan deploy

### Menjalankan

```bash
cd kusafa-app
npm install
npm run dev            # http://localhost:5173 atau port berikutnya
```

Environment Vercel hanya `VITE_SUPABASE_URL` dan `VITE_SUPABASE_ANON_KEY`. **Jangan** menaruh service role key di frontend.

### Menguji

```bash
npm run typecheck      # wajib hijau
npm run test           # 14 uji aturan putaran
npm run build          # wajib berhasil
python scripts/check_repo_safety.py   # wajib lolos sebelum push
```

Uji database (membaca `.env.local`, tidak mencetak rahasia; sebagian menulis + ROLLBACK):

```bash
python scripts/qa/test_t7c_target_tujuan.py      # 48/48 (T7c, baru)
python scripts/qa/test_targets_t7.py             # 34/34
python scripts/qa/regression_execute.py          # 8/8 (termasuk cek EXECUTE PUBLIC)
python scripts/qa/rls_matrix.py                  # 94/97 (3 SKIP)
python scripts/qa/test_t6a_tabel.py              # 14/14
python scripts/qa/test_t6b_input_wasilah.py      # 29/29
python scripts/qa/test_t6d2_masul_input.py       # 68/68
python scripts/qa/test_t6e_hapus_capaian.py      # 35/35 (perlu baris bulan 8 sementara)
python scripts/qa/test_seed_bersih.py            # 6/6
python scripts/qa/test_no_halaqah.py             # 9/9
python scripts/qa/test_students_without_halaqah.py    # 13/13
python scripts/qa/compare_alquran_full_excel.py  # 7/7 (penuh)
python scripts/qa/compare_rabiul_awwal_excel.py  # 7/7
python scripts/qa/test_data_awal_tahun_kedua.py  # 5/5
python scripts/qa/run_pre_t6_db_tests.py         # 16/16
```

Sidik jari database (wajib untuk uji yang menulis):

```bash
python scripts/qa/db_fingerprint.py --simpan /tmp/fp_sebelum.json
# ...jalankan uji...
python scripts/qa/db_fingerprint.py --banding /tmp/fp_sebelum.json   # harus "SAMA"
```

E2E browser memakai Playwright dan build **QA** (`dist-qa/`). Sejak Butir 1 Langkah 2, `serve_dist.py`
**menolak** menyajikan `dist/` (produksi); hanya `serve_dist.py qa <port>` yang diizinkan:

```bash
npm run qa:build                                   # bangun dist-qa (bundel QA -> Supabase QA)
QA_TARGET=qa python3 scripts/qa/serve_dist.py qa 4173 &
QA_TARGET=qa BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7_target_ui.py
QA_TARGET=qa BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7_target_tulis.py
QA_TARGET=qa BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7c_form_e2e.py   # T7c [3/3] form (baru, 4/4)
QA_TARGET=qa BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/smoke_e2e.py
```

### Deploy

```bash
git push origin main
```

Vercel otomatis membangun project `kusafa-app`. Verifikasi HTTP 200 dan bundel `dist/assets/index-*.js` sama dengan build lokal. Smoke produksi **baca saja**; jangan menulis di produksi tanpa pemulihan + sidik jari.

### Aturan uji yang mengikat

- Database lokal = produksi (satu Supabase). Uji yang menulis hanya boleh menyentuh baris yang dibuatnya sendiri, menyimpan lebih dulu, memulihkan di `finally`, lalu **sidik jari wajib SAMA**.
- `change_log` append-only: boleh tumbuh, baris lama wajib utuh; `db_fingerprint.py` memeriksa log terpisah.
- Seed ulang menghidupkan data yang sudah dihapus. Setiap penghapusan yang disetujui wajib punya skrip idempoten di `scripts/db/fixes/`.
- Uji banding Excel harus **penuh**, bukan sampel.
- **Batasi keluaran perintah** (AGENTS.md) agar sesi tidak mati karena galat 413.

## CHECKLIST SESI E (penerapan ke PRODUKSI; butuh izin Mudir)

1. **Izin Mudir** (wajib sebelum apa pun; tulis di percakapan, bukan hanya rencana).
2. **Backup produksi** sebelum migrasi pertama (dump pg_dump/Supabase backup); catat ukuran + waktu.
3. **Sidik jari produksi SEBELUM**: `python scripts/qa/db_fingerprint.py --env prod --simpan docs/qa/db_fingerprint_prod_<tanggal>.json` (harus 16.505/20; banding `db_fingerprint_prod_2026-12-04.json`).
4. **Terapkan SATU PER SATU** `000048` → `000049` → `000050` → `000051` → `000052` → `000053` ke produksi; setelah SETIAP migrasi: `db_fingerprint.py --env prod --banding` (harus tetap SAMA; baris tidak berubah) + cek `schema_migrations` tercatat. Jangan lompat.
5. **Tambah `halaqah_subject_periods` (dan tabel baru lain dari 000048-000053) ke daftar tabel** `scripts/qa/db_fingerprint.py` supaya ikut sidik jari; banding ulang QA (16.513? baru) & produksi.
6. **Verifikasi GRANT/A3 di produksi**: `regression_execute.py` (target produksi baca saja? gunakan varian QA) — minimal cek: 6 RPC baru GRANT `authenticated`+`service_role`, **anon 0**; RLS `halaqah_teachers`/`halaqah_members` aktif; guard A3.
7. **Skrip pemulihan siap** (jangan dijalankan kecuali perlu): `2026-12-04_t8b_pulihkan_mapel_usulan.sql`, `2026-12-05_t8b_pulihkan_anggota_bulan.sql`, `2026-12-05_t8b_pulihkan_pengampu.sql`.
8. **Merge `t8b-tadabbur-ui` ke main** HANYA setelah `000050`+`000051` di produksi; deploy; smoke baca saja (URL Vercel) — tidak menulis.
9. **Sidik jari produksi SESUDAH** semua migrasi: baris sama (324/55/…), checksum hanya berubah di tabel dengan kolom baru; catat selisih di STATUS.
10. **Lapor** tabel Butir|Hasil|Bukti ke Mudir; berhenti — jangan kerjakan sesi berikutnya di sesi yang sama.
