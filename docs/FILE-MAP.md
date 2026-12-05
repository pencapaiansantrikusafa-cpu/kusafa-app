# FILE-MAP - peta kode KUSAFA

Diperbarui 1 Desember 2026. Satu baris per berkas penting: apa fungsinya.
Dibaca bersama `docs/STATUS.md` (kondisi nyata) dan `docs/HANDOVER.md` (serah terima).

---

## 1. Akar repo

| Berkas | Fungsi |
|---|---|
| `index.html` | Halaman tunggal Vite; memuat `/src/main.tsx`. |
| `package.json` | Skrip `dev`, `build`, `preview`, `typecheck`, `test`, `seed:build`, `seed:users`, `db:sql`. Tidak ada `lint`. |
| `vite.config.ts` | Konfigurasi Vite + plugin React. |
| `tsconfig.json` | Konfigurasi TypeScript (mode ketat). |
| `tailwind.config.js` | Tema Tailwind; warna `kusafa` dan `kusafa-light`. |
| `postcss.config.js` | Tailwind + autoprefixer. |
| `vercel.json` | Aturan penulisan ulang rute agar aplikasi satu halaman tidak 404 di Vercel. |
| `public/.htaccess` | Aturan penulisan ulang rute untuk hosting cPanel/Apache. |
| `.env.example` | Contoh nama variabel lingkungan (tanpa nilai). |
| `.githooks/pre-commit` | Hook: menjalankan `check_repo_safety.py --staged` sebelum tiap commit. Aktif lewat `git config core.hooksPath .githooks`. |
| `AGENTS.md` | Aturan kerja tetap untuk agent/developer. |
| `README.md` | Ringkasan proyek, status, cara setup dan deploy. |
| `docs/SPEC.md` | Aturan bisnis, role, model data (sumber kebenaran aturan). |
| `docs/STATUS.md` | Status tiap tahap dan kondisi nyata database/deploy. |
| `docs/HANDOVER.md` | Serah terima untuk sesi berikutnya. |
| `docs/FILE-MAP.md` | Berkas ini. |
| `docs/DATA-NOTES.md` | Pemetaan Excel dan temuan data terbuka. |
| `docs/CHANGELOG.md` | Ringkasan perubahan per tahap. |
| `qa-output/` | **T8a [2a-1]**: tujuan keluaran uji (JSON + tangkapan layar), **gitignored**. Semua `OUT`/`HASIL`/`FOTO` skrip `scripts/qa/` menulis ke sini. |
| `docs/qa/` | **T8a [2a-1]**: hanya **bukti sengaja** — 8 tangkapan layar notifikasi (`t7/`, `t7c3/`) + laporan bertanggal historis + `t8a/BUKTI.md`. Keluaran hidup tidak lagi ditulis ke sini. **T9 (pekerjaan 1)**: bukti tangkapan layar `t9/ganti-bulan-berjalan-360.png`. |
| `docs/CATATAN-TAHAPAN.md` | Catatan khusus T6-T10 (tidak mengubah urutan tugas). |
| `prompts/OPENCODE.md` | Urutan tugas T0-T10. |
| `prompts/00-SETUP-OTOMATIS.md` | Prompt setup awal (arsip). |

---

## 2. `src/` - aplikasi React

### 2.1 Titik masuk

| Berkas | Fungsi |
|---|---|
| `src/main.tsx` | Melekatkan React ke `#root`; membungkus `BrowserRouter` + `AuthProvider` + `StrictMode`. |
| `src/App.tsx` | Daftar rute. Bila belum login menampilkan `LoginPage`; setelah login memakai `AppLayout`; menu yang belum dibuat memakai `PlaceholderPage`. |
| `src/index.css` | Impor Tailwind + gaya dasar. |
| `src/vite-env.d.ts` | Tipe variabel lingkungan Vite. |

### 2.2 `src/components/`

