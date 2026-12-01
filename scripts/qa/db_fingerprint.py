"""Sidik jari database: jumlah baris + checksum per tabel.

Tujuan (T6d3): database lokal dan produksi adalah SATU Supabase. Setiap rangkaian uji
yang MENULIS (E2E, smoke, uji DB) wajib memulihkan baris PERSIS. Alat ini merekam
keadaan seluruh tabel `public` sebelum dan sesudah uji; bila berbeda, uji dianggap
GAGAL dan selisihnya dilaporkan.

Yang direkam per tabel:
  - jumlah baris (count);
  - checksum isi: md5 dari semua baris (kolom diurutkan nama) yang diserialkan dengan
    `row_to_json(...::text)`, diurutkan menurut primary key (atau seluruh kolom bila
    tabel tidak punya PK), sehingga checksum berubah bila ADA satu nilai berubah
    (termasuk `entered_by`/`entered_at`/`updated_by`).

Sengaja memakai query COUNT/checksum di sisi server, bukan mengambil semua baris:
`progress_entries` 2.000+ baris dan `curriculum_items` 10.000+ baris melebihi batas
1.000 baris Supabase.

Pakai:
  python scripts/qa/db_fingerprint.py                      # cetak sidik jari sekarang
  python scripts/qa/db_fingerprint.py --simpan qa-output/x.json   # simpan untuk banding
  python scripts/qa/db_fingerprint.py --banding qa-output/x.json  # banding dengan berkas
  # hasil: keluar 0 bila SAMA, 1 bila BERBEDA (daftar tabel yang berubah dicetak)

Catatan: hanya MEMBACA. Tidak pernah menulis ke database.
"""
from __future__ import annotations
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

import argparse
import json
import pathlib
import sys

import psycopg

import env_db   # noqa: E402

TABEL = [
    "academic_years", "hijri_months", "subjects", "books", "curriculum_items",
    "students", "guardians", "student_levels", "halaqahs", "halaqah_members",
    "halaqah_teachers", "halaqah_subjects", "targets", "progress_entries",
    "attendance", "monthly_notes", "month_domain_settings", "app_settings", "profiles",
]


def kolom(c, tabel: str) -> list[str]:
    return [r[0] for r in c.execute(
        "select column_name from information_schema.columns "
        "where table_schema='public' and table_name=%s order by ordinal_position", (tabel,)).fetchall()]


def urutan(c, tabel: str, semua: list[str]) -> str:
    """Urutan deterministik: primary key bila ada, selain itu seluruh kolom."""
    pk = [r[0] for r in c.execute(
        """select a.attname from pg_index i
           join pg_attribute a on a.attrelid = i.indrelid and a.attnum = any(i.indkey)
           where i.indrelid = ('public.' || %s)::regclass and i.indisprimary
           order by array_position(i.indkey, a.attnum)""", (tabel,)).fetchall()]
    pakai = pk or semua
    return ", ".join(f'"{k}"' for k in pakai)


def sidik_log(c) -> dict:
    """Sidik jari `change_log` DITANGANI TERPISAH.

    Log bersifat append-only: uji yang menulis (lalu memulihkan data) memang MENAMBAH
    baris log, dan baris lama tidak boleh berubah/hilang. Karena itu yang dibandingkan:
      - jumlah baris tidak boleh berkurang;
      - checksum baris yang sudah ada saat perekaman (id <= maks_id) harus tetap sama.

    `TABEL` (data) dibandingkan PERSIS; `change_log` hanya "tumbuh, isi lama utuh".
    """
    n, maks = c.execute("select count(*), coalesce(max(id), 0) from public.change_log").fetchone()
    cek = c.execute(
        "select coalesce(md5(string_agg(t::text, '' order by id)), '') "
        "from public.change_log t where t.id <= %s", (maks,)).fetchone()[0]
    return {"baris": n, "maks_id": maks, "checksum_sampai_maks": cek}


def sidik(c, tabel: str) -> dict:
    semua = kolom(c, tabel)
    susunan = urutan(c, tabel, semua)
    sql = (
        f"select count(*), coalesce(md5(string_agg(t::text, '' order by {susunan})), '') "
        f'from public."{tabel}" t'
    )
    n, cek = c.execute(sql).fetchone()
    return {"baris": n, "checksum": cek}


def rekam(lingkungan: str = "prod") -> dict:
    # QA memakai pgbouncer mode transaksi (port 6543); prepared statement psycopg
    # bentrok dengannya. Mematikan prepare (None) aman untuk prod juga.
    conn = psycopg.connect(env_db.database_url(lingkungan), autocommit=True,
                           connect_timeout=30, prepared_statement_name_func=None,
                           prepare_threshold=None)
    c = conn.cursor()
    hasil = {t: sidik(c, t) for t in TABEL}
    hasil["_log_change_log"] = sidik_log(c)
    conn.close()
    return hasil


