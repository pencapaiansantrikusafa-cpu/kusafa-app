#!/usr/bin/env python3
"""
Menjalankan file SQL (atau satu query) ke database Supabase tanpa perlu psql. Berjalan di Windows, macOS, dan Linux.
Membaca URL database per lingkungan (--env qa|prod; bawaan prod) dari .env.local / .env.qa.local.
Nilainya tidak pernah dicetak (hanya host/ref tanpa kata sandi).

Contoh:
    python scripts/db/run_sql.py supabase/seed/01_curriculum.sql --env qa
    python scripts/db/run_sql.py --env qa --query "select count(*) from public.students"
(Di Windows, jika 'python' tidak dikenali, coba 'py'.)
"""
import argparse, os, sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__))))
import env_db   # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="file .sql yang dijalankan berurutan")
    ap.add_argument("--query", help="satu query; hasilnya ditampilkan")
    env_db.add_arg(ap)   # --env qa|prod (bawaan prod)
    ap.add_argument("--ya-saya-yakin-prod", action="store_true",
                    help="paksa menulis ke produksi (hanya untuk perbaikan produksi disetujui Mudir)")
    a = ap.parse_args()
    if not a.files and not a.query:
        ap.error("beri minimal satu file .sql atau --query")
    # Seed / berkas yang menulis massal hanya boleh ke QA.
    joined = " ".join(a.files).lower()
    menyentuh_seed = any(s in joined for s in ("seed/", "truncate", "/fixes/"))
    if menyentuh_seed and a.env == "prod" and not a.ya_saya_yakin_prod:
        sys.exit("Menjalankan berkas seed/fixes ke PRODUKSI ditolak. Pakai --env qa "
                 "(atau --env prod --ya-saya-yakin-prod bila memang perbaikan produksi).")
    env = a.env
    url = env_db.database_url(env)
    print(f"[{env}] {env_db.describe(env)}")
    try:
        import psycopg
    except ImportError:
        sys.exit("Pasang dulu: pip install -r scripts/seed/requirements.txt")
    try:
        with psycopg.connect(url, autocommit=True, connect_timeout=20,
                             prepared_statement_name_func=None, prepare_threshold=None) as conn:
            for f in a.files:
                conn.execute(open(f, encoding="utf-8").read())
                print("OK:", f)
            if a.query:
                cur = conn.execute(a.query)
                if cur.description:
                    print(" | ".join(c.name for c in cur.description))
                    for row in cur.fetchall():
                        print(" | ".join("" if v is None else str(v) for v in row))
                else:
                    print("OK")
    except Exception as e:   # tidak mencetak URL atau kata sandi
        sys.exit(f"Gagal: {type(e).__name__}: {str(e)[:600]}")

if __name__ == "__main__":
    main()
