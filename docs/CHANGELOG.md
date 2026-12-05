# CHANGELOG - ringkasan perubahan per tahap

Disusun dari riwayat Git (diperiksa 23 November 2026). Tanggal memakai waktu komit lokal.
Ini ringkasan, bukan daftar komit lengkap; daftar lengkap ada di `git log`.

---

## 5 Desember 2026 - T8b [1/2] SESI D: pengampu per mapel, hari/sesi, halaqah (QA saja; produksi tidak disentuh)

- **Migrasi `000053`** (hanya QA; `schema_migrations` QA = 53): kolom `halaqah_teachers.is_active`
  (boolean not null default true; 55 baris lama TIDAK berubah; mengganti/menghentikan pengampu =
  `is_active=false`, bukan DELETE); filter `is_active` pada `teaches_halaqah_subject`,
  `student_in_taught_halaqah`, `student_in_taught_domain`, `pengampu_utama_halaqah`,
  `wasilah_input_boot` (semua baris lama aktif → keluaran identik); trigger audit
  `catat_perubahan_halaqah` pada `halaqahs`/`halaqah_members`/`halaqah_teachers`/`halaqah_subjects`
  (pola `catat_perubahan_setelan`; REVOKE PUBLIC+anon+authenticated); RPC `buat_halaqah`,
  `ubah_halaqah` (nama/kategori/label/**is_active**), `pengampu_boleh_ubah` (Masul domain +
  Mudir/Admin; pengampu TIDAK), `tetap_pengampu` (utama/pendamping + hari/sesi opsional semua
  domain; ganti utama = baris lama `is_active=false`; mapel wajib aktif bulan berjalan),
  `hentikan_pengampu`, `pengampu_halaqah`. Skrip pemulihan:
  `scripts/db/fixes/2026-12-05_t8b_pulihkan_pengampu.sql` (definisi lama diekstrak
  000006/000049/000033; idempoten; diuji dlm transaksi + rollback). **Produksi belum punya `000053`.**
- **Uji baru `test_t8b_pengampu.py` 48/48 LULUS** (masuk suite): hak per role (Masul domain BOLEH;
  Masul domain lain/pengampu/Musyrif/Mudarris/anon DITOLAK; Mudir/Admin BOLEH); utama+pendamping;
  hari/sesi NULL diterima & nilai tak valid ditolak; ganti utama → baris lama nonaktif + pengusul
  ikut utama baru; mapel tidak aktif ditolak; buat/ubah halaqah & nonaktif hanya Masul domain +
  Mudir/Admin tanpa DELETE; audit `change_log`; atomik; akses input pengampu mengikuti `is_active`.
- **Bukti identik `t8b_pengampu_baseline_2026-12-05.json`**: 19 pengampu × 1014 sel mapel, 55 baris,
  checksum kolom lama `40c27364...` — setelah migrasi **IDENTIK** (termasuk `wasilah_input_boot`).
- **Sidik jari QA 16.512 / 20** (checksum `halaqah_members` dari `000052` + `halaqah_teachers` dari
  kolom `is_active`; baris tetap 324 & 55); **produksi SAMA 16.505 / 20**.
- **Suite QA penuh 32/32 LULUS**; guard A3 `regression_execute.py` LULUS; RLS `halaqah_teachers`
  aktif; 6 RPC baru GRANT `authenticated`+`service_role`, **anon 0**.

## 5 Desember 2026 - T8b [1/2] SESI C: anggota halaqah per bulan (QA saja; produksi tidak disentuh)

- **Migrasi `000052`** (hanya QA; `schema_migrations` QA = 52): kolom `halaqah_members.joined_month_id` /
  `left_month_id` (uuid, FK `hijri_months`, NULL = sejak awal / masih aktif); backfill TANPA mengubah baris
  lama (324 baris = sejak awal, `joined_month_id` NULL; `left_on` 0 baris → `left_month_id` NULL);
  trigger `halaqah_members_satu_aktif` (satu keanggotaan aktif per santri per domain per bulan, interval
  setengah-terbuka [ord(masuk), ord(keluar))); helper `anggota_boleh_ubah(domain, bulan, setuju)` (bulan
  berjalan = Masul domain/Mudir-Admin; bulan lalu = Mudir-Admin + konfirmasi; mendatang DITOLAK semua);
  RPC `pindah_santri` / `keluar_anggota` / `batalkan_keluar` (tanpa DELETE, atomik, domain sama);
  RPC baca `anggota_bulan` / `riwayat_keanggotaan`; `mapel_tuntas`, `input_alquran_data`,
  `wasilah_input_form`, `wasilah_simpan_gabungan` dibuat **sadar bulan** (create or replace, GRANT terjaga).
  Skrip pemulihan: `scripts/db/fixes/2026-12-05_t8b_pulihkan_anggota_bulan.sql` (idempoten).
  **Produksi belum punya `000052`.**
- **Uji baru `test_t8b_anggota_bulan.py` 22/22 LULUS** (masuk suite): hak per role (Masul domain BOLEH,
  domain lain/Musyrif/Mudarris/anon DITOLAK; Mudir/Admin BOLEH); bulan lalu hanya Mudir-Admin + konfirmasi;
  bulan mendatang DITOLAK semua; semantic bulan (pindah: baris lama `left_on`+`left_month_id` terisi,
  tidak dihapus, baris baru `joined_month_id`; `anggota_bulan` bulan lalu masih memuat santri di halaqah
  lama, bulan berjalan di halaqah baru); capaian lama (progress_entries) tetap di halaqah lama; keluar lalu
  `batalkan_keluar` mengembalikan; trigger menolak dua keanggotaan aktif tumpang tindih; atomik.
- **Perbaikan `pindah_santri`** (ditemukan uji): keanggotaan aktif dicari **di domain halaqah tujuan**
  (sebelumnya `order by id limit 1` bisa memilih domain lain → "domain sama" keliru).
- **Guard A3 `regression_execute.py` 10/10 PASS** (0 fungsi publik terbuka ke anon; RLS aktif).
- **Bukti identik**: baseline `docs/qa/t8b_anggota_baseline_2026-12-05.json` (38 halaqah × 324 anggota;
  `mapel_tuntas` 1014 sel hash `82393a5b...`); setelah migrasi `anggota_bulan(h,m)` == baseline untuk semua
  halaqah × bulan; `mapel_tuntas` hash SAMA; 324 baris & checksum kolom lama utuh.

## 5 Desember 2026 - T8b [1/2] BAGIAN 2B: wajib tadabbur (QA saja; produksi tidak disentuh)

- **Migrasi `000051`** (hanya QA; `schema_migrations` QA = 51): kolom `app_settings.wajib_tadabbur_mulai_month_id
  uuid` nullable (NULL = **nonaktif**, default); helper `tadabbur_wajib(p_bulan)` (SECURITY DEFINER, stable,
  GRANT authenticated); RPC `set_wajib_tadabbur(p_mulai_month_id)` (Mudir/Admin saja; NULL = nonaktifkan;
  bulan 0 / tak dikenal DITOLAK); trigger `catat_setelan_app` untuk audit. Skrip pemulihan:
  `scripts/db/fixes/2026-12-05_t8b_pulihkan_wajib_tadabbur.sql` (idempoten). **Produksi belum punya `000051`.**
- **Uji baru `test_t8b_wajib_tadabbur.py` 29/29 LULUS** (masuk suite): hitung "belum lengkap" DB
  (`kunci_bulan`/`kalender_matriks`) sadar wajib per halaqah & bulan; matriks turun `n_aktif == n_isi + 1`;
  saat setting NULL identik; RPC hanya Mudir/Admin; audit; data uji dipulihkan (`monthly_notes` 0 baris,
  setting NULL).
- **Uji baru `test_t8b_belum_identik.py` IDENTIK**: baseline `docs/qa/t8b_belum_baseline_2026-12-05.json`
  (38 halaqah x 13 bulan = 494 sel, 39 matriks); `--banding` IDENTIK (hash sama, setting NULL) membuktikan
  keluaran "belum lengkap" tidak berubah saat nonaktif.
- **Guard A3 `regression_execute.py` 10/10 PASS** (90 fungsi publik, 0 terbuka ke anon).
- **Suite QA 29/30**: satu **flake timing** `test_t6b_e2e` "halaman siap" wasilah 2,21 s vs batas 1,5 s
  (baseline 1,40 s; bukan regresi; BELUM diverifikasi hijau). Sidik jari QA SAMA 16.512/20 & produksi
  SAMA 16.505/20.
- **UI Bagian 2B** (cabang lokal `t8b-tadabbur-ui`, commit `c6409ba` + perbaikan `45ac783`, **TIDAK
  di-push**): FormInputAlQuran (Catatan→Tadabbur, simpan utamakan `note` lama), InputAlQuranPage
  (peta `tadabbur` + `tadabburWajib`), TabelAlQuran (kolom Tadabbur), TabelCapaian, KotakBelumLengkap
  (baca `app_settings` sekali, `lengkap()` + tadabbur), DialogKunciBulan (teks tadabbur),
  PengaturanKalenderPage (kontrol Mudir/Admin + RPC). typecheck bersih; build sukses.
  Perbaikan `45ac783`: nama RPC `set_wajib_tadabur` → `set_wajib_tadabbur` (dua b, sesuai migrasi) dan
  pengosongan tadabbur tetap tersimpan (flag `adaCatatan`).
- **E2E UI `test_t8b_wajib_tadabbur_ui.py` 16/16 LULUS** (di cabang): nonaktif = label tanpa "(wajib)";
  aktivasi lewat kontrol UI (RPC) = label "(wajib)", badge "belum lengkap" BERTAMBAH, kartu "Aktif mulai";
  Mudir isi + `note` DIPERTAHANKAN + kosongkan → NULL; Masul Al Quran menulis; laporan kolom TADABBUR;
  elementFromPoint OK; data & setting dipulihkan persis.
- **Urutan merge UI (HANYA setelah izin Mudir):** terapkan migrasi `000050` + `000051` ke produksi dulu
  (sesi E), baru merge `t8b-tadabbur-ui` ke `main` (`c6409ba` + `45ac783` + `f13742b`). JANGAN merge UI
  sebelum migrasinya ada di produksi.

---

## 4 Desember 2026 - T8b [1/2] BAGIAN 2: tadabbur Al Qur'an (QA saja; produksi tidak disentuh)

- **Migrasi `000050`** (hanya QA; `schema_migrations` QA = 50): kolom `tadabbur text` (nullable) di
  `monthly_notes` + CHECK `monthly_notes_tadabbur_alquran` (tadabbur non-NULL hanya untuk domain `alquran`);
  `input_alquran_data` menyertakan kunci `tadabbur` pada objek `catatan`. Skrip pemulihan:
  `scripts/db/fixes/2026-12-04_t8b_pulihkan_tadabbur.sql`. RLS `notes_*` dan aturan tulis Catatan
  (Mudir/Admin; Masul domain; pengampu di bulan terbuka) otomatis berlaku untuk tadabbur (kolom pada tabel
  sama), **tanpa pelonggaran / fungsi DEFINER baru**.
- **Uji baru `test_t8b_tadabbur.py` 16/16 LULUS** (masuk suite): pengampu isi & mengosongkan
  (`note=''`, `tadabbur=NULL`) di bulan terbuka; bulan terkunci & bulan 0 DITOLAK; halaqah lain DITOLAK;
  Masul Al Quran DITERIMA & Masul Wasilah DITOLAK; Mudir pada bulan terkunci DITERIMA; anon DITOLAK;
  CHECK domain; `input_alquran_data` memuat `tadabbur`. Sidik jari QA SAMA 16.512/20 & produksi SAMA
  16.505/20. Langkah 0 run #2 `test_t6b_e2e` 16/16 (wasilah 1.40s, ghayah 0.87s).

---

## 4 Desember 2026 - T8b [1/2] SESI B: usulan & penetapan mapel halaqah (QA saja)

- **Migrasi `000049`** (hanya QA; `schema_migrations` QA = 49): tabel `halaqah_mapel_proposals` +
  `halaqah_mapel_proposal_items` + enum `halaqah_usulan_status`; helper `pengampu_utama_halaqah` (Q6),
  `target_cek_mapel_aktif`, `target_mapel_diblokir`; internal `terapkan_mapel_halaqah` (tutup/buka periode
  + sinkron cermin `halaqah_subjects` dalam transaksi yang sama, Q5); RPC `usul/setujui/tolak/batalkan/
  tetap_mapel_halaqah` + baca `usul_mapel_matriks`/`riwayat_mapel_halaqah`.
- **Target terblokir (Q4):** cek mapel dipindah dari `target_validasi_tujuan` (7-param tetap, tanpa overload)
  ke trigger `target_cek_mapel_aktif_trg` pada `targets` **hanya INSERT** — target baru untuk mapel yang
  dihentikan ditolak dengan pesan jelas; **target lama tidak disentuh/dibatalkan otomatis**.
- **Alur:** pengampu **UTAMA** mengusulkan, Masul domain menetapkan; Masul juga bisa menetapkan langsung via
  `tetap_mapel_halaqah` (Q6/Q2). Bulan {berjalan, mendatang} diterima untuk usul; bulan lalu hanya
  Mudir/Admin + `p_setuju`. Domain **Al Qur'an ditolak** (Q1, tetap 3 bidang baku).
- **Uji baru `test_t8b_mapel_usulan.py` 48/48 LULUS** (matriks role, bulan, atomik, cermin, target terblokir);
  `test_t8b_mapel_aktif_identik.py` **532/532** tetap hijau. Suite QA **26/27**; satu **flake timing**
  `test_t6b_e2e` ("halaman siap < 1,5 s") yang juga gagal saat sendiri (lingkungan, bukan regresi;
  **BELUM DIVERIFIKASI hijau**).
- **Sidik jari** QA **SAMA 16.512 / 19**, produksi **SAMA 16.505 / 19** (baseline 2026-12-04). Produksi
  **tidak disentuh**. Skrip pemulihan `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_usulan.sql`.

## 4 Desember 2026 - T8b [1/2] SESI A: periode mata pelajaran per halaqah (QA saja)

- **Keputusan Mudir Q1-Q6 disetujui** (docs/qa/T8B-RENCANA-1-2.md §11) dan implementasi dibagi per
  sesi A-E (§11A). Sesi A hanya migrasi `000048`; produksi **tidak disentuh**.
- **Migrasi `000048`** (hanya QA): tabel baru `halaqah_subject_periods` (masa berlaku mapel per
  halaqah), trigger urutan bulan, RLS baca staf + tulis hanya lewat RPC (sesi B), backfill **78
  periode terbuka** dari `halaqah_subjects`, `halaqah_mapel_aktif` kini **sadar bulan**
  (`p_bulan NULL` = berlaku sekarang), dan `halaqah_tanpa_mapel` membaca periode.
- **78 baris `halaqah_subjects` tidak diubah** (cermin "kondisi sekarang", Q5); bukti 38 halaqah x 13
  bulan (+NULL) = **532/532 sel IDENTIK** sebelum/sesudah; cermin == hasil fungsi bulan berjalan
  (0 selisih, semua halaqah).
- **Uji baru:** `test_t8b_mapel_aktif_identik.py` (532 sel + cermin + backfill idempoten + trigger +
  RLS/GRANT/anon) dan `test_t8b_mapel_periode_roles.py` (7 role staf + anon). Guard A3 10/10.
- **Skrip pemulihan** `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql` (definisi lama
  diekstrak dari `000033`), sudah di repo sebelum migrasi diterapkan.

## 4 Desember 2026 - T9 (pekerjaan 1): semua dialog aman dari bilah menu bawah HP

- **Bug diperbaiki:** dialog **"Ganti bulan berjalan"** di HP tertutup bilah menu bawah sehingga tombol
  **Batal / Ganti bulan berjalan** tidak bisa ditekan. Penyebab: dialog dirender di dalam
  `<div class="isolate">` AppLayout, jadi `z-50` kalah dari bilah bawah `z-30` di konteks akar.
- **Komponen bersama baru `src/components/DialogDasar.tsx`:** portal ke `<body>` (keluar dari konteks
  `isolate`), footer aksi tetap terlihat (`data-dialog-aksi`, tidak ikut tergulir), safe-area
  (`env(safe-area-inset-bottom)`), `z-50` di atas bilah bawah `z-30`, panel dropdown `z-60` tetap di atas
  dialog, `role="dialog"` + `aria-modal` + `aria-labelledby`.
- **12 komponen kini memakai DialogDasar** (dulu menyusun overlay `fixed inset-0` sendiri):
  DialogAksiPaket, DialogAksiTarget, DialogGantiBulanBerjalan, DialogHapusCapaian, DialogHariEfektif,
  DialogKunciBulan, DialogRiwayatSantri, DialogRiwayatTarget, FormTarget, FormTargetPaket,
  KonfirmasiPutaran, dan dialog detail capaian di `TabelCapaian`. Pencarian ulang: `fixed inset-0` /
  `role="dialog"` kini hanya di DialogDasar.
- **Uji baru `scripts/qa/test_t9_dialog_aman.py` 36/36 LULUS** untuk 9 dialog pada 360 px dan 1280 px:
  `document.elementFromPoint` di tengah tiap tombol footer = tombol itu sendiri (bukan bilah menu),
  tinggi >= 44 px, klik sungguhan menutup, dialog lebih tinggi dari layar tetap punya aksi terlihat,
  konsol bersih, dan pemeriksaan statis (tanpa dialog di luar DialogDasar). Tanpa menulis data.
- **Suite QA 24/24 LULUS.** Sidik jari produksi **SAMA 16.505 / 19 tabel data, change_log 4.063 / maks
  6008** (sebelum & sesudah seluruh rangkaian, 0 perubahan produksi); QA **SAMA 16.512 / 19**.
- **Koreksi pelari QA:** `qa_test.py` memanggil `db_fingerprint.py` tanpa `--env` (bawaan `prod`), jadi
  pesan "Sidik jari QA" selama ini membandingkan **produksi**. Diperbaiki ke `--env qa`. Bug pelari,
  bukan kebocoran data (uji tulis sudah dijaga `guard_target` + dist-qa sejak T8a). Selisih QA vs
  produksi = 7 baris `attendance` (bagian seed QA, bukan residu; tidak dibersihkan).
- **Docstring uji dirapikan:** 5 berkas `test_t7*.py` yang menulis `serve_dist.py 4173 &` dikoreksi
  menjadi `serve_dist.py qa 4173 &`.
- **Tanpa migrasi.** Deploy frontend lewat push main. Bukti tangkapan layar:
  `docs/qa/t9/ganti-bulan-berjalan-360.png`.

---

## 3 Desember 2026 - T8a [2b-2]: tanggal Hijriah di header + pengingat pergantian bulan

- **Tanggal Hijriah hari ini** tampil di header (samping **Keluar**) untuk **semua role**, hanya teks:
  desktop `23 Jumadal Akhir 1448 H` + label kecil `Umm al-Qura`; HP 360 px `23 Jum. Akhir 1448 H`
  tanpa label. Tombol Keluar kini `min-h-11` (≥44 px) dan header tidak menggeser samping.
- **Satu fungsi hitung** `src/lib/hijri.ts` dipakai header **dan** pengingat; zona waktu selalu
  `Asia/Jakarta`; nama bulan memakai ejaan aplikasi dari nomor bulan global 1–12. Bila Intl
  `islamic-umalqura` tidak tersedia, tanggal tidak tampil, tanpa galat/layout rusak.
- **Pengingat pergantian bulan** di kepala kotak “Data belum lengkap” saja (bukan banner, tidak bisa
  ditutup): aktif bila tanggal sudah melewati bulan penanda **atau** HE bulan sesudahnya sudah diisi
  **atau** HE bulan penanda kosong. Hanya membandingkan **bulan**, teks tanpa tanggal pasti, dan
  **tidak menambah angka “N hal”**. Pengampu tidak diberi tautan kalender (ajakan menghubungi
  Mudir/Admin/Masul domain) dan **tidak melihat “Lengkap”** saat HE bulan berjalan kosong.
- **Cakupan HE** yang belum diatur: bulan berjalan lebih dulu, lalu `+N bulan sebelumnya`.
- **Tanpa migrasi.** Uji baru `scripts/qa/test_t8a_pengingat.py` **44/44** (jam palsu per skenario,
  7 role, 1280/360 px, Intl hilang, zona perangkat New York); **suite QA 23/23 LULUS**, sidik jari QA
  **SAMA**. `test_t7e_ui.py` diberi jam palsu bulan penanda agar pemeriksaan “Lengkap” lama tetap sah.
- **Catatan SPEC:** tanggal bisa berbeda ±1 hari dari kalender madrasah/Kemenag dan tidak dipakai
  sebagai dasar data apa pun selain pengingat.

## 2 Desember 2026 - T7h: simpan gabungan saat target bulan depan sudah disetujui

- **Perilaku baru (keputusan Mudir)**: bila target bulan depan **sudah disetujui** dan pengampu memilih
  butir berbeda pada simpan gabungan, **capaian tetap tersimpan**, target yang sudah disetujui **tetap
  berlaku**, dan perubahan target menjadi **usulan baru** (`diajukan`) menunggu Masul domain/Mudir/Admin.
  Sebelumnya seluruh transaksi ditolak sehingga capaian ikut hilang.
- **Tidak berubah**: saat belum ada target disetujui (perilaku lama), Masul domain/Mudir/Admin menggantikan
  langsung, pengampu tidak boleh mengosongkan target, aturan bulan terkunci T8a.
- **Pesan UI jelas**: pengampu melihat "Target bulan depan masih berstatus usulan ... target yang sudah
  disetujui tetap berlaku sampai usulan itu disetujui" (bukan "berhasil" polos).
- **Migrasi** `20261202000047_t7h_target_usulan_gabungan.sql` (create or replace; tanpa perubahan skema)
  diterapkan **ke QA** lebih dulu, lalu ke **PRODUKSI dengan izin Mudir** (2 Des 2026): definisi lama
  000036 disimpan sebagai `scripts/db/fixes/2026-12-02_t7h_rollback_000047.sql`, sidik jari sebelum
  `docs/qa/db_fingerprint_t7h_prod_sebelum.json`, `schema_migrations` produksi **47**, md5 definisi
  fungsi QA = produksi, smoke baca saja **42/42**, sidik jari sesudah **SAMA**.
- **Uji**: baru `test_t7h_target_usulan.py` (10/10, savepoint + rollback) dan skenario 1b di
  `test_t7c3_form_e2e.py` (pesan UI). **Uji lama dipensiunkan**: `test_t7_target_tulis.py` dihapus setelah
  ke-36 pernyataannya dipetakan (`docs/qa/T7H-PEMETAAN-UJI.md`).

## 2 Desember 2026 - T8a [2b-1]: layar Pengaturan kalender

- **Halaman baru** `/pengaturan/kalender/<domain>` (menu **Pengaturan**): tab domain di atas judul
  ("Pengaturan kalender - <domain>"), kartu **bulan berjalan** global, dan daftar bulan 0–12 dengan
  Hari Efektif | Keterangan | Status kunci | Data belum lengkap | Aksi.
- **Hak per role**: Mudir/Admin semua domain; Masul Al Quran/Wasilah/Ghayah hanya domainnya (akses
  langsung domain lain dialihkan); Musyrif/ah dan Mudarris/ah menu tersembunyi + rute ditolak.
- **Aksi**: isian HE (0–31) + keterangan lewat `simpan_hari_efektif` (galat izin+sakit+alpha tampil jelas,
  dialog santri terdampak bila ada kehadiran); kunci via `kunci_bulan` (dialog menampilkan jumlah data belum
  lengkap); **Buka kunci** hanya Mudir/Admin; **Ganti bulan berjalan** hanya Mudir/Admin dengan dialog
  akibat (bulan lama "lewat", bulan baru jadi default, batas kotak "Data belum lengkap"). Bulan 0 tanpa
  isian/kunci, HE kosong tampil "⚠ belum diatur".
- **Tautan** dari kotak "Data belum lengkap" (item "Hari Efektif belum diatur") ke halaman ini untuk role berhak.
- **Tampilan**: HP 360 px kartu per bulan tanpa geser samping (tombol ≥44 px); desktop 1280 px tabel rapi;
  respons usang diabaikan saat ganti tab; halaman siap < 1,5 detik.
- **Berkas**: baru `src/lib/kalender.ts`, `src/components/{DialogHariEfektif,DialogKunciBulan,
  DialogGantiBulanBerjalan,KalenderList}.tsx`, `src/pages/PengaturanKalenderPage.tsx`,
  `scripts/qa/test_t8a_ui.py`; diubah `src/lib/roles.ts`, `src/App.tsx`, `src/components/TabDomain.tsx`,
  `src/components/KotakBelumLengkap.tsx`, `scripts/qa/qa_test.py`.
- **Tanpa migrasi baru.** `typecheck`/`build` hijau; `test_t8a_ui.py` **36/36**, `test_t8a_kalender.py`
  **49/49**, suite QA **21/21 LULUS + 1 DITUNDA**; sidik jari QA **SAMA** (16.505/20); 8 tangkapan layar
  `docs/qa/t8a/`; sidik jari produksi **SAMA**.

---

## 1 Desember 2026 - T8a [2a-5]: diagnosis test_t7c3_e2e + produksi 46 migrasi

- **Diagnosis berbukti**: kegagalan `test_t7c3_e2e` di "2. Simpan gabungan…" dan "13h Tuntas…" disebabkan
  **5 baris `targets` Wasilah sisa uji** (satu `disetujui`), bukan migrasi 000045/000046 dan bukan selektor
  bulan. Respons jaringan: `POST /rest/v1/rpc/wasilah_simpan_gabungan` → **400 P0001** "Target bulan depan
  sudah disetujui…"; capaian ikut batal. Bukti layar: `qa-output/diag_t7c3/`.
- **Perbaikan**: pembersih QA `bersihkan_residu_qa.py` kini menghapus **target Wasilah/Ghayah non-DUMMY**
  (idempoten, QA saja) + skrip bukti 5 ID eksplisit; pemilihan bulan di 5 berkas uji diperketat ke
  **label penuh ber-anchor** (`^…$`); `test_t6a_tabel` menegaskan anon **ditolak GRANT** (000046).
- **QA**: suite penuh **20/20 LULUS + 1 DITUNDA** (`test_t7_target_tulis`), sidik jari QA **SAMA**;
  `typecheck` + `build` hijau.
- **Produksi**: `000045` lalu `000046` diterapkan (`apply_migrations.py --env prod`) → **46 migrasi**
  (QA = produksi). Bukti ROLLBACK sebelum penerapan: 000045 hanya definisi `target_paket_matriks`;
  000046 mencabut **147 table + 752 column + 1 sequence** grant, **semuanya `anon`**, tanpa mengubah objek.
- **Verifikasi produksi**: anon REST `targets` **401/42501**; hak `anon`+`authenticated` QA vs produksi
  **SAMA**; smoke baca saja **42/42**; guard A3/A3b **10/10** (25 objek public, 0 hak anon); sidik jari
  produksi **SAMA** (16.505/20).
- **Risiko dicatat**: default privilege **`supabase_admin`** masih memberi anon (tidak bisa diubah oleh
  `postgres`); guard A3 wajib setelah setiap migrasi. Rencana mundur 000046 disiapkan (STATUS 2ad).

---

## 1 Desember 2026 - T8a [2a-1]: migrasi 000043-000044 ke produksi + kebersihan keluaran uji

- **Keputusan Mudir butir A = TERIMA.** Bukti paritas ACL di produksi (transaksi ROLLBACK,
  `scripts/qa/acl_diff_rollback.py`): selisih **tepat 24** = 1 table grant + 23 column grant, semuanya
  `anon` SELECT `targets`; tidak ada perubahan lain. Bukti: `docs/qa/t8a/BUKTI.md`.
- **`000043`+`000044` diterapkan ke PRODUKSI** (`apply_migrations.py --env prod`, berkas sudah di-commit) →
  **44 migrasi**. Produksi selaras QA: anon **tanpa hak SELECT** `targets` (REST anon → **401/42501**).
- **Guard regresi baru `A3`** di `regression_execute.py`: `has_table_privilege('anon', …)` = false untuk
  `change_log`/`app_settings`/`targets` (menegaskan "tanpa data", tidak melonggarkan) → **11/11**.
- **Verifikasi produksi:** `rls_matrix` **94/97 OK / 3 SKIP / 0 GAGAL**; smoke baca saja **42/42**; hak
  tabel/kolom `anon`+`authenticated` QA vs produksi **SAMA**; sidik jari produksi **SAMA** (16.505/20).
- **Kebersihan keluaran (butir B):** semua skrip uji menulis ke `qa-output/` (gitignored); **50** berkas
  keluaran lama `docs/qa/` dilepas dari pelacakan; **8 tangkapan layar bukti dipertahankan**; suite tidak
  lagi mengotori Git; pembersih residu hanya QA.
- **A2 (hanya mendata):** 21 objek `public` masih memberi `anon` GRANT ALL + default privilege tabel baru
  memberi `anon` ALL. Usulan (cabut semua hak anon + `ALTER DEFAULT PRIVILEGES`, uji di QA dulu) ditulis
  sebagai keputusan untuk Mudir (STATUS 2ac). **Belum dikerjakan.**
- **Berikutnya:** T8a **[2a-2] label bulan** (bukan layar Pengaturan kalender, bukan T8a [2/2] UI).

---

## 1 Desember 2026 - T7g-B: pelari uji QA, guard produksi, suite penuh di QA

- **Berkas kata sandi per lingkungan (butir 0).** Isi berkas `users.csv` lama = kata sandi **produksi**
  (login 7/7 di PRODUKSI **dan** QA — identik, **tidak ada kata sandi direset**). Dipisah jadi
  `scripts/seed/output/users.prod.csv` (produksi, TIDAK pernah direset) dan `users.qa.csv`, keduanya
  gitignored. `env_db.users_csv()` / `users_csv_untuk_target()`; `create_auth_users.py` menulis ke berkas
  sesuai `--env` + menolak sasaran salah (`cocok_target`); skrip uji/smoke baca berkas sesuai target.
  `smoke_login.py --env prod` dan `--env qa` masing-masing **7/7**.
- **Pelari uji QA (butir 1).** `vite build --mode qa` → `dist-qa` (gitignored); `serve_dist.py qa [port]`;
  `npm run qa:prepare` (`qa_prepare.py`); `npm run qa:test` (`qa_test.py`: batas waktu per uji, log ke
  `/tmp/<uji>.log`, sidik jari QA sebelum/sesudah, pembersih residu otomatis). Semua skrip uji kini
  membaca `.env.qa.local` saat `QA_TARGET=qa` (`env_db.env_path_override`/`ambil_env`/`kunci_env`).
- **Guard produksi (butir 2).** `env_db.tolak_prod`/`guard_qa`/`cocok_target` — `create_auth_users.py` dan
  `run_sql.py seed` ke produksi **DITOLAK**; label `LINGKUNGAN: QA` tanpa rahasia.
- **Dokumen (butir 3-4).** `docs/DEPLOY.md` baru (urutan migrasi/seed + peringatan dependensi `000042` +
  daftar periksa T10); bagian baru AGENTS.md "Disiplin lingkungan QA (T7g)".
- **Migrasi perbaikan lingkungan QA (di-commit SEBELUM diterapkan, idempoten, no-op di produksi).**
  `20261201000043` samakan GRANT bawaan Supabase (seed QA tidak menjalankan GRANT, jadi `authenticated`
  kekurangan SELECT); `20261201000044` pulihkan pengecualian 3 tabel SELECT-only (`change_log`,
  `app_settings`, `targets`). QA kini **44 migrasi** tercatat.
- **Suite penuh di QA (butir 5): 16/21 LULUS**, sidik jari QA **SAMA**, sidik jari **PRODUKSI SAMA**
  sebelum-sesudah. Diperbaiki: `t7d_paket_alquran` (targets QA dikembalikan 363), `t6a_tabel` (15 residu
  capaian Wasilah/Ghayah dibersihkan), `t6e_hapus_capaian` (hak `change_log` via 000044),
  `t6d2_e2e_masul` (prepared statement pgbouncer + residu). **1 DITUNDA**: `test_t7_target_tulis.py`
  (ketidakcocokan uji-vs-aplikasi pra-ada sejak T7d — lihat STATUS bagian 2ab).

---

## 30 November 2026 - T7g [LANGKAH 1-3]: pelari DB per lingkungan, seed QA, verifikasi QA=produksi

- **LANGKAH 1 — pelari DB per lingkungan (`--env qa|prod`).** Modul baru `scripts/db/env_db.py` menjadi
  sumber tunggal resolusi koneksi: prod membaca `.env.local`, QA membaca `.env.qa.local` (variabel
  `QA_DATABASE_URL`/`QA_SUPABASE_URL`/`QA_SUPABASE_SERVICE_ROLE_KEY`). Nilai QA HANYA dipetakan ke variabel
  lingkungan proses — `.env.local` tidak pernah diubah dan `QA_DATABASE_URL` tidak pernah disalin ke `DATABASE_URL`
  di berkas mana pun. `run_sql.py`, `db_fingerprint.py`, dan `create_auth_users.py` kini menerima `--env`
  (bawaan `prod` untuk skrip lama). Skrip yang MENULIS (`create_auth_users.py`, dan `run_sql.py` saat
  menjalankan berkas seed/fixes) MENOLAK produksi kecuali diberi `--ya-saya-yakin-prod`. Perintah npm baru
  **`npm run qa:db:apply`** (`scripts/db/apply_migrations.py`): menerapkan SEMUA `supabase/migrations`
  berurutan ke proyek QA, idempoten (yang sudah tercatat di `schema_migrations` dilewati), dan mencatat
  setiap versi; `--rekam-saja` untuk mencatat versi tanpa menjalankan SQL. Isi berkas migrasi yang sudah
  diterapkan di produksi TIDAK diubah.
- **LANGKAH 2 — seed QA.** `qa:db:apply` menjalankan **42/42 migrasi** ke proyek QA (0 gagal); tabel
  pencatat `supabase_migrations.schema_migrations` dibuat meniru struktur produksi. Seed dari Excel lokal
  (`data/source`, sama dengan produksi) dimuat ke QA: `create_auth_users.py --env qa` (24 akun dummy, kata
  sandi acak ke `scripts/seed/output/users.csv` yang tidak ikut Git dan tidak dicetak), lalu
  `01_curriculum.sql` + `02_school_data.sql`. Selanjutnya skrip `scripts/db/fixes` pembentuk keadaan
  produksi dijalankan berurutan (HE dummy Wasilah/Ghayah, hapus kehadiran Jumadal Ula & Ramadhan, pulihkan
  Shafar, pulihkan capaian 024, hapus target dummy lama, target DUMMY tujuan akhir, hapus target percobaan
  R5, koreksi HE Rabiul Awwal = 3). Penanda "bulan berjalan" (`app_settings`) diisi ulang karena insert
  migrasi `000042` waktu dijalankan masih menemui `month_domain_settings` kosong (seed belum masuk); hasil =
  Rabiul Akhir (bulan 7), sama dengan produksi.
- **LANGKAH 3 — verifikasi QA = produksi.** Sidik jari QA vs produksi: **16.505 baris, 20 tabel, SEMUA SAMA**
  (jumlah baris identik per tabel). `change_log` QA 22 vs produksi 3.943 — wajar (append-only; QA baru berisi
  jejak skrip fixes). Perbandingan skema: **20 tabel, 57 kebijakan RLS, 75 fungsi, 4 view, matriks hak
  EXECUTE (public/anon/authenticated/service_role), dan 42 migrasi tercatat — SEMUA SAMA.** Perbedaan
  checksum pada 7 tabel ternyata hanya berasal dari ID surrogate (UUID) dan tanggal (`created_at`/
  `entered_at`/`joined_on`); perbandingan berdasar kunci bisnis (nama+role pengguna, target per domain/mapel/
  status, jumlah izin/sakit/alpha per domain, peran pengampu, anggota per halaqah) **identik SAMA**.
  **Sidik jari PRODUKSI SAMA (16.505 baris, 20 tabel) sebelum dan sesudah seluruh pekerjaan** — tidak ada data
  produksi yang tersentuh.

---

## 30 November 2026 - T7g [LANGKAH 0 + 0b]: lingkungan QA terpisah (setup awal) + perbaikan SPEC bagian 3

- **LANGKAH 0b (jawaban Mudir untuk HANDOVER 5 butir 15): YA.** Baris ringkas `docs/SPEC.md` bagian 3
  "Hari Efektif, kunci bulan, pengguna" dipecah menjadi **tiga baris**: (1) Mengatur **Hari Efektif** —
  Mudir/Admin semua domain, Masul domainnya; (2) **Mengunci bulan** — Masul boleh mengunci domainnya,
  membuka kunci **hanya Mudir/Admin**; (3) **Mengelola pengguna (akun)** — Mudir/Admin saja. Catatan
  bagian 5f diperbarui (tidak lagi "menunggu konfirmasi"). Keputusan final dicatat di HANDOVER 3.6.
- **LANGKAH 0:** `.env.qa.local` ada dan hanya memuat **nama** variabel `QA_SUPABASE_URL`,
  `QA_SUPABASE_ANON_KEY`, `QA_SUPABASE_SERVICE_ROLE_KEY`, `QA_DATABASE_URL` (nilai tidak ditampilkan).
  `.gitignore` sudah menutupnya lewat `.env.*`. `scripts/check_repo_safety.py` diperluas: penugasan
  variabel rahasia QA (`QA_SUPABASE_SERVICE_ROLE_KEY`/`QA_SUPABASE_ANON_KEY`/`QA_DATABASE_URL`) kini
  ditandai bila muncul di berkas yang dilacak; `QA_SUPABASE_URL` (publik) tetap diizinkan.

---

## 30 November 2026 - T8a [1/2] BACKEND: kalender, "bulan berjalan" eksplisit, Hari Efektif + keterangan, kunci bulan

- **Migrasi `20261130000042_t8a_kalender_bulan_berjalan`** (commit `d30fb61` + push **sebelum** diterapkan).
- **"Bulan berjalan" jadi penanda eksplisit** (keputusan Mudir): tabel baru `app_settings` (1 baris,
  `bulan_berjalan_month_id` = bulan 7) + RPC `set_bulan_berjalan` (Mudir/Admin). `target_bulan_berjalan` dan
  `target_info_konfirmasi` kini membaca penanda ini, bukan "bulan terbesar yang punya HE"; hasil identik.
- **Kolom `keterangan`** di `month_domain_settings`; `simpan_hari_efektif` menerimanya (HE kecil sah + alasan).
- **`kunci_bulan` / `buka_kunci_bulan`**: Masul boleh kunci domain sendiri, hanya Mudir/Admin buka (diaudit);
  mengembalikan hitungan "data belum lengkap".
- **`kalender_matriks`**: satu panggilan 39 baris (bulan 0–12 × 3 domain) = HE, keterangan, status kunci,
  penanda bulan berjalan, label tahun (1–3 = TA, 4–12 = TA+1, bulan 0 = "Data Awal (TA)").
- **Audit**: trigger `catat_perubahan_setelan` mencatat `app_settings` + `month_domain_settings`; check
  `change_log.aksi` diperluas ke `insert`. Semua fungsi baru hanya `authenticated`.
- **Uji**: baru `test_t8a_kalender.py` **49/49**; E2E `test_t7c3_e2e.py` **33/33**; uji lama hijau
  (regression 8/8, rls 94/97+3 SKIP, targets_t7 34/34, t7c_target_tujuan 48/48, t7c_simpan 19/19, t7d 18/18);
  sidik jari **SAMA**. UI **T8a [2/2]** menyusul.

## 30 November 2026 - PRA-T8a + koreksi: bersihkan 10 target percobaan (izin Mudir)

- Skrip `scripts/db/fixes/2026-11-30_pra_t8a_hapus_8_target_percobaan.sql` (8 baris) + koreksi
  `2026-11-30_pra_t8a_hapus_2_target_sirah.sql` (2 target Sirah Level 1A bulan 2–3 yang ternyata masih ada,
  cocok STATUS 2w butir 1c). Keduanya di-commit + push **sebelum** dijalankan, idempoten; 10 delete tercatat.
- `targets` 373→**363** (Al Qur'an 327, Wasilah 25 DUMMY, Ghayah 11).

## 30 November 2026 - T7f: selidiki 6 kegagalan uji pra-ada

- **24 baris wasilah sisa** terpulihkan (tercatat `change_log`). **HTTP 400 simpan gabungan Masul = penolakan
  SAH**, bukan bug (tanpa migrasi). Uji E2E dibuat **tahan DB tidak bersih**: `test_t6b_e2e.py` **16/16**,
  `test_t6d2_e2e_masul.py` **18/18**, `test_t7c3_e2e.py` **33/33**; sidik jari **SAMA**.

---

## 30 November 2026 - T7e: penyempurnaan tampilan kecil (urutan header, judul Input dinamis, kotak "data belum lengkap" accordion)

- **Urutan header** setiap halaman bertab: **tab domain → judul → teks pengantar → kotak "data belum lengkap"**.
  Tab dipindah ke atas judul (`CapaianPage.tsx`, `TargetPage.tsx`); kotak diletakkan paling atas konten
  (`TabelCapaian.tsx`, `InputAlQuranPage.tsx`, `InputWasilahPage.tsx`, `AlquranPaketPage.tsx`, `TargetDomainPage.tsx`).
- **Judul Input dinamis** (`InputPage.tsx`): "Input Al Qur'an" / "Input Ilmu Wasilah" / "Input Ilmu Ghayah"
  + teks pengantar per domain; judul lama yang duplikat di halaman Input domain dihapus.
- **Teks usang** ("belum dibuat", "di T8/T10", "menyusul") dibersihkan dari tampilan.
- **`KotakBelumLengkap`** jadi **accordion tertutup** default; buka via klik/`Enter` dengan `aria-expanded`
  + `aria-controls="kotak-belum-lengkap-isi"`. Lencana **amber "⚠ Data belum lengkap — N hal"** atau
  **hijau "✓ Lengkap"**; terbuka menampilkan butir per jenis + jumlah + daftar. Tampil di Capaian/Input/Target
  ketiga domain, jangkauan bulan 1 s.d. bulan berjalan. `bulanId` opsional (Capaian/Target memakai
  `target_bulan_berjalan`); bug lama yang mengirim `bulanId` (bukan `bulanEfektif`) ke `target_belum_domain` diperbaiki.
- **Tanpa RPC/migrasi baru** (penyimpangan disengaja): lencana dan rincian dari **satu** pemuatan asinkron
  yang sudah ada → angka lencana dijamin sama dengan daftar. Judul siap < 0,3 s; lencana ±1,4-2,1 s.
- **Uji**: E2E baru `scripts/qa/test_t7e_ui.py` **35/35** (urutan, judul dinamis, teks usang hilang,
  tertutup→buka + `aria-expanded`, warna/ikon/angka, angka lencana = jumlah daftar, 360 & 1280 px, konsol bersih);
  `test_t7_target_ui.py` **38/38**, `test_t7c3_e2e.py` **33/33**, `test_t7d_paket_ui_e2e.py` **13/13**,
  `test_t6d_tab_capaian` **28/28**, `test_input_dropdown_e2e` **10/10**, `test_t6e_e2e_hapus` **16/16**,
  `test_t7c3_form_e2e` **4/4**, `npm test` fail 0. Sidik jari **SAMA** (16.538 baris, 19 tabel).
  Tangkapan layar `docs/qa/t7e/` (6 PNG), laporan `docs/qa/t7e_e2e.json`.
- **Smoke produksi (30 Nov 2026)**: `smoke_e2e.py` disesuaikan membuka accordion (pemilih
  `main button[aria-controls="kotak-belum-lengkap-isi"]`) sebelum mencari "belum punya halaqah".
  Hasil terhadap `https://kusafa-app.vercel.app` (baca saja, 7 role): **42/42 PASS**; bundle produksi
  memuat build T7e.
- **Sisa GAGAL pra-ada (bukan T7e, terbukti di build HEAD)**: `test_t6b_e2e.py` 11/14 (baris `progress_entries`
  wasilah sisa) dan simpan Masul Wasilah/Ghayah **HTTP 400** (memunculkan 5 GAGAL di `test_t7c3_e2e.py`
  13b/13c/13d/13h/13i). Usulan tindak lanjut: periksa simpan gabungan T7c + bersihkan baris sisa (perlu persetujuan).

---

## 29 November 2026 - T7d [2/2] UI: halaman `/target/alquran` SATU baris per santri (paket) + notifikasi per paket

- **Kebutuhan Mudir**: tab target Al Qur'an menampilkan **satu baris per santri** (tiga bidang = satu paket),
  bukan tiga baris terpisah; notifikasi "menunggu persetujuan" dihitung **per paket** (satu per santri).
- **UI** `src/pages/AlquranPaketPage.tsx` (baru, dirute dari `TargetPage.tsx` saat `domain=alquran`):
  filter halaqah (default per amanah)/bulan berlaku/status; satu panggilan `target_paket_matriks` per halaqah;
  halaman siap < 1,5 detik.
- **Komponen baru**: `TabelTargetPaket.tsx` (tabel desktop + kartu HP 360 px, sel kosong "–", menunggu
  "berlaku → menunggu"), `FormTargetPaket.tsx` (3 isian angka, kosong = tidak berubah, tolak 0/negatif;
  massal + kecualikan santri; bulan lewat/terkunci hanya Mudir/Admin + konfirmasi),
  `DialogAksiPaket.tsx` (setujui; tolak alasan wajib; batalkan), `DialogRiwayatSantri.tsx` (riwayat per
  bidang & per paket). `KotakBelumLengkap.tsx`: hitung notifikasi **per paket** (`ringkasBidang`).
- **Tidak berubah**: tab Wasilah/Ghayah (`TargetDomainPage.tsx`, `FormTarget.tsx`) dan RPC-nya. Semua tulis
  lewat RPC paket yang sudah ada; tidak ada aturan baru di React.
- **Migrasi `20261129000041_targets_paket_matriks_grants.sql`**: mengembalikan `REVOKE/GRANT`
  `target_paket_matriks` (terhapus saat `000040` recreate view/fungsi) — ditemukan uji `test_targets_t7`.
- **Uji**: E2E `test_t7d_paket_ui_e2e.py` **13/13** (tulis lewat UI, per role, 360/1280 px, konsol bersih);
  `test_t7_target_ui.py` **37/37**; `test_t7d_paket_alquran.py` **18/18**; `test_targets_t7.py` **34/34**;
  rangkaian T7c tetap hijau (t7c3_e2e 33/33, form 4/4, simpan_gabungan 19/19, kewajiban 13/13, tujuan 48/48);
  `regression_execute` 8/8; `rls_matrix` 94/97 (+3 SKIP). Sidik jari DB **SAMA** (16.504 baris).

---

## 29 November 2026 - T7d [1/2] BACKEND: target Al Qur'an SATU PAKET per santri

- **Kebutuhan Mudir**: tabel target Al Qur'an **satu baris per santri** (Tilawah/Tahfidz/Kitabah per hari).
  Di database tetap satu baris per (santri, bidang); tiga baris pengajuan kini berbagi satu `pengajuan_id`.
- **Migrasi `20261129000038_targets_paket_alquran.sql`**: kolom `targets.pengajuan_id` (NULL baris lama) +
  backfill deterministik per (santri, bulan, status, dibuat) → **327 baris Al Qur'an jadi 109 paket**; index
  `pengajuan` + `(santri, bulan, status)`. RPC paket atomik `ajukan_target_paket` (kosong = tidak berubah;
  minimal satu bidang; pengampu→`diajukan`, Masul Al Quran/Mudir/Admin→`disetujui`), `setujui_paket`,
  `tolak_paket` (alasan wajib), `batalkan_paket` (pengaju, `diajukan` saja), `ajukan_target_massal_alquran_paket`
  (satu paket/santri, bisa kecualikan), `setujui_semua_alquran_halaqah`. Helper `santri_halaqah_alquran` +
  `pengampu_halaqah_alquran`. Tanpa EXECUTE anon.
- **Migrasi `20261129000039_targets_paket_matriks_baca.sql`**: RPC baca `target_paket_matriks(halaqah, bulan)` —
  matriks satu baris per santri; satu query `targets` + agregat `FILTER` (tanpa fungsi per baris, **0,07 s**).
- **Tidak berubah**: `v_monthly_report` Al Qur'an identik (2.036 baris, view tak merujuk `pengajuan_id`),
  individu didahulukan, harian × Hadir, bentuk baris per santri (`halaqah_id` NULL).
- **Uji** `scripts/qa/test_t7d_paket_alquran.py` **18/18 LULUS**, sidik jari **SAMA** (16.504 baris).
  UI adalah T7d [2/2] — BELUM dimulai.

---

## 29 November 2026 - T7c [3c] SELESAI: notifikasi per role 33/33, temuan 25-vs-24 terpecah (uji + timeout RPC)

- **Penyebab E2E notifikasi menggantung (13b) DITEMUKAN & DIPERBAIKI** — dua sebab:
  (A) `scripts/qa/serve_dist.py` memakai `socketserver.TCPServer` **satu koneksi** → Chrome preconnect
  yang diam membuat server kelaparan (curl timeout). Kini **`ThreadingMixIn`** + timeout soket 30 dtk.
  (B) loop notifikasi (`tunggu_notifikasi_selesai`/`buka_target_wasilah`) memanggil
  **`page.wait_for_timeout`** yang **tidak punya batas waktu** → menggantung selamanya saat koneksi
  driver↔Chrome tersendat (jejak `faulthandler`: utas utama diam di `select()`). Kini memakai
  `locator.wait_for` (satu panggilan berbatas) + `time.sleep`; semua panggilan berbatas waktu.
- **Pengerasan uji** `test_t7c3_e2e.py`: `signal.alarm` (pengawas keras, `finally` pemulihan wajib jalan),
  `faulthandler.dump_traceback_later`, halaman baru per peran, log progres tiap langkah. E2E kini
  **jalan sampai selesai** (±3 menit) — **29 LULUS / 4 GAGAL** (sementara; 4 sisa = temuan 25-vs-24 yang
  diselesaikan di bawah), sidik jari **SAMA** (16.504 baris).
- **Tangkapan layar** notifikasi per role (HP 360 px + desktop) di `docs/qa/t7c3/` (7 berkas).
- **Temuan 25-vs-24 TERPECAH menjadi dua penyebab nyata**:
  (1) **sisi uji** — `buka_target_wasilah()` memeriksa `#input-wasilah-bulan` segera setelah `load`;
  bila React belum me-mount, `count()` = 0 sehingga pemilihan bulan 6 **dilewati diam-diam** dan kotak
  memakai bulan default 7 (menghitung "belum" untuk bulan 8 = 25) vs cermin bulan 6 (24). Kini
  `wait_for_selector("#input-wasilah-bulan")` sebelum memilih.
  (2) **sisi database** — RPC `target_belum_domain` bulan 6 gagal **HTTP 500 `57014 canceling statement
  due to statement timeout`** (batas `authenticated` 8 dtk) karena policy RLS: policy tulis `for all`
  ikut dievaluasi untuk SELECT (`can_manage(domain_of_book(...))` per baris) dan `is_staff()` dipanggil
  per baris. Terukur sebelum: `count(*) curriculum_items` 3,48 s, `mapel_tuntas` 25× 3,63 s, RPC 3,56 s.
- **Migrasi `20261129000037_rls_select_performa.sql`**: policy tulis `for all` dipecah menjadi
  insert/update/delete (syarat sama persis) + syarat baca dibungkus `using ((select public.is_staff()))`
  agar dievaluasi sekali per perintah (InitPlan). Hasil: RPC **0,11-0,14 s**, `count(*) curriculum_items`
  **0,083 s**. Hak akses & semantik bisnis **tidak berubah**. Berkas di-commit+push dulu (`cef9b87`),
  baru diterapkan, lalu tercatat di `schema_migrations`.
- **Keputusan Mudir tercatat**: halaqah × mapel yang untuk bulan depan **sudah punya target hidup
  (`diajukan`/`disetujui`) tidak dihitung "belum punya target"**; hanya yang belum ada target sama sekali.
  Fungsi `target_belum_domain` memang sudah mengikuti aturan itu — tidak ada perubahan logika.
- **Aturan baru di `AGENTS.md`**: migrasi **di-commit dulu sebelum diterapkan** ke database; semua
  perintah uji **berbatas waktu** + keluaran ke `/tmp/*.log` (tidak menunggu tanpa batas).
- **Hasil akhir**: `test_t7c3_e2e.py` **33 LULUS / 0 GAGAL**, sidik jari **SAMA** (16.504 baris);
  `npm test` 14/14; `typecheck` hijau; `build` berhasil; smoke produksi **42/42 PASS**; `check_repo_safety.py`
  **LOLOS**.

---

## 28 November 2026 - T7c [3b] UI `/target` massal + tabel Capaian target

- **Tab `/target` Wasilah & Ghayah** (`TabelTargetHalaqah.tsx` baru + `TargetDomainPage.tsx`): **satu baris per halaqah**, kolom = mapel aktif bulan itu berisi **label butir tujuan akhir** + status + pengaju/penyetuju. Tombol **"Setujui semua target halaqah ini"** (`setujui_target_halaqah`) untuk Masul domain/Mudir/Admin; tolak per target dengan alasan wajib; **bulan terkunci/lewat hanya Mudir/Admin + dialog konfirmasi eksplisit**; Ubah = baris baru berlaku mulai bulan X lewat `FormTarget` (`DropdownCari`, hanya butir mapel itu). HP 360 px: kartu per halaqah, tanpa geser samping.
- **Tabel Capaian** (`TabelWasilah.tsx`): menampilkan `target_label` + status **"Tercapai"/"Kurang N butir"**, "–" bila tak ada target disetujui; angka dari `v_monthly_report` (React tidak menghitung).
- **Ambang beban halaman Input**: diukur 5 putaran → median **1,382 s**, maksimum **2,394 s** (median < 1,5 s; tidak perlu optimasi).
- **Uji**: `test_t7c3_e2e.py` **24/24** (per role, bulan terkunci, Level 6, 360/1280 px, pulihkan data); semua uji lama hijau; sidik jari **SAMA** (16.504 baris, 19 tabel). Migrasi tidak berubah (tetap `000036`).

---

## 27 November 2026 - T7c [2/3] BACKEND (simpan gabungan capaian + target bulan depan, tuntas, laporan)

- **Koreksi penamaan:** T7c **[2/3] = BACKEND**, **[3/3] = UI** (sebelumnya tertukar di dokumen).
- **Langkah 0:** hapus 1 target Al Qur'an percobaan Mudir (R5) via skrip idempoten (`targets` Al Qur'an 328→327,
  sidik jari hanya `targets` -1, tercatat `change_log`); `test_t6e_hapus_capaian.py` diperbaiki (baris bulan 8
  sementara; **35/35**, sidik jari SAMA); smoke produksi **42/42** (baca saja).
- **Migrasi `20261127000033_halaqah_mapel_aktif`**: sumber tunggal mapel aktif + `bulan_berikutnya` + helper
  tuntas/Level 6; `wasilah_input_boot`/`form` memakainya.
- **Migrasi `20261127000034_wasilah_simpan_gabungan`**: RPC simpan gabungan (capaian + target bulan depan satu
  transaksi; wajib target kecuali tuntas; pengampu `diajukan`, Masul `disetujui`) + `wasilah_target_bulan_depan`
  (DEFINER) + `halaqah_status_tuntas`.
- **Migrasi `20261127000035_v_monthly_report_tujuan_akhir`**: `v_monthly_report` Wasilah/Ghayah menampilkan butir
  target + posisi + status `Tercapai`/`Kurang N butir` (lintas buku); Al Qur'an identik.
- **Uji baru** `test_t7c_simpan_gabungan.py` **18/18**; regresi penuh hijau (target 34/34 & 48/48, RLS 94/97,
  T6a/T6b/T6e, typecheck/build/npm test). Sidik jari SAMA. **UI tetap belum** (T7c [3/3]).

---

## 26 November 2026 - T7c [1/3] (target Wasilah/Ghayah = TUJUAN AKHIR: database, RPC, DUMMY, uji)

- **Migrasi `20261126000032_targets_tujuan_akhir`** (dicatat di `schema_migrations`): kolom `target_item_id`,
  constraint `targets_bentuk_check` (Al Qur'an tetap per santri **atau** halaqah; Wasilah/Ghayah halaqah +
  butir tanpa amount), unique index satu target menunggu per (halaqah, mapel, bulan), trigger butir
  milik buku mapel & aktif, `REVOKE EXECUTE` dari PUBLIC + anon untuk 15 fungsi target, `setujui_target_halaqah`
  (bulk "Setujui semua target halaqah ini"), `riwayat_target` menyertakan butir & buku.
- **Panggilan lama tetap jalan**: parameter butir `DEFAULT NULL`, jadi frontend Al Qur'an (9 argumen) sukses;
  pengajuan Wasilah/Ghayah dengan `amount` ditolak dengan pesan jelas.
- **DUMMY**: 36 baris bentuk lama (`amount = 1`) dihapus, dibuat ulang bentuk butir (25 Wasilah + 11 Ghayah);
  skrip lama T7b ditandai usang. 1 baris target Al Qur'an sisa uji **dihapus 27 Nov 2026** (R5; DATA-NOTES 0b).
- **Uji**: `test_t7c_target_tujuan.py` **48/48**, `test_targets_t7.py` **34/34** (disesuaikan bentuk baru),
  `regression_execute.py` **8/8** (tambah cek EXECUTE PUBLIC), `rls_matrix.py` **94/97** (3 SKIP),
  E2E target baca-saja **36/36**, E2E tulis **38/38**, sidik jari **SAMA** (16.505 baris, 19 tabel).
  `typecheck` hijau; `build` berhasil.
- **BELUM (T7c [2/3] BACKEND, [3/3] UI)**: simpan gabungan + tuntas + laporan (BACKEND); lalu UI `/target` untuk Wasilah/Ghayah (form butir, tampilan butir, bulk di UI).

---

## 26 November 2026 - T7 [2/2] lanjutan (uji UI target yang menulis + E2E ulang)

- **Uji tulis lewat UI/RPC** `scripts/qa/test_t7_target_tulis.py` **38/38 LULUS** (1280 & 360 px):
  pengampu ajukan 3 target `diajukan` → Masul Al Quran setujui (laporan `v_monthly_report` memakai target
  baru, `target_monthly` = target harian × Hadir) → tolak dengan alasan (pengampu melihat alasan) →
  pengaju batalkan → Masul lintas domain dialihkan & tidak menyetujui → bulan lewat diblokir untuk pengampu
  dan butuh centang Mudir/Admin (berhasil) → bulan terkunci butuh centang Mudir/Admin → tab & URL.
- **Disiplin data:** salinan penuh + semua target uji bertanda `note`; `pulihkan_data.py` mendapat
  parameter `urus` sehingga baris target baru milik orang lain (mis. Mudir mencoba `/target`) **tidak
  dihapus**. Sidik jari **SAMA**, `targets` kembali **363**, tidak ada baris uji tertinggal.
- **E2E ulang (hijau):** T6a 14/14, T6b 14/14, T6d2 14/14, T6e 16/16, dropdown 10/10, smoke produksi
  Vercel 42/42 (baca saja). Data/jejak dipulihkan tiap rangkaian.
- **Perbaikan uji dropdown:** langkah a2 memakai "Jumadal Ula" (bulan sebelumnya Rabiul Akhir terisi),
  bukan "Jumadal Akhir" yang bulan sebelumnya (Jumadal Ula) memang kosong di seed. Logika aplikasi tetap.
- `change_log` kini **305** baris (append-only). T7 dinyatakan selesai; **T8 belum dimulai**.

---

## 26 November 2026 - T7 [2/2] (UI `/target`, notifikasi target, tampilan target di laporan)

- **Halaman `/target`** (rute `target` + `target/:domain`, tab 3 domain): daftar target dengan saringan
  Tahun + Bulan berlaku (dua dropdown terpisah), halaqah, mata pelajaran, status; pengampu hanya halaqah
  yang diampu. Berkas: `TargetPage.tsx`, `TargetDomainPage.tsx`, `FormTarget.tsx`, `DialogAksiTarget.tsx`,
  `DialogRiwayatTarget.tsx`, `src/lib/target.ts`.
- **Form ajukan/ubah**: Al Qur'an per santri harian (termasuk massal per halaqah), Wasilah/Ghayah per halaqah
  bulanan; bulan berlaku default bulan berjalan; bulan 0 tidak ditawarkan; bulan lewat/terkunci butuh
  centang konfirmasi (hanya Mudir/Admin). Semua tulis lewat RPC; galat database ditampilkan apa adanya.
- **Aksi**: Setujui, Tolak (alasan wajib), Batalkan (hanya pengaju, hanya status `diajukan`), Ubah (baris
  baru; target lama utuh), Riwayat dari `riwayat_target`.
- **Notifikasi target** di kotak "Data belum lengkap" (Masul domainnya/Mudir/Admin): menunggu persetujuan,
  jumlah target DUMMY, dan sasaran belum punya target (santri×mapel Al Qur'an, halaqah×mapel Wasilah/Ghayah).
- **Kolom target di laporan**: NULL tampil `–`, angka 0 tetap `0`; angka dari `v_monthly_report` (aturan f).
- **Performa**: nama sasaran/mapel/bulan/pelaku satu query embed PostgREST (tanpa mengunduh seluruh
  santri/profil). Siap halaman **847 ms** (< 1,5 detik). Kartu ringkas di HP 360 px.
- **Uji**: `npm run typecheck` hijau, `npm run build` berhasil, `npm run test` 14/14,
  `scripts/qa/test_t7_target_ui.py` **36/36 LULUS** (baca saja, 1280 px + 360 px, konsol bersih).
  `pulihkan_data.py` diperluas menangani tabel `targets` (untuk uji tulis berikutnya).
- **Dokumen**: `docs/DATA-NOTES.md` bagian 12 (capaian Wasilah/Ghayah 0 baris itu benar; tidak ada Excel
  capaian lain), `docs/HANDOVER.md` catatan dua penomoran (setup A-G vs tahap kerja T0-T10; T10 belum dimulai).

---

## 26 November 2026 - T7 [1b/2] (fondasi target dinamis, UI belum)

- **Migrasi `20261126000021`-`20261126000031`:**
  - `targets` + kolom `alasan_tolak`, `rejected_by/at`, `entered_by/at`, `updated_by/at`; enum status `dibatalkan`.
  - RPC `ajukan_target`, `setujui_target`, `tolak_target`, `ubah_target`, `ajukan_target_massal_alquran`,
    `riwayat_target`, `batalkan_target`; helper `target_*`. Semua `SECURITY DEFINER`, cek hak internal,
    `EXECUTE` hanya `authenticated`.
  - Policy INSERT/UPDATE/DELETE `targets` dihapus; privilege tulis dicabut dari `anon`/`authenticated`.
    `SELECT` tetap untuk staf. Seluruh perubahan target lewat RPC.
  - Trigger `catat_jejak_targets` (pengisi/pengubah) dan `catat_perubahan_targets` (`change_log` UPDATE/DELETE).
  - View `v_monthly_report`: `target_monthly` NULL untuk tanpa target/Hari Efektif kosong/bulan 0; 0 hanya
    target harian dengan Hadir 0; bulanan = `amount`; individu didahulukan; tiebreak deterministik.
- **Target DUMMY (izin Mudir):** 25 Wasilah + 11 Ghayah, `amount=1`, bulanan, berlaku Syawwal 1447;
  skrip `scripts/db/fixes/2026-11-26_t7b_target_dummy_wasilah_ghayah.sql`. Wajib diganti T8/T10.
- **effective_month_id 327 target lama:** sebelum dan sesudah tetap **Data Awal 1447 (`month_no=0`)**;
  tidak ada backfill, tidak ada perubahan data lama.
- **Uji:** `test_targets_t7.py` 34/34; `verify_t7_report_unchanged.sql` 2.036 baris, 0 beda; RLS 94/97
  (3 SKIP); semua uji lama hijau; sidik jari SAMA (16.504 baris). `typecheck`/`build` hijau.
- **Belum:** UI `/target` dan E2E UI (T7 [2/2]).

---

## 25 November 2026 - T6e (hapus capaian + log perubahan)

- **Langkah 0:** E2E Simpan lewat UI untuk Mudarris/ah, Musyrif/ah, dan halaqah Level 6 (`test_t6e_langkah0_pengampu.py` 12/12); data dipulihkan persis, sidik jari sama.
- **Migrasi `20261125000019_hapus_capaian_log.sql`:** 4 RPC hapus capaian (satu & massal, pratinjau + eksekusi) dengan cek role di dalam fungsi; tabel `change_log` + trigger `catat_perubahan` (UPDATE/DELETE pada `progress_entries`, `attendance`, `monthly_notes`).
- **Migrasi `20261125000020_log_abaikan_update_kosong.sql`:** UPDATE tanpa perubahan nilai tidak dicatat (mencegah ribuan baris log palsu saat pemulihan data).
- **UI:** `DialogHapusCapaian.tsx` + tombol "Hapus capaian"/"Hapus semua" hanya untuk Mudir/Admin; dialog menyebut santri, bidang, bulan, nilai, peringatan putaran, konfirmasi bulan terkunci & bulan sesudahnya; setelah hapus sel kembali "belum diisi".
- **Uji:** DB 35/35, E2E 16/16, uji penerimaan 15/15. Semua uji lama hijau; sidik jari identik.
- **Data:** 3 baris capaian Jumadal Ula (percobaan Mudir) dihapus lewat fitur (log +3 DELETE), 7 baris kehadiran Jumadal Ula dihapus lewat SQL (`2026-11-25_hapus_kehadiran_jumadal_ula.sql`). Capaian 2.036, kehadiran Al Qur'an 599.
- **Disiplin:** `db_fingerprint.py` memeriksa `change_log` terpisah (append-only); `pulihkan_data.py` memasukkan kembali baris yang dihapus uji.

---

## 25 November 2026 - T6d3 (pembersihan data + disiplin uji)

- **7 baris kehadiran Ramadhan** (Al Qur'an, tanpa capaian) dihapus lagi. Penyebab munculnya: seed dijalankan ulang 24 Nov; penghapusan 23 Nov tidak pernah dibuat skrip. Skrip baru `scripts/db/fixes/2026-11-25_hapus_kehadiran_ramadhan.sql` + uji penjaga `scripts/qa/test_seed_bersih.py`. Kehadiran Al Qur'an 613 → 606.
- **Nilai izin/sakit/alpha Shafar** dipulihkan sesuai seed/Excel (37 baris yang berbeda) lewat `scripts/db/fixes/2026-11-25_pulihkan_shafar.sql`; penyebab perbedaan dilaporkan (perubahan manual di luar repo sebelum T6d2, tidak ada jejak).
- **Rekonsiliasi 2.039 vs 2.038:** 1 baris seed hilang — `1443.dummy-nis.024` Kitabah Dzul Qa'dah "Menyalin - 25" — dipulihkan (`2026-11-25_pulihkan_capaian_024.sql`). Total capaian kembali 2.039.
- **Uji banding Excel penuh** `scripts/qa/compare_alquran_full_excel.py` (7/7): 109 santri, 599 pasangan santri-bulan, 1.673 sel capaian.
- **Sidik jari database** `scripts/qa/db_fingerprint.py` (18 tabel, jumlah + checksum) dan `scripts/qa/pulihkan_data.py` (pemulihan persis). Semua uji yang menulis memakainya; **smoke produksi hanya membaca**.
- Uji lama `test_input_dropdown_e2e.py` ternyata menghapus 20 baris seed saat dijalankan (dalam sesi ini); sudah diperbaiki dan barisnya dipulihkan dengan `scripts/db/fixes/2026-11-25_pulihkan_data_seed.py`.
- `AGENTS.md`: bagian "Disiplin data dan uji" ditambahkan.

---

## 25 November 2026 - T6d2 (seragamkan hak input Masul + jejak pengisi)

- **Keputusan Mudir:** Masul Al Quran, Masul Wasilah, dan Masul Ghayah boleh **input capaian, catatan, dan kehadiran di SEMUA halaqah domainnya**. Tetap ditolak: domain lain, bulan terkunci, bulan 0, menghapus. Pengampu tetap hanya halaqahnya. Menggantikan keputusan 3d.
- **Migrasi `20261125000017_masul_input_domain.sql`**: satu aturan tulis untuk ketiga domain; policy khusus `wasilah`/`ghayah` dihapus; kolom `updated_by`/`updated_at` + trigger `catat_jejak` pada capaian, kehadiran, catatan.
- **Migrasi `20261125000018_catat_jejak_tanpa_jwt.sql`**: trigger tidak menyentuh baris lama saat `auth.uid()` NULL (seed/skrip), agar jejak seed tidak tertimpa.
- **Kode**: `roles.ts` (`hanyaHalaqahDiampu` kini hanya Musyrif/ah & Mudarris/ah, fungsi baru `bolehInputDomain`), `InputAlQuranPage.tsx`, `InputWasilahPage.tsx`, `TabelCapaian.tsx` (`ambilSemua` menggantikan `.limit(2000)`).
- **Uji**: `test_t6d2_masul_input.py` **68/68**; `test_t6d2_e2e_masul.py` **14/14**; matriks RLS **67 OK / 8 SKIP / 0 GAGAL**; seluruh uji lama hijau (T6a 14/14, T6b 29/29, DB 16/16, regresi 7/7, Excel 7/7, smoke).
- **Perbaikan data**: 1 baris capaian Wasilah sisa uji matriks dihapus; 1 baris kehadiran Ghayah yang hilang dipulihkan; kedua skrip uji diperbaiki agar tidak lagi meninggalkan/menghapus baris (baris sasaran uji hapus kini dibuat di dalam transaksi; uji T6d2 memeriksa hitungan per domain).
- Dokumen: STATUS 2k + catatan data terbuka, HANDOVER 3f (menggantikan 3d) & 3g, SPEC bagian 3 dan 8, FILE-MAP.

---

### Langkah [6] - Jawaban Mudir + verifikasi & penutupan celah
- **Signup**: celah ditemukan — signup tertutup hanya karena provider email dimatikan, yang **ikut mematikan login**; dengan email valid signup berhasil. Ditutup dengan `disable_signup=true` (provider email aktif). Uji `scripts/qa/test_auth_signup_closed.py` **9/9**.
- **`students_without_halaqah`**: jalur "tampil semua" hanya untuk koneksi admin tanpa JWT (skrip lokal/service_role) — dipertahankan; authenticated tanpa profil/musyrif/mudarris **0 baris**, anon ditolak. Uji `test_students_without_halaqah_p6.py` 6/7 (1 SKIP).
- **`attendance_guard_override`**: migrasi `20261124000010_attendance_guard_revoke.sql` mencabut EXECUTE dari authenticated/PUBLIC/anon; trigger tetap jalan.
- **Uji regresi** `scripts/qa/regression_execute.py` **7/7**: 20 fungsi public tanpa EXECUTE anon; musyrif tak bisa mengubah data lewat fungsi admin.
- **Uji DB pra-T6** kini **16/16**; uji Rabiul Awwal mengharapkan 19 — **DIKOREKSI di [6a] menjadi 3**.
- **Smoke E2E browser** `scripts/qa/smoke_e2e.py`: 29/29 lokal (7 role, Mudir simpan+hapus satu capaian), 29/29 di react-router 7, 28/28 produksi.
- **react-router 7.18.6 di-merge** ke `main` setelah smoke lulus (izin Mudir); `npm audit` react-router bersih.
- **Data Awal tahun kedua**: tanpa bulan 0, Syawwal 1448 membandingkan Ramadhan 1447; ditulis di `docs/SPEC.md` 4a-1; uji `test_data_awal_tahun_kedua.py` 5/5.
- `docs/DATA-NOTES.md`: rentang Excel dikoreksi `BZ5:B113` → `BZ5:BZ113`. Favicon ditambahkan (menghapus 404 konsol).

### Langkah [6a] - Koreksi data: Hari Efektif Rabiul Awwal = 3 (24 November 2026)
- **Koreksi Mudir:** Hari Efektif Rabiul Awwal (bulan 6, Al Qur'an) = **3 hari** adalah **BENAR** (libur ~2 pekan lebih). Perubahan 3→19 adalah kekeliruan.
- Pemulihan 19→3: `scripts/db/fixes/2026-11-24_rabiul_awwal_revert_to_3.sql`. Skrip lama 3→19 **dibatalkan** (penghenti keras, hanya riwayat).
- Bukti: `scripts/qa/compare_rabiul_awwal_excel.py` **7/7 PASS** — HE, Hadir, izin/sakit/alpha, label+posisi capaian cocok dengan Excel untuk 109 santri; sampel 15. Tidak ada kolom turunan tersimpan yang berubah (Hadir/selisih dihitung view).
- Uji `run_pre_t6_db_tests.py` kembali mengharapkan **3** (`E_hari_efektif_rabiul_awwal_3`), 16/16 PASS. Seluruh QA lain hijau; smoke E2E 29/29.
- `AGENTS.md`: ditambahkan aturan "nilai Hari Efektif kecil bisa sah (libur); jangan diubah tanpa konfirmasi Mudir".
- Dokumen diselaraskan: DATA-NOTES 3a, SPEC 4a-2, STATUS, HANDOVER 3b, FILE-MAP.

### T5c - Percepat halaman Input Al Qur'an (pencarian item di server)
- Migrasi `20261124000011_curriculum_search.sql`: RPC `curriculum_items_search(subject, q, limit 60)` & `curriculum_items_by_ids(ids)`; indeks GIN trigram pada label; `pg_trgm` di skema `extensions`.
- `DropdownCari` mendapat mode `diServer` (tunda 200 ms, urutan skor sama dengan versi klien); `InputPage` tidak lagi mengunduh 9.177 item; `KotakBelumLengkap` memakai data halaqah & pengampu dari halaman induk.
- Hasil: halaman siap **3,0-4,0 s -> 1,44-1,95 s**; permintaan item **128 -> 2**; payload ~1,4 MB -> ~0,55 MB. **Target <1 detik belum** (penundaan jaringan). Perhitungan identik (114 baris dibandingkan).
- Uji regresi menangkap 31 fungsi ekstensi terbuka ke anon -> dipindah ke skema `extensions`; kini 0.
- QA: `npm test` 14/14, tsc/build lulus, DB 16/16, regresi 7/7, smoke E2E 29/29.

### T5c-2 - Satu permintaan per tahap halaman Input (25 November 2026)
- Migrasi `20261124000012_input_alquran_data.sql`: RPC `input_alquran_boot()` dan `input_alquran_data(halaqah, bulan, bulan_lalu)`.
  `SECURITY INVOKER`, cek `is_staff()`, EXECUTE hanya authenticated/service_role, anon ditolak.
- `InputPage`: ±20 permintaan berurutan -> **2 RPC**; aturan "hanya halaqah diampu" tetap di React; nama halaqah tidak dikirim.
- `KotakBelumLengkap`: opsi `tunda` agar tidak menahan form.
- Hasil: halaman siap **1,44-1,95 s -> 0,97 s median produksi** (0,93-0,99 s lokal); HP 360 ~0,95-1,05 s; permintaan data 3.
- Perhitungan identik (114 baris; paket RPC vs view: 0 beda). QA: npm test 14/14, DB 16/16, regresi 7/7, smoke 29/29 lokal & 28/28 produksi.

### T6d - Tab domain di halaman Capaian (25 November 2026)
- `src/components/TabDomain.tsx` (baru, komponen bersama): tab Al Qur'an / Ilmu Wasilah / Ilmu Ghayah memakai `<Link>`, jadi tab aktif tercermin di URL. HP 360: tiga tab dibagi rata, tinggi sentuh 44 px, tanpa geseran samping; desktop: sebaris.
- `CapaianPage` memakai tab; `InputPage` memakai komponen yang sama (fungsi `PemilihDomain` lama dihapus — tidak ada duplikat).
- Menu Capaian tidak lagi ber-submenu di menu samping/bilah bawah (digantikan tab). `roles.ts`: `DOMAIN_URUT`, `domainCapaianUntuk`.
- Hak akses tidak berubah: ketiga domain tetap dapat dilihat semua staf (RLS `is_staff`); RLS/view/perhitungan tidak disentuh.
- Uji `test_t6d_tab_capaian.py` **28/28** lokal & produksi; smoke 43/43 lokal, 42/42 produksi.

### T6b - Input Ilmu Wasilah & Ilmu Ghayah (25 November 2026)
- Migrasi `000013`: `wasilah_input_boot`, `wasilah_input_form`, `wasilah_input_save`, `wasilah_can_write`. Input sekali per halaqah x mapel, disalin ke semua anggota aktif dalam satu transaksi (semua-atau-tidak-sama-sekali). Bulan 0 & bulan terkunci ditolak. SECURITY INVOKER, cek staf di dalam fungsi, anon tanpa EXECUTE.
- Migrasi `000014`: Hadir & Hari Efektif dari `v_attendance` (sebelumnya form menghitung di React - dilarang).
- Migrasi `000015`: keputusan Mudir - Masul Wasilah/Ghayah = penanggung jawab domain (policy tulis).
- Migrasi `000016`: koreksi temuan uji - policy 000015 ikut memberi Masul Al Quran akses semua halaqah Al Qur'an; dibatasi ke wasilah/ghayah.
- Halaman `/input/wasilah` & `/input/ghayah` (plus `/input/alquran`): satu RPC per tahap, pencarian item di server, satu dropdown per mata pelajaran. Halaman siap **0,86-0,87 s**.
- Uji: DB `test_t6b_input_wasilah.py` **29/29**; E2E `test_t6b_e2e.py` **14/14**; matriks RLS **44 OK/8 SKIP/0 GAGAL**; smoke per role **43/43**.

### T6c - "Bulan lalu" tampil sejak awal (25 November 2026)
- Laporan Mudir: keterangan "Bulan lalu" baru muncul setelah item dipilih. Kini selalu tampil, termasuk saat dropdown masih kosong; datanya dari view.
- Uji E2E Al Qur'an bertambah langkah a2 (bulan Jumadal Akhir): 3 dropdown kosong + "Bulan lalu" berisi. **10/10**.

### T6a - Tabel capaian Ilmu Wasilah & Ilmu Ghayah (25 November 2026)
- `src/pages/TabelWasilah.tsx` (baru): per mata pelajaran Lalu / Kini / Selisih / target, lalu tabel anggota Nama Santri, Hadir/HE, Izin, Sakit, Alpha, Catatan (SPEC 5.6). Semua angka dari `v_monthly_report`/`v_attendance`.
- `TabelCapaian.tsx`: tulisan "dikerjakan pada T6" dihapus; anggota hanya `left_on is null`; mata pelajaran dari `halaqah_subjects`.
- `PemilihTahunBulan.tsx`: notifikasi "data belum lengkap" per domain (dulu selalu "capaian Al Qur'an").
- **DUMMY (izin Mudir):** `scripts/db/fixes/2026-11-25_he_wasilah_ghayah_dummy.sql` - Hari Efektif Wasilah/Ghayah = Al Qur'an bulan 1-7 + kehadiran 0/0/0. Excel sumber tidak punya kolom HE. Wajib diganti data asli (T8/T10).
- Uji `scripts/qa/test_t6a_tabel.py` **14/14**; tampilan diuji Playwright (Mudir) untuk kedua domain, konsol bersih.

### T5c-3 - Perbaikan bug label dropdown Input (25 November 2026)
- **Laporan Mudir (produksi):** setelah memilih item, dropdown tetap menulis "— belum diisi —".
- **Akar masalah:** pada mode pencarian server (T5c), `opsi` dropdown hanya berisi item yang sudah tersimpan; item yang baru dipilih tidak masuk daftar sehingga `DropdownCari` tidak menemukan labelnya. Akibat turunan: keterangan "Bulan lalu" dan centang "khatam" juga tidak muncul karena item baru tidak dikenali.
- **Perbaikan:** `DropdownCari` menyimpan objek pilihan (nilai+label+siklik) dan meneruskannya lewat `onChange`; `FormInputAlQuran` menyimpan item baru beserta label & siklik; `InputPage` menyertakan `siklik` pada hasil cari dan membuang `itemTambahan` yang menduplikasi `items`.
- **Data:** 2.036 baris tetap utuh; 0 baris baru hari ini. Uji E2E menyimpan satu capaian dummy lalu mengembalikan baris itu persis (diverifikasi).
- **Celah uji lama:** smoke hanya memeriksa halaman termuat & simpan, tidak teks tombol dropdown. Uji baru `scripts/qa/test_input_dropdown_e2e.py` **9/9 LULUS**: label tampil setelah pilih dari daftar/pencarian, khatam muncul, simpan -> database cocok -> muat ulang label tetap tampil. Reproduksi: `scripts/qa/repro_input_dropdown.py`.
- QA lain hijau: npm test 14/14, DB 16/16, regresi 7/7, Excel 7/7, RLS 38 OK/8 SKIP/0 GAGAL, smoke 29/29 lokal.

### Langkah [1] - Audit dan hardening fungsi
- Daftar 18 fungsi public; migrasi `20261121000007_harden_function_grants.sql`: cabut `EXECUTE` anon/PUBLIC, grant hanya authenticated+service_role, `SET search_path` fungsi INVOKER.
- Uji DB pra-T6 (`scripts/qa/run_pre_t6_db_tests.py`).

### Langkah [2] - Keputusan bulan 0 dan santri tanpa halaqah
- Aturan bulan 0 (Data Awal) ditetapkan: bukan bulan efektif/target, bukan bulan input staf; migrasi `20261121000008_month_zero_not_open.sql` (`month_is_open(bulan 0)=false`).
- NIS 023/024 dibiarkan sebagai kasus uji "santri yang tidak ikut semua halaqah"; `scripts/qa/test_no_halaqah.py` (9/9 PASS).

### Langkah [3] - Perbaikan data
- ~~Hari Efektif Rabiul Awwal 3→19~~ **DIBATALKAN 24 Nov 2026:** 3 hari adalah nilai **BENAR** (libur ~2 pekan lebih). Lihat koreksi [6a].

### Langkah [4] - Notifikasi "santri belum punya halaqah"
- Migrasi `20261121000009_students_without_halaqah.sql`: fungsi `students_without_halaqah`(_count) security definer, cek `can_manage`, revoke anon.
- UI di `KotakBelumLengkap.tsx` (perluasan "data belum lengkap", bukan sistem baru). Uji 13/13 PASS.

### Langkah [5] - Audit lengkap + dokumentasi
- Matriks RLS otomatis `scripts/qa/rls_matrix.py` (38/46 OK, 8 SKIP, 0 GAGAL).
- Uji unit `tests/audit-rules.test.mjs` (npm test 14/14).
- Analisis kinerja muat item (9.177 item Al Qur'an) + 3 opsi; **belum diubah**.
- react-router: kedua advisory tertambal hanya di mayor 7; diuji di branch `chore/react-router-fix` (tidak di-merge).
- Rencana ESLint; `check_repo_safety.py` diperkuat (pola VERCEL_OIDC_TOKEN, sb_secret, service_role, postgres://).
- `npm run typecheck` dan `npm run build` lulus.

---

## 22 November 2026

### A-G - Persiapan dan rilis awal
- **A. Alat**: Node 26.13, npm 11.20, Python 3.12.16, git 2.39, gh 2.105. Tidak ada yang perlu dipasang.
- **B. Proyek**: kerangka Vite + React + TypeScript + Tailwind; `npm install`, `typecheck`, dan `build` hijau.
- **C. Git dan GitHub**: repo publik `pencapaiansantrikusafa-cpu/kusafa-app`; hook `.githooks/pre-commit` menjalankan pemeriksaan keamanan.
- **D. Supabase**: project `kusafa` (Singapore); 6 migrasi diterapkan; 18 tabel dengan RLS, 44 kebijakan.
- **E. Seed**: `build_seed.py` berhasil tanpa galat; data dummy dimuat (9 bidang, 158 buku, 10.954 item, 109 santri, 38 halaqah, 327 target, 2.036 capaian).
- **F. Uji lokal**: aplikasi tersambung ke Supabase.
- **G. Vercel**: situs produksi aktif.

### T2 - Login, kerangka, dan menu per role
- Halaman login bahasa Indonesia, profil dari tabel `profiles`, menu berbeda per role.
- Kerangka: header, menu samping yang bisa dilipat jadi ikon, bilah bawah untuk HP.

### T3 - Tabel capaian halaqah Al Qur'an
- Tabel per halaqah dan bulan: Lalu / Kini / Selisih per bidang, target bulanan, Hadir/HE.
- Sorotan merah muda untuk selisih di bawah target, kuning untuk Hadir kurang dari Hari Efektif, selalu disertai teks.
- Sel kosong tampil "belum diisi", bukan 0.
- Dropdown Tahun dan Bulan dipisah; nama musyrif/ah dan pengampu ditampilkan.
- Submenu Capaian (Al Qur'an, Ilmu Wasilah, Ilmu Ghayah) bisa diketuk, termasuk dalam mode ikon.

### T4 - Halaman satu santri
- Grafik dan tabel riwayat per rentang Semester 1 / Semester 2 / satu tahun.
- Grafik memakai posisi kumulatif; bulan kosong memutus garis (bukan 0).
- Tilawah, Tahfidz, dan Kitabah dalam satu kotak grafik; kehadiran di kotak terpisah.

### T5 - Input capaian Al Qur'an
- Formulir per santri: Tilawah, Tahfidz, Kitabah, izin/sakit/alpha, Hari Efektif khusus (Mudir/Admin saja), catatan.
- Simpan langsung ke database (`progress_entries`, `attendance`, `monthly_notes`); isi tersimpan tampil lagi saat dibuka.
- Putaran Tilawah: pilihan "khatam, mulai putaran baru" hanya untuk buku siklik dan bila putaran bulan lalu diketahui; putaran = putaran bulan lalu + 1.
- Konfirmasi "Capaian lebih kecil dari bulan lalu. Pengulangan atau khatam?" menahan simpan sampai dijawab (aplikasi tidak menebak).
- Peringatan bila bulan sesudahnya sudah terisi (putaran bulan berikutnya perlu ditinjau).
- Bulan terkunci: simpan dinonaktifkan dan pesan galat database ditampilkan apa adanya.
- Uji unit aturan putaran: `tests/putaran.test.mjs` (6 uji).

## 23 November 2026

### Audit dokumentasi dan verifikasi kondisi nyata (sesi ini)
- **Diperiksa langsung**: `npx tsc --noEmit` lulus (0 galat), `npm run build` berhasil (2,34 dtk, 475,43 kB/gzip 136,20 kB), `npm run test` 6/6 lulus, `python scripts/check_repo_safety.py` lolos. Tidak ada skrip `lint`.
- **Supabase diverifikasi via query**: 6 migrasi tercatat, 18 tabel semua RLS aktif (44 kebijakan), 4 view, 18 fungsi `public`, hitung baris tabel sesuai STATUS, `month_domain_settings` hanya domain `alquran` bulan 1-7, 7 presensi Ramadhan tanpa capaian memang sudah 0 (599 presensi).
- **Vercel/produksi**: situs `https://kusafa-app.vercel.app` HTTP 200; bundel produksi sama dengan build lokal commit `cdb7c98`.
- **Dokumen diperbarui**: `docs/STATUS.md`, `docs/HANDOVER.md`, `docs/FILE-MAP.md`, `docs/DATA-NOTES.md`, `README.md`, `docs/CHANGELOG.md` disesuaikan dengan fakta terverifikasi. Koreksi: fungsi `public` = 18 (bukan 19); kerentanan npm = 2 sedang (`react-router`/`react-router-dom`).
- **Tidak ada perubahan logika aplikasi.** Tidak ada rahasia/data santri yang di-commit.

### T5b - Perbaikan masukan
- Semua dropdown memakai `DropdownCari` (ada kotak pencarian).
- Halaqah yang ditawarkan mengikuti amanah (`hanyaHalaqahDiampu`).
- Notifikasi "Data belum lengkap - awal tahun sampai bulan berjalan": kolom musyrif/ah, ringkasan x/y terisi per bulan, saringan halaqah untuk Mudir/Admin/Masul Al Quran.
- Tabel notifikasi: kepala kolom beku dua arah (atas dan kiri).
- Submenu mode ikon kembali melayang dan menutupi isi halaman.

### T5 - Uji browser dengan akun pengampu
- Simpan sungguhan dari browser berhasil: 3 bidang tertulis ke `progress_entries` lalu tampil lagi setelah muat ulang. Data uji dihapus kembali.
- **Perbaikan:** ringkasan kehadiran menampilkan "izin 0, sakit 0, alpha 0" untuk bulan yang belum diisi. Kini "—" (kosong bukan 0).
- **Perbaikan:** item dropdown terduplikasi karena `useMemo` mengubah state (peringatan kunci ganda React). Kini memo murni.

### T5 - Perapian atas keputusan Mudir
- **Dropdown selalu melayang di atas semua isi**: panel dipindahkan ke `<body>` (portal) dengan `LAPISAN_DROPDOWN = 60`. Sebelumnya terpotong kartu/`rounded-xl` dan tertutup kotak notifikasi. Bila ruang di bawah sempit, panel terbuka ke atas.
- **Pencarian dropdown mengutamakan nomor**: "88" atau "menyalin 88" langsung menemukan "Menyalin - 88"; panel menulis "Menampilkan 60 dari N".
- **Label item memakai nama mata pelajaran**: "Tahfidz · An Naba' - 40".
- **Dialog konfirmasi memakai teks dropdown**, bukan angka posisi.
- **Konfirmasi hanya untuk bidang yang diubah**; bidang yang sudah mundur tetapi tidak disentuh diberi penanda ⚠. Selisih dibaca dari `v_monthly_report`.
- **Data Ramadhan dirapikan**: 7 baris kehadiran tanpa capaian dihapus (presensi 606 → 599).

### Dokumentasi
- Ditambahkan `docs/STATUS.md` (sumber kebenaran status) dan `docs/FILE-MAP.md` (peta kode dan database).
- `docs/HANDOVER.md`, `docs/DATA-NOTES.md`, `README.md`, dan `AGENTS.md` disusun ulang agar sesuai kondisi nyata.
- **Koreksi angka**: jumlah capaian dummy yang mundur dari bulan sebelumnya adalah **69** (Tahfidz 27, Kitabah 26, Tilawah 16), bukan 43 seperti tertulis pada catatan sebelumnya.

---

## Belum dikerjakan
T6 (tabel dan input Wasilah/Ghayah), T7 (target dinamis), T8 (kurikulum, halaqah, santri, kalender, Hari Efektif & kunci bulan), T9 (QA otomatis), T10 (hapus data dummy, repo privat).
