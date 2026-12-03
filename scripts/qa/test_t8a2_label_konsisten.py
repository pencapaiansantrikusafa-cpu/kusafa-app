#!/usr/bin/env python3
"""T8a [2a-2] uji konsistensi label bulan: SQL vs TypeScript (HANYA BACA).

Membandingkan aturan label di dua tempat:
  - SQL: ekspresi label yang dipakai `target_paket_matriks` (dan dicek juga
    keluaran nyata fungsi itu untuk satu target),
  - TS : `labelBulan()` di `src/lib/bulan.ts` (dijalankan lewat Node).

Cakupan: bulan 0-12 untuk TA 1447 dan TA contoh berikutnya (1448). Gagal bila
ada satu label berbeda. Tidak menulis ke database; aman dijalankan di QA.

Jalankan (QA):
  QA_TARGET=qa python3 scripts/qa/test_t8a2_label_konsisten.py
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import sys as _sys, pathlib as _pl

_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t8a2_label_konsisten.py', menulis=False)

try:  # QA memakai pgbouncer mode transaksi; prepared statement psycopg bentrok.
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

import psycopg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
INPUT = pathlib.Path("/tmp/t8a2_label_input.json")
OUTPUT = pathlib.Path("/tmp/t8a2_label_ts.json")

# Ekspresi SQL yang SAMA dengan `target_paket_matriks` (migrasi 000045).
LABEL_SQL = """case when month_no = 0 then 'Data Awal (TA ' || hijri_year || ')'
  else name || ' ' || case when month_no between 1 and 3 then hijri_year
                       when month_no >= 4 then hijri_year + 1
                       else hijri_year end || ' H (TA ' || hijri_year || ')' end"""


def ambil_kasus(cur) -> list[dict]:
    sql = f"""
      with bulan as (
        select name, month_no, hijri_year
        from public.v_months_ordered
        where hijri_year = 1447
      )
      select name, month_no, hijri_year, {LABEL_SQL.replace('hijri_year', 'hijri_year')} as label
      from bulan
      union all
      select name, month_no, hijri_year + 1,
             case when month_no = 0 then 'Data Awal (TA ' || (hijri_year + 1) || ')'
                  else name || ' ' || case when month_no between 1 and 3 then (hijri_year + 1)
                                       when month_no >= 4 then (hijri_year + 1) + 1
                                       else (hijri_year + 1) end
                       || ' H (TA ' || (hijri_year + 1) || ')' end as label
      from bulan
      order by 3, 2
    """
    rows = cur.execute(sql).fetchall()
    return [
        {"name": r[0], "month_no": r[1], "hijri_year": r[2], "sql_label": r[3]}
        for r in rows
    ]


def label_ts(kasus: list[dict]) -> list[dict]:
    INPUT.write_text(json.dumps(kasus, ensure_ascii=False), encoding="utf-8")
    kode = f"""
