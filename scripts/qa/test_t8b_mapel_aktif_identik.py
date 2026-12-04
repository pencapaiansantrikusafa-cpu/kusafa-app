#!/usr/bin/env python3
"""Uji T8b sesi A (migrasi 000048): bukti 38x13 IDENTIK + cermin + RLS/GRANT.

Dua mode:
  --simpan <berkas.json>   : TANGKAP baseline SEBELUM 000048 (baca saja).
  --banding [berkas.json]  : SESUDAH 000048, ulangi + banding IDENTIK; jalankan
                             pemeriksaan cermin, backfill idempoten, trigger,
                             RLS/GRANT, anon ditolak. Semua tulis di ROLLBACK.

Hanya QA (env_db.guard_target). Tidak mencetak data santri / UUID berderet.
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

env_db.guard_target("test_t8b_mapel_aktif_identik.py", menulis=True)

import psycopg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
BASELINE = ROOT / "docs" / "qa" / "t8b_mapel_baseline_2026-12-04.json"


def koneksi(autocommit: bool = True):
    return psycopg.connect(env_db.database_url("qa"), autocommit=autocommit,
                           connect_timeout=30, prepared_statement_name_func=None,
                           prepare_threshold=None)


def halaqah_dan_bulan(c):
    halaqah = c.execute(
        "select id, code from public.halaqahs where is_active order by code, id").fetchall()
    bulan = c.execute(
        "select id, month_no from public.v_months_ordered order by ord").fetchall()
    return halaqah, bulan


def potret(c) -> dict:
    """Hash isi fungsi per sel: 38 halaqah x (13 bulan + NULL)."""
    halaqah, bulan = halaqah_dan_bulan(c)
    sel: dict[str, dict] = {}
    for hid, _kode in halaqah:
        for mid, _no in list(bulan) + [(None, None)]:
            if mid is None:
                rows = c.execute(
                    "select subject_id::text, name, sort_order "
                    "from public.halaqah_mapel_aktif(%s, null)", (hid,)).fetchall()
                kunci = f"{hid}|NULL"
            else:
                rows = c.execute(
                    "select subject_id::text, name, sort_order "
                    "from public.halaqah_mapel_aktif(%s, %s)", (hid, mid)).fetchall()
                kunci = f"{hid}|{mid}"
            isi = [[r[0], r[1], r[2]] for r in rows]
            sel[kunci] = {
                "n": len(isi),
                "h": hashlib.sha256(
                    json.dumps(isi, ensure_ascii=False).encode()).hexdigest()[:24],
            }
    gabungan = hashlib.sha256(
        json.dumps(sel, sort_keys=True).encode()).hexdigest()
    hs = c.execute(
        "select count(*), coalesce(md5(string_agg(t::text, '' order by halaqah_id, subject_id)), '') "
        "from public.halaqah_subjects t").fetchone()
    return {
        "jumlah_halaqah": len(halaqah),
        "jumlah_bulan": len(bulan),
        "jumlah_sel": len(sel),
        "halaqah_subjects_baris": hs[0],
        "halaqah_subjects_checksum": hs[1],
        "gabungan": gabungan,
        "sel": sel,
    }


def simpan(berkas: pathlib.Path) -> int:
    c = koneksi()
    p = potret(c)
    berkas.parent.mkdir(parents=True, exist_ok=True)
    berkas.write_text(json.dumps(p, indent=0, ensure_ascii=False), encoding="utf-8")
    print(f"BASELINE disimpan: {berkas.name} | {p['jumlah_halaqah']} halaqah x "
          f"{p['jumlah_bulan']} bulan (+NULL) = {p['jumlah_sel']} sel | "
          f"halaqah_subjects {p['halaqah_subjects_baris']}")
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
    kini = potret(c)

    # 1) Identitas 38x13 (+NULL).
    beda = [k for k in base["sel"] if kini["sel"].get(k) != base["sel"][k]]
    cek(f"identik {kini['jumlah_sel']} sel (halaqah x bulan + NULL)", not beda,
        "" if not beda else f"{len(beda)} sel berbeda, mis. {beda[:3]}")
    cek("gabungan hash identik", base["gabungan"] == kini["gabungan"])
    # 2) halaqah_subjects 78 utuh (jumlah + checksum).
    cek("halaqah_subjects 78 baris utuh",
        base["halaqah_subjects_baris"] == 78 and kini["halaqah_subjects_baris"] == 78,
        f"{base['halaqah_subjects_baris']} -> {kini['halaqah_subjects_baris']}")
    cek("halaqah_subjects checksum tidak berubah",
        base["halaqah_subjects_checksum"] == kini["halaqah_subjects_checksum"])

    # 3) Backfill periode: 78 terbuka, unik.
    n, buka, unik = c.execute(
        "select count(*), count(*) filter (where effective_to_month_id is null), "
        "count(distinct (halaqah_id, subject_id)) from public.halaqah_subject_periods").fetchone()
    cek("periode backfill 78 baris terbuka", n == 78 and buka == 78 and unik == 78,
        f"total={n} terbuka={buka} unik={unik}")

    # 4) Q5 cermin: halaqah_subjects == fungsi periode untuk bulan berjalan.
    cermin_salah = c.execute("""
      with sekarang as (select public.bulan_berjalan() as b),
      fn as (
        select h.id as halaqah_id, mp.subject_id
        from public.halaqahs h
        cross join lateral public.halaqah_mapel_aktif(h.id, (select b from sekarang)) mp
      )
      select count(*) from (
        (select halaqah_id, subject_id from public.halaqah_subjects
         except select halaqah_id, subject_id from fn)
        union all
        (select halaqah_id, subject_id from fn
         except select halaqah_id, subject_id from public.halaqah_subjects)
      ) x""").fetchone()[0]
    cek("cermin halaqah_subjects == fungsi (bulan berjalan, semua halaqah)",
        cermin_salah == 0, f"{cermin_salah} selisih")

    # 5) halaqah_tanpa_mapel konsisten dengan fungsi.
    tanpa_salah = c.execute("""
      with sekarang as (select public.bulan_berjalan() as b)
      select count(*) from public.halaqahs h
      where public.halaqah_tanpa_mapel(h.id)
            <> (not exists (select 1 from public.halaqah_mapel_aktif(h.id, (select b from sekarang))))""").fetchone()[0]
    cek("halaqah_tanpa_mapel konsisten", tanpa_salah == 0, f"{tanpa_salah} selisih")

    # 6) GRANT: fungsi + tabel.
    def hak(fn_sql: str) -> bool:
        return bool(c.execute(fn_sql).fetchone()[0])
    cek("GRANT fungsi: authenticated boleh",
        hak("select has_function_privilege('authenticated', 'public.halaqah_mapel_aktif(uuid,uuid)', 'EXECUTE')")
        and hak("select has_function_privilege('authenticated', 'public.halaqah_tanpa_mapel(uuid)', 'EXECUTE')"))
    cek("GRANT fungsi: anon TIDAK boleh (A3)",
        not hak("select has_function_privilege('anon', 'public.halaqah_mapel_aktif(uuid,uuid)', 'EXECUTE')")
        and not hak("select has_function_privilege('anon', 'public.halaqah_tanpa_mapel(uuid)', 'EXECUTE')"))
    cek("GRANT tabel: authenticated SELECT, anon tidak, tulis tidak",
        hak("select has_table_privilege('authenticated', 'public.halaqah_subject_periods', 'SELECT')")
        and not hak("select has_table_privilege('anon', 'public.halaqah_subject_periods', 'SELECT')")
        and not hak("select has_table_privilege('authenticated', 'public.halaqah_subject_periods', 'INSERT')"))
    cek("RLS aktif di halaqah_subject_periods",
        bool(c.execute("select relrowsecurity from pg_class where oid = 'public.halaqah_subject_periods'::regclass").fetchone()[0]))

    # 7) Anon benar-benar ditolak saat memanggil (bukan hanya privilege).
    cet = koneksi(autocommit=True)
    cet.execute("begin")
    try:
        cet.execute("set local role anon")
        try:
            cet.execute("select * from public.halaqah_mapel_aktif((select id from public.halaqahs limit 1), null)")
            cek("anon ditolak memanggil fungsi", False, "DITERIMA")
        except Exception:  # noqa: BLE001
            cek("anon ditolak memanggil fungsi", True)
        try:
            cet.execute("select count(*) from public.halaqah_subject_periods")
            cek("anon ditolak membaca tabel", False, "DITERIMA")
        except Exception:  # noqa: BLE001
            cek("anon ditolak membaca tabel", True)
    finally:
        cet.execute("rollback")
        cet.close()

    # 8) Backfill idempoten + trigger urutan (transaksi + ROLLBACK).
    ct = koneksi(autocommit=False)
    try:
        sebelum = ct.execute("select count(*) from public.halaqah_subject_periods").fetchone()[0]
        ct.execute("""
          insert into public.halaqah_subject_periods
            (halaqah_id, subject_id, effective_from_month_id, effective_to_month_id)
          select hs.halaqah_id, hs.subject_id, null, null
          from public.halaqah_subjects hs
          on conflict do nothing""")
        sesudah = ct.execute("select count(*) from public.halaqah_subject_periods").fetchone()[0]
        cek("backfill idempoten (ulang tidak menambah)", sebelum == 78 and sesudah == 78,
            f"{sebelum} -> {sesudah}")
        # Trigger: from > to harus ditolak (pilih from = bulan 7, to = bulan 3).
        hid, sid = ct.execute("select halaqah_id, subject_id from public.halaqah_subjects limit 1").fetchone()
        m_hi, m_lo = [r[0] for r in ct.execute(
            "select id from public.v_months_ordered where month_no in (7,3) order by ord desc").fetchall()]
        try:
            ct.execute("insert into public.halaqah_subject_periods "
                       "(halaqah_id, subject_id, effective_from_month_id, effective_to_month_id) "
                       "values (%s, %s, %s, %s)", (hid, sid, m_hi, m_lo))
            cek("trigger urutan menolak from > to", False, "DITERIMA")
        except Exception as e:  # noqa: BLE001
            cek("trigger urutan menolak from > to", "tidak boleh setelah" in str(e).lower(),
                str(e).splitlines()[0][:90])
    finally:
        ct.rollback()
        ct.close()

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
    # Tanpa argumen (dipanggil pelari suite) = banding terhadap baseline.
    return banding(BASELINE)


if __name__ == "__main__":
    sys.exit(main())
