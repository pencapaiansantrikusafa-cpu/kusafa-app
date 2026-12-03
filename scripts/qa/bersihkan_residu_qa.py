#!/usr/bin/env python3
"""Bersihkan residu uji di QA agar suite mulai dari baseline bersih (T7g-B butir 5).

Baseline bersih QA = keadaan produksi:
  - progress_entries: hanya domain Al Qur'an (Wasilah/Ghayah = 0 baris; Excel tak punya
    capaian kedua domain itu, semua diinput lewat aplikasi).
  - targets: 363 baris (Al Qur'an 327, Wasilah 25 DUMMY, Ghayah 11).

Putaran suite yang dipaksa berhenti (batas waktu / Ctrl-C) bisa menyisakan baris uji
karena blok `finally` pemulihan tidak sempat jalan. Skrip ini menghapus HANYA baris
residu domain Wasilah/Ghayah (bukan baris seed DUMMY yang memang sah untuk targets).

Aman dijalankan ulang (idempoten). HANYA untuk QA (--env qa). TIDAK untuk produksi.
Setiap penghapusan tercatat di change_log (jejak, bukan sampah).

Jalankan: python3 scripts/qa/bersihkan_residu_qa.py
"""
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "db")))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('bersihkan_residu_qa.py', menulis=True)


def main():
    env_db.tolak_prod("qa", "bersihkan_residu_qa.py")
    url = env_db.database_url("qa")
    import psycopg

    with psycopg.connect(url, autocommit=True, connect_timeout=30,
                         prepared_statement_name_func=None, prepare_threshold=None) as db:
        # 1) Capaian Wasilah/Ghayah harus 0 baris (semua adalah residu uji).
        n = db.execute(
            "select count(*) from public.progress_entries pe "
            "join public.subjects s on s.id = pe.subject_id "
            "where s.domain in ('wasilah','ghayah')").fetchone()[0]
        if n:
            db.execute("delete from public.progress_entries pe using public.subjects s "
                       "where s.id = pe.subject_id and s.domain in ('wasilah','ghayah')")
        print(f"progress_entries Wasilah/Ghayah dihapus: {n} (harus 0 setelah ini)")

        # 2) Target Wasilah/Ghayah non-DUMMY adalah residu uji.
        #    Baseline QA = produksi: SEMUA target Wasilah/Ghayah sah berbentuk DUMMY
        #    (25 Wasilah + 11 Ghayah). Uji yang dipaksa berhenti (batas waktu / SIGKILL)
        #    bisa meninggalkan target non-DUMMY; target seperti itu memblokir uji
        #    berikutnya dengan pesan "Target bulan depan sudah disetujui" dan membuat
        #    simpan gabungan ditolak. Hapus HANYA yang non-DUMMY.
        n2 = db.execute(
            "select count(*) from public.targets "
            "where domain in ('wasilah','ghayah') "
            "and coalesce(note,'') not like 'DUMMY%'").fetchone()[0]
        if n2:
            db.execute(
                "delete from public.targets "
                "where domain in ('wasilah','ghayah') "
                "and coalesce(note,'') not like 'DUMMY%'")
        print(f"targets Wasilah/Ghayah non-DUMMY dihapus: {n2} (harus 0 setelah ini)")

        # 3) Kehadiran/notes tidak disentuh (bukan baseline domain Wasilah/Ghayah).

    print("QA bersih. Sidik jari acuan: alquran 2036 capaian, targets 363.")


if __name__ == "__main__":
    main()
