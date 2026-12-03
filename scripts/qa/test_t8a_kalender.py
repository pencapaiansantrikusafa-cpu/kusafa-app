#!/usr/bin/env python3
"""Uji T8a [1/2] BACKEND: kalender (bulan berjalan eksplisit, Hari Efektif +
keterangan, kunci bulan). Semua tulis berjalan di transaksi yang selalu
ROLLBACK, jadi tidak ada baris yang tersisa. Tidak mencetak identitas/nama
santri atau UUID panjang.

Cakupan:
  1. bulan_berjalan() + set_bulan_berjalan(): hak per role, bulan 0 ditolak, anon.
  2. IDENTITAS: saat penanda = 7, target_bulan_berjalan & target_info_konfirmasi
     memberi hasil sama dengan logika LAMA (bulan terbesar ber-setelan).
  3. Mengganti penanda ke 8 mengubah "bulan lewat" + bulan berjalan.
  4. simpan_hari_efektif: hak per role, lintas domain ditolak, validasi
     izin+sakit+alpha, bulan 0 ditolak, jumlah santri terdampak.
  5. kunci_bulan / buka_kunci_bulan: Masul domainnya ya, lintas domain tidak,
     buka kunci hanya Mudir/Admin.
  6. kalender_matriks: satu panggilan, 39 baris (13 bulan x 3 domain).
  7. Uji POSITIF: authenticated berhak punya EXECUTE; anon tidak.
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t8a_kalender.py', menulis=True)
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

import re
import sys
import pathlib
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[2]
ENV = {}
for line in (pathlib.Path(env_db.env_path_override()) if env_db.env_path_override() else (ROOT / ".env.local")).read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        ENV[k.strip()] = v.strip().strip('"').strip("'")

c = psycopg.connect(env_db.ambil_env(ENV, "DATABASE_URL"), autocommit=True, connect_timeout=30)
results: list[dict] = []


def record(name: str, ok: bool, detail: str = "") -> None:
    safe = re.sub(
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        "<id>", detail)
    results.append({"uji": name, "ok": bool(ok), "detail": safe[:300]})
    print(("LULUS" if ok else "GAGAL") + " | " + name + (" | " + safe[:160] if safe else ""))


def one(sql: str, args=()):
    r = c.execute(sql, args).fetchone()
    return r[0] if r else None


def rows(sql: str, args=()):
    return c.execute(sql, args).fetchall()


P = {role: str(pid) for role, pid in rows(
    "select distinct on (role) role::text,id from public.profiles where is_active order by role,full_name")}


def begin_as(role: str):
    c.execute("begin")
    if role == "anon":
        c.execute("set local role anon")
    else:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P[role],))
        c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def rollback():
    c.execute("rollback")


def call(role: str, sql: str, args=()):
    begin_as(role)
    try:
        cur = c.execute(sql, args)
        return True, (cur.fetchone() if cur.description else cur.rowcount), ""
    except Exception as e:
        return False, None, str(e).splitlines()[0][:300]
    finally:
        rollback()


# Konteks data dummy (tanpa mencetak nilai sensitif).
roles_needed = ("mudir", "admin", "masul_alquran", "masul_wasilah", "masul_ghayah",
                "musyrif", "mudarris")
missing = [r for r in roles_needed if r not in P]
if missing:
    print("GAGAL | konteks peran lengkap | profil tidak tersedia: " + ", ".join(missing))
    sys.exit(1)

month0 = one("select id from public.hijri_months where month_no=0 order by id limit 1")
month7 = one("select id from public.hijri_months where month_no=7 order by id limit 1")
month8 = one("select id from public.hijri_months where month_no=8 order by id limit 1")
DOM = ("alquran", "wasilah", "ghayah")
MASUL_DOM = {"masul_alquran": "alquran", "masul_wasilah": "wasilah", "masul_ghayah": "ghayah"}
if not all((month0, month7, month8)):
    print("GAGAL | konteks bulan lengkap | bulan tidak ditemukan")
    sys.exit(1)

FUNGSI_BARU = ["bulan_berjalan", "set_bulan_berjalan", "simpan_hari_efektif",
               "kunci_bulan", "buka_kunci_bulan", "kalender_matriks",
               "target_bulan_berjalan", "target_info_konfirmasi"]


def marker() -> str:
    return one("select bulan_berjalan_month_id::text from public.app_settings where id=1")


# ----------------------------------------------------------------------------
# 7. Uji POSITIF EXECUTE (dijalankan lebih dulu, hanya membaca hak).
# ----------------------------------------------------------------------------
def uji_execute():
    ok_semua = True
    for fn in FUNGSI_BARU:
        oid = one("select p.oid from pg_proc p join pg_namespace n on n.oid=p.pronamespace "
                  "where n.nspname='public' and p.proname=%s limit 1", (fn,))
        authed = one("select has_function_privilege('authenticated',%s,'EXECUTE')", (oid,))
        anon = one("select has_function_privilege('anon',%s,'EXECUTE')", (oid,))
        pub = one("select has_function_privilege('public',%s,'EXECUTE')", (oid,))
        ok = bool(authed) and not anon and not pub
        ok_semua = ok_semua and ok
        record(f"EXECUTE {fn}: authenticated=ya, anon/public=tidak", ok,
               f"authed={authed} anon={anon} public={pub}")
    return ok_semua


# ----------------------------------------------------------------------------
# 1. set_bulan_berjalan: hak per role + bulan 0 + anon.
# ----------------------------------------------------------------------------
def uji_set_bulan_berjalan():
    ok_semua = True
    # Hak: hanya mudir/admin boleh. Cek efek DI DALAM transaksi (sebelum rollback).
    for role in ("mudir", "admin"):
        begin_as(role)
        try:
            res = c.execute("select public.set_bulan_berjalan(%s)", (month8,)).fetchone()[0]
            no_baru = one("select m.month_no from public.hijri_months m "
                          "where m.id = public.bulan_berjalan()")
            lulus = res.get("ok") is True and no_baru == 8
        except Exception as e:
            lulus, no_baru = False, str(e).splitlines()[0][:120]
        finally:
            rollback()
        ok_semua = ok_semua and lulus
        record(f"set_bulan_berjalan -> {role} boleh, penanda jadi bulan 8", lulus,
               f"no_baru={no_baru}")
    # Masul / musyrif / mudarris ditolak.
    for role in ("masul_alquran", "masul_wasilah", "masul_ghayah", "musyrif", "mudarris"):
        ok, res, err = call(role, "select public.set_bulan_berjalan(%s)", (month8,))
        no_baru = one("select m.month_no from public.hijri_months m "
                      "where m.id = public.bulan_berjalan()")
        lulus = (not ok) and no_baru == 7 and "Mudir" in err
        ok_semua = ok_semua and lulus
        record(f"set_bulan_berjalan -> {role} ditolak", lulus, f"err={err}")
    # anon ditolak (tanpa EXECUTE).
    ok, res, err = call("anon", "select public.set_bulan_berjalan(%s)", (month8,))
    lulus = not ok
    ok_semua = ok_semua and lulus
    record("set_bulan_berjalan -> anon ditolak", lulus, f"err={err}")
    # Bulan 0 ditolak meski mudir.
    ok, res, err = call("mudir", "select public.set_bulan_berjalan(%s)", (month0,))
    no_baru = one("select m.month_no from public.hijri_months m "
                  "where m.id = public.bulan_berjalan()")
    lulus = (not ok) and no_baru == 7 and "Bulan 0" in err
    ok_semua = ok_semua and lulus
    record("set_bulan_berjalan -> bulan 0 ditolak", lulus, f"err={err}")
    return ok_semua


# ----------------------------------------------------------------------------
# 2. IDENTITAS saat penanda = 7: fungsi beri hasil sama dengan logika LAMA.
# ----------------------------------------------------------------------------
def bulan_lama(domain):
    """Logika LAMA: bulan terbesar (ord) yang punya baris month_domain_settings."""
    return one("select m.id::text from public.v_months_ordered m "
               "join public.month_domain_settings s on s.month_id = m.id and s.domain = %s "
               "where m.month_no <> 0 order by m.ord desc limit 1", (domain,))


def uji_identitas():
    ok_semua = True
    if marker() != str(month7):
        record("IDENTITAS penanda = bulan 7", False,
               f"marker_no={one('select m.month_no from public.hijri_months m where m.id = public.bulan_berjalan()')}")
        return False
    for d in DOM:
        baru = one("select public.target_bulan_berjalan(%s)::text", (d,))
        lama = bulan_lama(d)
        lulus = baru == lama
        ok_semua = ok_semua and lulus
        record(f"IDENTITAS target_bulan_berjalan({d}) sama dgn logika lama", lulus,
               f"baru={baru} lama={lama}")
        info = one("select public.target_info_konfirmasi(%s,%s)->>'lewat'", (month7, d))
        # logika lama: month7 tidak lewat karena month7 = bulan terbesar ber-setelan
        lulus = info == "false"
        ok_semua = ok_semua and lulus
        record(f"IDENTITAS target_info_konfirmasi({d}, bulan 7).lewat = false", lulus, f"lewat={info}")
    return ok_semua


# ----------------------------------------------------------------------------
# 3. Ganti penanda ke 8 -> bulan berjalan + "bulan lewat" berubah.
# ----------------------------------------------------------------------------
def uji_ganti_penanda():
    ok_semua = True
    begin_as("mudir")
    try:
        c.execute("select public.set_bulan_berjalan(%s)", (month8,))
        no = one("select m.month_no from public.hijri_months m where m.id = public.bulan_berjalan()")
        lulus = no == 8
        ok_semua = ok_semua and lulus
        record("Penanda = 8 -> bulan berjalan 8", lulus, f"no={no}")
        baru = one("select public.target_bulan_berjalan('alquran')::text")
        lulus = baru == str(month8)
        ok_semua = ok_semua and lulus
        record("Penanda = 8 -> target_bulan_berjalan ikut 8", lulus, f"match={baru == str(month8)}")
        info = one("select public.target_info_konfirmasi(%s,'alquran')", (month7,))
        lewat = info["lewat"]
        lulus = lewat is True
        ok_semua = ok_semua and lulus
        record("Penanda = 8 -> bulan 7 jadi 'lewat' (rentang notifikasi bergeser)", lulus,
               f"lewat={lewat}")
        info8 = one("select public.target_info_konfirmasi(%s,'alquran')", (month8,))
        lulus = info8["lewat"] is False
        ok_semua = ok_semua and lulus
        record("Penanda = 8 -> bulan 8 TIDAK lewat", lulus, f"lewat={info8['lewat']}")
    finally:
        rollback()
    # pastikan kembali 7 setelah rollback
    lulus = marker() == str(month7)
    ok_semua = ok_semua and lulus
    record("Rollback: penanda kembali ke bulan 7", lulus,
           f"marker_no={one('select m.month_no from public.hijri_months m where m.id = public.bulan_berjalan()')}")
    return ok_semua


def bulan_lama(domain):
    """Logika LAMA: bulan terbesar (ord) yang punya baris month_domain_settings."""
    return one("select m.id::text from public.v_months_ordered m "
               "join public.month_domain_settings s on s.month_id = m.id and s.domain = %s "
               "where m.month_no <> 0 order by m.ord desc limit 1", (domain,))


# ----------------------------------------------------------------------------
# 4. simpan_hari_efektif.
# ----------------------------------------------------------------------------
def uji_hari_efektif():
    ok_semua = True
    jml_hadir7 = one("select count(*) from public.attendance where month_id=%s and domain='alquran'", (month7,))
    he7 = one("select effective_days from public.month_domain_settings where month_id=%s and domain='alquran'", (month7,))
    he7w = one("select effective_days from public.month_domain_settings where month_id=%s and domain='wasilah'", (month7,))
    if he7 is None or he7w is None or jml_hadir7 == 0:
        record("konteks HE bulan 7", False, f"he7={he7} he7w={he7w} hadir={jml_hadir7}")
        return False

    # Mudir/Admin semua domain.
    for role in ("mudir", "admin"):
        ok, res, err = call(role, "select public.simpan_hari_efektif(%s,'alquran',%s,%s,true)",
                            (month7, he7, "uji HE"))
        lulus = ok and res and res[0]["ok"] is True
        ok_semua = ok_semua and lulus
        record(f"simpan_hari_efektif -> {role} boleh (nilai sama, tanpa konfirmasi)", lulus, f"err={err}")
    # Masul domainnya boleh; lintas domain ditolak.
    ok, res, err = call("masul_alquran", "select public.simpan_hari_efektif(%s,'alquran',%s,%s,true)",
                        (month7, he7, "uji HE"))
    lulus = ok and res and res[0]["ok"] is True
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> Masul Al Quran di domainnya boleh", lulus, f"err={err}")
    ok, res, err = call("masul_alquran", "select public.simpan_hari_efektif(%s,'wasilah',%s,%s,true)",
                        (month7, he7w, "uji lintas"))
    lulus = (not ok) and ("Masul" in err or "domain" in err)
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> Masul Al Quran lintas domain ditolak", lulus, f"err={err}")
    # Pengampu (musyrif) ditolak.
    ok, res, err = call("musyrif", "select public.simpan_hari_efektif(%s,'alquran',%s,%s,true)",
                        (month7, he7, "uji"))
    lulus = not ok
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> Musyrif/ah ditolak", lulus, f"err={err}")
    # anon ditolak.
    ok, res, err = call("anon", "select public.simpan_hari_efektif(%s,'alquran',%s,%s,true)",
                        (month7, he7, "uji"))
    lulus = not ok
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> anon ditolak", lulus, f"err={err}")
    # Bulan 0 ditolak.
    ok, res, err = call("mudir", "select public.simpan_hari_efektif(%s,'alquran',5,%s,true)",
                        (month0, "uji"))
    lulus = (not ok) and "Bulan 0" in err
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> bulan 0 ditolak", lulus, f"err={err}")
    # Jumlah santri terdampak saat MENGUBAH HE bulan yang sudah punya kehadiran.
    baru = (he7 or 0) + 1
    ok, res, err = call("mudir", "select public.simpan_hari_efektif(%s,'alquran',%s,%s,false)",
                        (month7, baru, "uji ganti"))
    r = res[0] if (ok and res) else {}
    lulus = ok and r.get("perlu_konfirmasi") is True and r.get("jumlah_terdampak") == jml_hadir7
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> ubah HE bulan ber-kehadiran minta konfirmasi + jumlah terdampak",
           lulus, f"terdampak={r.get('jumlah_terdampak')} harap={jml_hadir7}")
    # Dengan p_setuju=true -> tersimpan, jumlah terdampak tetap dilaporkan.
    ok, res, err = call("mudir", "select public.simpan_hari_efektif(%s,'alquran',%s,%s,true)",
                        (month7, baru, "uji ganti"))
    r = res[0] if (ok and res) else {}
    lulus = ok and r.get("ok") is True and r.get("jumlah_terdampak") == jml_hadir7
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> dengan p_setuju tersimpan + laporkan terdampak", lulus,
           f"ok={r.get('ok')} terdampak={r.get('jumlah_terdampak')}")
    # Bulan 8 (belum ada kehadiran) -> langsung tersimpan tanpa konfirmasi.
    ok, res, err = call("mudir", "select public.simpan_hari_efektif(%s,'alquran',20,%s,false)",
                        (month8, "HE bulan 8"))
    r = res[0] if (ok and res) else {}
    lulus = ok and r.get("ok") is True and r.get("jumlah_terdampak") == 0
    ok_semua = ok_semua and lulus
    record("simpan_hari_efektif -> bulan 8 (tanpa kehadiran) langsung tersimpan", lulus, f"ok={r.get('ok')}")
    # Validasi HE >= izin+sakit+alpha terbesar: sisipkan kehadiran sementara lalu tolak HE kekecilan.
    begin_as("mudir")
    try:
        santri = one("select student_id from public.halaqah_members hm "
                     "join public.halaqahs h on h.id=hm.halaqah_id "
                     "where h.domain='alquran' and hm.left_on is null "
                     "and not exists (select 1 from public.attendance a "
                     "where a.student_id=hm.student_id and a.month_id=%s and a.domain='alquran') "
                     "limit 1", (month7,))
        if santri is None:
            record("simpan_hari_efektif -> validasi izin+sakit+alpha", False, "santri tanpa kehadiran tidak ditemukan")
            return False
        c.execute("insert into public.attendance (student_id, month_id, domain, izin, sakit, alpha) "
                  "values (%s,%s,'alquran',10,8,7)", (santri, month7))
        c.execute("savepoint sp_tolak")
        ok, res, err = call_mudir_he(19)
        c.execute("rollback to savepoint sp_tolak")
        lulus = (not ok) and "izin+sakit+alpha" in err
        ok_semua = ok_semua and lulus
        record("simpan_hari_efektif -> HE < izin+sakit+alpha terbesar ditolak", lulus, f"err={err}")
        c.execute("savepoint sp_terima")
        ok, res, err = call_mudir_he(25)
        c.execute("rollback to savepoint sp_terima")
        lulus = ok and res and res[0]["ok"] is True
        ok_semua = ok_semua and lulus
        record("simpan_hari_efektif -> HE >= izin+sakit+alpha terbesar diterima", lulus, f"err={err}")
    finally:
        rollback()
    return ok_semua


def call_mudir_he(nilai):
    """Panggil simpan_hari_efektif bulan 7 alquran sebagai mudir (dalam transaksi terbuka)."""
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["mudir"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    try:
        cur = c.execute("select public.simpan_hari_efektif(%s,'alquran',%s,'uji',true)", (month7, nilai))
        return True, cur.fetchone(), ""
    except Exception as e:
        return False, None, str(e).splitlines()[0][:300]


# ----------------------------------------------------------------------------
# 5. kunci_bulan / buka_kunci_bulan.
# ----------------------------------------------------------------------------
def uji_kunci():
    ok_semua = True
    # Masul kunci domainnya -> boleh; laporkan jumlah belum lengkap; terkunci di DB.
    begin_as("masul_alquran")
    try:
        r = c.execute("select public.kunci_bulan(%s,'alquran')", (month8,)).fetchone()[0]
        terkunci = one("select is_locked from public.month_domain_settings "
                       "where month_id=%s and domain='alquran'", (month8,))
        lulus = r.get("terkunci") is True and terkunci is True and "jumlah_belum_lengkap" in r
    except Exception as e:
        lulus, terkunci = False, str(e).splitlines()[0][:120]
    finally:
        rollback()
    ok_semua = ok_semua and lulus
    record("kunci_bulan -> Masul Al Quran kunci domainnya (laporkan belum lengkap)", lulus,
           f"terkunci={terkunci}")
    # Masul lintas domain -> ditolak.
    ok, res, err = call("masul_alquran", "select public.kunci_bulan(%s,'wasilah')", (month8,))
    lulus = not ok
    ok_semua = ok_semua and lulus
    record("kunci_bulan -> Masul Al Quran lintas domain ditolak", lulus, f"err={err}")
    # Buka kunci: Masul TIDAK boleh (kunci dulu di transaksi yang sama, savepoint).
    begin_as("masul_alquran")
    try:
        c.execute("select public.kunci_bulan(%s,'alquran')", (month8,))
        c.execute("savepoint sp_buka")
        try:
            c.execute("select public.buka_kunci_bulan(%s,'alquran')", (month8,))
            buka_ok = True
            err_buka = ""
        except Exception as e:
            buka_ok = False
            err_buka = str(e).splitlines()[0][:120]
        c.execute("rollback to savepoint sp_buka")
        masih = one("select is_locked from public.month_domain_settings "
                    "where month_id=%s and domain='alquran'", (month8,))
        lulus = (not buka_ok) and masih is True
    finally:
        rollback()
    ok_semua = ok_semua and lulus
    record("buka_kunci_bulan -> Masul ditolak (bulan tetap terkunci)", lulus,
           f"err={err_buka} masih={masih}")
    # Buka kunci: hanya Mudir/Admin (kunci dulu, lalu buka, dalam satu transaksi).
    for role in ("mudir", "admin"):
        begin_as(role)
        try:
            c.execute("select public.kunci_bulan(%s,'alquran')", (month8,))
            r = c.execute("select public.buka_kunci_bulan(%s,'alquran')", (month8,)).fetchone()[0]
            masih = one("select coalesce(is_locked,false) from public.month_domain_settings "
                        "where month_id=%s and domain='alquran'", (month8,))
            lulus = r.get("terkunci") is False and masih is False
        except Exception as e:
            lulus, masih = False, str(e).splitlines()[0][:120]
        finally:
            rollback()
        ok_semua = ok_semua and lulus
        record(f"buka_kunci_bulan -> {role} boleh membuka kunci", lulus, f"masih={masih}")
    # anon ditolak kunci.
    ok, res, err = call("anon", "select public.kunci_bulan(%s,'alquran')", (month8,))
    lulus = not ok
    ok_semua = ok_semua and lulus
    record("kunci_bulan -> anon ditolak", lulus, f"err={err}")
    # kunci bulan 0 ditolak.
    ok, res, err = call("mudir", "select public.kunci_bulan(%s,'alquran')", (month0,))
    lulus = (not ok) and "Bulan 0" in err
    ok_semua = ok_semua and lulus
    record("kunci_bulan -> bulan 0 ditolak", lulus, f"err={err}")
    return ok_semua


# ----------------------------------------------------------------------------
# 6. kalender_matriks.
# ----------------------------------------------------------------------------
def uji_matriks():
    ok_semua = True
    begin_as("mudir")
    try:
        j = one("select public.kalender_matriks()")
        boleh = j["boleh"]
        n = len(j["matriks"])
        berjalan = j["bulan_berjalan"]
        lulus = boleh is True and n == 39 and berjalan == str(month7)
        ok_semua = ok_semua and lulus
        record("kalender_matriks -> satu panggilan, 39 baris, ada bulan_berjalan", lulus,
               f"boleh={boleh} n={n} berjalan_match={berjalan == str(month7)}")
        # bulan 7 = berjalan, ada HE; bulan 0 = bulan_nol, HE null.
        b7 = [m for m in j["matriks"] if m["month_no"] == 7 and m["domain"] == "alquran"][0]
        b0 = [m for m in j["matriks"] if m["month_no"] == 0 and m["domain"] == "alquran"][0]
        b8 = [m for m in j["matriks"] if m["month_no"] == 8 and m["domain"] == "wasilah"][0]
        lulus = (b7["berjalan"] is True and b7["hari_efektif"] is not None
                 and b7["hijri_year_efektif"] == 1448
                 and b0["bulan_nol"] is True and b0["hari_efektif"] is None
                 and b8["hari_efektif"] is None)
        ok_semua = ok_semua and lulus
        record("kalender_matriks -> HE bulan 7 ada, bulan 0 kosong, bulan 8 kosong, label 1448", lulus,
               f"he7={b7['hari_efektif']} hije7={b7['hijri_year_efektif']} he8={b8['hari_efektif']}")
    finally:
        rollback()
    return ok_semua


def main():
    total = 0
    gagal = 0
    for fn in (uji_execute, uji_set_bulan_berjalan, uji_identitas, uji_ganti_penanda,
               uji_hari_efektif, uji_kunci, uji_matriks):
        if not fn():
            gagal += 1
        total += 1
    n_ok = sum(1 for r in results if r["ok"])
    print(f"\nRINGKASAN: {n_ok}/{len(results)} LULUS, {len(results) - n_ok} GAGAL "
          f"(kelompok: {total - gagal}/{total})")
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()