#!/usr/bin/env python3
"""Uji T8b Bagian 2B (migrasi 000051): bukti "belum lengkap" IDENTIK.

Dua mode:
  --simpan <berkas.json>   : TANGKAP baseline SEBELUM 000051 (baca saja).
                             Menyimpan kalender_matriks() + flag per
                             (halaqah x bulan) "belum lengkap kehadiran".
  --banding [berkas.json]  : SESUDAH 000051, ulangi + banding IDENTIK. Karena
                             pengaturan wajib-tadabbur default NULL (belum
                             aktif), seluruh keluaran harus PERSIS sama.
                             Menegaskan pengaturan memang NULL saat dibanding.

Hanya QA (guard_target). Tidak menulis data permanen (kalender_matriks baca;
flag per halaqah dihitung dengan query baca). Tidak mencetak data santri.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

_here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_here))
sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402

env_db.guard_target("test_t8b_belum_identik.py", menulis=True)

import psycopg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASELINE = ROOT / "docs" / "qa" / "t8b_belum_baseline_2026-12-05.json"


def koneksi(autocommit: bool = True):
    return psycopg.connect(env_db.database_url("qa"), autocommit=autocommit,
                           connect_timeout=30, prepared_statement_name_func=None,
                           prepare_threshold=None)


def potret(c) -> dict:
    """kalender_matriks + flag per halaqah x bulan (baca saja)."""
    km = c.execute("select public.kalender_matriks()").fetchone()[0]
    baris = (km or {}).get("matriks") or []
    matriks = {}
    for r in baris:
        k = f"{r['bulan']}|{r['domain']}"
        matriks[k] = {
            "jumlah_belum_lengkap": int(r["jumlah_belum_lengkap"]),
            "hari_efektif": r["hari_efektif"],
            "terkunci": bool(r["terkunci"]),
            "berjalan": bool(r["berjalan"]),
        }
    # Flag per (halaqah, bulan): halaqah aktif punya >=1 anggota aktif yang
    # belum punya baris kehadiran pada (bulan, domain halaqah).
    sel = {}
    for hid, dom, mid, belum in c.execute("""
        select hh.id::text, hh.domain::text, m.id::text,
               exists (
                 select 1 from public.halaqah_members hm
                 where hm.halaqah_id = hh.id and hm.left_on is null
                   and not exists (
                     select 1 from public.attendance a
                     where a.student_id = hm.student_id and a.month_id = m.id
                       and a.domain = hh.domain))
        from public.halaqahs hh
        cross join public.hijri_months m
        where hh.is_active
        order by hh.id, m.id""").fetchall():
        sel[f"{hid}|{mid}"] = {"belum": bool(belum), "domain": dom}
    return {
        "jumlah_halaqah": len({k.split("|")[0] for k in sel}),
        "jumlah_bulan": len({k.split("|")[1] for k in sel}),
        "jumlah_sel": len(sel),
        "matriks": matriks,
        "sel": sel,
        "gabungan": hashlib.sha256(
            json.dumps({"matriks": matriks, "sel": sel}, sort_keys=True).encode()).hexdigest(),
    }


def simpan(berkas: pathlib.Path) -> int:
    c = koneksi()
    p = potret(c)
    berkas.parent.mkdir(parents=True, exist_ok=True)
    berkas.write_text(json.dumps(p, indent=0, ensure_ascii=False), encoding="utf-8")
    print(f"BASELINE disimpan: {berkas.name} | {p['jumlah_halaqah']} halaqah x "
          f"{p['jumlah_bulan']} bulan = {p['jumlah_sel']} sel | "
          f"kalender_matriks {len(p['matriks'])} baris")
    c.close()
    return 0


def banding(berkas: pathlib.Path) -> int:
    gagal = 0

    def cek(nama: str, ok: bool, detail: str = "") -> None:
        nonlocal gagal
        if not ok:
            gagal += 1
        print(("LULUS" if ok else "GAGAL") + " | " + nama + ((" | " + detail) if detail else ""))

    base = json.loads(berkas.read_text(encoding="utf-8"))
    c = koneksi()
    # Pengaturan wajib-tadabbur harus NULL (belum aktif) saat dibanding.
    v = c.execute(
        "select wajib_tadabbur_mulai_month_id from public.app_settings where id=1").fetchone()
    cek("pengaturan wajib-tadabbur NULL (belum aktif) saat banding",
        v is not None and v[0] is None, f"{v}")
    kini = potret(c)
    cek(f"kalender_matriks IDENTIK ({len(base['matriks'])} baris)",
        base["matriks"] == kini["matriks"])
    beda = [k for k in base["sel"] if kini["sel"].get(k) != base["sel"][k]]
    cek(f"flag halaqah x bulan IDENTIK ({kini['jumlah_sel']} sel)", not beda,
        "" if not beda else f"{len(beda)} sel berbeda, mis. {beda[:3]}")
    cek("gabungan hash identik", base["gabungan"] == kini["gabungan"])
    print(f"RINGKASAN: {kini['jumlah_sel']} sel; gagal={gagal}")
    c.close()
    return 0 if gagal == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--simpan", type=pathlib.Path)
    ap.add_argument("--banding", nargs="?", const=str(BASELINE), type=pathlib.Path)
    a = ap.parse_args()
    if a.simpan:
        return simpan(a.simpan)
    if a.banding:
        return banding(a.banding)
    return banding(BASELINE)


if __name__ == "__main__":
    sys.exit(main())
