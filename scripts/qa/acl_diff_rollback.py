#!/usr/bin/env python3
"""Bukti paritas ACL (T8a [2a] butir A).

Membandingkan keadaan hak akses (ACL) di SATU database SEBELUM vs SESUDAH
menjalankan berkas migrasi GRANT, di dalam transaksi yang diakhiri ROLLBACK.
Bila selisih kosong -> migrasi tidak mengubah ACL/objek apa pun.

Cakupan snapshot:
  - hak tabel per role (information_schema.role_table_grants)
  - hak kolom per role (information_schema.role_column_grants)
  - hak sequence per role (information_schema.role_usage_grants)
  - hak EXECUTE fungsi per role (information_schema.role_routine_grants)
  - default privileges (pg_default_acl, dirinci per objek)
  - jumlah tabel/view/sequence/fungsi/trigger/policy (deteksi objek berubah)

Pemakaian:
  python3 scripts/qa/acl_diff_rollback.py --env prod supabase/migrations/000043.sql ...
  (DB dibuka dengan autocommit=False; SET LOCAL ROLLBACK di akhir.)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('acl_diff_rollback.py', menulis=True)

try:
    import psycopg
except ImportError:  # pragma: no cover
    sys.exit("psycopg tidak terpasang")


def connect(env: str) -> "psycopg.Connection":
    url = env_db.database_url(env)
    if ":6543" in url or "port=6543" in url:
        return psycopg.connect(url, autocommit=False,
                               prepare_threshold=None,
                               prepared_statement_name_func=None)
    return psycopg.connect(url, autocommit=False)


SNAP_QUERIES = {
    "table_grants": """
        select table_schema, table_name, grantee, privilege_type
        from information_schema.role_table_grants
        where table_schema = 'public'
        order by 1,2,3,4""",
    "column_grants": """
        select table_schema, table_name, column_name, grantee, privilege_type
        from information_schema.role_column_grants
        where table_schema = 'public'
        order by 1,2,3,4,5""",
    "sequence_grants": """
        select object_schema, object_name, grantee, privilege_type
        from information_schema.role_usage_grants
        where object_schema = 'public'
        order by 1,2,3,4""",
    "routine_grants": """
        select routine_schema, routine_name, grantee, privilege_type
        from information_schema.role_routine_grants
        where routine_schema = 'public'
        order by 1,2,3,4""",
    "default_acl": """
        select pg_get_userbyid(d.defaclrole) as owner,
               n.nspname as schema, d.defaclobjtype as objtype,
               d.defaclacl::text as acl
        from pg_default_acl d
        left join pg_namespace n on n.oid = d.defaclnamespace
        order by 1,2,3,4""",
    "objek_counts": """
        select 'tabel' as jenis, count(*) from pg_class c
          join pg_namespace n on n.oid=c.relnamespace
          where n.nspname='public' and c.relkind in ('r','p')
        union all
        select 'view', count(*) from pg_class c
          join pg_namespace n on n.oid=c.relnamespace
          where n.nspname='public' and c.relkind in ('v','m')
        union all
        select 'sequence', count(*) from pg_class c
          join pg_namespace n on n.oid=c.relnamespace
          where n.nspname='public' and c.relkind='S'
        union all
        select 'fungsi', count(*) from pg_proc p
          join pg_namespace n on n.oid=p.pronamespace
          where n.nspname='public' and p.prokind='f'
        union all
        select 'trigger', count(*) from pg_trigger t
          join pg_class c on c.oid=t.tgrelid
          join pg_namespace n on n.oid=c.relnamespace
          where n.nspname='public' and not t.tgisinternal
        union all
        select 'policy', count(*) from pg_policies where schemaname='public'
        order by 1""",
}


def statements_for_test(sql_text: str) -> str:
    """Buang begin/commit milik skrip dan insert schema_migrations.

    Migrasi GRANT memuat `begin; ... commit;` sendiri. Bila dijalankan apa adanya
    di dalam transaksi penguji, `commit` akan menutup transaksi sehingga ROLLBACK
    tak berlaku. Kita hanya perlu pernyataan pengubah ACL; pencatatan migrasi diuji
    terpisah saat penerapan resmi. Pendekatan aman: ekstrak hanya pernyataan
    GRANT/REVOKE/ALTER DEFAULT PRIVILEGES dari teks migrasi.
    """
    import re
    found = re.findall(
        r"^[ \t]*((?:grant|revoke|alter)\b[^;]*;)",
        sql_text, flags=re.IGNORECASE | re.MULTILINE,
    )
    return "\n".join(found)


def snapshot(conn) -> dict:
    out = {}
    with conn.cursor() as cur:
        for key, sql in SNAP_QUERIES.items():
            cur.execute(sql)
            out[key] = [tuple(r) for r in cur.fetchall()]
    return out


def fmt_row(r) -> str:
    return "|".join("" if v is None else str(v) for v in r)


def diff(before: dict, after: dict) -> dict:
    hasil = {}
    for key in SNAP_QUERIES:
        b = set(before[key])
        a = set(after[key])
        hilang = sorted(b - a, key=fmt_row)
        muncul = sorted(a - b, key=fmt_row)
        hasil[key] = {"hilang": hilang, "muncul": muncul}
    return hasil


def main() -> int:
    ap = argparse.ArgumentParser()
    env_db.add_arg(ap)
    ap.add_argument("files", nargs="*", help="berkas migrasi yang diuji (dijalankan berurutan)")
    ap.add_argument("--out", default="/tmp/acl_diff_result.json")
    args = ap.parse_args()

    if args.env == "prod":
        print("[prod] Mode BUKTI: transaksi diakhiri ROLLBACK (tidak ada perubahan permanen).")

    conn = connect(args.env)
    try:
        before = snapshot(conn)
        with conn.cursor() as cur:
            for f in args.files:
                sql = statements_for_test(pathlib.Path(f).read_text(encoding="utf-8"))
                if sql.strip():
                    cur.execute(sql)
        after = snapshot(conn)
    finally:
        conn.rollback()
        conn.close()

    hasil = diff(before, after)
    total_selisih = sum(len(v["hilang"]) + len(v["muncul"]) for v in hasil.values())
    ringkas = {
        "env": args.env,
        "files": args.files,
        "total_selisih": total_selisih,
        "perpohon": {k: {"hilang": len(v["hilang"]), "muncul": len(v["muncul"])}
                     for k, v in hasil.items()},
        "detail": hasil,
    }
    pathlib.Path(args.out).write_text(json.dumps(ringkas, ensure_ascii=False, indent=2),
                                      encoding="utf-8")

    print(f"Selisih total ACL/objek: {total_selisih}")
    for k, v in hasil.items():
        h, m = len(v["hilang"]), len(v["muncul"])
        if h or m:
            print(f"  {k}: hilang={h} muncul={m}")
    print("HASIL:", "KOSONG (identik, migrasi no-op)" if total_selisih == 0
          else "ADA SELISIH -> BERHENTI & laporkan")
    print(f"Detail: {args.out}")
    return 0 if total_selisih == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
