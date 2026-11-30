-- Perbaikan QA (T7g-B): kembalikan 1 target Wasilah DUMMY yang terhapus berlebih.
--
-- Skrip 2026-12-01_t7gb_qa_hapus_2_target_sisa_uji.sql menghapus 2 baris Wasilah
-- butir cd7267f2 (offset 10) padahal hanya 1 yang merupakan sisa uji; QA jadi 24
-- target Wasilah sedangkan produksi 25. Skrip ini mengembalikan SATU baris
-- cd7267f2 dengan menyalin bentuk baris cd7267f2 yang masih ada (idempoten:
-- bila jumlah sudah >= 11, tidak melakukan apa-apa).
--
-- HANYA untuk QA. Jangan dijalankan ke produksi (produksi sudah 11).

insert into public.targets (domain, subject_id, halaqah_id, target_item_id, status, note, proposed_by, approved_by)
select t.domain, t.subject_id, t.halaqah_id, t.target_item_id, 'disetujui', 'DUMMY', t.proposed_by, t.approved_by
from public.targets t
where t.domain = 'wasilah' and t.target_item_id = 'cd7267f2-c163-54e2-b123-326a75e36a1d'
  and (select count(*) from public.targets
       where domain = 'wasilah' and target_item_id = 'cd7267f2-c163-54e2-b123-326a75e36a1d') < 11
limit 1;
