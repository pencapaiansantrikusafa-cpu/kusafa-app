# SPEC - aturan aplikasi KUSAFA

Sumber lengkap: dokumen "KUSAFA - System Design" dan "Pembuatan Aplikasi KUSAFA". Ringkasan yang mengikat ada di sini.

## 1. Tujuan
Memantau capaian santri per bulan Hijriyah di tiga domain, membandingkannya dengan bulan sebelumnya dan target, dan menampilkan kehadiran.
Kurikulum, halaqah, pengampu, dan dropdown harus bisa diubah dari aplikasi tanpa mengubah kode.

## 2. Domain dan halaqah
| Domain | Bidang | Halaqah | Input capaian |
|---|---|---|---|
| Al Qur'an (`alquran`) | Tilawah (halaman), Tahfidz (baris), Kitabah (halaman) | 14 halaqah: HLQ-PA-1..7 (Putra), HLQ-PI-1..7 (Putri); satu musyrif/ah | Individual per santri |
| Ilmu Wasilah (`wasilah`) | Baca, Tulis, Sirah, Hisab | **Satu halaqah = satu Level.** Tiap mata pelajaran punya pengampu, hari, dan sesi KBM sendiri (Jadwal Ilmu Wasilah). Halaqah boleh belum punya pengampu dan jadwal (Level 6) | Satu kali per halaqah dan mata pelajaran, otomatis disalin ke tiap anggota |
| Ilmu Ghayah (`ghayah`) | Adab dan Iman (Asmaul Husna, Matan Ahsanul Akhlaq), Aqidah dan Fiqih (Matan Safinatun Najah) | Kelompok usia, Putra/Putri; satu muallim + pendamping; semua asatidzah boleh mengajar | Sama dengan Wasilah |

Muhasabah bukan bidang kurikulum; hanya catatan (`monthly_notes`). Level hanyalah label (`student_levels`); posisi belajar dicatat per bidang. Sistem mulazamah: santri pindah ke tahap berikutnya begitu tuntas, tanpa menunggu semester dan tanpa ganti nama level.

## 3. Role dan hak akses
Role: `mudir`, `admin`, `masul_alquran` (Masul Al Quran), `masul_wasilah` (Masul Wasilah), `masul_ghayah` (Masul Ghayah), `musyrif` (Musyrif/ah), `mudarris` (Mudarris/ah), `wali` (disiapkan, belum aktif).