| Berkas | Fungsi |
|---|---|
| `DialogDasar.tsx` | **T9 (pekerjaan 1)**: kerangka bersama **SEMUA** dialog/modal. Portal ke `<body>` (keluar dari konteks `isolate` AppLayout, jadi `z-50` benar-benar di atas bilah menu bawah `z-30`), footer aksi tetap terlihat (`data-dialog-aksi`, tidak ikut tergulir), safe-area (`env(safe-area-inset-bottom)`), isian bisa digulir, `role="dialog"`+`aria-modal`, panel dropdown `z-60` tetap di atas dialog. Dipakai **12 komponen** (DialogAksiPaket/AksiTarget/GantiBulanBerjalan/HapusCapaian/HariEfektif/KunciBulan/RiwayatSantri/RiwayatTarget, FormTarget, FormTargetPaket, KonfirmasiPutaran, dialog detail di `TabelCapaian`). |
| `AppLayout.tsx` | Kerangka setelah login: header, menu samping (bisa dilipat jadi ikon), bilah bawah untuk HP, isi halaman ber-`isolate`. **T8a [2b-2]**: header menampilkan **tanggal Hijriah hari ini** untuk semua role di samping **Keluar** (desktop `23 Jumadal Akhir 1448 H` + label `Umm al-Qura`; HP 360 px bentuk ringkas `23 Jum. Akhir 1448 H`), tombol Keluar `min-h-11` (≥44 px), tanpa geser samping. Hitungan dari `src/lib/hijri.ts`. |
| `AuthProvider.tsx` | Menyediakan profil pengguna yang login (dari tabel `profiles`) ke seluruh aplikasi. |
| `NavLinks.tsx` | Menu dan ikon SVG-nya; submenu "Capaian" (Al Qur'an, Ilmu Wasilah, Ilmu Ghayah). |
| `DropdownCari.tsx` | **Satu-satunya dropdown** yang boleh dipakai. Punya kotak cari (cocok teks + nomor), panel dilayangkan ke `<body>` dengan `LAPISAN_DROPDOWN = 60`, dan menulis "Menampilkan 60 dari N". Menyimpan objek pilihan (label & `siklik`) di state agar label tetap tampil walau item tidak ada di daftar/hasil pencarian terakhir; `onChange` meneruskan objek pilihan. |
| `PemilihTahunBulan.tsx` | Dua dropdown terpisah: Tahun Hijriyah dan Bulan. Tidak pernah digabung. |
| `PemilihHalaqah.tsx` | Dropdown halaqah berlabel "HLQ-PA-1 - Ust. Fulan 1" + fungsi `ambilGuru()`, `ambilPengampu()`, `halaqahDiampu()` untuk menyaring sesuai amanah. |
| `KotakBelumLengkap.tsx` | Kotak "Data belum lengkap" (awal tahun s.d. bulan berjalan): ringkasan x/y per bulan, tabel santri belum lengkap dengan kepala kolom beku dua arah, saringan halaqah. **T7**: bagian Target (menunggu persetujuan, target DUMMY, sasaran belum punya target) untuk Masul domainnya/Mudir/Admin. **T7c [3c]**: untuk Wasilah/Ghayah memakai `target_belum_domain` (kekurangan = mapel aktif tanpa target bulan depan; "Tuntas, menunggu keputusan Masul"; Level 6 tak dihitung; jumlah & daftar sesuai database). **T7e**: jadi **accordion tertutup** default (klik/`Enter`, `aria-expanded` + `aria-controls="kotak-belum-lengkap-isi"`) dengan **lencana** ikon+teks+angka (amber "⚠ Data belum lengkap — N hal" / hijau "✓ Lengkap"); `bulanId` opsional (Capaian/Target memakai `target_bulan_berjalan`); perbaikan bug mengirim `bulanId` (bukan `bulanEfektif`) ke `target_belum_domain`. **T8a [2b-2]**: strip **pengingat pergantian bulan** di kepala kotak (`data-pengingat="kalender"`, tidak bisa ditutup, tanpa tautan untuk pengampu, tidak menambah angka N); lencana amber "Data belum lengkap" (tanpa N) bila pengingat aktif, termasuk saat HE bulan berjalan kosong; daftar HE belum diatur: bulan berjalan dulu lalu `+N bulan sebelumnya`; pemicu D dihitung di browser dari `src/lib/hijri.ts`. |
| `FormTarget.tsx` | **T7**: form ajukan/ubah target (alquran per santri harian; wasilah/ghayah per halaqah bulanan), pilihan target massal Al Qur'an, bulan berlaku default bulan berjalan, peringatan + centang konfirmasi bulan lewat/terkunci (hanya Mudir/Admin), catatan. Semua tulis lewat RPC. |
| `DialogAksiTarget.tsx` | **T7**: dialog Setujui / Tolak (alasan **wajib**) / Batalkan, dengan centang konfirmasi bila bulan berlaku lewat atau terkunci. |
| `DialogRiwayatTarget.tsx` | **T7**: riwayat target satu sasaran dari RPC `riwayat_target` (nilai, periode, status, pengaju/penyetuju/penolak, alasan, catatan). |
| `KonfirmasiPutaran.tsx` | Dialog "Capaian lebih kecil dari bulan lalu. Pengulangan atau khatam?" - memakai teks dropdown, bukan angka posisi. |
| `GrafikGaris.tsx` | Grafik garis SVG sederhana; bulan kosong ditampilkan kosong (bukan 0). |
| `GrafikGabungan.tsx` | Beberapa garis dalam satu kotak; garis putus-putus untuk kehadiran. |
| `KalenderList.tsx` | **T8a [2b-1]**: daftar bulan 0–12 halaman Pengaturan kalender. Desktop 1280 px = tabel (Bulan, Hari Efektif, Keterangan, Status kunci, Data belum lengkap, Aksi); HP 360 px = kartu per bulan tanpa geser samping (tombol ≥44 px). Bulan 0 tanpa isian/kunci; HE kosong "⚠ belum diatur"; "Buka kunci" hanya tampil bila `bolehBukaKunci`. |
| `DialogHariEfektif.tsx` | **T8a [2b-1]**: dialog isi Hari Efektif (angka bulat 0–31) + keterangan (≤120 karakter) lewat `simpan_hari_efektif`; galat server tampil di bawah isian; bila RPC melaporkan santri terdampak, dialog konfirmasi berisi jumlahnya muncul sebelum menyimpan (`p_setuju=true`). |
| `DialogKunciBulan.tsx` | **T8a [2b-1]**: konfirmasi `kunci_bulan`/`buka_kunci_bulan`; saat mengunci menampilkan jumlah "data belum lengkap" bulan+domain; "Buka kunci" hanya tersedia bagi Mudir/Admin (Masul hanya mengunci). |
| `DialogGantiBulanBerjalan.tsx` | **T8a [2b-1]**: dialog ganti **bulan berjalan** global (Mudir/Admin) lewat `set_bulan_berjalan`; menjelaskan akibat (bulan lama "lewat", bulan baru jadi default, batas kotak "Data belum lengkap"); bulan 0 tidak ditawarkan; dua dropdown Tahun+Bulan terpisah. |

### 2.3 `src/lib/`

| Berkas | Fungsi |
|---|---|
| `supabase.ts` | Klien Supabase dari `VITE_SUPABASE_URL` + `VITE_SUPABASE_ANON_KEY`. Tidak boleh memakai kunci service role. |
| `auth-context.ts` | Konteks React untuk profil pengguna. |
| `roles.ts` | Tipe role, label role lengkap (Masul Al Quran, Masul Wasilah, Masul Ghayah), daftar menu per role, `hanyaHalaqahDiampu()` (kini hanya Musyrif/ah & Mudarris/ah), `bolehInputDomain()` (Masul = semua halaqah domainnya), `batasiPemberitahuan()`, `isPeninjau()`. **T8a [2b-1]**: `domainKalenderUntuk()`, `bolehKelolaKalender()`, `bolehGantiBulanBerjalan()`, `bolehBukaKunci()` + menu Pengaturan untuk Masul (path `/pengaturan/kalender`). |
| `hijri.ts` | **T8a [2b-2]**: satu sumber hitung **tanggal Hijriah hari ini** (Umm al-Qura, selalu `Asia/Jakarta`, jam bisa disuntik lewat `window.__KUSAFA_JAM_UJI__`). Nama bulan memakai ejaan aplikasi dari **nomor bulan global 1–12** (bukan nama Intl / bukan `month_no` TA). Juga `bulanGlobalDariApp()` dan `bulanHijriahSudahLewat()` (banding **bulan** saja). Bila Intl `islamic-umalqura` tidak tersedia → `null`, tanpa galat. Dipakai `AppLayout` (header) dan `KotakBelumLengkap` (pengingat). |
| `laporan.ts` | Tipe baris `v_monthly_report` + pemformat angka. **Tidak** menghitung selisih/target/kehadiran (itu di database). |
| `putaran.ts` | Aturan putaran Tilawah: `bolehKhatam()`, `putaranUntukSimpan()`. Diuji di `tests/putaran.test.mjs`. |
| `posisi.ts` | Pemanggil RPC `item_position` dengan cache, dipakai form input saat memeriksa capaian lebih kecil dari bulan lalu. |
| `ambil-semua.ts` | Pengambil bertahap: Supabase membatasi 1.000 baris per permintaan, jadi daftar panjang wajib memakai ini. |
| `target.ts` | **T7**: pembungkus RPC target (`ajukan_target`, `ubah_target`, `setujui_target`, `tolak_target`, `batalkan_target`, `ajukan_target_massal_alquran`, `riwayat_target`, `target_info_konfirmasi`), tipe `BarisTarget`, dan `STATUS_LABEL`/`STATUS_GAYA`. Tidak ada aturan target dihitung di sini. |
| `kalender.ts` | **T8a [2b-1]**: tipe baris `kalender_matriks` (`BarisKalender`, `MatriksKalender`) + hasil `simpan_hari_efektif`/`kunci_bulan`, dan `bulanUnik()` untuk pemilih bulan berjalan. Angka tetap dari database. |

### 2.4 `src/pages/`

| Berkas | Fungsi |
|---|---|
| `LoginPage.tsx` | Formulir login (email + kata sandi) lewat Supabase Auth. |
| `CapaianPage.tsx` | Halaman Capaian per domain; memilih halaqah, tahun, bulan. **T7e**: tab domain di **atas** judul. |
| `TabelCapaian.tsx` | Tabel capaian halaqah + nama pengampu; **T6e**: tombol "Hapus capaian" per santri & "Hapus semua <mapel>" (massal) hanya untuk Mudir/Admin, memanggil RPC hapus. **T7e**: kotak "data belum lengkap" paling atas konten. |
| `DialogHapusCapaian.tsx` | **T6e**: dialog konfirmasi hapus (menyebut santri/jumlah, bidang, bulan, nilai), peringatan putaran, centang konfirmasi bulan terkunci/bulan sesudahnya. |
| `TabDomain.tsx` | Komponen **bersama** tab domain (Al Qur'an / Ilmu Wasilah / Ilmu Ghayah) untuk halaman Capaian, Input, **Target**, dan **Pengaturan kalender** (`dasar` = `/capaian`, `/input`, `/target`, `/pengaturan/kalender`). Memakai `<Link>` ke `${dasar}/${domain}` sehingga tab aktif tercermin di URL; HP 360 tiga tab dibagi rata, tinggi sentuh 44 px. |
| `InputPage.tsx` | Pemilih domain halaman Input; rute `/input`, `/input/alquran`, `/input/wasilah`, `/input/ghayah`. Domain mengikuti role (`domainInputUntuk`). |
| `InputAlQuranPage.tsx` | Halaman Input Al Qur'an (T5/T5c-2); isi tidak berubah, hanya berkas dipisah dari pemilih domain. |
| `InputWasilahPage.tsx` | Halaman Input Ilmu Wasilah/Ghayah: `wasilah_input_boot` + `wasilah_input_form`, pencarian item server, batas halaqah sesuai amanah. |
| `FormInputWasilah.tsx` | Form input Wasilah/Ghayah: satu dropdown per **mata pelajaran** (bukan per santri), label pilihan disimpan beserta objeknya, tabel anggota dengan Hadir/HE dari database. Pesan sesudah simpan membedakan "capaian tersimpan, target masih usulan" (T7h 1b) dari simpan biasa. |
| `TabelWasilah.tsx` | Tabel capaian Ilmu Wasilah & Ilmu Ghayah (T6a): ringkasan Lalu/Kini/Selisih/target per mata pelajaran + tabel anggota (Hadir/HE, Izin, Sakit, Alpha, Catatan). Angka dari view; mata pelajaran dari `halaqah_subjects`. **T7c [3b]**: menampilkan label butir target + status "Tercapai"/"Kurang N butir" ("–" bila tak ada target disetujui). |
| `TabelAlQuran.tsx` | Tabel Al Qur'an: kolom per bidang berisi Lalu / Kini / Selisih, target, Hadir/HE, sorotan di bawah target. Target kosong ditampilkan `–` (0 tetap `0`). |
| `TargetPage.tsx` | **T7**: tab 3 domain rute `/target`, `/target/alquran`, `/target/wasilah`, `/target/ghayah` (domain mengikuti role). |
| `TargetDomainPage.tsx` | **T7**: daftar target satu domain; saringan Tahun+Bulan terpisah, halaqah (batas amanah untuk pengampu), mata pelajaran, status; tombol Ajukan/Ubah/Setujui/Tolak/Batalkan/Riwayat; tabel desktop + kartu ringkas HP 360 px. Nama sasaran/mapel/bulan/pelaku lewat embed PostgREST. Baca `targets` langsung; tulis hanya lewat RPC. **T7c [3b]**: Wasilah/Ghayah memakai `TabelTargetHalaqah` (satu baris per halaqah) + bulk `setujui_target_halaqah` + konfirmasi bulan terkunci/lewat (Mudir/Admin). |
| `TabelTargetHalaqah.tsx` | **T7c [3b]**: matriks target Wasilah/Ghayah satu baris per halaqah (kolom = mapel aktif bulan itu), sel berisi label butir target + status + pengaju/penyetuju, tombol Setujui/Tolak/Batalkan/Ubah/Riwayat + "Setujui semua target halaqah ini"; HP = kartu per halaqah tanpa tabel lebar. |
| `AlquranPaketPage.tsx` | **T7d [2/2]**: halaman `/target/alquran` SATU baris per santri (tiga bidang = satu paket). Saringan halaqah (default per amanah)/bulan berlaku/status; satu panggilan `target_paket_matriks` per halaqah; aksi per paket + "Setujui semua target halaqah ini"; dirute dari `TargetPage.tsx` saat `domain=alquran`. Wasilah/Ghayah tetap `TargetDomainPage.tsx`. |
| `TabelTargetPaket.tsx` | **T7d [2/2]**: tabel desktop (Sasaran, Tilawah, Tahfidz, Kitabah, Berlaku mulai, Status, Pengaju/penyetuju, Aksi) + kartu HP 360 px (tiga nilai berjajar, tanpa geser samping). Sel kosong "–"; nilai menunggu "berlaku → menunggu". Tombol Setujui/Tolak/Batalkan/Riwayat per paket. |
| `FormTargetPaket.tsx` | **T7d [2/2]**: form ajukan paket — 3 isian angka (kosong = tidak berubah, tolak 0/negatif), bulan default bulan berjalan, mode massal per halaqah + kotak kecualikan santri, konfirmasi bulan lewat/terkunci (Mudir/Admin). |
| `DialogAksiPaket.tsx` | **T7d [2/2]**: dialog setujui / tolak (alasan wajib, tampil ke pengaju) / batalkan (pengaju, `diajukan`) per paket + konfirmasi bulan lewat/terkunci. |
| `DialogRiwayatSantri.tsx` | **T7d [2/2]**: riwayat target seorang santri, dikelompokkan per bidang dan per paket (`riwayat_target` per bidang), tanpa RPC baru. |
| `SantriPage.tsx` | Halaman satu santri: pilih domain + rentang (Semester 1/2/satu tahun), grafik dan riwayat. |
| `InputPage.tsx` | Halaman Input: pilih halaqah + tahun + bulan, daftar santri, Hari Efektif domain, kotak belum lengkap. Memuat item per buku (label diberi nama mata pelajaran). **T7e**: judul + teks pengantar **dinamis per domain** ("Input Al Qur'an"/"Input Ilmu Wasilah"/"Input Ilmu Ghayah"); judul lama di halaman domain dihapus. |
| `FormInputAlQuran.tsx` | Formulir input per santri: Tilawah/Tahfidz/Kitabah, izin/sakit/alpha, Hari Efektif khusus, catatan; konfirmasi hanya untuk bidang yang diubah; penanda ⚠ untuk yang sudah mundur. |
| `PlaceholderPage.tsx` | Bingkai "belum diisi" untuk menu T7-T8. |
| `PengaturanKalenderPage.tsx` | **T8a [2b-1]**: halaman `/pengaturan/kalender/<domain>` (menu Pengaturan). Tab domain di atas judul; kartu bulan berjalan global; daftar bulan 0–12 satu panggilan `kalender_matriks` per tab; dialog HE/kunci/ganti bulan; respons usang diabaikan saat ganti tab. Akses: Mudir/Admin semua domain, Masul domainnya, pengampu dialihkan. |

---

## 3. `supabase/`

| Berkas | Fungsi |
|---|---|
| `config.toml` | Konfigurasi Supabase CLI (acuan; Site URL diatur manual di dashboard). |
| `migrations/20261121000001_core_calendar.sql` | Tahun ajaran, bulan Hijriyah, Hari Efektif + kunci bulan per domain. |
| `migrations/20261121000002_students_curriculum.sql` | Santri, wali, level, bidang, buku, item kurikulum. |
| `migrations/20261121000003_halaqah.sql` | Halaqah, anggota, mata pelajaran per halaqah, pengampu/jadwal. |
| `migrations/20261121000004_targets_progress.sql` | Target, capaian (`progress_entries`), kehadiran, catatan bulanan. |
| `migrations/20261121000005_functions_views.sql` | Fungsi bantu (posisi, hak akses, urut ulang) dan view laporan. |
| `migrations/20261121000006_rls.sql` | Semua kebijakan Row Level Security. |
| `migrations/20261121000007_harden_function_grants.sql` | Hardening fungsi: cabut `EXECUTE` anon/PUBLIC, grant hanya authenticated+service_role, `SET search_path` pada fungsi INVOKER. |
| `migrations/20261121000008_month_zero_not_open.sql` | Bulan 0 (Data Awal) bukan bulan input staf: `month_is_open(bulan 0, domain)` = false; bulan 1-12 tetap ikut `is_locked`. |
| `migrations/20261121000009_students_without_halaqah.sql` | Notifikasi "santri belum punya halaqah": fungsi `students_without_halaqah`(_count) security definer, periksa `can_manage` di dalam fungsi, `revoke` anon. |
| `migrations/20261124000010_attendance_guard_revoke.sql` | Cabut `EXECUTE` `attendance_guard_override()` dari authenticated/PUBLIC/anon (fungsi trigger; trigger tetap jalan karena SECURITY DEFINER). |
| `migrations/20261124000012_input_alquran_data.sql` | T5c-2: RPC `input_alquran_boot()` (halaqah+bulan+pengampu) & `input_alquran_data()` (seluruh isi form dalam satu JSON; angka dari view, tidak dihitung ulang). |
| `migrations/20261124000011_curriculum_search.sql` | T5c: RPC `curriculum_items_search` (cari item per bidang, maks 60, skor = versi klien) & `curriculum_items_by_ids`; indeks GIN trigram label; `pg_trgm` di skema `extensions`; EXECUTE hanya authenticated/service_role. |
| `migrations/20261125000017_masul_input_domain.sql` | T6d2: satu aturan tulis untuk **ketiga domain** (`is_full_access` ATAU Masul domainnya ATAU pengampu halaqah, dengan `month_is_open`); hapus tetap hanya Mudir/Admin. Menambah `updated_by`/`updated_at` di `progress_entries`, `attendance`, `monthly_notes` + trigger `catat_jejak`. |
| `migrations/20261125000019_hapus_capaian_log.sql` | T6e: RPC `hapus_capaian_info`/`hapus_capaian`/`hapus_capaian_massal_info`/`hapus_capaian_massal` (cek `is_full_access()` di dalam fungsi) + tabel `change_log` + trigger `catat_perubahan` (UPDATE/DELETE tiga tabel). |
| `migrations/20261125000020_log_abaikan_update_kosong.sql` | T6e: `catat_perubahan` mengabaikan UPDATE yang tidak mengubah nilai (cegah log palsu dari pemulihan data). |
| `migrations/20261125000018_catat_jejak_tanpa_jwt.sql` | T6d2: trigger `catat_jejak` tidak menyentuh baris lama bila `auth.uid()` NULL (seed/skrip), supaya jejak seed tidak tertimpa. |
| `migrations/20261126000021_targets_dinamis.sql` | T7a: helper `target_*`, view target bulan 0/kasus (f) + target individu/halaqah. |
| `migrations/20261126000022_targets_rpc.sql` | T7a: RPC `ajukan_target`, `setujui_target`, `tolak_target`. |
| `migrations/20261126000023_targets_rpc2.sql` | T7a: RPC `ubah_target`, `ajukan_target_massal_alquran`, `riwayat_target`. |
| `migrations/20261126000024_targets_grants.sql` | T7a: `EXECUTE` RPC target hanya `authenticated`; anon dicabut. |
| `migrations/20261126000025_targets_rpc_fix_volatile.sql` | T7a: RPC tulis `VOLATILE`; perbaikan validasi massal. |
| `migrations/20261126000026_targets_view_f_fix.sql` | T7a: `target_monthly` NULL bila Hari Efektif kosong; bulan 0 NULL. |
| `migrations/20261126000027_targets_view_tiebreak.sql` | T7a: tiebreak `created_at desc, id desc` saat beberapa target seord. |
| `migrations/20261126000028_targets_status_cancel.sql` | T7a: enum `target_status` + `dibatalkan`. |
| `migrations/20261126000029_targets_rpc_only_audit_cancel.sql` | T7a: hapus policy tulis + cabut privilege tulis; RPC `batalkan_target`. |
| `migrations/20261126000030_targets_massal_xor_fix.sql` | T7a: massal Al Qur'an tetap per santri (bukan halaqah). |
| `migrations/20261126000031_targets_audit_semantics.sql` | T7a: `catat_jejak_target` mencatat pengubah, pengaju asli tetap. |
| `migrations/20261127000033_halaqah_mapel_aktif.sql` | **T7c [2/3]**: `halaqah_mapel_aktif(halaqah, bulan)` sumber tunggal mapel aktif (+ `bulan_berikutnya`, `mapel_butir_terakhir`, `mapel_tuntas`, `halaqah_tanpa_mapel`); `wasilah_input_boot`/`form` memakainya. |
| `migrations/20261204000048_t8b_mapel_periode.sql` | **T8b [1/2] sesi A (QA saja)**: tabel `halaqah_subject_periods` (masa berlaku mapel per halaqah) + trigger urutan bulan + RLS baca staf/tulis RPC; backfill **78 periode terbuka** dari `halaqah_subjects`; `halaqah_mapel_aktif` kini sadar bulan (`p_bulan NULL` = berlaku sekarang), `halaqah_tanpa_mapel` baca periode. `halaqah_subjects` tidak diubah. |
| `migrations/20261204000049_t8b_mapel_usulan.sql` | **T8b [1/2] sesi B (QA saja)**: tabel `halaqah_mapel_proposals` + `halaqah_mapel_proposal_items` + enum `halaqah_usulan_status`; helper `pengampu_utama_halaqah` (Q6), `target_cek_mapel_aktif`, `target_mapel_diblokir`, internal `terapkan_mapel_halaqah` (tutup/buka periode + sinkron cermin `halaqah_subjects` dalam transaksi yang sama, Q5); `target_validasi_tujuan` 7-param (cek mapel pindah ke trigger bulan-aware); trigger `target_cek_mapel_aktif_trg` pada `targets` **hanya INSERT** (Q4: target baru untuk mapel berhenti ditolak, target lama utuh); RPC `usul/setujui/tolak/batalkan/tetap_mapel_halaqah` + baca `usul_mapel_matriks`/`riwayat_mapel_halaqah`. Domain Al Qur'an ditolak (Q1). |
| `migrations/20261204000050_t8b_tadabbur.sql` | **T8b [1/2] Bagian 2 (QA saja)**: kolom `tadabbur text` (nullable) di `monthly_notes` + CHECK `monthly_notes_tadabbur_alquran` (tadabbur non-NULL hanya untuk domain `alquran`); `input_alquran_data` menyertakan kunci `tadabbur` pada objek `catatan`. RLS `notes_*` tidak diubah (aturan tulis Catatan otomatis berlaku untuk kolom tadabbur). |
| `migrations/20261205000051_t8b_wajib_tadabbur.sql` | **T8b [1/2] Bagian 2B (QA saja)**: pengaturan **wajib Tadabbur** (default nonaktif). Kolom `app_settings.wajib_tadabbur_mulai_month_id uuid` nullable (NULL = nonaktif); helper `tadabbur_wajib(p_bulan)` (SECURITY DEFINER, stable, GRANT authenticated; in-scope = `ord(month) >= ord(mulai)`); RPC `set_wajib_tadabbur(p_mulai_month_id)` (Mudir/Admin; NULL = nonaktifkan; bulan 0/tak dikenal DITOLAK); trigger `catat_setelan_app` (audit). RLS note tidak berubah. |
| `migrations/20261205000052_t8b_anggota_bulan.sql` | **T8b [1/2] SESI C (QA saja)**: anggota halaqah **per bulan**. Kolom `halaqah_members.joined_month_id`/`left_month_id` (FK `hijri_months`; NULL = sejak awal / masih aktif; baris seed tidak diubah); trigger `halaqah_members_satu_aktif` (satu keanggotaan aktif per santri per domain per bulan); helper `anggota_boleh_ubah` (bulan berjalan/lalu/mendatang per role); RPC `pindah_santri`/`keluar_anggota`/`batalkan_keluar` (tanpa DELETE, atomik, domain sama); RPC baca `anggota_bulan`/`riwayat_keanggotaan`; `mapel_tuntas`+`input_alquran_data`+`wasilah_input_form`+`wasilah_simpan_gabungan` sadar bulan. |
| `migrations/20261205000053_t8b_halaqah_pengampu.sql` | **T8b [1/2] SESI D (QA saja)**: pengampu **per mapel**, hari/sesi, halaqah. Kolom `halaqah_teachers.is_active` (default true; ganti/hentikan = `is_active=false`, bukan DELETE); filter `is_active` pada `teaches_halaqah_subject`/`student_in_taught_halaqah`/`student_in_taught_domain`/`pengampu_utama_halaqah`/`wasilah_input_boot`; trigger audit `catat_perubahan_halaqah` (halaqahs/members/teachers/subjects); RPC `buat_halaqah`/`ubah_halaqah` (is_active)/`pengampu_boleh_ubah` (Masul domain+Mudir/Admin; pengampu TIDAK)/`tetap_pengampu` (utama+pendamping; hari/sesi opsional; mapel wajib aktif bulan berjalan)/`hentikan_pengampu`/`pengampu_halaqah`. |
| `migrations/20261127000034_wasilah_simpan_gabungan.sql` | **T7c [2/3]**: RPC `wasilah_simpan_gabungan(halaqah, bulan, capaian, target, konfirmasi)` (capaian + target bulan depan satu transaksi), `wasilah_target_bulan_depan` (DEFINER), `halaqah_status_tuntas` (notifikasi Masul). |
| `migrations/20261202000047_t7h_target_usulan_gabungan.sql` | **T7h**: `wasilah_target_bulan_depan` tidak lagi menolak perubahan saat target sudah disetujui — target disetujui tetap berlaku, perubahan menjadi usulan `diajukan`; `wasilah_simpan_gabungan` menambah hasil `target_diajukan`/`target_disetujui_tetap` untuk pesan UI. |
| `migrations/20261127000035_v_monthly_report_tujuan_akhir.sql` | **T7c [2/3]**: `v_monthly_report` (+base) menambah `target_item_id, target_label, target_pos, target_tercapai, target_kurang, target_status` untuk Wasilah/Ghayah; Al Qur'an identik. |
| `migrations/20261128000036_kewajiban_target_gabungan.sql` | **T7c [3/3]**: notifikasi `target_belum_domain` (mapel aktif halaqah yang belum punya target hidup untuk bulan depan; tuntas & Level 6 dikecualikan), `halaqah_mapel_aktif` dipakai bersama, `bulanan`/`tahunan` tetap; kewajiban target bulan depan untuk mapel yang capaianannya disimpan. |
| `migrations/20261129000037_rls_select_performa.sql` | **T7c [3c]**: performa RLS — policy tulis `for all` (`items_write`, `books_write`, `halaqahs_write`, `halaqah_subjects_write`, `halaqah_teachers_write`, `halaqah_members_write`, `subjects_write`) dipecah menjadi `insert`/`update`/`delete` (syarat sama persis) dan syarat baca dibungkus `using ((select public.is_staff()))` agar dievaluasi sekali per perintah. RPC `target_belum_domain` **3,56 s → 0,11 s** (menghapus galat `57014 statement timeout`). Hak akses tidak berubah. |
| `migrations/20261129000038_targets_paket_alquran.sql` | **T7d [1/2]**: kolom `targets.pengajuan_id` (uuid; NULL baris lama) + backfill per (santri, bulan, status, dibuat) → 327 baris Al Qur'an jadi 109 paket; index `pengajuan` + `(santri, bulan, status)`; RPC paket `ajukan_target_paket`, `setujui_paket`, `tolak_paket` (alasan wajib), `batalkan_paket` (pengaju, `diajukan` saja), `ajukan_target_massal_alquran_paket`, `setujui_semua_alquran_halaqah`; helper `santri_halaqah_alquran` + `pengampu_halaqah_alquran`. Tanpa EXECUTE anon. |
| `migrations/20261129000039_targets_paket_matriks_baca.sql` | **T7d [1/2]**: RPC baca `target_paket_matriks(halaqah, bulan)` — matriks satu baris per santri (nilai berlaku + menunggu per bidang, berlaku_mulai, status ringkas, pengaju/penyetuju). Satu query `targets` + agregat `FILTER` (tanpa fungsi per baris); hak di dalam fungsi. |
| `migrations/20261129000041_targets_paket_matriks_grants.sql` | **T7d [2/2]**: mengembalikan hak eksekusi `target_paket_matriks` — cabut dari `public`/`anon`, berikan ke `authenticated` dan peran backend — karena hak itu hilang saat `000040` me-recreate fungsi, membuat `test_targets_t7` (EXECUTE anon) gagal. Tidak mengubah skema data. |
| `migrations/20261130000042_t8a_kalender_bulan_berjalan.sql` | **T8a [1/2]**: tabel baru `app_settings` (`bulan_berjalan_month_id`, `updated_by/at`, 1 baris) + RPC `set_bulan_berjalan` (Mudir/Admin); `target_bulan_berjalan`/`target_info_konfirmasi` membaca penanda itu; kolom `month_domain_settings.keterangan` + `simpan_hari_efektif` menerimanya; RPC `kunci_bulan`/`buka_kunci_bulan` (Masul kunci domain sendiri, hanya Mudir/Admin buka; hitung "data belum lengkap"); view/ fungsi `kalender_matriks` (39 baris, bulan 0–12 × 3 domain, label tahun); trigger `catat_perubahan_setelan` mengaudit `app_settings`+`month_domain_settings` (check `change_log.aksi` + `insert`); REVOKE EXECUTE PUBLIC/anon untuk semua fungsi baru. |
| `migrations/20261201000045_t8a2_label_bulan_ta.sql` | **T8a [2a-2]**: `target_paket_matriks` memakai label bulan seragam `"Rabiul Akhir 1448 H (TA 1447)"` / `"Data Awal (TA 1447)"`; tidak menyentuh tabel/hak. Diterapkan ke produksi T8a [2a-5]. |
| `migrations/20261202000046_t8a4_anon_grants_revoke.sql` | **T8a [2a-4]**: cabut SEMUA hak `anon` pada table/view/sequence `public` + default privilege role `postgres` untuk anon; `authenticated`/`service_role` tidak berubah. Diterapkan ke produksi T8a [2a-5] (anon REST 401/42501). |
| `migrations/20261126000032_targets_tujuan_akhir.sql` | **T7c**: kolom `targets.target_item_id` (FK `curriculum_items`), `amount` boleh kosong untuk Wasilah/Ghayah, constraint `targets_bentuk_check`, unique index `targets_satu_diajukan_uk`, trigger `target_validasi_butir` (butir milik buku mapel & aktif), RPC `ajukan_target`/`ubah_target` versi butir (parameter baru DEFAULT NULL, tanpa overload), `setujui_target_halaqah` (bulk), `riwayat_target` + butir/buku, `REVOKE EXECUTE` PUBLIC+anon untuk seluruh keluarga fungsi target. |
| `seed/01_curriculum.sql`, `seed/02_school_data.sql` | Hasil `build_seed.py`. **Tidak di-commit** (`.gitignore`) karena berisi data. |
| `.temp/` | Berkas kerja Supabase CLI. Tidak di-commit. |

Migrasi **tidak boleh diubah** setelah dijalankan. Perubahan skema = berkas baru `20261125000019_...`
(nomor `000010`-`000018` sudah terpakai).

---

## 4. `scripts/` dan `tests/`

| Berkas | Fungsi |
|---|---|
| `scripts/check_repo_safety.py` | Memeriksa repo sebelum commit: menolak `.env`, `.xlsx`, `.zip`, seed SQL, `users.csv`, token, kunci rahasia. |
| `scripts/db/fixes/2026-11-25_hapus_kehadiran_jumadal_ula.sql` | T6e: hapus 7 baris kehadiran Jumadal Ula percobaan Admin (0/0/0, tanpa capaian). Aman dijalankan ulang. |
| `scripts/db/fixes/2026-11-25_hapus_kehadiran_ramadhan.sql` | **T6d3** (keputusan Mudir): hapus baris kehadiran Ramadhan tanpa capaian. Aman dijalankan ulang; jalankan sesudah seed. |
| `scripts/db/fixes/2026-11-25_pulihkan_shafar.sql` | **T6d3**: pulihkan izin/sakit/alpha Shafar (37 baris berbeda) sesuai seed/Excel. |
| `scripts/db/fixes/2026-11-25_pulihkan_capaian_024.sql` | **T6d3**: masukkan kembali 1 baris seed yang hilang (024 Kitabah Dzul Qa'dah "Menyalin - 25"). |
| `scripts/db/fixes/2026-11-25_pulihkan_data_seed.py` | **T6d3**: pemulihan umum baris seed yang hilang/berbeda + jejak. `--jalankan` untuk menulis. |
| `scripts/db/fixes/2026-11-25_he_wasilah_ghayah_dummy.sql` | **DUMMY**: Hari Efektif Wasilah & Ghayah = Al Qur'an bulan 1-7 + baris kehadiran 0/0/0. Idempoten, tidak menimpa nilai yang ada. Wajib diganti data asli. |
| `scripts/db/fixes/2026-11-24_rabiul_awwal_revert_to_3.sql` | Pemulihan Hari Efektif Rabiul Awwal 19 → 3 (koreksi Mudir). |
| `scripts/db/fixes/2026-11-24_rabiul_awwal_effective_days.sql` | **DIBATALKAN** — skrip 3→19 keliru; hanya jejak riwayat, diberi penghenti keras. |
| `scripts/db/env_db.py` | **T7g**: resolusi koneksi per lingkungan (`--env qa|prod`). Prod baca `.env.local`, QA baca `.env.qa.local` (variabel `QA_*`). `tolak_prod()` membuat skrip yang MENULIS menolak produksi; `describe()` mencetak host/ref tanpa kata sandi. TIDAK pernah menimpa `.env.local` atau menyalin `QA_DATABASE_URL` ke `DATABASE_URL`. **T7g-B**: `users_csv()`/`users_csv_untuk_target()` (berkas kata sandi per lingkungan), `env_path_override()`/`ambil_env()`/`kunci_env()` (arahkan skrip uji ke `.env.qa.local` saat `QA_TARGET=qa`), `guard_qa()` (host/ref QA ≠ produksi), `cocok_target()` (tolak `--env` vs `BASE_URL` tak cocok). |
| `scripts/db/run_sql.py` | Menjalankan berkas SQL atau satu query ke database tanpa `psql`; `--env qa|prod` (bawaan prod). Menolak berkas seed/fixes ke produksi kecuali `--ya-saya-yakin-prod`. Tidak pernah mencetak URL/kata sandi. |
| `scripts/db/apply_migrations.py` | **T7g**: `npm run qa:db:apply` — menerapkan SEMUA `supabase/migrations` berurutan ke proyek QA, idempoten (yang sudah tercatat dilewati), mencatat ke `schema_migrations`. `--rekam-saja` untuk mencatat versi tanpa menjalankan SQL. Tidak mengubah isi berkas migrasi. |
| `scripts/seed/build_seed.py` | Membangun `supabase/seed/*.sql`, `scripts/seed/output/users.csv`, dan `seed-report.md` dari 5 file Excel. |
| `scripts/seed/create_auth_users.py` | Membuat akun dummy di Supabase Auth (`--env qa|prod`; bawaan prod). Menulis = hanya QA (`tolak_prod` + `cocok_target`); baca berkas kata sandi sesuai `--env` (`users.qa.csv` / `users.prod.csv`, gitignored). |
| `scripts/seed/smoke_login.py` | Menguji login beberapa akun dummy tanpa browser; kata sandi tidak dicetak. |
| `scripts/seed/requirements.txt` | Dependensi Python untuk skrip seed. |
| `scripts/qa/db_fingerprint.py` | **T6d3**: sidik jari database (19 tabel, jumlah baris + checksum md5). `--simpan` sebelum uji, `--banding` sesudah; hasil wajib SAMA. `--env qa|prod` (**T7g**) untuk membandingkan QA vs produksi. Hanya membaca. |
| `scripts/qa/pulihkan_data.py` | **T6d3**: simpan salinan penuh `progress_entries`/`attendance`/`monthly_notes`/`targets` lalu pulihkan persis (nilai + jejak). **T7 [2/2]**: parameter `urus` membatasi baris yang boleh disentuh uji, sehingga baris baru milik orang lain (mis. Mudir mencoba `/target`) tidak dihapus. Dipakai semua uji yang menulis. |
| `scripts/qa/test_t6e_hapus_capaian.py` | T6e (35 uji, transaksi + ROLLBACK): role, pratinjau, hapus satu/massal, bulan terkunci, bulan sesudahnya, bulan 0, log DELETE/UPDATE tiga tabel, log tanpa JWT, log tidak bisa diubah/dihapus/ditulis. |
| `scripts/qa/test_t6e_e2e_hapus.py` | T6e E2E (16 uji): Masul tanpa tombol hapus, dialog (santri/bulan/nilai), hapus satu & massal, bulan terkunci minta centang, data dipulihkan persis. |
| `scripts/qa/test_t6e_uji_penerimaan.py` | T6e **uji penerimaan** (15 uji): 3 baris capaian percobaan Mudir dihapus lewat UI; log 3 DELETE; sidik jari tepat -3/+3. Tidak dipulihkan. |
| `scripts/qa/test_t6e_langkah0_pengampu.py` | T6e langkah 0 (12 uji): E2E Simpan Mudarris/ah, Musyrif/ah, halaqah Level 6; data dipulihkan persis. |
| `scripts/qa/test_seed_bersih.py` | **T6d3**: uji penjaga sesudah seed (capaian 2.039, Ramadhan tanpa capaian 0, kehadiran 606/756/749, Wasilah/Ghayah 0, catatan 0). Hanya membaca. |
| `scripts/qa/compare_alquran_full_excel.py` | **T6d3**: banding Excel **PENUH** (109 santri, semua bulan 1-7, kehadiran + capaian). Hanya membaca. |
| `scripts/qa/rls_matrix.py` | Matriks RLS role × tabel × operasi (94 OK / 3 SKIP); tiap probe transaksi sendiri + ROLLBACK — termasuk baris sasaran uji hapus yang dibuat **di dalam** transaksi agar tidak tertinggal. |
| `scripts/qa/test_t6d2_masul_input.py` | T6d2 (68 uji, transaksi + ROLLBACK): ketiga Masul boleh insert/update capaian+kehadiran+catatan di semua halaqah domainnya, ditolak di domain lain/bulan terkunci/bulan 0, tidak boleh hapus; jejak `entered_by`/`updated_by`; hitungan baris per domain tidak berubah. |
| `scripts/qa/test_t6d2_e2e_masul.py` | T6d2 E2E (14 uji): ketiga Masul melihat semua halaqah domainnya, domain lain dialihkan, Simpan menulis capaian dengan `entered_by`, Musyrif tetap satu halaqah, data & jejak dipulihkan. |
| `scripts/qa/run_pre_t6_db_tests.py` | Uji DB pra-T6 (16 uji): trigger Hari Efektif, bulan terkunci, RLS lintas halaqah, `can_manage`, Hari Efektif Rabiul Awwal = **3** (libur). |
| `scripts/qa/test_no_halaqah.py` | Santri tanpa halaqah di suatu domain: tidak tampil, RLS menolak penulisan. |
| `scripts/qa/test_students_without_halaqah.py` | Notifikasi per role (Mudir/Admin semua domain, Masul domainnya, Musyrif/Mudarris 0). |
| `scripts/qa/test_students_without_halaqah_p6.py` | Jalur "tampil semua" fungsi: authenticated tanpa profil/musyrif/mudarris 0 baris, koneksi admin melihat semua, anon ditolak. |
| `scripts/qa/regression_execute.py` | Regresi: tiap fungsi public tanpa `EXECUTE` anon **dan tanpa `EXECUTE` PUBLIC** (loop `pg_proc` + `aclexplode`); musyrif tak bisa mengubah data lewat fungsi admin. |
| `scripts/qa/test_auth_signup_closed.py` | `disable_signup=true`, signup ditolak `signup_disabled`, login 7 role berhasil. |
| `scripts/qa/measure_input_perf.py` | Ukur waktu siap halaman Input, jumlah permintaan, byte item (Playwright; `VIEWPORT=360`, `ULANG=n`, `HASIL=...`). |
| `scripts/qa/test_t6d_tab_capaian.py` | E2E tab domain: terlihat di 1280 & 360 px, tanpa geseran samping, sentuh >= 44 px, klik mengganti isi & URL, muat ulang & tombol kembali bekerja, tab per role, menu lama tidak ada. |
| `scripts/qa/test_t6b_input_wasilah.py` | Uji tulis Wasilah/Ghayah (29 uji, transaksi + ROLLBACK): salinan ke anggota, luar halaqah aman, anggota keluar aman, bulan 0/terkunci, item salah, RLS per role, Masul per domain, anon. |
| `scripts/qa/test_t6b_e2e.py` | E2E tampilan Wasilah/Ghayah: pilih -> label tampil, simpan -> database semua anggota, muat ulang -> label tetap; data uji dipulihkan. |
| `scripts/qa/test_t6a_tabel.py` | Uji baca T6a (14 uji): angka dari view, santri tanpa halaqah tidak muncul, bulan kosong bukan 0, HE DUMMY Wasilah/Ghayah = Al Qur'an bulan 1-7, kehadiran 0/0/0, anon 0 baris. |
| `scripts/qa/test_t7h_target_usulan.py` | **T7h** (10 uji, transaksi + SAVEPOINT/ROLLBACK): 1a pengampu mengajukan; **1b** target sudah disetujui + butir berbeda → capaian tersimpan, target disetujui tetap, usulan baru `diajukan`; pengampu mengosongkan target ditolak; bulan terkunci ditolak; Masul domain/Mudir/Admin ganti langsung; Masul domain lain ditolak. |
| `docs/qa/T7H-PEMETAAN-UJI.md` | Pemetaan 36 pernyataan `test_t7_target_tulis.py` (dipensiunkan) ke uji pengganti. |
| `scripts/qa/test_t7c_simpan_gabungan.py` | **T7c [2/3]** (18 uji, transaksi + ROLLBACK): simpan gabungan berhasil, ditolak tanpa target (capaian tak tersimpan), tuntas dikecualikan, bulan terakhir tanpa target, hak per role & lintas domain, target di bawah capaian, Level 6, lintas buku Tercapai/Kurang N, `v_monthly_report` Al Qur'an identik. |
| `scripts/qa/test_t7c_target_tujuan.py` | **T7c** (48 uji, transaksi + ROLLBACK): bentuk target (Al Qur'an panggilan lama tetap jalan; Wasilah/Ghayah wajib butir, amount ditolak jelas), constraint, satu target menunggu (penggantian + unique index), hak per role & lintas domain, bulk `setujui_target_halaqah` (termasuk bulan terkunci), ubah/batal, `v_monthly_report` Al Qur'an identik, DUMMY bentuk baru, dan tidak ada overload. |
| `scripts/qa/test_t7d_paket_alquran.py` | **T7d [1/2]** (18 uji, transaksi + ROLLBACK): paket atomik (satu paket_id 3 baris), bidang kosong tidak membuat baris, minimal satu bidang, pengampu→diajukan vs Masul→disetujui, setuju/tolak (alasan wajib)/batal (hanya pengaju), paket pengganti, massal (kecualikan), setujui_semua, matriks baca + hak role, bulan lewat hanya Mudir+konfirmasi. |
| `scripts/qa/test_t7d_paket_ui_e2e.py` | **T7d [2/2]** (E2E tulis lewat UI, 13 uji): pengampu ajukan 3 bidang → satu baris "Menunggu"; atomik; paket parsial; notifikasi per paket; Masul setujui → nilai berlaku; tolak beralasan; batalkan; massal + kecualikan + "Setujui semua"; HP 360 px; pulihkan PERSIS + sidik jari SAMA. |
| `scripts/qa/test_targets_t7.py` | T7 (34 uji, transaksi + ROLLBACK): role pengaju/penyetuju, Masul lintas domain, Mudir/Admin, anon, status tidak dipakai laporan, tolak wajib alasan, ubah baris baru, massal, riwayat, bulan 0, lewat/terkunci, kasus (f), individu vs halaqah, tiebreak, bulanan tidak dikali Hadir, tulis langsung ditolak. |
| `scripts/qa/test_t8a_kalender.py` | **T8a [1/2]** (49 uji, transaksi + ROLLBACK): penanda bulan berjalan `app_settings` + `set_bulan_berjalan` (hak Mudir/Admin, diaudit), `target_bulan_berjalan`/`target_info_konfirmasi` membaca penanda, kolom `keterangan` + `simpan_hari_efektif`, `kunci_bulan`/`buka_kunci_bulan` (Masul kunci domain sendiri, hanya Mudir/Admin buka, hitung "data belum lengkap"), `kalender_matriks` (39 baris, label tahun), audit `catat_perubahan_setelan`, hak EXECUTE (authenticated ya, anon/PUBLIC tidak). |
| `scripts/qa/verify_t7_report_unchanged.sql` | T7: bandingkan rumus laporan **sebelum** vs **sesudah** untuk seluruh 2.036 baris Al Qur'an; hasil 0 beda. |
| `scripts/qa/test_t7_target_tulis.py` | T7 [2/2] E2E **menulis lewat UI/RPC** (38 uji): pengampu ajukan -> Masul setujui (laporan pakai target baru), tolak + alasan (dilihat pengampu), batalkan, Masul lintas domain, bulan lewat/terkunci butuh konfirmasi Mudir/Admin, tab & URL 1280/360 px; semua target uji bertanda `note`, dipulihkan persis, sidik jari SAMA. |
| `scripts/db/fixes/2026-11-26_t7b_target_dummy_wasilah_ghayah.sql` | T7b: DUMMY bentuk LAMA - **DIGANTIKAN T7c, jangan dijalankan** (database menolak bentuk amount). |
| `scripts/db/fixes/2026-11-26_t7c_hapus_target_dummy_lama.sql` | **T7c**: hapus DUMMY bentuk lama (`amount = 1`, tanpa butir, catatan berpola koma). Idempoten; **tidak** menyentuh DUMMY bentuk baru. |
| `scripts/db/fixes/2026-11-26_t7c_target_dummy_tujuan.sql` | **T7c**: buat DUMMY bentuk baru (satu per halaqah x mapel, butir pertama, Syawwal 1447). Idempoten; wajib diganti data asli T8/T10. |
| `scripts/qa/test_input_dropdown_e2e.py` | Uji E2E **tampilan** dropdown Input: label terpilih setelah pilih dari daftar/pencarian, centang khatam, simpan -> database -> muat ulang; memulihkan data uji. Langkah a2 memakai bulan Jumadal Ula (bulan sebelumnya Rabiul Akhir terisi). |
| `scripts/qa/test_t7_target_ui.py` | T7 [2/2] E2E **baca-saja** (38 uji, 1280 & 360 px): tab & URL halaman Target, saringan, form, dialog aksi, riwayat, notifikasi target; konsol bersih. **T7e**: membuka accordion "data belum lengkap" sebelum membaca isi `main`, dan mencari bulan yang benar-benar punya target (butir 9b) untuk uji riwayat. |
| `scripts/qa/test_t7e_ui.py` | **T7e** E2E (35 uji, 1280 & 360 px): urutan tab→judul→teks→kotak di 5 halaman, judul Input dinamis per domain, teks usang hilang, accordion tertutup→klik/Enter + `aria-expanded`, lencana amber "⚠ … N hal" vs hijau "✓ Lengkap", angka lencana = jumlah butir daftar, konsol bersih; **baca-saja**. |
| `scripts/qa/repro_input_dropdown.py` | Reproduksi bug label dropdown per langkah + sapuan dropdown tiap role (Playwright). |
| `scripts/qa/serve_dist.py` | Server statis `dist/` (SPA) untuk mengukur hasil build tanpa `serve`. **29 Nov 2026**: kini `ThreadingMixIn` (thread per koneksi) + timeout soket 30 dtk — sebelumnya `TCPServer` satu-koneksi yang kelaparan saat Chrome preconnect diam (penyebab E2E menggantung). **T7g-B**: argumen `qa` melayani `dist-qa` (bawaan `dist`). |
| `scripts/qa/qa_prepare.py` | **T7g-B**: `npm run qa:prepare` — pastikan `.env.qa.local` lengkap, bangun `dist-qa` (`vite build --mode qa` memakai variabel frontend QA), cetak label `LINGKUNGAN: QA`. |
| `scripts/qa/qa_test.py` | **T7g-B**: `npm run qa:test` — pelari suite QA: batas waktu per uji, log ke `/tmp/<uji>.log`, jalankan pembersih residu + sidik jari QA sebelum/sesudah (wajib SAMA), subset via `--hanya`. **T8a [2a-1]**: keluaran uji ditulis ke `qa-output/` (gitignored). **T8a [2b-1]**: mendaftarkan `test_t8a_ui.py` di suite. **T9 (pekerjaan 1)**: mendaftarkan `test_t9_dialog_aman.py`; sidik jari kini `--env qa` (sebelumnya keliru membandingkan produksi). **T8b sesi A**: mendaftarkan `test_t8b_mapel_aktif_identik.py` dan `test_t8b_mapel_periode_roles.py`. **T8b sesi B**: `test_t8b_mapel_usulan.py`. **T8b Bagian 2**: `test_t8b_tadabbur.py`. **T8b Bagian 2B**: `test_t8b_wajib_tadabbur.py` + `test_t8b_belum_identik.py`. |
| `scripts/qa/test_t8b_mapel_aktif_identik.py` | **T8b sesi A**: bukti 38 halaqah x 13 bulan (+NULL) = **532 sel IDENTIK** sebelum/sesudah `000048`; `halaqah_subjects` 78 utuh (jumlah+checksum); cermin == fungsi periode bulan berjalan (0 selisih); backfill 78 terbuka + idempoten; trigger urutan; GRANT fungsi/tabel; RLS aktif; anon ditolak. `--simpan <berkas>` = baseline sebelum migrasi; tanpa argumen = banding. |
| `scripts/qa/test_t8b_mapel_periode_roles.py` | **T8b sesi A**: RLS + GRANT per role (mudir, admin, 3 Masul, musyrif, mudarris, anon) pada `halaqah_subject_periods` & `halaqah_mapel_aktif`; tulis langsung staf ditolak RLS; hasil staf == owner; semua tulis di ROLLBACK. |
| `scripts/qa/test_t8b_mapel_usulan.py` | **T8b sesi B**: matriks role & aturan usul/setujui/tolak/batal/tetap (Q2/Q6); bulan berjalan/mendatang/lalu; atomik (kegagalan setelah terapkan tidak menyisakan perubahan; setujui ganda tidak dobel); cermin == fungsi bulan berjalan (Q5); target lama **utuh** setelah mapel dihentikan + RPC target baru **ditolak jelas** (Q4); `halaqah_tanpa_mapel` Level 6; anon ditolak. Semua tulis di ROLLBACK. |
| `scripts/qa/test_t8b_tadabbur.py` | **T8b Bagian 2 (16 uji)**: per role — pengampu isi & **kosongkan** (`note=''`, `tadabbur=NULL`) di bulan terbuka (jejak `entered_by` terisi otomatis); bulan terkunci & bulan 0 DITOLAK; halaqah lain DITOLAK; Masul Al Quran DITERIMA & Masul Wasilah DITOLAK; Mudir pada bulan terkunci DITERIMA; anon baca/tulis DITOLAK; CHECK `monthly_notes_tadabbur_alquran` (tadabbur domain lain DITOLAK, `NULL` dibolehkan); `input_alquran_data` memuat `tadabbur`. Pola satu transaksi: tulis + verifikasi + ROLLBACK; `monthly_notes` akhir 0 baris. |
| `scripts/qa/test_t8b_wajib_tadabbur.py` | **T8b Bagian 2B (29 uji)**: hitung "belum lengkap" DB (`kunci_bulan`/`kalender_matriks`) sadar wajib per halaqah & bulan (in-scope vs nonaktif); matriks turun `n_aktif == n_isi + 1`; saat setting NULL identik; RPC `set_wajib_tadabbur` hanya Mudir/Admin (pengampu/Masul DITOLAK); bulan 0 & tak dikenal DITOLAK; audit `catat_setelan_app`; `tadabbur_wajib` hanya untuk bulan in-scope. Semua tulis di ROLLBACK; `monthly_notes` akhir 0 baris; setting akhir NULL. |
| `scripts/qa/test_t8b_belum_identik.py` | **T8b Bagian 2B pembanding**: baseline `docs/qa/t8b_belum_baseline_2026-12-05.json` (38 halaqah x 13 bulan = 494 sel, 39 matriks); `--banding` membuktikan keluaran "belum lengkap" saat setting nonaktif IDENTIK (hash sama). |
| `scripts/qa/test_t9_dialog_aman.py` | **T9 (pekerjaan 1)** E2E baca-saja (36 uji): untuk 9 dialog pada 360 px & 1280 px — `document.elementFromPoint` di tengah tiap tombol footer = tombol itu sendiri (tidak tertutup bilah menu bawah), tinggi >= 44 px, seluruh kotak dalam layar, klik sungguhan menutup, dialog lebih tinggi dari layar tetap punya aksi terlihat, konsol bersih, dan pemeriksaan statis (tanpa `role="dialog"`/`fixed inset-0` di luar `DialogDasar`). Semua dialog ditutup Batal/Tutup (tanpa menulis data). |
| `scripts/qa/test_t8a_ui.py` | **T8a [2b-1]** E2E (36 uji, 1280 & 360 px): menu/rute Pengaturan kalender per role (Mudir/Admin semua domain, Masul domainnya, Musyrif/Mudarris ditolak), kartu bulan berjalan + dialog ganti (7→8→7), daftar bulan 0–12, isian HE + keterangan, validasi HE < izin+sakit+alpha ditolak, dialog santri terdampak, kunci/buka kunci, kunci menolak input pengampu, bulan 0 tanpa isian, label bulan seragam, waktu siap < 1,5 detik, respons usang saat ganti tab, tanpa geser samping 360 px; menulis lalu **memulihkan persis** + sidik jari QA SAMA. |
| `scripts/qa/acl_diff_rollback.py` | **T8a [2a-1]**: bukti paritas ACL — snapshot hak tabel/kolom/sequence/fungsi + default privilege + jumlah objek, jalankan berkas migrasi GRANT, lalu **ROLLBACK**; laporkan selisih. Dipakai membuktikan 000043+000044 hanya mencabut 24 hak `anon` pada `targets` di produksi; **T8a [2a-5]** membuktikan 000046 mencabut 900 hak `anon` (147 table + 752 column + 1 sequence) tanpa mengubah objek. |
| `scripts/qa/bersihkan_residu_qa.py` | **T7g-B**: hapus residu capaian Wasilah/Ghayah QA; **T8a [2a-5]**: juga menghapus **target Wasilah/Ghayah non-DUMMY** (baseline QA = produksi, hanya DUMMY). Idempoten, menolak produksi, dijalankan otomatis `qa_test.py` sebelum tiap suite. |
| `scripts/db/fixes/2026-12-02_t7c3_qa_hapus_sisa_target_uji.sql` | **T8a [2a-5]**: hapus 5 target Wasilah sisa uji (ID eksplisit) yang membuat simpan gabungan ditolak 400 P0001; QA saja, idempoten. |
| `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_periode.sql` | **T8b sesi A**: pulihkan `halaqah_mapel_aktif` dan `halaqah_tanpa_mapel` ke definisi lama (diekstrak dari `000033`); tabel periode **tidak** di-drop (data aman). Aman dijalankan ulang. |
| `scripts/db/fixes/2026-12-04_t8b_pulihkan_mapel_usulan.sql` | **T8b sesi B**: pulihkan `target_validasi_tujuan` ke definisi lama `000032` (cek cermin `halaqah_subjects`), drop trigger/fungsi/tabel baru + enum, lepas catatan migrasi `000049`. Tabel usulan hanya berisi data uji QA. Aman dijalankan ulang (`if exists`). |
| `scripts/db/fixes/2026-12-04_t8b_pulihkan_tadabbur.sql` | **T8b Bagian 2**: pulihkan `input_alquran_data` ke definisi lama `000012` (verbatim, tanpa `tadabbur`), drop CHECK `monthly_notes_tadabbur_alquran` + kolom `tadabbur`, lepas catatan migrasi `000050`. Aman dijalankan ulang (`if exists`). |
| `scripts/db/fixes/2026-12-05_t8b_pulihkan_wajib_tadabbur.sql` | **T8b Bagian 2B**: drop trigger `catat_setelan_app` + fungsi `tadabbur_wajib`/`set_wajib_tadabbur` + kolom `app_settings.wajib_tadabbur_mulai_month_id`, lepas catatan migrasi `000051`. Aman dijalankan ulang (`if exists`). |
| `scripts/db/fixes/2026-12-05_t8b_pulihkan_anggota_bulan.sql` | **T8b SESI C**: kembalikan `mapel_tuntas` ke definisi `000033` (verbatim); drop trigger `halaqah_members_satu_aktif` + fungsi `anggota_boleh_ubah`/`pindah_santri`/`keluar_anggota`/`batalkan_keluar`/`anggota_bulan`/`riwayat_keanggotaan`; drop kolom `joined_month_id`/`left_month_id`; lepas catatan migrasi `000052`. Aman dijalankan ulang (`if exists`). |
| `scripts/qa/test_t8b_anggota_bulan.py` | **T8b SESI C**: uji per-role pindah/keluar/batal + bulan berjalan/lalu/mendatang + semantic bulan + trigger satu-aktif + atomik (transaksi + ROLLBACK, tanpa menyisakan baris). |
| `scripts/qa/test_t8b_pengampu.py` | **T8b SESI D**: uji per-role tetap/hentikan pengampu + utama/pendamping + hari/sesi NULL & validasi + ganti utama (riwayat `is_active=false`, pengusul ikut utama baru) + mapel tak aktif ditolak + buat/ubah halaqah & nonaktif + audit `change_log` + atomik + akses input mengikuti `is_active` (transaksi + ROLLBACK). |
| `scripts/qa/t8b_pengampu_baseline.py` | **T8b SESI D**: baseline matriks akses pengampu (19 pengampu × 1014 sel + `pengampu_utama_halaqah` + akses santri hash + `form_boleh` + `halaqah_teachers` checksum + `wasilah_input_boot`); `--simpan`/`--banding`; hanya membaca. |
| `scripts/db/fixes/2026-12-02_qa_pulihkan_hak_anon_sementara.sql` | **T8a [2a-5]**: pulihkan GRANT anon **sementara** di QA untuk uji banding 000046; setelah uji cabut lagi dengan menjalankan ulang `000046`. QA saja. |
| `docs/DEPLOY.md` | **T7g-B**: urutan migrasi/seed/deploy per lingkungan; peringatan dependensi urutan migrasi `000042` (`app_settings` membaca `month_domain_settings`); set ulang `set_bulan_berjalan`; daftar periksa T10. |
| `scripts/qa/compare_rabiul_awwal_excel.py` | Bandingkan HE/Hadir/izin-sakit-alpha/label+posisi capaian Rabiul Awwal DB vs Excel (109 santri, sampel 15); hanya baca. |
| `scripts/qa/test_data_awal_tahun_kedua.py` | Tahun kedua tanpa bulan 0; Syawwal 1448 membandingkan Ramadhan 1447 (transaksi + ROLLBACK). |
| `scripts/qa/smoke_e2e.py` | Smoke browser Playwright 7 role; Mudir menulis lalu menghapus satu capaian (`entered_at` baru saja). **T7e**: membuka accordion "data belum lengkap" sebelum mencari "belum punya halaqah". |
| `tests/putaran.test.mjs` | 6 uji aturan putaran (khatam +27, pengulangan -577, dll). |
| `tests/audit-rules.test.mjs` | 8 uji cermin rumus SPEC (posisi lintas buku, target×Hadir, mundur, khatam, bulan terkunci). |

---

## 5. Tabel database (`public`)

Semua 18 tabel ber-RLS aktif. Kolom yang ditulis di sini hanya yang penting.

| Tabel | Kolom utama | Relasi |
|---|---|---|
| `academic_years` | `id`, `hijri_year`, `name`, `is_active` | - |
| `hijri_months` | `id`, `academic_year_id`, `month_no` (0 = Data Awal, 1 = Syawwal ... 12 = Ramadhan), `name`, `semester`, `start_date`, `end_date` | `academic_year_id` → `academic_years` |
| `month_domain_settings` | `month_id`, `domain`, `effective_days`, `is_locked`, `keterangan` | `month_id` → `hijri_months` |
| `app_settings` | `id`, `bulan_berjalan_month_id`, `wajib_tadabbur_mulai_month_id` (nullable, NULL = nonaktif), `updated_by`, `updated_at` (1 baris; penanda "bulan berjalan" global + pengaturan wajib Tadabbur) | `bulan_berjalan_month_id` → `hijri_months`; `wajib_tadabbur_mulai_month_id` → `hijri_months` |
| `subjects` | `id`, `domain`, `code`, `name`, `unit`, `sort_order`, `is_active` | - |
| `books` | `id`, `subject_id`, `name`, `stage_order`, `sort_order`, `is_cyclic`, `cycle_length`, `value_offset`, `is_active` | `subject_id` → `subjects` |
| `curriculum_items` | `id`, `book_id`, `label`, `detail`, `value`, `seq`, `is_active` | `book_id` → `books` |
| `students` | `id`, `nis`, `full_name`, `gender`, `angkatan`, `is_active` | - |
| `guardians` | `profile_id`, `student_id` | ke `profiles`, `students` |
| `student_levels` | `student_id`, `academic_year_id`, `domain`, `level_label` | ke `students`, `academic_years` |
| `profiles` | `id` (= `auth.users.id`), `full_name`, `role`, `gender`, `is_active` | - |
| `halaqahs` | `id`, `academic_year_id`, `domain`, `code`, `name`, `category`, `level_label`, `is_active` | `academic_year_id` → `academic_years` |
| `halaqah_members` | `id`, `halaqah_id`, `student_id`, `joined_on`, `left_on` | ke `halaqahs`, `students` |
| `halaqah_subjects` | `halaqah_id`, `subject_id` | ke `halaqahs`, `subjects` |
| `halaqah_subject_periods` | `id`, `halaqah_id`, `subject_id`, `effective_from_month_id`, `effective_to_month_id`, `created_by/at`, `updated_by/at` | ke `halaqahs`, `subjects`, `hijri_months`, `profiles`. **T8b sesi A**: masa berlaku mapel per halaqah; satu periode terbuka per (halaqah, mapel); RLS baca staf, tulis hanya RPC (sesi B). |
| `halaqah_teachers` | `id`, `halaqah_id`, `profile_id`, `subject_id`, `schedule_days`, `kbm_session`, `teacher_role` | ke `halaqahs`, `profiles`, `subjects` |
| `progress_entries` | `id`, `student_id`, `halaqah_id`, `subject_id`, `month_id`, `item_id`, `putaran`, `entered_by`, `entered_at` | ke `students`, `halaqahs`, `subjects`, `hijri_months`, `curriculum_items` |
| `attendance` | `student_id`, `month_id`, `domain`, `izin`, `sakit`, `alpha`, `effective_days_override` | ke `students`, `hijri_months` |
| `monthly_notes` | `student_id`, `month_id`, `domain`, `note`, `tadabbur` | ke `students`, `hijri_months` |
| `targets` | `id`, `domain`, `subject_id`, `student_id`, `halaqah_id`, `effective_month_id`, `amount`, `amount_period`, `status`, `proposed_by`, `approved_by`, `approved_at`, `alasan_tolak`, `rejected_by/at`, `entered_by/at`, `updated_by/at` | ke `subjects`, `students`, `halaqahs`, `hijri_months`, `profiles` |

Kunci unik penting: `progress_entries (student_id, subject_id, month_id)`, `attendance (student_id, month_id, domain)`, `monthly_notes (student_id, month_id, domain)`.

---

## 6. Fungsi dan view SQL

| Nama | Jenis | Fungsi |
|---|---|---|
| `item_position(item, putaran)` | fungsi | Posisi = `value + value_offset + (putaran-1) * cycle_length`. |
| `month_is_open(month, domain)` | fungsi | `not is_locked` untuk bulan+domain itu. |
| `current_app_role()` | fungsi | Role pengguna yang login. |
| `is_staff()` / `is_full_access()` / `is_any_masul()` | fungsi | Pemeriksaan hak akses dasar untuk RLS. |
| `is_masul_of(domain)` | fungsi | Apakah pengguna Masul untuk domain itu. |
| `can_manage(domain)` | fungsi | Boleh mengelola domain (Mudir/Admin/Masul domain). |
| `student_in_taught_domain(santri, domain)` | fungsi | Santri berada di halaqah domain itu yang diampu pengguna. |
| `student_in_taught_halaqah(santri, bidang)` | fungsi | Versi per mata pelajaran. |
| `teaches_halaqah_subject(halaqah, bidang)` | fungsi | Apakah pengguna mengampu mata pelajaran itu di halaqah itu. |
| `domain_of_subject(bidang)` / `domain_of_book(buku)` / `domain_of_halaqah(halaqah)` | fungsi | Menurunkan domain dari id. |
| `create_academic_year(tahun, nama, dengan_baseline)` | fungsi | Membuat tahun ajaran baru. |
| `resequence_subject(bidang)` | fungsi | Menomori ulang `value` item Wasilah/Ghayah; menolak Al Qur'an. |
| `reorder_items(buku, daftar_id)` | fungsi | Mengurutkan ulang item dalam satu buku. |
| `attendance_guard_override()` | trigger | Menjaga `effective_days_override` hanya boleh diisi Mudir/Admin. |
| `v_months_ordered` | view | Bulan berurutan + `prev_month_id` (bulan pembanding otomatis). |
| `v_monthly_report_base` | view | Dasar perhitungan laporan (posisi, posisi bulan lalu, kehadiran, target). |
| `v_monthly_report` | view | Laporan bulanan siap pakai: `pos`, `selisih`, `hadir`, `effective_days`, `target_monthly`, `below_target`, `attendance_short`, `item_label`, `prev_item_label`. **T7c [2/3]**: + `target_item_id, target_label, target_pos, target_tercapai, target_kurang, target_status` (Wasilah/Ghayah menampilkan tujuan akhir + status `Tercapai`/`Kurang N butir`; Al Qur'an NULL). |
| `v_attendance` | view | Kehadiran per santri/bulan/domain (Hadir dihitung database). |
| `target_bulan_berjalan(domain)` | fungsi | Bulan berjalan per domain (bulan non-0 dengan setting terbaru). |
| `target_info_konfirmasi` / `target_cek_konfirmasi` | fungsi | Deteksi bulan lewat/terkunci dan wajib konfirmasi. |
| `target_boleh_ajukan` / `target_validasi_bentuk` | fungsi | Cek hak pengaju dan bentuk target per domain. |
| `ajukan_target` / `setujui_target` / `tolak_target` | fungsi | RPC target (tolak wajib alasan). |
| `ubah_target` | fungsi | Membuat baris target baru; baris lama tetap. |
| `ajukan_target_massal_alquran` | fungsi | Membuat target Al Qur'an per santri dalam satu halaqah. |
| `ajukan_target_paket` / `setujui_paket` / `tolak_paket` / `batalkan_paket` | fungsi | **T7d [1/2]**: pengajuan target Al Qur'an SATU PAKET per santri (satu `pengajuan_id`; kosong = tidak berubah; atomik; pengampu→diajukan, Masul Al Quran/Mudir/Admin→disetujui). |
| `ajukan_target_massal_alquran_paket` / `setujui_semua_alquran_halaqah` | fungsi | **T7d [1/2]**: paket massal per halaqah (satu paket/santri, bisa kecualikan) dan setujui semua paket menunggu halaqah. |
| `target_paket_matriks(halaqah, bulan)` | fungsi | **T7d [1/2]**: matriks satu baris per santri — nilai berlaku per bidang (disetujui terbaru ≤ bulan), nilai menunggu, berlaku_mulai, status ringkas, pengaju/penyetuju; satu query. |
| `santri_halaqah_alquran` / `pengampu_halaqah_alquran` | fungsi | **T7d [1/2]**: halaqah Al Qur'an santri saat ini; cek pengampu halaqah. |
| `riwayat_target` | fungsi | Riwayat target satu sasaran (santri/halaqah + mapel). |
| `batalkan_target` | fungsi | Pengaju membatalkan target `diajukan` (tidak menghapus). |
| `catat_jejak_target` | trigger | Mengisi `entered_*`/`updated_*` target. |
| `catat_perubahan` | trigger | Menulis `change_log` untuk UPDATE/DELETE `progress_entries`, `attendance`, `monthly_notes`, `targets`. |
