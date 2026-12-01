-- Perbaikan QA (T8a [2a]): kembalikan 1 target Wasilah DUMMY (butir cd7267f2) yang
-- note-nya dikosongkan oleh uji lalu terhapus, sehingga QA kembali 25 DUMMY = produksi.
--
-- Latar: uji `test_t7c_target_tujuan` kasus G1 menghitung target DUMMY (note LIKE
-- 'DUMMY - target sementara Wasilah/Ghayah (tujuan akhir)%'). Baris butir cd7267f2
-- (id dfc518b3) kehilangan note-nya saat putaran E2E (30 Nov, aktor masul_wasilah via
-- aplikasi), jadi tidak terhitung DUMMY: QA 24 DUMMY vs produksi 25 DUMMY -> G1 GAGAL.
-- Skrip hapus sementara (2026-12-01_t8a_qa_hapus_1_target_wasilah_sisa_uji.sql) sudah
-- di-rollback secara logis oleh skrip ini: barisnya di-insert ulang.
--
-- Pemulihan PERSIS dari change_log (nilai_lama aksi delete), hanya note DUMMY baku
-- diisi ulang agar terhitung DUMMY seperti 24 baris cd7267f2 lainnya.
-- Kolom kloning diambil dari baris cd7267f2 sesama (domain wasilah) yang masih ada.
--
-- Idempoten: hanya berjalan bila jumlah cd7267f2 < 11 (produksi = 11).
-- HANYA untuk QA. Jangan dijalankan ke produksi.

insert into public.targets (
  domain, subject_id, halaqah_id, target_item_id, effective_month_id,
  amount, amount_period, status, note, proposed_by, approved_by
)
select
  t.domain, t.subject_id, t.halaqah_id, t.target_item_id, t.effective_month_id,
  t.amount, t.amount_period, 'disetujui',
  'DUMMY - target sementara Wasilah/Ghayah (tujuan akhir), diganti data asli T8/T10 (izin Mudir 26 Nov 2026)',
  t.proposed_by, t.approved_by
from public.targets t
where t.domain = 'wasilah'
  and t.target_item_id = 'cd7267f2-c163-54e2-b123-326a75e36a1d'
  and (select count(*) from public.targets
       where domain = 'wasilah'
         and target_item_id = 'cd7267f2-c163-54e2-b123-326a75e36a1d') < 11
limit 1;
