#!/usr/bin/env python3
"""Baseline matriks akses pengampu (T8b SESI D, migrasi 000053).

HANYA MEMBACA. Dipakai SEBELUM migrasi untuk menyimpan keadaan, dan SESUDAH
migrasi untuk membuktikan akses pengampu IDENTIK.

Yang direkam (tanpa data pribadi santri: daftar santri di-hash):
  (i)  Matriks akses pengampu: untuk SETIAP akun pengampu (profile yang ada di
       halaqah_teachers) x SEMUA halaqah x SEMUA bulan (0..12) x mapel aktif:
       teches_halaqah_subject + wasilah_can_write (sel yang dipakai layar Input /
       RLS capaian). Pola 38 halaqah x 13 bulan = 494 sel, total sel mapel
       (halaqah, bulan, mapel) = 1014 (pola 532/1014).
       Ditambah: pengampu_utama_halaqah per halaqah; akses santri per
       (halaqah, mapel) via student_in_taught_halaqah; akses santri per domain
       via student_in_taught_domain; `boleh` form Input per (halaqah, bulan).
  (ii) Isi halaqah_teachers: hash per baris (55 baris) + keluaran fungsi yang
       membacanya (teaches/utama/santri-halaqah/santri-domain/guru boot).
  (iii) Status is_active halaqah sekarang.

Pakai:
  python scripts/qa/t8b_pengampu_baseline.py --simpan docs/qa/t8b_pengampu_baseline_2026-12-05.json
  python scripts/qa/t8b_pengampu_baseline.py --banding docs/qa/t8b_pengampu_baseline_2026-12-05.json
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

_here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_here))
sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402

# QA memakai pgbouncer mode transaksi: matikan prepared statement.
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

import psycopg  # noqa: E402

UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


def md5(t: str) -> str:
    return hashlib.md5(t.encode("utf-8")).hexdigest()


def utama() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--simpan", help="simpan baseline ke berkas (mode SEBELUM)")
    ap.add_argument("--banding", help="bandingkan keberjalan sekarang dengan berkas baseline")
    a = ap.parse_args()
    if not (a.simpan or a.banding):
        ap.error("pilih --simpan atau --banding")

    conn = psycopg.connect(env_db.database_url("qa"), autocommit=True, connect_timeout=30,
                           prepared_statement_name_func=None, prepare_threshold=None)
    c = conn.cursor()

    # ---- halaqah & bulan & mapel (tetap) ----
    halaqah = c.execute("""
        select h.id::text, h.code, h.domain::text, h.is_active
        from public.halaqahs h order by h.code""").fetchall()
    bulan = c.execute("""
        select m.id::text, ay.hijri_year, m.month_no, m.name
        from public.hijri_months m join public.academic_years ay on ay.id = m.academic_year_id
        order by ay.hijri_year, m.month_no""").fetchall()

    # ---- (iii) status halaqah is_active ----
    status_halaqah = {r[1]: {"domain": r[2], "is_active": r[3]} for r in halaqah}

    # ---- (ii) isi halaqah_teachers: hash per baris ----
    # Kolom lama (000003) di-hash TERPISAH agar checksum kolom lama bisa
    # dibandingkan walau kolom baru (is_active) ditambahkan.
    kolom_lama = ["id", "halaqah_id", "profile_id", "subject_id",
                  "schedule_days", "kbm_session", "teacher_role"]
    baris_lama = c.execute(f"""
        select md5(concat_ws('|', {', '.join('t.' + k + '::text' for k in kolom_lama)}))
        from public.halaqah_teachers t order by t.id""").fetchall()
    n_teachers = c.execute("select count(*) from public.halaqah_teachers").fetchone()[0]
    baris_semua = c.execute("""
        select md5(t::text) from public.halaqah_teachers t order by t.id""").fetchall()

    # ---- akun pengampu (profile yang ada di halaqah_teachers) ----
    pengampu = c.execute("""
        select p.id::text, p.role::text, p.full_name
        from public.profiles p
        where exists (select 1 from public.halaqah_teachers ht where ht.profile_id = p.id)
        order by p.role, p.full_name""").fetchall()

    # ---- `boleh` form Input (dihitung SEKALI; hanya is_staff, bukan pengampu) ----
    # input_alquran_data / wasilah_input_form memeriksa is_staff() di awal, jadi
    # nilai `boleh` sama untuk semua staf dan TIDAK berubah oleh migrasi pengampu.
    staf_id = c.execute("select id::text from public.profiles where role='musyrif' order by full_name limit 1").fetchone()[0]
    c.execute("begin")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (staf_id,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    _berjalan = c.execute("select public.bulan_berjalan()::text").fetchone()[0]
    form_rows = c.execute("""
        select (case when h.domain = 'alquran'
                     then (public.input_alquran_data(h.id, %s) ->> 'boleh')::boolean
                     else (public.wasilah_input_form(h.id, %s) ->> 'boleh')::boolean end)
        from public.halaqahs h order by h.code""", (_berjalan, _berjalan)).fetchall()
    FORM_BOLEH = "".join("Y" if b[0] else "N" for b in form_rows)
    c.execute("rollback")

    akses: dict[str, dict] = {}
    hitung_role: dict[str, int] = {}
    for pid, role, nama in pengampu:
        hitung_role[role] = hitung_role.get(role, 0) + 1
        kunci = f"{role}#{hitung_role[role]}"
        c.execute("begin")
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pid,))
        c.execute("select set_config('request.jwt.claim.role','authenticated',true)")

        # (i-a) matriks mapel per (halaqah, bulan, mapel): teaches + can_write.
        # Sel = halaqah x bulan x mapel aktif; pola 494 sel halaqah x bulan,
        # 1014 sel (halaqah, bulan, mapel). Disimpan sebagai string 2 char/sel.
        cells = c.execute("""
            select public.teaches_halaqah_subject(h.id, mp.subject_id),
                   public.wasilah_can_write(h.id, mp.subject_id)
            from public.halaqahs h
            join public.hijri_months m on m.academic_year_id = h.academic_year_id
            join public.academic_years ay on ay.id = m.academic_year_id
            join lateral public.halaqah_mapel_aktif(h.id, m.id) mp on true
            order by h.code, ay.hijri_year, m.month_no, mp.sort_order, mp.name""").fetchall()
        matrix = "".join(("T" if t else "F") + ("Y" if w else "N") for t, w in cells)
        n_sel = len(cells)
        n_boleh = sum(1 for t, w in cells if w)

        # (i-b) pengampu utama per halaqah (proposer mapel mengikuti utama).
        utama_rows = c.execute("""
            select h.code, public.pengampu_utama_halaqah(h.id)
            from public.halaqahs h order by h.code""").fetchall()
        utama_str = "".join("Y" if u else "N" for _, u in utama_rows)

        # (i-c) akses santri per (halaqah, mapel): student_in_taught_halaqah.
        # Daftar santri di-hash (bukan dicetak) supaya tidak membawa data pribadi.
        santri_rows = c.execute("""
            select h.code, s.name,
                   md5(string_agg(hm.student_id::text, '' order by hm.student_id))
            from public.halaqah_members hm
            join public.halaqahs h on h.id = hm.halaqah_id
            join public.halaqah_subjects hs on hs.halaqah_id = h.id
            join public.subjects s on s.id = hs.subject_id
            where hm.left_on is null
              and public.student_in_taught_halaqah(hm.student_id, s.id)
            group by h.code, s.name order by h.code, s.name""").fetchall()
        gabung = {}
        for kode, sname, hsh in santri_rows:
            gabung.setdefault(kode, {})[sname] = hsh
        santri_halaqah = gabung
        n_santri_sel = len(santri_rows)

        # (i-d) akses santri per domain: student_in_taught_domain.
        domain_rows = c.execute("""
            select h.domain::text,
                   md5(string_agg(distinct hm.student_id::text, '' order by hm.student_id::text))
            from public.halaqah_members hm
            join public.halaqahs h on h.id = hm.halaqah_id
            where hm.left_on is null
              and public.student_in_taught_domain(hm.student_id, h.domain)
            group by h.domain order by h.domain""").fetchall()
        santri_domain = {r[0]: r[1] for r in domain_rows}

        c.execute("rollback")

        akses[kunci] = {
            "role": role,
            "jumlah_sel_mapel": n_sel,
            "jumlah_mapel_boleh_tulis": n_boleh,
            "matrix_mapel": matrix,
            "utama_per_halaqah": utama_str,
            "santri_halaqah": santri_halaqah,
            "santri_domain": santri_domain,
            "form_boleh": FORM_BOLEH,
        }

    # (ii-b) keluaran fungsi yang membaca halaqah_teachers (keseluruhan, hash).
    # guru boot (wasilah_input_boot): daftar halaqah + guru untuk dropdown Input.
    mudir_id = c.execute("select id::text from public.profiles where role='mudir' order by full_name limit 1").fetchone()[0]
    c.execute("begin")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (mudir_id,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    guru_boot = {}
    for dom in ("wasilah", "ghayah"):
        b = c.execute("select public.wasilah_input_boot(%s::public.domain_kind)", (dom,)).fetchone()[0]
        guru_boot[dom] = {"jumlah_halaqah": len(b.get("halaqah", [])),
                          "jumlah_guru": len(b.get("guru", [])),
                          "hash": md5(json.dumps(b, sort_keys=True, ensure_ascii=True))}
    c.execute("rollback")

    hasil = {
        "dibuat": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "jumlah_pengampu": len(pengampu),
        "jumlah_halaqah": len(halaqah),
        "jumlah_bulan": len(bulan),
        "status_halaqah": status_halaqah,
        "halaqah_teachers": {
            "jumlah": n_teachers,
            "hash_kolom_lama": md5("".join(r[0] for r in baris_lama)),
            "hash_per_baris": [r[0] for r in baris_semua],
        },
        "fungsi_baca_pengampu": guru_boot,
        "akses_pengampu": akses,
    }
    hasil["hash_total"] = md5(json.dumps(
        {k: v for k, v in hasil.items() if k != "dibuat"}, sort_keys=True, ensure_ascii=True))

    c.close()
    conn.close()

    if a.simpan:
        p = pathlib.Path(a.simpan)
        p.write_text(json.dumps(hasil, indent=1, ensure_ascii=True), encoding="utf-8")
        print(f"baseline disimpan: {p}")
        print(f"  pengampu={len(pengampu)} halaqah={len(halaqah)} bulan={len(bulan)} "
              f"teachers={n_teachers} hash_total={hasil['hash_total'][:12]}")
        for k, v in akses.items():
            print(f"  {k}: sel={v['jumlah_sel_mapel']} boleh_tulis={v['jumlah_mapel_boleh_tulis']}")
        return 0

    # ---- banding ----
    base = json.loads(pathlib.Path(a.banding).read_text(encoding="utf-8"))
    beda: list[str] = []
    # hash_total sengaja TIDAK dibandingkan: ia memuat hash_per_baris yang
    # memakai md5(t::text) -> berubah wajar saat kolom is_active ditambahkan.
    # Yang dibandingkan: seluruh komponen fungsional + checksum kolom lama.
    for k in ("jumlah_pengampu", "jumlah_halaqah", "jumlah_bulan"):
        if base.get(k) != hasil.get(k):
            beda.append(f"{k}: {base.get(k)} -> {hasil.get(k)}")
    if base.get("fungsi_baca_pengampu") != hasil["fungsi_baca_pengampu"]:
        beda.append("fungsi_baca_pengampu (wasilah_input_boot) berubah")
    if base.get("status_halaqah") != hasil["status_halaqah"]:
        beda.append("status_halaqah berubah")
    if base.get("halaqah_teachers", {}).get("jumlah") != n_teachers:
        beda.append(f"halaqah_teachers jumlah: {base.get('halaqah_teachers', {}).get('jumlah')} -> {n_teachers}")
    if base.get("halaqah_teachers", {}).get("hash_kolom_lama") != hasil["halaqah_teachers"]["hash_kolom_lama"]:
        beda.append("halaqah_teachers checksum KOLOM LAMA berubah (baris lama tersentuh!)")
    for k, v in akses.items():
        b = base.get("akses_pengampu", {}).get(k)
        if b is None:
            beda.append(f"pengampu {k}: tidak ada di baseline")
            continue
        for kk in ("matrix_mapel", "utama_per_halaqah", "santri_halaqah",
                   "santri_domain", "form_boleh"):
            if b.get(kk) != v.get(kk):
                beda.append(f"pengampu {k}: {kk} berubah")
        if b.get("jumlah_sel_mapel") != v["jumlah_sel_mapel"]:
            beda.append(f"pengampu {k}: jumlah_sel_mapel {b.get('jumlah_sel_mapel')} -> {v['jumlah_sel_mapel']}")
    if beda:
        print("BEDA dari baseline:")
        for x in beda[:40]:
            print("  -", x)
        return 1
    print(f"IDENTIK dengan baseline: {len(akses)} pengampu, {n_sel} sel mapel per pengampu, "
          f"{n_teachers} baris halaqah_teachers (kolom lama utuh), "
          f"fungsi baca pengampu (wasilah_input_boot) sama.")
    return 0


if __name__ == "__main__":
    sys.exit(utama())