def cek_log_sampai(maks_id: int, lingkungan: str = "prod") -> str:
    """Checksum baris log yang SUDAH ADA saat perekaman (id <= maks_id) pada keadaan sekarang."""
    # QA memakai pgbouncer mode transaksi (port 6543); prepared statement psycopg
    # bentrok dengannya. Mematikan prepare (None) aman untuk prod juga.
    conn = psycopg.connect(env_db.database_url(lingkungan), autocommit=True,
                           connect_timeout=30, prepared_statement_name_func=None,
                           prepare_threshold=None)
    c = conn.cursor()
    cek = c.execute(
        "select coalesce(md5(string_agg(t::text, '' order by id)), '') "
        "from public.change_log t where t.id <= %s", (maks_id,)).fetchone()[0]
    conn.close()
    return cek


def banding(a: dict, b: dict, log_lama_utuh: bool | None = None) -> list[dict]:
    beda = []
    for t in sorted(set(a) | set(b)):
        x, y = a.get(t), b.get(t)
        if t == "_log_change_log":
            # Log: hanya boleh TUMBUH; baris lama (id <= maks sebelum) tidak boleh berubah.
            if x is None or y is None:
                beda.append({"tabel": "change_log", "sebelum": x, "sesudah": y, "selisih_baris": 0})
            elif y["baris"] < x["baris"] or log_lama_utuh is False:
                beda.append({"tabel": "change_log", "sebelum": x, "sesudah": y,
                             "selisih_baris": y["baris"] - x["baris"],
                             "baris_lama_utuh": log_lama_utuh})
            continue
        if x != y:
            beda.append({
                "tabel": t,
                "sebelum": x,
                "sesudah": y,
                "selisih_baris": (y or {}).get("baris", 0) - (x or {}).get("baris", 0),
            })
    return beda


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--simpan", help="simpan sidik jari ke berkas JSON")
    p.add_argument("--banding", help="bandingkan sidik jari sekarang dengan berkas JSON")
    p.add_argument("--ringkas", action="store_true", help="cetak satu baris ringkas")
    env_db.add_arg(p)
    a = p.parse_args()

    sekarang = rekam(a.env)
    total = sum(v["baris"] for k, v in sekarang.items() if k != "_log_change_log")

    if a.simpan:
        pathlib.Path(a.simpan).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(a.simpan).write_text(json.dumps(sekarang, indent=2, ensure_ascii=False),
                                          encoding="utf-8")
        print(f"sidik jari disimpan: {a.simpan} ({total} baris, {len(sekarang)} tabel)")
        return 0

    if a.banding:
        lama = json.loads(pathlib.Path(a.banding).read_text(encoding="utf-8"))
        log_lama = lama.get("_log_change_log")
        # Baris log yang sudah ada saat perekaman harus UTUH: checksum sekarang (id <= maks lama)
        # wajib sama dengan checksum yang tersimpan di berkas.
        log_utuh = None
        if log_lama and log_lama.get("maks_id"):
            log_utuh = cek_log_sampai(log_lama["maks_id"], a.env) == log_lama["checksum_sampai_maks"]
        beda = banding(lama, sekarang, log_utuh)
        if not beda:
            print(f"SAMA: {total} baris, {len(sekarang)} tabel (sidik jari identik)")
            return 0
        print("BERBEDA - sidik jari tidak identik:")
        for d in beda:
            print(f"  {d['tabel']}: baris {d['sebelum'] and d['sebelum']['baris']} -> "
                  f"{d['sesudah'] and d['sesudah']['baris']} (selisih {d['selisih_baris']}), "
                  f"checksum {'berubah' if (d['sebelum'] or {}).get('checksum') != (d['sesudah'] or {}).get('checksum') else 'tetap'}")
        return 1

    if a.ringkas:
        print(json.dumps({t: v["baris"] for t, v in sekarang.items()}, ensure_ascii=False))
        return 0

    print(f"sidik jari {len(sekarang) - 1} tabel data, total {total} baris "
          f"(+ change_log {sekarang['_log_change_log']['baris']} baris, dipantau terpisah)")
    for t, v in sekarang.items():
        if t == "_log_change_log":
            print(f"  {'change_log (append-only)':22} {v['baris']:>6}  maks_id={v['maks_id']}")
            continue
        print(f"  {t:22} {v['baris']:>6}  {v['checksum']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