import fs from 'node:fs';
import {{ labelBulan }} from './src/lib/bulan.ts';
const data = JSON.parse(fs.readFileSync({json.dumps(str(INPUT))}, 'utf8'));
const out = data.map(x => ({{...x,
  ts_label: labelBulan({{id: 'x', name: x.name, month_no: x.month_no, hijri_year: x.hijri_year}})
}}));
fs.writeFileSync({json.dumps(str(OUTPUT))}, JSON.stringify(out));
"""
    hasil = subprocess.run(
        ["node", "--input-type=module", "-e", kode],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    if hasil.returncode != 0:
        raise SystemExit(f"Node gagal menilai bulan.ts: {hasil.stderr.strip()[:300]}")
    return json.loads(OUTPUT.read_text(encoding="utf-8"))


def cek_fungsi(cur, mudir_id, kasus_ts_by_key) -> tuple[bool, str]:
    """Bandingkan keluaran NYATA target_paket_matriks dengan label TS.

    Memilih target yang halaqah Al Qur'an aktifnya punya anggota, lalu memakai
    anggota halaqah itu (agar baris matriks pasti ada). Hanya BACA.
    """
    baris = cur.execute(
        "select tg.student_id, tg.effective_month_id, vm.name, vm.month_no, vm.hijri_year "
        "from public.targets tg "
        "join public.v_months_ordered vm on vm.id = tg.effective_month_id "
        "where tg.domain = 'alquran' and tg.status = 'disetujui' "
        "and tg.student_id is not null "
        "and exists (select 1 from public.halaqah_members hm "
        "            join public.halaqahs h on h.id = hm.halaqah_id and h.domain = 'alquran' "
        "            where hm.student_id = tg.student_id and hm.left_on is null) "
        "order by vm.ord desc limit 1"
    ).fetchone()
    if not baris:
        return True, "tidak ada target Al Qur'an disetujui bersantri berhalaqah; cek fungsi dilewati"
    student_id, month_id, name, month_no, hijri_year = baris
    halaqah = cur.execute(
        "select hm.halaqah_id from public.halaqah_members hm "
        "join public.halaqahs h on h.id = hm.halaqah_id and h.domain = 'alquran' "
        "where hm.student_id = %s and hm.left_on is null limit 1", (student_id,)
    ).fetchone()
    if not halaqah:
        return True, "santri target tidak punya halaqah Al Qur'an aktif; cek fungsi dilewati"
    halaqah_id = halaqah[0]
    harap = kasus_ts_by_key.get((name, month_no, hijri_year))
    if harap is None:
        harap = label_ts([{"name": name, "month_no": month_no, "hijri_year": hijri_year}])[0]["ts_label"]

    cur.execute("set local role authenticated")
    cur.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(mudir_id),))
    cur.execute("select set_config('request.jwt.claim.role', 'authenticated', true)")
    hasil = cur.execute(
        "select berlaku_mulai from public.target_paket_matriks(%s, %s) where student_id = %s",
        (halaqah_id, month_id, student_id),
    ).fetchone()
    if not hasil or not hasil[0]:
        return False, "target_paket_matriks tidak mengembalikan berlaku_mulai"
    if hasil[0] != harap:
        return False, f"fungsi='{hasil[0]}' TS='{harap}' (bulan {month_no} TA {hijri_year})"
    return True, f"fungsi='{hasil[0]}' = TS (bulan {month_no} TA {hijri_year})"


def main() -> int:
    env_db.guard_qa("test_t8a2_label_konsisten.py", menulis=False)
    url = env_db.database_url("qa")
    with psycopg.connect(url, autocommit=False, connect_timeout=30,
                         prepared_statement_name_func=None, prepare_threshold=None) as conn:
        cur = conn.cursor()
        kasus = ambil_kasus(cur)
        conn.rollback()
        gabung = label_ts(kasus)
        beda = [x for x in gabung if x["sql_label"] != x["ts_label"]]
        print(f"Kasus: {len(gabung)} (bulan 0-12, TA 1447 & 1448)")
        for x in beda:
            print(f"  BEDA bulan {x['month_no']} TA {x['hijri_year']}: "
                  f"SQL='{x['sql_label']}' TS='{x['ts_label']}'")
        print(f"Label SQL vs TS: {'SAMA' if not beda else 'BERBEDA'}")

        by_key = {(x["name"], x["month_no"], x["hijri_year"]): x["ts_label"] for x in gabung}
        mudir = cur.execute(
            "select id from public.profiles where role = 'mudir' and is_active limit 1"
        ).fetchone()
        if not mudir:
            print("Fungsi target_paket_matriks: DILEWATI (tidak ada profil Mudir aktif)")
            conn.rollback()
            return 0 if not beda else 1
        ok_fungsi, pesan = cek_fungsi(cur, mudir[0], by_key)
        conn.rollback()
        print(f"Fungsi target_paket_matriks: {'LULUS' if ok_fungsi else 'GAGAL'} - {pesan}")
        return 0 if (not beda and ok_fungsi) else 1


if __name__ == "__main__":
    sys.exit(main())