| Aksi | Mudir, Admin | Masul Al Quran / Masul Wasilah / Masul Ghayah | Musyrif/ah, Mudarris/ah |
|---|---|---|---|
| Melihat semua halaqah dan santri | Ya | Ya | Ya |
| Input capaian, catatan, kehadiran | Semua halaqah, kapan saja | **Semua halaqah di domainnya** (Al Qur'an / Ilmu Wasilah / Ilmu Ghayah), memperbaiki/menimpa isian, **bukan** menghapus | Halaqah yang diampu |
| **Hapus capaian** (satu santri atau massal satu halaqah × mapel × bulan) | **Ya** (bulan terkunci dan bulan sesudahnya terisi wajib konfirmasi eksplisit) | **Tidak** | **Tidak** |
| Membaca **log perubahan** | **Ya** | Tidak | Tidak |
| Mengajukan target | Ya | Ya | Ya, halaqah yang diampu |
| Menyetujui target | Ya | Hanya domain masing-masing | Tidak |
| Mengatur **Hari Efektif** | Ya (semua domain) | Hanya domainnya (Masul Al Qur'an → Al Qur'an, dst.) | Tidak |
| **Mengunci bulan** | Ya | Hanya mengunci domainnya; membuka kunci **hanya Mudir/Admin** | Tidak |
| **Mengelola pengguna (akun)** | Ya | Tidak | Tidak |
| Kurikulum, halaqah, pengampu | Ya | Hanya domain masing-masing | Tidak |
Pengampu hanya bisa mengisi bulan yang belum terkunci. Mudir dan Admin bisa mengubah bulan terkunci. Hari Efektif khusus santri hanya Mudir/Admin.

**Catatan (keputusan final Mudir 25 November 2026, T6d2 — menggantikan catatan T6b/3d):** **ketiga Masul**
(Masul Al Quran, Masul Wasilah, Masul Ghayah) adalah **penanggung jawab domain** dan boleh **input capaian,
catatan, dan kehadiran di SEMUA halaqah domainnya**, walau tidak tercatat di `halaqah_teachers`.
Ditegakkan oleh policy `progress_insert`/`progress_update`, `attendance_insert`/`attendance_update`,
`notes_insert`/`notes_update` (migrasi `20261125000017`), dan `wasilah_can_write`.

Yang **tetap** berlaku untuk Masul:
- **Tidak boleh menyentuh domain lain** (`is_masul_of` memeriksa domainnya).
- **Bulan terkunci ditolak** (Masul bukan `is_full_access()`); hanya Mudir/Admin yang boleh mengubah.
- **Bulan 0 (Data Awal) ditolak** oleh RLS (`month_is_open`) dan oleh fungsi input.
- **Tidak boleh menghapus** — policy hapus hanya `is_full_access()`.
- Pengampu (Musyrif/ah, Mudarris/ah) **tetap hanya halaqahnya sendiri**.

**Jejak pengisi:** ketiga tabel (`progress_entries`, `attendance`, `monthly_notes`) punya `entered_by`
+ `entered_at` (siapa mengisi) dan, sejak migrasi `20261125000017`, `updated_by` + `updated_at`
(siapa terakhir mengubah). Trigger `catat_jejak` mengisi jejak saat menyimpan dan mencatat pengubah
terakhir saat orang lain menimpa; pada koneksi tanpa JWT (seed/skrip) trigger **tidak menyentuh** baris
yang sudah ada.

## 3b. Hapus capaian dan log perubahan (keputusan final Mudir 25 November 2026, T6e)

- **Siapa:** hanya **Mudir** dan **Admin**. Pengampu dan Masul tetap hanya bisa **input/menimpa**, tidak
  menghapus. Diperiksa di dalam RPC (`is_full_access()`), bukan hanya di tampilan; RLS hapus tabel tetap
  `is_full_access()` sebagai penjaga terakhir. Anon tanpa `EXECUTE`.
- **Arti hapus:** menghapus baris `progress_entries`. Rumus, view, target, dan kehadiran **tidak berubah**.
  Setelah dihapus, tampilan kembali **“belum diisi”** (kosong, bukan 0).
- **Cakupan:**
  1. **satu capaian satu santri** (`hapus_capaian_info` + `hapus_capaian`);
  2. **massal** satu halaqah × mata pelajaran × bulan (hasil input massal Wasilah/Ghayah)
     (`hapus_capaian_massal_info` + `hapus_capaian_massal`), dialog menyebut **jumlah santri terdampak**
     dan daftarnya.
- **Bulan terkunci:** Mudir/Admin **boleh** menghapus, tetapi wajib **centang konfirmasi eksplisit**
  (`p_setuju_terkunci`); tanpa itu RPC menolak.
- **Bulan 0 (Data Awal):** tetap bukan bulan input staf, **tidak** bisa dihapus lewat fitur ini.
- **Dampak putaran/selisih:** bila **bulan sesudahnya sudah terisi** untuk santri+mapel yang sama,
  penghapusan membuat pembanding bulan sesudahnya berubah (selisih tidak konsisten). RPC **menolak**
  dengan pesan jelas (sarankan hapus mulai dari bulan terakhir) kecuali pemanggil memberi
  `p_setuju_lanjutan = true`. Bila capaian itu **khatam/mulai putaran baru** (putaran > putaran bulan
  lalu), dialog memperingatkan bahwa putaran bulan sesudahnya perlu ditinjau.

### 3b-1. Log perubahan (satu mekanisme)

- Tabel **`public.change_log`** mencatat **UPDATE dan DELETE** pada `progress_entries`, `attendance`,
  `monthly_notes`, dan (sejak T7) `targets`: `nilai_lama` (JSON seluruh baris), `nilai_baru` (JSON untuk UPDATE), `aktor`,
  `aktor_role`, `terjadi_pada`, `sumber`, dan `kunci` baris.
- **`sumber`**: `aplikasi` bila ada pengguna ber-JWT; `skrip:<user database>` bila tanpa JWT
  (seed/skrip lokal) — dengan `aktor = NULL`. Jadi perubahan tanpa jejak (seperti nilai Shafar yang
  dulu berubah ke 0) dapat dilacak sejak T6e.
- **UPDATE yang tidak mengubah nilai apa pun tidak dicatat** (migrasi `000020`), supaya pemulihan data
  tidak membanjiri log dengan baris palsu. **DELETE selalu dicatat.**
- **Log tidak bisa diubah/dihapus lewat aplikasi:** RLS aktif, hanya policy SELECT untuk
  `is_full_access()`; INSERT/UPDATE/DELETE/TRUNCATE dicabut dari `authenticated`; anon tanpa akses.
  Penulis satu-satunya adalah trigger `catat_perubahan` (SECURITY DEFINER, tanpa EXECUTE untuk siapa pun).
- **Catatan jujur:** `TRUNCATE` (dipakai seed ulang) **tidak** memicu trigger baris, jadi seed ulang
  tidak tercatat di log. Karena itu `scripts/qa/test_seed_bersih.py` dan sidik jari database tetap wajib.

## 4. Model data
Skema ada di `supabase/migrations/`. Inti:
- Kalender: `academic_years`, `hijri_months` (`month_no` 0 = Data Awal hanya di tahun pertama pemakaian, diisi manual Admin; 1 = Syawwal ... 12 = Ramadhan; semester 1 = bulan 1-6, semester 2 = bulan 7-12), `month_domain_settings` (Hari Efektif per bulan per domain, kunci bulan).

- Kurikulum: `subjects` > `books` > `curriculum_items` (`value`, `seq`, `label`, `detail`).
- Halaqah: `halaqahs`, `halaqah_subjects`, `halaqah_teachers` (pengampu per mata pelajaran, hari, sesi), `halaqah_members`.
- Capaian: `progress_entries` (satu baris per santri, bidang, bulan; `putaran`), `attendance` (izin, sakit, alpha), `monthly_notes`, `targets`.
- Laporan: `v_monthly_report` (selisih, hadir, target bulanan, `below_target`, `attendance_short`), `v_attendance`.

### 4a. Aturan bulan 0 (Data Awal) - keputusan final 24 November 2026
`hijri_months` sengaja berisi **13 baris** setiap tahun pertama pemakaian: `month_no` 0 s.d. 12.

- **Bulan 0 adalah catatan awal, bukan bulan efektif.** Ia dipakai sebagai catatan awal santri baru dan pembanding Syawwal pada tahun pertama. Bulan 0 **tidak** punya Hari Efektif, **tidak** dihitung sebagai bulan berjalan oleh notifikasi "data belum lengkap", dan **tidak** menghasilkan target bulanan (Hadir dan Hari Efektifnya kosong, jadi target bulanan kosong).
- **Bulan 1-12 = Syawwal s.d. Ramadhan.** Ini bulan efektif untuk input, target, kehadiran, dan laporan.
- **Pembanding Syawwal mengikuti aturan ini:**
  - Tahun pertama (ada bulan 0): Syawwal dibandingkan dengan **bulan 0 (Data Awal)**.
  - Tahun berikutnya (tidak dibuat bulan 0): Syawwal dibandingkan dengan **bulan 12 (Ramadhan) tahun sebelumnya**. Santri lama memakai bulan terakhir tahun sebelumnya sebagai catatan awal.
- **`v_months_ordered`** memberi `ord = hijri_year * 100 + month_no` dan `prev_month_id = lag(...)`. Bulan 0 punya `prev_month_id` kosong; Syawwal tahun pertama memakai bulan 0; Syawwal tahun berikutnya memakai Ramadhan tahun sebelumnya.
- **`v_monthly_report` / `v_monthly_report_base`**: baris bulan 0 boleh ada (capaian awal), tetapi `selisih`, `hadir`, `effective_days`, dan `target_monthly` bernilai kosong. Baris itu bukan bulan efektif dan bukan target bulanan; hanya pembanding.
- **Target boleh berlaku dari bulan 0.** `targets.effective_month_id` boleh menunjuk bulan 0 sebagai titik mulai ("berlaku dari Data Awal"), tetapi bulan 0 sendiri tidak menghitung target bulanan karena tidak punya kehadiran.
- **Bulan 0 bukan bulan input staf.** `month_is_open(bulan 0, domain)` = **false** (migrasi `20261121000008_month_zero_not_open.sql`). Form input menyembunyikan bulan 0 (`tanpaDataAwal`). Admin/Mudir tetap dapat mengisi Data Awal secara manual karena policy memakai `is_full_access()` lebih dahulu.

#### 4a-1. Tahun kedua dan seterusnya — Data Awal otomatis (keputusan Mudir 24 November 2026)

- **Hanya tahun pertama pemakaian** yang memakai bulan 0 "Data Awal" dan diisi manual oleh **Admin/Mudir**.
- **Mulai tahun ajaran kedua, Data Awal TIDAK diisi manual.** Nilainya otomatis diambil dari capaian **bulan terakhir tahun sebelumnya — Ramadhan** (bulan 12). Aturan ini berlaku juga bagi santri tahun pertama yang naik ke tahun kedua.
- `create_academic_year(hijri_year, name, with_baseline)` **tidak boleh** membuat/meminta bulan 0 untuk tahun kedua: panggil dengan `with_baseline = false` (12 bulan, `month_no` 1..12). Tidak ada layar yang meminta Data Awal santri lama.
- Konsekuensinya: **Syawwal tahun kedua dibandingkan dengan Ramadhan tahun sebelumnya** lewat `v_months_ordered.prev_month_id`, tanpa baris Data Awal baru.
- Bukti uji (transaksi + ROLLBACK): `scripts/qa/test_data_awal_tahun_kedua.py` — 5/5 lulus 24 Nov 2026. Meliputi: 1448 hanya 12 bulan tanpa bulan 0; `prev_month_id` Syawwal 1448 = Ramadhan 1447; `selisih` di `v_monthly_report` = pos(Syawwal 1448) − pos(Ramadhan 1447) untuk santri yang naik tahun; tidak ada baris Data Awal 1448.

#### 4a-2. Hari Efektif kecil = SAH (koreksi Mudir 24 November 2026)

- **`month_domain_settings.effective_days` boleh kecil karena libur.** Rabiul Awwal 1447 domain Al Qur'an = **3 hari** adalah **benar** (libur sekitar dua pekan lebih); Syawwal = 4 hari (bulan pembuka tahun ajaran).
- Nilai 19 untuk Rabiul Awwal pernah diterapkan keliru pada 24 Nov 2026 dan **sudah dikembalikan ke 3** (`scripts/db/fixes/2026-11-24_rabiul_awwal_revert_to_3.sql`). Skrip lama 3→19 **dibatalkan** dan diberi penghenti keras.
- Akibatnya Hadir bulan itu = 3 − (izin+sakit+alpha), jadi **1–3** untuk data dummy, bukan 17–19.
- Bukti: `scripts/qa/compare_rabiul_awwal_excel.py` — 7/7 PASS, HE/Hadir/absensi/label+posisi capaian cocok dengan Excel untuk seluruh 109 santri.
- Jangan menandai nilai kecil sebagai kesalahan dan jangan mengubahnya tanpa konfirmasi Mudir (lihat `AGENTS.md`).

## 4b. Pengelolaan dropdown (harus tetap bisa diubah setelah aplikasi jadi)
Layar kelola kurikulum (tugas T8) harus bisa menambah, mengubah, mengurutkan ulang, dan menonaktifkan bidang, buku, dan item, oleh Mudir/Admin atau Masul Al Quran / Masul Wasilah / Masul Ghayah sesuai domain.
- Item yang sudah dipakai capaian tidak dihapus, hanya dinonaktifkan.
- **Wasilah dan Ghayah**: nilai = nomor urut baris. Setelah menambah, menyisipkan, atau memindah item, panggil `resequence_subject(subject_id)`; untuk mengurutkan ulang satu buku panggil `reorder_items(book_id, daftar_semua_id_item_urut_baru)`. Menyisipkan item di tengah buku menambah jarak antara item sebelum dan sesudahnya, jadi selisih lama yang melintasi titik itu ikut berubah. Tampilkan peringatan ini sebelum menyimpan.
- **Al Qur'an**: kolom `value` diisi manual oleh pengelola dan tidak dihitung ulang otomatis; `resequence_subject` menolak bidang Al Qur'an. Tampilkan peringatan bila nilai tumpang tindih atau turun di tengah surat/buku.
- Buku baru di Wasilah/Ghayah otomatis masuk di urutan paling akhir bidangnya (atur `stage_order`/`sort_order`, lalu `resequence_subject`).

## 5. Aturan perhitungan
1. **Posisi** = `curriculum_items.value + books.value_offset + (putaran - 1) * cycle_length` (fungsi `item_position`).
   Al Qur'an: `value` dari file dropdown. Iqro' (jilid 1-6) dijajarkan ke Karima lewat `value_offset`. Wasilah/Ghayah: `value` = nomor urut baris dalam buku, `value_offset` = jumlah item buku-buku sebelumnya di bidang yang sama.
2. **Selisih** = posisi bulan ini - posisi bulan pembanding. Bulan pembanding otomatis bulan sebelumnya (Syawwal dibandingkan dengan Ramadhan tahun lalu; di awal pemakaian, Admin mengisi Data Awal manual). Pengguna hanya memilih bulan yang dilihat.
3. **Putaran Tilawah** (Al Qur'an, 604 halaman). Form input punya pilihan "khatam, mulai putaran baru" yang menaikkan `putaran`. Tanpa pilihan itu, capaian yang lebih kecil dari bulan lalu adalah pengulangan (selisih negatif). Aplikasi tidak menebak.
4. **Kehadiran**: Hadir = Hari Efektif - (izin + sakit + alpha). Hari Efektif sama untuk semua santri dalam satu domain dan bulan, bisa berbeda antar domain. Pengecualian: santri yang masuk terlambat punya Hari Efektif khusus (`attendance.effective_days_override`), hanya diisi Mudir/Admin (dijaga trigger); bila ada, angka itu dipakai. Di tabel tampil sebagai Hadir/HE santri itu.
   **Nilai Hari Efektif yang kecil adalah SAH** bila karena libur panjang; contoh yang sudah final: **Rabiul Awwal 1447 = 3 hari** (libur ~2 pekan lebih) dan **Syawwal 1447 = 4 hari** (bulan pembuka tahun ajaran). Jangan menandainya "janggal", jangan menaikkannya, dan jangan mengubahnya tanpa konfirmasi Mudir. Acuan angkanya adalah Excel sumber (`3-Al Quran (halaqah dan pencapaian).xlsx`, blok `HE` per bulan).
5. **Target**: Al Qur'an individual dan harian; target bulanan = target harian x Hadir. Wasilah/Ghayah target untuk halaqah dan bulanan, **tidak** dikali Hadir. Target individu didahulukan dari target halaqah. Status: `diajukan`, `disetujui`, `ditolak`, `dibatalkan`; hanya `disetujui` yang dipakai laporan. **Sejak T7c (§5e): target Wasilah/Ghayah adalah TUJUAN AKHIR (butir kurikulum), bukan jumlah.**
   - **Bulan berlaku** (`effective_month_id`) dipilih saat mengajukan (default bulan berjalan); berlaku penuh sebulan, tidak dipecah, sampai diganti, lintas tahun ajaran. Bulan 0 boleh menjadi titik mulai target tetapi tidak menghasilkan `target_monthly`.
   - **Ubah target** membuat baris baru; target lama tetap sebagai riwayat. Bulan lewat/terkunci hanya Mudir/Admin dengan konfirmasi eksplisit.
   - **Penolakan wajib alasan**; target ditolak tidak dihapus. Pengaju dapat membatalkan target yang masih `diajukan`.
   - **`target_monthly`**: NULL bila tidak ada target, Hari Efektif belum diatur, atau bulan 0; **0** hanya bila target harian ada dan Hadir benar-benar 0.
   - **Semua tulis target lewat RPC** (lihat §5d); tidak ada INSERT/UPDATE/DELETE langsung dari API.
6. **Tampilan halaqah Wasilah dan Ghayah**: per mata pelajaran tampil Capaian Bulan Lalu, Capaian Bulan Ini, Selisih; lalu tabel anggota: Nama Santri, Hadir/HE, Izin, Sakit, Alpha, Catatan.
   Dilaksanakan di `src/pages/TabelWasilah.tsx` (T6a). Yang ditampilkan hanya mata pelajaran yang **ditetapkan untuk halaqah itu** (`halaqah_subjects`), bukan seluruh bidang domain; halaqah tanpa penetapan (mis. Level 6 Wasilah) menampilkan pesan, bukan tabel kosong. Anggota hanya dari `halaqah_members` dengan `left_on is null`. Semua angka (posisi, selisih, Hadir, Hari Efektif, target) dibaca dari `v_monthly_report`/`v_attendance`. Bulan yang belum diinput tampil "belum diisi", bukan 0.

## 5b. Tab domain di halaman Capaian dan Input (T6d, 25 November 2026)

- Halaman **Capaian** (`/capaian/alquran`, `/capaian/wasilah`, `/capaian/ghayah`) dan halaman **Input**
  menampilkan **tab domain** di bagian atas: **Al Qur'an, Ilmu Wasilah, Ilmu Ghayah** (urutan baku
  `DOMAIN_URUT`). Satu komponen bersama: `src/components/TabDomain.tsx`.
- **Tab aktif tercermin di URL.** Klik tab menuju rute domain itu; muat ulang dan tombol kembali
  membuka domain yang sama.
- **Visibilitas tab mengikuti hak lihat yang sudah ada, bukan aturan baru:** di Capaian ketiga domain
  dapat dilihat semua staf (`progress_read`/`halaqahs_read`/`students_read` = `is_staff()`); di Input,
  tab mengikuti hak tulis (`domainInputUntuk`). Bila kelak Capaian dibatasi per domain, ubah
  `domainCapaianUntuk` dan RLS bersama-sama.
- **Menu Capaian tidak lagi ber-submenu** di menu samping/bilah bawah; tab menggantikannya.
- **Responsif:** HP 360 px - tiga tab dibagi rata, tinggi sentuh minimal 44 px, tanpa geseran ke samping;
  desktop - tombol sebaris.

## 5c. Input Ilmu Wasilah dan Ilmu Ghayah (T6b)

- **Sekali per halaqah x mata pelajaran**, disalin database ke **semua anggota aktif** (`halaqah_members.left_on is null`) dalam **satu transaksi**: `wasilah_input_save(halaqah, bulan, items)`. Bila satu mata pelajaran ditolak (bukan mapel halaqah, item bukan milik mapel itu, tidak berhak, bulan terkunci), **seluruh** penyimpanan batal - tidak ada penyimpanan sebagian.
- **Anggota yang sudah keluar tidak ikut disalin**, dan baris lamanya tidak diubah. Menyimpan ulang memperbarui baris yang sama (tidak menggandakan) karena kunci unik `(student_id, subject_id, month_id)`.
- **Bulan 0 (Data Awal) ditolak oleh fungsi**, bukan hanya disembunyikan di tampilan. **Bulan terkunci** ditolak untuk pengampu dan Masul; hanya Mudir/Admin yang boleh.
- **Halaman**: `/input/wasilah` dan `/input/ghayah` (juga `/input/alquran`); `/input` tetap Al Qur'an. Domain yang ditawarkan mengikuti role (`domainInputUntuk` di `src/lib/roles.ts`); database tetap penjaga terakhir.
- **Satu permintaan per tahap** (`wasilah_input_boot` untuk pembukaan, `wasilah_input_form` untuk isi) dan **pencarian item di server**. Halaman siap 0,86-0,87 s.
- **Hadir dan Hari Efektif dibaca dari `v_attendance`**, tidak dihitung di React (migrasi `20261125000014`).
- **Nilai tersimpan tampil kembali** saat halaman dibuka; label item disimpan beserta objeknya seperti perbaikan T5c-3.
- **Hanya mata pelajaran yang ditetapkan halaqah** (`halaqah_subjects`) yang tampil. Halaqah tanpa penetapan (mis. Level 6 Wasilah) menampilkan pesan, bukan form kosong.

## 5d. Target dinamis (T7, 26 November 2026)

- **Siapa:** pengampu mengajukan untuk santri/halaqah yang diampu; **Masul Al Quran / Masul Wasilah /
  Masul Ghayah** menyetujui hanya domainnya; **Mudir/Admin** semua domain. Pengampu tidak menyetujui.
  Target yang dibuat langsung oleh Masul/Mudir/Admin otomatis `disetujui`.
- **Bentuk:** Al Qur'an per santri per bidang, harian; massal per halaqah lalu sesuaikan per santri;
  individu didahulukan dari halaqah. Wasilah/Ghayah per halaqah per mata pelajaran, bulanan, tidak
  dikali Hadir.
- **Bulan:** default bulan berjalan; boleh dipilih. Bulan lewat atau `is_locked`: hanya Mudir/Admin
  dengan konfirmasi eksplisit. Bulan 0 tidak boleh menjadi bulan berlaku.
- **Status:** `diajukan` / `disetujui` / `ditolak` / `dibatalkan`. Hanya `disetujui` dipakai laporan.
  Tolak wajib alasan; target tidak dihapus. Pengaju dapat membatalkan yang masih `diajukan`.
- **Ubah:** baris baru dengan `effective_month_id` baru; baris lama utuh. Riwayat: `riwayat_target`.
- **Tulis hanya RPC:** `ajukan_target`, `setujui_target`, `tolak_target`, `ubah_target`,
  `ajukan_target_massal_alquran`, `batalkan_target`. Policy tulis langsung `targets` dihapus dan
  privilege tulis dicabut dari `anon`/`authenticated`; anon tanpa `EXECUTE`.
- **Audit:** `entered_by/at` (pengisi), `updated_by/at` (pengubah); `change_log` mencatat UPDATE/DELETE
  `targets` (nilai lama + baru).
- **DUMMY:** 25 target Wasilah + 11 target Ghayah adalah DUMMY (izin Mudir), diganti data asli T8/T10;
  dikenali dari `note like 'DUMMY - target sementara Wasilah/Ghayah%'`.
- **Tampilan (UI):** target kosong (NULL) ditampilkan `–` dan **berbeda dari 0**; angka target yang tampil
  selalu dari `v_monthly_report`, tidak ada hitungan target di React. Halaman `/target` menawarkan domain
  sesuai role (Mudir/Admin 3 domain; Masul 1 domain; pengampu 1 domain, halaqah sesuai amanah).
- **Notifikasi target** ada di kotak "Data belum lengkap" (bukan sistem paralel) untuk Masul domainnya,
  Mudir, Admin: jumlah menunggu persetujuan, jumlah target DUMMY, dan sasaran yang belum punya target
  (santri×mapel Al Qur'an; halaqah×mapel Wasilah/Ghayah, target `disetujui` berlaku sampai bulan berjalan).

### 5d-1. Paket target Al Qur'an (T7d [1/2], 29 November 2026)

Tampilan target Al Qur'an **satu baris per santri** (kolom Tilawah/Tahfidz/Kitabah). Di database tetap
**satu baris per (santri, bidang)**; tiga baris pengajuan berbagi **satu `targets.pengajuan_id`**.

- **Ajukan paket** `ajukan_target_paket(santri, bulan, tilawah, tahfidz, kitabah, konfirmasi)`:
  hanya bidang yang **diisi** menjadi baris (kosong = **tidak berubah**, bukan nol); minimal satu bidang;
  satu `pengajuan_id`; **ATOMIK** (satu bidang gagal → semua batal). Pengampu santri halaqahnya →
  `diajukan`; Masul Al Quran/Mudir/Admin → langsung `disetujui`.
- **Setujui/tolak/batal per paket:** `setujui_paket`, `tolak_paket` (alasan wajib), `batalkan_paket`
  (hanya pengaju, hanya `diajukan`). Paket baru dari pengaju **menggantikan** paket yang masih `diajukan`
  untuk (santri, bulan) itu (lama → `dibatalkan`).
- **Massal** `ajukan_target_massal_alquran_paket` (satu paket per santri anggota; santri bisa dikecualikan)
  dan **setujui semua** `setujui_semua_alquran_halaqah` (Masul Al Quran/Mudir/Admin).
- **Matriks baca** `target_paket_matriks(halaqah, bulan)`: satu baris per santri; nilai berlaku per bidang
  (`disetujui` terbaru ≤ bulan), nilai menunggu, berlaku mulai, status ringkas, pengaju/penyetuju.
- **Tidak berubah:** individu didahulukan dari halaqah, `effective_month_id`, `target_monthly = harian × Hadir`,
  `v_monthly_report`, bentuk baris per santri (`halaqah_id` NULL). Bulan lewat/terkunci hanya Mudir/Admin
  + konfirmasi eksplisit.

#### 5d-1b. UI T7d [2/2]: halaman `/target/alquran` satu baris per santri (29 November 2026)

- **Satu baris per santri**: tab `/target/alquran` membaca `target_paket_matriks` — tiga bidang dianggap satu
  paket. Kolom: Sasaran, Tilawah, Tahfidz, Kitabah, Berlaku mulai, Status, Pengaju/penyetuju, Aksi.
  **Sel kosong** = "–" (tidak berubah); **nilai menunggu** tampil **"berlaku → menunggu"**.
- **Form ajukan paket**: tiga isian angka harian; **kosong = tidak berubah** (bukan nol); menolak 0/negatif
  dengan pesan jelas. Bulan default = bulan berjalan. Mode **massal** per halaqah dengan kotak
  **kecualikan santri**. Bulan lewat/terkunci hanya Mudir/Admin + dialog konfirmasi.
- **Aksi per paket**: Setujui; Tolak (alasan wajib, tampil ke pengaju); Batalkan (pengaju, `diajukan` saja);
  Riwayat per santri (dikelompokkan per bidang dan per paket). **"Setujui semua target halaqah ini"**.
- **Notifikasi** (`KotakBelumLengkap`): "menunggu persetujuan" dihitung **per PAKET** (satu per santri,
  ringkasan mis. "paket: Tilawah 2, Tahfidz 10, Kitabah 1"); Masul Al Quran/Mudir/Admin. Wasilah/Ghayah
  tidak berubah (tetap butir target).
- **Semua tulis lewat RPC yang sudah ada**; tidak ada aturan baru di React. Tab Wasilah/Ghayah tetap
  `TargetDomainPage.tsx`.

## 5e. Target Wasilah/Ghayah = TUJUAN AKHIR (T7c, keputusan Mudir 26 November 2026)

Memperbaiki §5d untuk domain Wasilah/Ghayah. Al Qur'an **tidak berubah** (jumlah harian × Hadir).

- **Bentuk:** target Wasilah/Ghayah adalah **satu butir kurikulum** (`target_item_id` -> `curriculum_items`)
  yang berarti **posisi akhir bulan depan**, **bukan jumlah**. Wajib: `halaqah_id` + `subject_id` +
  `target_item_id`, `amount` KOSONG, `amount_period = 'bulanan'`. Butir wajib milik **buku mata pelajaran
  itu** dan **aktif**. Al Qur'an tetap `amount` + `harian` per **santri**, `target_item_id` kosong.
- **Pemetaan mapel dari Excel BENAR** (kondisi saat ini); tidak ada perubahan data/seed. Level Dasar B
  **sudah tuntas Baca dan Tulis**.
- **Pergantian mapel halaqah** = wewenang Masul domainnya atas usulan pengampu, "berlaku mulai bulan X",
  bukan otomatis (layar di **T8**); satu halaqah pindah mapel serentak.
- **Level 6 = tuntas semua mapel WASILAH**: tampil "Tuntas, belum ada pelajaran lanjutan", tidak dihitung
  dalam notifikasi kekurangan; kurikulum lanjutan mungkin ditambah kelak.
- **Wajib bersamaan input capaian:** target bulan depan diisi bersamaan input capaian bulan ini untuk tiap
  mapel aktif; pengampu tidak boleh mengosongkan. Pengecualian: halaqah sudah di butir terakhir mapel
  (tuntas) -> target tidak wajib, status "Tuntas, menunggu keputusan Masul".
- **Target di bawah capaian boleh** dengan peringatan (pengulangan).
- **Satu target menunggu** per (halaqah, mapel, bulan berlaku): pengajuan baru menggantikan yang masih
  `diajukan` (lama menjadi `dibatalkan`); yang sudah `disetujui` diganti lewat `ubah_target` (baris baru).
- **Bulk:** ada `setujui_target_halaqah` = "Setujui semua target halaqah ini" (per halaqah x bulan);
  Masul domain/Mudir/Admin; bulan lewat/terkunci tetap hanya Mudir/Admin + konfirmasi eksplisit.
- **DUMMY:** DUMMY lama (36 baris `amount = 1`) **sudah dihapus** 26 Nov 2026 (`change_log`); DUMMY baru
  bentuk tujuan akhir dibuat (25 Wasilah + 11 Ghayah, satu per halaqah x mapel), ditandai `DUMMY` di
  catatan (`note`). Wajib diganti data asli T8/T10. Skrip: `scripts/db/fixes/2026-11-26_t7c_*.sql`.
- **Penerapan database (T7c [1/3]):**
  - kolom `targets.target_item_id` -> `curriculum_items` (FK); `amount` boleh kosong hanya untuk
    Wasilah/Ghayah;
  - constraint `targets_bentuk_check`: Al Qur'an = `amount` + `harian` + per **santri ATAU halaqah**
    (aturan (c): individu didahulukan dari halaqah) + butir kosong; Wasilah/Ghayah = halaqah + butir,
    `amount` kosong, `bulanan`;
  - trigger `target_validasi_butir`: butir wajib milik **buku mapel itu** dan **aktif**;
  - unique index `targets_satu_diajukan_uk` pada (halaqah, mapel, bulan) untuk status `diajukan`;
  - RPC: `ajukan_target`, `ubah_target` (parameter butir **DEFAULT NULL** sehingga panggilan lama Al Qur'an
    tetap jalan), `setujui_target`, `tolak_target`, `batalkan_target`, `riwayat_target` (menyertakan butir
    & buku), `setujui_target_halaqah` (bulk);
  - `REVOKE EXECUTE` dari **PUBLIC + anon** untuk seluruh keluarga fungsi target; hanya `authenticated`
    yang dapat menjalankan RPC (dijaga `regression_execute.py`).
  - **Sementara sampai BACKEND [2/3]:** (SUDAH SELESAI 27 Nov 2026, lihat blok berikut) `v_monthly_report.target_monthly` untuk target Wasilah/Ghayah = NULL (tidak ada angka target); laporan tetap mengenali `target_id`. Bukan 0.
- **Penerapan database (BACKEND T7c [2/3], 27 Nov 2026):**
  - `halaqah_mapel_aktif(halaqah, bulan)` = **satu-satunya sumber** mapel aktif; dipakai `wasilah_input_boot`/`form`. Saat ini = `halaqah_subjects`; T8 menambah masa berlaku di dalamnya tanpa mengubah pemanggil.
  - `bulan_berikutnya(bulan)` = bulan setelah bulan terpilih (`v_months_ordered`); NULL bila bulan terakhir.
  - Tuntas: `mapel_butir_terakhir(subject)`, `mapel_tuntas(halaqah, subject, bulan)`, `halaqah_tanpa_mapel(halaqah)` (Level 6), `halaqah_status_tuntas(halaqah, bulan)` (data notifikasi Masul).
  - RPC `wasilah_simpan_gabungan(halaqah, bulan, capaian, target, konfirmasi)` = capaian bulan ini + target bulan depan dalam **satu transaksi**; menolak mapel aktif (yang boleh ditulis pemanggil) tanpa target **kecuali tuntas**; tanpa bulan berikutnya = target tidak diminta; pengampu → `diajukan`, Masul/Mudir/Admin → `disetujui` (lewat `wasilah_target_bulan_depan` DEFINER); target di bawah capaian diterima + dilaporkan.
  - `v_monthly_report`: kolom `target_item_id, target_label, target_pos, target_tercapai, target_kurang, target_status` (`'Tercapai'` / `'Kurang N butir'`, lintas buku). Al Qur'an identik (butir NULL).
  - **Kewajiban target (keputusan Mudir 27 Nov = keputusan ⓐ, sebelumnya asumsi §5.13):** wajib hanya untuk mapel yang **capaiannya sedang disimpan**; tidak wajib bila mapel sudah **tuntas** atau sudah punya **target hidup** bulan berikutnya; koreksi capaian tidak memaksa mengisi ulang target. Mapel lain yang belum punya target dilaporkan lewat notifikasi "belum punya target" (`target_belum_domain`, [3c]).
  - **Tampilan (T7c [3b]):** tab `/target` Wasilah/Ghayah = **satu baris per halaqah** (kolom = mapel aktif bulan itu, berisi label butir target) + tombol "Setujui semua target halaqah ini" (`setujui_target_halaqah`, Masul domain/Mudir/Admin); tolak beralasan wajib; **bulan terkunci/lewat hanya Mudir/Admin + dialog konfirmasi eksplisit**; Ubah = baris baru berlaku mulai bulan X. Tabel Capaian menampilkan `target_label` + "Tercapai"/"Kurang N butir"/"–" (angka dari `v_monthly_report`, tidak dihitung React).

### 5e-3. T7h: simpan gabungan saat target bulan depan sudah disetujui (2 Desember 2026)

Implementasi: migrasi `20261202000047_t7h_target_usulan_gabungan` (create or replace fungsi
`wasilah_target_bulan_depan` dan `wasilah_simpan_gabungan`; tidak mengubah skema tabel).

1. **1a — belum ada target disetujui** di bulan berikutnya: perilaku lama; pengampu mengajukan → `diajukan`.
2. **1b — sudah ada target disetujui** di bulan berikutnya dan pengampu memilih butir **berbeda**:
   capaian **tetap tersimpan**; target yang sudah disetujui **tetap berlaku** (tidak dibatalkan);
   perubahan target disimpan sebagai **usulan baru** (`diajukan`) dan menunggu persetujuan
   Masul domain / Mudir / Admin. Usulan lama (jika ada) dibatalkan; usulan yang identik tidak digandakan.
3. **Masul domain, Mudir, Admin**: menggantikan target **langsung** (target disetujui lama →
   `dibatalkan`, baris baru → `disetujui`), tanpa usulan.
4. **Pengampu tidak boleh mengosongkan** target bulan depan (aturan kewajiban T7c tetap; kecuali
   sudah punya target hidup atau tuntas).
5. **Bulan terkunci** tetap mengikuti T8a: pengampu ditolak; hanya Mudir/Admin dengan konfirmasi.
6. **Pesan UI wajib menjelaskan**: setelah simpan, pengampu melihat bahwa capaian tersimpan dan
   target masih berstatus **usulan** (bukan "berhasil" polos). `wasilah_simpan_gabungan`
   mengembalikan `target_diajukan` dan `target_disetujui_tetap` untuk itu.

Uji: `scripts/qa/test_t7h_target_usulan.py` (per role, rollback penuh) + skenario 1b di
`test_t7c3_form_e2e.py`.

## 5f. Kalender, "bulan berjalan", Hari Efektif, dan kunci bulan (T8a, keputusan Mudir 30 November 2026)

Implementasi: migrasi `20261130000042`. Bagian ini adalah **keputusan kalender terbaru** dan menerangkan
hak akses kalender secara rinci. Baris ringkas di **bagian 3** ("Hari Efektif", "Mengunci bulan",
"Mengelola pengguna") **sudah disesuaikan** dengan keputusan Mudir (jawaban HANDOVER 5 butir 15,
30 November 2026); bila ada perbedaan redaksi, **bagian 5f ini yang berlaku**.

- **"Bulan berjalan" = penanda global eksplisit**, satu untuk semua domain, ditetapkan **manual oleh
  Mudir/Admin** lewat `set_bulan_berjalan(month_id)`, **bukan** diturunkan dari `month_domain_settings`.
  Disimpan di tabel `app_settings` (1 baris). Nilai awal = bulan 7 (Rabiul Akhir).
- **Hari Efektif (HE) per bulan per domain** di `month_domain_settings(effective_days)` + kolom
  **`keterangan`** untuk menjelaskan HE kecil yang sah (mis. libur panjang). **Bulan 0 (Data Awal) tidak
  punya HE.** HE bulan 8–12 diisi Mudir **lewat layar baru** (T8a [2/2]), bukan data dummy.
- **Kunci bulan per bulan/domain** (`is_locked`):
  - Masul Al Quran / Masul Wasilah / Masul Ghayah boleh **mengunci domainnya sendiri** (`kunci_bulan`).
  - **Hanya Mudir/Admin yang bisa membuka kunci** (`buka_kunci_bulan`); setiap buka kunci **diaudit** ke
    `change_log`.
  - `kunci_bulan`/`buka_kunci_bulan` mengembalikan **jumlah "data belum lengkap"** = halaqah aktif di domain
    yang masih punya ≥1 anggota aktif tanpa baris kehadiran untuk bulan+domain itu.
- **`kalender_matriks()`** = satu panggilan, 39 baris (bulan 0–12 × 3 domain): HE, keterangan, status kunci,
  penanda `bulan_berjalan`, dan **label tahun Hijriyah**: bulan 1–3 = TA, bulan 4–12 = TA+1, bulan 0 =
  "Data Awal (TA)" (diverifikasi cocok `hijri_months`: bulan 7 = Rabiul Akhir 1448 H).
- **Audit:** trigger `catat_perubahan_setelan` mencatat perubahan `app_settings` dan `month_domain_settings`
  ke `change_log` (`aksi` = `insert`/`update`/`delete`). Semua fungsi kalender baru hanya untuk
  `authenticated` (tanpa EXECUTE `anon`/`PUBLIC`).
- **Layar (T8a [2b-1], 2 Desember 2026):** menu **Pengaturan** membuka
  `/pengaturan/kalender/<domain>` dengan tab domain di atas judul ("Pengaturan kalender - <domain>").
  Mudir/Admin melihat semua tab; **Masul hanya tab domainnya**; pengampu (Musyrif/ah, Mudarris/ah)
  **tidak melihat menu** dan rute langsung ditolak. Isi layar: kartu **bulan berjalan** (global, tombol
  "Ganti bulan berjalan" hanya Mudir/Admin), daftar bulan 0–12 (Hari Efektif, keterangan, status kunci,
  jumlah data belum lengkap, aksi), serta dialog isi HE (0–31) dan kunci/buka kunci. Bulan 0 hanya
  "Data Awal (TA …)" tanpa isian dan tanpa kunci. Simpan memakai `simpan_hari_efektif`; bila bulan sudah
  punya kehadiran, dialog menampilkan jumlah santri terdampak sebelum melanjutkan. Kotak "Data belum
  lengkap" menaut ke layar ini untuk role yang berhak. Tidak ada migrasi baru untuk layar ini.
- **Wali** (role) ditunda setelah T10.

### 5f-1. Tanggal Hijriah di header dan pengingat pergantian bulan (T8a [2b-2], 3 Desember 2026)

Tanpa migrasi; seluruh hitungan dilakukan di browser.

- **Tanggal Hijriah hari ini di header** (samping tombol **Keluar**) untuk **semua role**, hanya teks,
  tanpa tombol. Sumber hitung tunggal `src/lib/hijri.ts` (`hitungTanggalHijriah`) yang **juga** dipakai
  pengingat, supaya keduanya tidak pernah bertentangan. Zona waktu **selalu `Asia/Jakarta`**, tidak
  mengikuti zona perangkat. Nama bulan memakai ejaan aplikasi, dipetakan dari **nomor bulan Hijriah
  global 1–12** (bukan nama Intl, bukan `month_no` aplikasi yang berurutan tahun ajaran). Contoh desktop:
  `23 Jumadal Akhir 1448 H` + label kecil `Umm al-Qura`; di layar 360 px menjadi `23 Jum. Akhir 1448 H`
  tanpa label. Bila `Intl` kalender `islamic-umalqura` tidak tersedia, teks **tidak ditampilkan**, tanpa
  galat dan tanpa merusak layout.
- **Pengingat pergantian bulan** muncul **hanya di kepala kotak "Data belum lengkap"** (bukan banner
  global), tidak bisa ditutup, dan **tidak menambah angka "N hal"**. Pemicunya (pemicu D), dihitung di
  browser dan hanya membandingkan **bulan** (bukan hari): (a) tanggal Hijriah hari ini sudah melewati
  bulan penanda, **atau** (b) HE bulan sesudah penanda sudah diisi, **atau** (c) HE bulan penanda sendiri
  masih kosong. Teks tidak menyebut tanggal pasti (`"Sudah masuk …"`). Pengampu tidak diberi tautan
  kalender, hanya ajakan menghubungi Mudir/Admin atau Masul domainnya; pengampu juga **tidak melihat
  "Lengkap"** saat HE bulan berjalan kosong. Daftar HE yang belum diatur menampilkan bulan berjalan lebih
  dulu, lalu `+N bulan sebelumnya`.
- **Catatan penting (±1 hari):** tanggal Hijriah di header memakai kalender **Umm al-Qura** dan bisa
  berbeda **±1 hari** dari kalender madrasah/Kemenag. Tanggal ini **bukan dasar data apa pun**; satu-satunya
  pemakaiannya adalah pengingat pergantian bulan di atas. Penetapan bulan berjalan tetap manual oleh
  Mudir/Admin. `hijri_months.start_date`/`end_date` **tidak dipakai** dan tidak diisi untuk logika ini.

## 6. Alur kerja
- Input bulanan: Admin isi Hari Efektif > pengampu isi capaian, kehadiran, catatan > sistem menghitung > Admin/Mudir mengunci bulan.
- Target: pengampu mengajukan > Masul Al Quran / Masul Wasilah / Masul Ghayah (sesuai domain), Mudir, atau Admin menyetujui.
- Kurikulum: tambah/ubah/nonaktifkan; dropdown mengikuti otomatis.
- Pergantian tahun ajaran: buat tahun baru (`create_academic_year`), salin halaqah dan anggota lalu sesuaikan; posisi santri berlanjut (tidak direset).

## 7. Ditunda
Login wali santri (tabel `guardians` sudah ada, kebijakan RLS belum dibuat). Hak akses role `wali` tidak ada sampai diaktifkan.

## 8. Pemeriksaan RLS (jalankan setelah mengubah hak akses)
Login sebagai: Mudir, Admin, Masul Al Quran, Masul Wasilah, Masul Ghayah, Musyrif/ah, Mudarris/ah. Untuk tiap role periksa:
- Bisa membaca semua halaqah dan santri.
- Musyrif/ah hanya bisa menulis capaian santri di halaqah Al Qur'an yang diampu; ditolak di halaqah lain.
- Mudarris/ah hanya bisa menulis mata pelajaran yang diampunya di Level tersebut.
- Pengampu ditolak menulis pada bulan terkunci; Mudir/Admin diterima.
- **Masul** (ketiga role) diterima menulis capaian, kehadiran, dan catatan di **semua halaqah domainnya**
  (termasuk halaqah yang bukan ampuannya), ditolak di **domain lain**, ditolak pada **bulan terkunci** dan
  **bulan 0**, dan **tidak bisa menghapus**.
- **Hapus capaian:** Mudir/Admin diterima; Masul (ketiga), Musyrif/ah, Mudarris/ah, anon **ditolak**.
  Bulan terkunci: Mudir/Admin ditolak tanpa konfirmasi, diterima dengan konfirmasi. Bulan sesudahnya
  terisi: ditolak tanpa konfirmasi lanjutan. Bulan 0: selalu ditolak.
- **Log perubahan:** Mudir/Admin bisa membaca; Masul/pengampu tidak; anon tidak. Tidak ada peran yang
  bisa INSERT/UPDATE/DELETE log.
- Pengampu tidak bisa menyetujui target; Masul sesuai domain bisa, Masul domain lain tidak. Target
  `diajukan`/`ditolak`/`dibatalkan` tidak dipakai laporan. **Tulis langsung `targets` ditolak untuk
  semua role (termasuk Mudir/Admin); semua perubahan lewat RPC.** Anon tanpa `EXECUTE` fungsi target.
- Hari Efektif hanya bisa diubah Admin/Mudir.

## 9. Notifikasi "santri belum punya halaqah" (keputusan final 24 November 2026)
Perluasan dari notifikasi "data belum lengkap" (bukan sistem paralel; satu kotak pemberitahuan di `KotakBelumLengkap.tsx`).

- **Definisi "belum punya halaqah di domain D"** (migrasi `20261121000009_students_without_halaqah.sql`):
  santri **aktif** (`students.is_active`) di **tahun ajaran aktif** (`academic_years.is_active`, tahun terbaru bila lebih dari satu) yang **tidak** punya **keanggotaan aktif** (`halaqah_members.left_on is null`) pada **halaqah aktif** (`halaqahs.is_active`) tahun itu untuk domain D.
  - `halaqah_subjects`/`subjects` **tidak** dipakai untuk menentukan "punya halaqah": domain sudah tersimpan di `halaqahs.domain`. Level 6 Wasilah yang belum punya mata pelajaran/pengampu tetap dihitung sebagai halaqah.
  - Level adalah keterangan tampilan saja (dari `student_levels` domain sama; kosong bila tidak ada). Santri tetap muncul.
- **Hak lihat:** Mudir dan Admin melihat **ketiga** domain; Masul Al Quran hanya Al Qur'an, Masul Wasilah hanya Ilmu Wasilah, Masul Ghayah hanya Ilmu Ghayah; Musyrif/ah dan Mudarris/ah **tidak** melihat; anon ditolak.
- **Implementasi:** dua fungsi `security definer` `students_without_halaqah()` (daftar: domain, tahun, NIS, nama, level) dan `students_without_halaqah_count()` (ringkasan jumlah per domain, termasuk 0). Keduanya memeriksa `can_manage(domain)` di dalam fungsi; `revoke ... from public, anon` dan `grant ... to authenticated, service_role`. Tidak ada tabel baru, jadi daftar **hilang otomatis** begitu santri dimasukkan ke halaqah.
- **Penugasan halaqah** adalah pekerjaan T8; halaman ini hanya menampilkan notifikasi, bukan formulir penugasan.
- **Catatan keamanan:** karena fungsi `security definer`, `current_user` di dalamnya selalu pemilik (postgres). Agar "tampil semua" hanya untuk skrip admin lokal tanpa JWT (bukan pengguna aplikasi), syaratnya `current_app_role() is null and session_user in ('postgres','service_role','supabase_admin')`. Pengguna aplikasi (PostgREST) selalu lewat `can_manage`.
