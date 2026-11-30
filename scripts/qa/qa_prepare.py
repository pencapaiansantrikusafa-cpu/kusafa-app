#!/usr/bin/env python3
"""Persiapan QA (T7g-B butir 1): pastikan QA siap + bangun dist-qa.

- Memastikan .env.qa.local punya QA_DATABASE_URL/QA_SUPABASE_URL/QA_SUPABASE_ANON_KEY
  (tanpa mencetak nilainya).
- Membangun frontend QA: vite build --mode qa -> dist-qa/ (gitignored), memakai
  VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY milik QA.
- Mencetak label "LINGKUNGAN: QA" (tanpa rahasia).

Jalankan: python3 scripts/qa/qa_prepare.py
"""
import os
import pathlib
import subprocess
import sys
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# QA memakai pgbouncer mode transaksi: prepared statement psycopg bentrok
# (DuplicatePreparedStatement). Matikan prepare hanya untuk koneksi QA (port 6543).
try:
    import psycopg as _psycopg
    _orig_connect = _psycopg.connect

    def _connect_qa(*a, **kw):
        info = (a[0] if a else kw.get("conninfo", "")) or ""
        if ":6543" in info or "port=6543" in info:
            kw.setdefault("prepared_statement_name_func", None)
            kw.setdefault("prepare_threshold", None)
        return _orig_connect(*a, **kw)

    _psycopg.connect = _connect_qa
except Exception:
    pass

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    env_db.TARGET = "qa"
    # 1) pastikan variabel QA ada
    env = env_db.baca_env_dict(str(ROOT / ".env.qa.local"))
    wajib = ["QA_DATABASE_URL", "QA_SUPABASE_URL", "QA_SUPABASE_ANON_KEY"]
    kurang = [k for k in wajib if not env.get(k)]
    if kurang:
        sys.exit(f".env.qa.local kurang variabel: {', '.join(kurang)}")
    print("LINGKUNGAN: QA")
    print(f"  DB  : {env_db.describe('qa')}")
    print(f"  URL : {env_db.hostref('qa')[0]} (frontend QA)")

    # 2) bangun dist-qa memakai variabel frontend QA
    fe = {
        "VITE_SUPABASE_URL": env["QA_SUPABASE_URL"],
        "VITE_SUPABASE_ANON_KEY": env["QA_SUPABASE_ANON_KEY"],
    }
    lingkaran = dict(os.environ)
    lingkaran.update(fe)
    print("Membangun dist-qa (vite build --mode qa) ...")
    hasil = subprocess.run(
        ["npx", "vite", "build", "--mode", "qa"],
        cwd=ROOT, env=lingkaran,
    )
    if hasil.returncode != 0:
        sys.exit("Build dist-qa GAGAL.")
    if not (ROOT / "dist-qa" / "index.html").exists():
        sys.exit("dist-qa/index.html tidak ditemukan.")
    print("dist-qa SIAP.")


if __name__ == "__main__":
    main()
