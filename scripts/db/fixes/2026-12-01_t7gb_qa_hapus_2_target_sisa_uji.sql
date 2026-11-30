-- Perbaikan QA (T7g-B butir 5): hapus 2 target sisa uji di QA yang tidak ada di produksi.
--
-- Latar: putaran suite QA yang dipaksa berhenti menyisakan 2 baris `targets` (sisa uji
-- akun dummy), sehingga QA = 365 target sedangkan produksi = 363. Uji
-- `test_t7d_paket_alquran` kasus 11 mensyaratkan `targets` kembali ke 363 persis.
--
-- Baris yang dihapus (kunci bisnis eksplisit, BUKAN pola like):
--   1) wasilah, target_item_id = cd7267f2-c163-54e2-b123-326a75e36a1d, disetujui (QA punya 12, produksi 11)
--   2) ghayah,  target_item_id = 60d7a7fd-415f-5281-8bee-2ac21d860121, disetujui (QA 1, produksi 0)
--
-- Aman dijalankan ulang (idempoten): hapus hanya baris terbaru yang melebihi jumlah produksi.
-- HANYA untuk QA. Tidak boleh dijalankan ke produksi.

-- 1) Wasilah: hapus satu baris terbaru dari butir itu (QA punya 1 lebih dari produksi).
delete from public.targets t
using (
  select id from public.targets
  where domain = 'wasilah'
    and target_item_id = 'cd7267f2-c163-54e2-b123-326a75e36a1d'
    and status = 'disetujui'
  order by created_at desc
  offset 10   -- produksi punya 11; sisanya (ke-12 dst) adalah sisa uji QA
) s
where t.id = s.id;

-- 2) Ghayah: hapus seluruh baris butir itu (produksi punya 0).
delete from public.targets
where domain = 'ghayah'
  and target_item_id = '60d7a7fd-415f-5281-8bee-2ac21d860121'
  and status = 'disetujui';
