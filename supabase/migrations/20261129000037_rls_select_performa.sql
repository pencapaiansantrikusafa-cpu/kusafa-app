-- ============================================================================
-- T7c [3/3] PERFORMA RLS: notifikasi "belum punya target" kena statement timeout
--
-- TEMUAN (T7c[3c], diukur di database, 29 November 2026):
--   RPC `target_belum_domain` menerima HTTP 500 `57014 canceling statement due to
--   statement timeout` saat dipanggil untuk bulan 6. Batas `authenticated` = 8 detik.
--   Waktu terukur sebagai Masul Wasilah SEBELUM migrasi ini:
--     * count(*) curriculum_items            = 3,48 s   (sebagai postgres: 0,11 s)
--     * mapel_tuntas 25x (baris RPC)         = 3,63 s
--     * RPC target_belum_domain('wasilah')   = 3,56 s (dua panggilan dari kotak -> >8 s)
--
-- DUA PENYEBAB, keduanya di policy RLS (bukan di logika bisnis):
--
--   1) Policy TULIS dibuat `for all` (items_write, books_write, halaqahs_write,
--      halaqah_subjects_write, halaqah_teachers_write, halaqah_members_write,
--      subjects_write). Policy `for all` juga dipakai untuk SELECT, sehingga setiap
--      baris `curriculum_items` (10.954 baris) mengevaluasi
--      `can_manage(domain_of_book(book_id))`: subquery ke books+subjects per baris.
--
--   2) Policy BACA memakai `using (public.is_staff())`. Fungsi itu dipanggil PER
--      BARIS (bukan sekali per perintah); biayanya ~80 mikrodetik per panggilan,
--      jadi 10.954 baris = ~0,85 s meski tanpa policy tulis di atas.
--
-- PERBAIKAN (semantik TIDAK berubah, hanya bentuk policy):
--   a) Policy tulis `for all` dipecah menjadi insert / update / delete dengan
--      syarat yang SAMA PERSIS (`can_manage(...)`).
--      Catatan: hak SELECT tidak berkurang, karena `can_manage(d)` selalu bernilai
--      benar hanya untuk role yang juga lolos `is_staff()` (mudir, admin, masul
--      domain) — dan hak SELECT tetap diberikan policy `*_read` (`is_staff()`).
--   b) Syarat baca dibungkus subselect: `using ((select public.is_staff()))`.
--      PostgreSQL lalu mengevaluasinya SEKALI per perintah (InitPlan), bukan per
--      baris. Nilainya hanya bergantung pada sesi (auth.uid()), jadi hasil sama.
--
-- HASIL TERUKUR SETELAH perbaikan (transaksi uji, Masul Wasilah):
--     * count(*) curriculum_items          = 0,083 s
--     * mapel_tuntas 25x                   = 0,097 s
--     * RPC target_belum_domain('wasilah') = 0,111 s
-- ============================================================================

begin;

-- ----------------------------------------------------------------------------
-- 1. Policy baca: evaluasi helper sekali per perintah.
-- ----------------------------------------------------------------------------
alter policy academic_years_read    on public.academic_years      using ((select public.is_staff()));
alter policy attendance_read        on public.attendance          using ((select public.is_staff()));
alter policy books_read             on public.books               using ((select public.is_staff()));
alter policy items_read             on public.curriculum_items    using ((select public.is_staff()));
alter policy guardians_read         on public.guardians           using ((select public.is_staff()));
alter policy halaqah_members_read   on public.halaqah_members     using ((select public.is_staff()));
alter policy halaqah_subjects_read  on public.halaqah_subjects    using ((select public.is_staff()));
alter policy halaqah_teachers_read  on public.halaqah_teachers    using ((select public.is_staff()));
alter policy halaqahs_read          on public.halaqahs            using ((select public.is_staff()));
alter policy hijri_months_read      on public.hijri_months        using ((select public.is_staff()));
alter policy month_settings_read    on public.month_domain_settings using ((select public.is_staff()));
alter policy notes_read             on public.monthly_notes       using ((select public.is_staff()));
alter policy profiles_read          on public.profiles            using ((select public.is_staff()));
alter policy progress_read          on public.progress_entries    using ((select public.is_staff()));
alter policy student_levels_read    on public.student_levels      using ((select public.is_staff()));
alter policy students_read          on public.students            using ((select public.is_staff()));
alter policy subjects_read          on public.subjects            using ((select public.is_staff()));
alter policy targets_read           on public.targets             using ((select public.is_staff()));
alter policy change_log_read        on public.change_log          using ((select public.is_full_access()));

