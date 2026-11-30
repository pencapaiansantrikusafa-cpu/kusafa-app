#!/usr/bin/env python3
"""Terapkan SEMUA migrasi supabase/migrations ke satu proyek (T7g), berurutan, idempoten.

- Migrasi yang sudah tercatat di supabase_migrations.schema_migrations DILEWATI.
- Setiap berkas migrasi memuat `insert into supabase_migrations.schema_migrations`
  sendiri, jadi pencatatan ikut jalan saat migrasi diterapkan.
- Dipakai utamanya untuk QA: `npm run qa:db:apply` (== --env qa).
- TIDAK mengubah isi berkas migrasi mana pun (yang sudah di produksi tidak tersentuh).
- Migrasi yang GAGAL (mis. bergantung data seed yang belum ada di DB kosong) dilaporkan;
  sisa migrasi sesudahnya tetap dicoba supaya pola kegagalan terlihat jelas.

Pemakaian:
    python scripts/db/apply_migrations.py --env qa
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import env_db   # noqa: E402

MIGR_DIR = pathlib.Path(__file__).resolve().parents[2] / "supabase" / "migrations"


def versi_dari_nama(nama: str) -> str | None:
    m = re.match(r"^(\d{14})_", nama)
    return m.group(1) if m else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    env_db.add_arg(ap)
    ap.add_argument("--rekam-saja", action="store_true",
                    help="hanya catat versi migrasi yang belum tercatat ke schema_migrations "
                         "(tanpa menjalankan SQL-nya; untuk DB yang skemanya sudah diverifikasi "
                         "sama dengan produksi, mis. QA hasil seed ulang).")
    a = ap.parse_args()

    try:
        import psycopg
    except ImportError:
        sys.exit("Pasang dulu: pip install -r scripts/seed/requirements.txt")

    berkas = sorted(p for p in MIGR_DIR.glob("*.sql"))
    if not berkas:
        sys.exit(f"Tidak ada migrasi di {MIGR_DIR}")

    url = env_db.database_url(a.env)
    print(f"[{a.env}] {env_db.describe(a.env)}")
    sudah = gagal = jalan = 0
    # QA = pgbouncer transaksi; matikan prepared statement (prod tetap aman).
    with psycopg.connect(url, autocommit=True, connect_timeout=30,
                         prepared_statement_name_func=None, prepare_threshold=None) as conn:
        tercatat = {r[0] for r in conn.execute(
            "select version from supabase_migrations.schema_migrations").fetchall()}
        for p in berkas:
            ver = versi_dari_nama(p.name)
            if ver is None:
                print(f"  LEWATI (nama tidak berpola NNNNNNNNNNNNNN_): {p.name}")
                continue
            if ver in tercatat:
                sudah += 1
                continue
            nama = p.stem
            if a.rekam_saja:
                conn.execute(
                    "insert into supabase_migrations.schema_migrations (version, name) "
                    "values (%s, %s) on conflict (version) do nothing", (ver, nama))
                jalan += 1
                continue
            try:
                conn.execute("begin")
                conn.execute(p.read_text(encoding="utf-8"))
                # Pastikan tercatat di schema_migrations walau berkas migrasi tidak
                # memuat insert-nya sendiri (migrasi lama mengandalkan CLI Supabase).
                conn.execute(
                    "insert into supabase_migrations.schema_migrations (version, name) "
                    "values (%s, %s) on conflict (version) do nothing", (ver, nama))
                conn.execute("commit")
                jalan += 1
                print(f"  OK   {p.name}")
            except Exception as e:   # catat lalu lanjut, tanpa URL/kata sandi
                try:
                    conn.execute("rollback")
                except Exception:
                    pass
                gagal += 1
                print(f"  GAGAL {p.name}: {type(e).__name__}: {str(e)[:220]}")

    print(f"[{a.env}] selesai: dijalankan={jalan}, sudah-ada(dilewati)={sudah}, gagal={gagal}, "
          f"total berkas={len(berkas)}")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
