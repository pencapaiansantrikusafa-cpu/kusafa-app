#!/usr/bin/env python3
"""Bukti ROLLBACK untuk migrasi 000045 (T8a [2a-2] label bulan).

Menjalankan BERKAS MIGRASI 000045 secara UTUH di dalam satu transaksi pada
lingkungan yang dipilih, membandingkan objek/ACL sebelum vs sesudah, lalu
ROLLBACK. Tidak ada perubahan permanen.

Yang dibuktikan:
  - fungsi `target_paket_matriks` berubah definisi (satu-satunya objek berubah);
  - GRANT/REVOKE fungsi & seluruh hak tabel/kolom/sequence/default TETAP;
  - jumlah tabel/view/sequence/fungsi/trigger/policy TETAP;
  - `schema_migrations` kembali ke jumlah semula sesudah ROLLBACK.

Jalankan (produksi, bukti saja):
  python3 scripts/qa/rollback_000045.py --env prod
"""
from __future__ import annotations

import argparse
import pathlib
import sys

_here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_here))
sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('rollback_000045.py', menulis=True)
import acl_diff_rollback as acl  # noqa: E402

try:
    import psycopg  # noqa: F401
except ImportError:  # pragma: no cover
    sys.exit("psycopg tidak terpasang")

ROOT = pathlib.Path(__file__).resolve().parents[2]
MIGR = ROOT / "supabase/migrations/20261201000045_t8a2_label_bulan_ta.sql"


def fungsi_meta(conn) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            "select oid::text, md5(pg_get_functiondef(oid)) "
            "from pg_proc where pronamespace = 'public'::regnamespace "
            "and proname = 'target_paket_matriks' and pronargs = 2"
        )
        return sorted(tuple(r) for r in cur.fetchall())


def snap(conn) -> dict:
    out = acl.snapshot(conn)
    out["fungsi_target_paket_matriks"] = fungsi_meta(conn)
    with conn.cursor() as cur:
        cur.execute("select count(*), max(version) from supabase_migrations.schema_migrations")
        out["schema_migrations"] = [tuple(cur.fetchone())]
    return out


def diff(before: dict, after: dict) -> dict:
    out = {}
    for key in sorted(set(before) | set(after)):
        b = set(before.get(key, []))
        a = set(after.get(key, []))
        out[key] = {"hilang": len(b - a), "muncul": len(a - b)}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    env_db.add_arg(ap)
    a = ap.parse_args()
    if a.env == "prod":
        print("[prod] Mode BUKTI: transaksi diakhiri ROLLBACK (tidak ada perubahan permanen).")
    print(f"Migrasi: {MIGR.name}")

    conn = acl.connect(a.env)
    try:
        sebelum = snap(conn)
        with conn.cursor() as cur:
            cur.execute(MIGR.read_text(encoding="utf-8"))
        sesudah = snap(conn)
        conn.rollback()
        kembali = snap(conn)
        conn.rollback()
    finally:
        conn.close()

    d = diff(sebelum, sesudah)
    d_kembali = diff(sebelum, kembali)
    print("\nPerubahan di dalam transaksi:")
    for key, val in d.items():
        if val["hilang"] or val["muncul"]:
            print(f"  {key}: hilang={val['hilang']} muncul={val['muncul']}")
    if not any(v["hilang"] or v["muncul"] for v in d.values()):
        print("  (tidak ada perubahan)")

    illegal = {
        k: v for k, v in d.items()
        if k not in ("fungsi_target_paket_matriks", "schema_migrations")
        and (v["hilang"] or v["muncul"])
    }
    fungsi_berubah = bool(d.get("fungsi_target_paket_matriks", {}).get("hilang")
                          or d.get("fungsi_target_paket_matriks", {}).get("muncul"))
    migrasi_naik = sesudah["schema_migrations"][0][0] == sebelum["schema_migrations"][0][0] + 1
    pulih = not any(v["hilang"] or v["muncul"] for v in d_kembali.values())

    print("\nKesimpulan:")
    print(f"  - target_paket_matriks berubah definisi : {'YA' if fungsi_berubah else 'TIDAK'}")
    print(f"  - objek/ACL lain berubah                : {'TIDAK' if not illegal else illegal}")
    print(f"  - schema_migrations naik 1 di transaksi : {'YA' if migrasi_naik else 'TIDAK'}"
          f" ({sebelum['schema_migrations'][0][0]} -> {sesudah['schema_migrations'][0][0]})")
    print(f"  - sesudah ROLLBACK kembali persis       : {'YA' if pulih else 'TIDAK'}")
    ok = fungsi_berubah and not illegal and migrasi_naik and pulih
    print("HASIL:", "LULUS" if ok else "GAGAL")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