-- ----------------------------------------------------------------------------
-- 2. Policy tulis `for all` dipecah per perintah, syarat sama persis.
--    Pola: drop policy <nama>; create policy <nama>_ins/_upd/_del.
-- ----------------------------------------------------------------------------
drop policy subjects_write on public.subjects;
create policy subjects_write_ins on public.subjects for insert to authenticated
  with check (public.can_manage(domain));
create policy subjects_write_upd on public.subjects for update to authenticated
  using (public.can_manage(domain)) with check (public.can_manage(domain));
create policy subjects_write_del on public.subjects for delete to authenticated
  using (public.can_manage(domain));

drop policy books_write on public.books;
create policy books_write_ins on public.books for insert to authenticated
  with check (public.can_manage(public.domain_of_subject(subject_id)));
create policy books_write_upd on public.books for update to authenticated
  using (public.can_manage(public.domain_of_subject(subject_id)))
  with check (public.can_manage(public.domain_of_subject(subject_id)));
create policy books_write_del on public.books for delete to authenticated
  using (public.can_manage(public.domain_of_subject(subject_id)));

drop policy items_write on public.curriculum_items;
create policy items_write_ins on public.curriculum_items for insert to authenticated
  with check (public.can_manage(public.domain_of_book(book_id)));
create policy items_write_upd on public.curriculum_items for update to authenticated
  using (public.can_manage(public.domain_of_book(book_id)))
  with check (public.can_manage(public.domain_of_book(book_id)));
create policy items_write_del on public.curriculum_items for delete to authenticated
  using (public.can_manage(public.domain_of_book(book_id)));

drop policy halaqahs_write on public.halaqahs;
create policy halaqahs_write_ins on public.halaqahs for insert to authenticated
  with check (public.can_manage(domain));
create policy halaqahs_write_upd on public.halaqahs for update to authenticated
  using (public.can_manage(domain)) with check (public.can_manage(domain));
create policy halaqahs_write_del on public.halaqahs for delete to authenticated
  using (public.can_manage(domain));

drop policy halaqah_subjects_write on public.halaqah_subjects;
create policy halaqah_subjects_write_ins on public.halaqah_subjects for insert to authenticated
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_subjects_write_upd on public.halaqah_subjects for update to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)))
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_subjects_write_del on public.halaqah_subjects for delete to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)));

drop policy halaqah_teachers_write on public.halaqah_teachers;
create policy halaqah_teachers_write_ins on public.halaqah_teachers for insert to authenticated
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_teachers_write_upd on public.halaqah_teachers for update to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)))
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_teachers_write_del on public.halaqah_teachers for delete to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)));

drop policy halaqah_members_write on public.halaqah_members;
create policy halaqah_members_write_ins on public.halaqah_members for insert to authenticated
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_members_write_upd on public.halaqah_members for update to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)))
  with check (public.can_manage(public.domain_of_halaqah(halaqah_id)));
create policy halaqah_members_write_del on public.halaqah_members for delete to authenticated
  using (public.can_manage(public.domain_of_halaqah(halaqah_id)));

-- ----------------------------------------------------------------------------
-- 3. Catat migrasi (dalam transaksi yang sama).
-- ----------------------------------------------------------------------------
insert into supabase_migrations.schema_migrations (version, name)
values ('20261129000037', 'rls_select_performa')
on conflict (version) do nothing;

commit;
