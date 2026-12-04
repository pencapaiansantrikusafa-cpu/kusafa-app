#!/usr/bin/env python3
"""Uji T8b sesi B (migrasi 000049): usulan & penetapan mapel halaqah + target terblokir.

Semua tulis dalam transaksi + ROLLBACK (savepoint). Tidak mengubah data.
Yang dibuktikan (rencana §8.2 dan §11A sesi B):
  A. Matriks role untuk usul/setujui/tolak/batalkan/tetap.
  B. Bulan berlaku: berjalan/mendatang diterima; bulan lalu hanya Mudir/Admin +
     p_setuju (usul menolak bulan lalu untuk semua; Q2).
  C. Atomik: kegagalan setelah terapkan dalam transaksi yang sama -> periode &
     usulan tidak berubah; setujui dua kali -> tidak menerapkan dua kali.
  D. Sinkron cermin: halaqah_subjects == halaqah_mapel_aktif bulan berjalan.
  E. Target diblokir: hentikan mapel -> targets utuh, helper benar, RPC target
     baru ditolak dengan pesan jelas; mapel aktif tetap boleh.
Hanya QA (guard_target). Tidak mencetak UUID panjang / data santri.
"""
from __future__ import annotations

import pathlib
import re
import sys

_here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_here))
sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402

env_db.guard_target("test_t8b_mapel_usulan.py", menulis=True)

import psycopg  # noqa: E402

UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
gagal = 0


def cek(nama: str, ok: bool, detail: str = "") -> None:
    global gagal
    if not ok:
        gagal += 1
    safe = re.sub(UUID_RE, "<id>", detail)[:150]
    print(("LULUS" if ok else "GAGAL") + " | " + nama + ((" | " + safe) if safe else ""))


c = psycopg.connect(env_db.database_url("qa"), autocommit=True, connect_timeout=30,
                    prepared_statement_name_func=None, prepare_threshold=None)

# ---------------------------------------------------------------------------
# Data uji (QA) - hanya dibaca.
# ---------------------------------------------------------------------------
P = {r: str(p) for r, p in c.execute(
    "select distinct on (role) role::text, id from public.profiles "
    "where is_active order by role, full_name").fetchall()}
roles = ("mudir", "admin", "masul_alquran", "masul_wasilah", "masul_ghayah", "musyrif", "mudarris")
hilang = [r for r in roles if r not in P]
cek("profil semua role tersedia", not hilang, ", ".join(hilang))

hid = {code: str(c.execute("select id from public.halaqahs where code=%s", (code,)).fetchone()[0])
       for code in ("Level 1A", "Kelompok 10", "Level 6")}


def teacher(halaqah_code: str, role: str, urut: int = 1) -> str:
    return str(c.execute(
        "select ht.profile_id from public.halaqahs h "
        "join public.halaqah_teachers ht on ht.halaqah_id=h.id "
        "join public.profiles p on p.id=ht.profile_id "
        "where h.code=%s and ht.teacher_role=%s and p.is_active "
        "order by p.full_name limit 1 offset %s", (halaqah_code, role, urut - 1)).fetchone()[0])


u_m1 = teacher("Level 1A", "utama", 1)   # pengampu UTAMA Level 1A
u_m3 = teacher("Level 1A", "utama", 2)   # pengampu UTAMA Level 1A (juga pendamping Kelompok 10)
u_f5 = teacher("Kelompok 10", "utama", 1)  # pengampu UTAMA Kelompok 10
u_pend = teacher("Kelompok 10", "pendamping", 1)  # pengampu PENDAMPING Kelompok 10

subj = {name: str(c.execute("select id from public.subjects where name=%s", (name,)).fetchone()[0])
        for name in ("Baca", "Tulis", "Sirah", "Hisab", "Adab dan Iman", "Aqidah dan Fiqih")}


def ci(subject_name: str) -> str:
    return str(c.execute(
        "select ci.id from public.subjects s join public.books b on b.subject_id=s.id "
        "join public.curriculum_items ci on ci.book_id=b.id "
        "where s.name=%s and ci.is_active order by ci.seq limit 1", (subject_name,)).fetchone()[0])


now = str(c.execute("select public.bulan_berjalan()").fetchone()[0])
nx = str(c.execute(
    "select id from public.v_months_ordered where ord="
    "(select min(ord) from public.v_months_ordered where ord>(select ord from public.v_months_ordered where id=%s))",
    (now,)).fetchone()[0])
pv = str(c.execute(
    "select id from public.v_months_ordered where ord="
    "(select max(ord) from public.v_months_ordered where ord<(select ord from public.v_months_ordered where id=%s))",
    (now,)).fetchone()[0])


def begin_as(role: str, pid: str | None = None) -> None:
    c.execute("begin")
    c.execute("reset role")
    if role == "anon":
        c.execute("set local role anon")
    else:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pid,))
        c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def rolld() -> None:
    try:
        c.execute("rollback")
    except Exception:  # noqa: BLE001
        c.execute("rollback")


def expect_err(fn, nama: str, fragmen: str = "", ok: bool = True) -> None:
    """Jalankan fn; benar bila menolak dengan pesan berisi fragmen."""
    try:
        fn()
        cek(nama, not ok, "DITERIMA (seharusnya ditolak)")
    except Exception as e:  # noqa: BLE001
        pesan = str(e).splitlines()[0]
        if ok:
            cek(nama, fragmen.lower() in pesan.lower(), pesan)
        else:
            cek(nama, False, pesan)


def usul(pid: str, h: str, bulan: str, ids: list[str], catatan: str = "") -> dict:
    begin_as("auth", pid)
    r = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                  (h, bulan, ids, catatan)).fetchone()[0]
    return r


def tetap(pid: str, h: str, bulan: str, ids: list[str], setuju: bool = False) -> dict:
    begin_as("auth", pid)
    r = c.execute("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                  (h, bulan, ids, setuju)).fetchone()[0]
    return r


def setujui(pid: str, proposal: str) -> dict:
    begin_as("auth", pid)
    r = c.execute("select public.setujui_usul_mapel(%s)", (proposal,)).fetchone()[0]
    return r


# ---------------------------------------------------------------------------
# Alat bantu: satu transaksi, banyak langkah, rollback di akhir.
# ---------------------------------------------------------------------------
def user_begin(pid: str | None = None) -> None:
    c.execute("begin")
    c.execute("reset role")
    if pid is None:
        return
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pid,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def ganti_user(pid: str) -> None:
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pid,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def attempt(sql: str, params: tuple = ()) -> tuple[bool, object, str]:
    """Jalankan dalam savepoint; kembali (ok, hasil, pesan)."""
    c.execute("savepoint sp_x")
    try:
        r = c.execute(sql, params).fetchone()
        c.execute("release savepoint sp_x")
        return True, (r[0] if r else None), ""
    except Exception as e:  # noqa: BLE001
        c.execute("rollback to savepoint sp_x")
        c.execute("release savepoint sp_x")
        return False, None, str(e).splitlines()[0]


def fn_attempt(fn, *args) -> tuple[bool, object, str]:
    c.execute("savepoint sp_x")
    try:
        r = fn(*args)
        c.execute("release savepoint sp_x")
        return True, r, ""
    except Exception as e:  # noqa: BLE001
        c.execute("rollback to savepoint sp_x")
        c.execute("release savepoint sp_x")
        return False, None, str(e).splitlines()[0]


# ---------------------------------------------------------------------------
# A1. usul_mapel_halaqah diterima untuk pengampu UTAMA + Mudir/Admin (Q6).
# ---------------------------------------------------------------------------
for label, pid in [("mudir", P["mudir"]), ("admin", P["admin"]),
                   ("utama1", u_m1), ("utama2", u_m3)]:
    user_begin(pid)
    try:
        r = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                      (hid["Level 1A"], nx, [subj["Baca"], subj["Sirah"]], None)).fetchone()[0]
        st = c.execute("select status::text from public.halaqah_mapel_proposals where id=%s",
                       (r["id"],)).fetchone()[0]
        n = c.execute("select count(*) from public.halaqah_mapel_proposal_items where proposal_id=%s",
                      (r["id"],)).fetchone()[0]
        cek(f"usul {label}: diajukan + 2 item", r["status"] == "diajukan" and st == "diajukan" and n == 2)
    except Exception as e:  # noqa: BLE001
        cek(f"usul {label}: diajukan + 2 item", False, str(e).splitlines()[0])
    finally:
        rolld()

# ---------------------------------------------------------------------------
# A2. usul ditolak: pendamping, Masul (bukan pengusul), musyrif, Al Qur'an,
#     bulan lalu, mapel tidak valid (Q1/Q2/Q6).
# ---------------------------------------------------------------------------
def deny_usul(nama: str, pid: str, h: str, bulan: str, ids: list[str], frag: str) -> None:
    user_begin(pid)
    try:
        c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)", (h, bulan, ids, None))
        cek(nama, False, "DITERIMA")
    except Exception as e:  # noqa: BLE001
        cek(nama, frag.lower() in str(e).splitlines()[0].lower(), str(e).splitlines()[0])
    finally:
        rolld()


hid_alq = str(c.execute("select id from public.halaqahs where domain='alquran' order by code limit 1").fetchone()[0])
deny_usul("usul: pendamping Kelompok 10 ditolak", u_pend, hid["Kelompok 10"], nx,
          [subj["Adab dan Iman"]], "pengampu utama")
deny_usul("usul: Masul Wasilah bukan pengusul ditolak", P["masul_wasilah"], hid["Level 1A"], nx,
          [subj["Baca"], subj["Sirah"]], "pengampu utama")
deny_usul("usul: musyrif ditolak", P["musyrif"], hid["Level 1A"], nx,
          [subj["Baca"], subj["Sirah"]], "pengampu utama")
deny_usul("usul: Al Qur'an ditolak (Q1)", P["mudir"], hid_alq, nx,
          [], "tidak dapat diusulkan")
deny_usul("usul: bulan lalu ditolak pengampu", u_m1, hid["Level 1A"], pv,
          [subj["Baca"], subj["Sirah"]], "Bulan lalu")
deny_usul("usul: bulan lalu ditolak Mudir", P["mudir"], hid["Level 1A"], pv,
          [subj["Baca"], subj["Sirah"]], "Bulan lalu")
deny_usul("usul: mapel domain lain ditolak", P["mudir"], hid["Level 1A"], nx,
          [subj["Adab dan Iman"]], "tidak valid")


def fset(h: str, bulan: str) -> set:
    return {r[0] for r in c.execute(
        "select subject_id::text from public.halaqah_mapel_aktif(%s,%s)", (h, bulan)).fetchall()}


def mset(h: str) -> set:
    return {r[0] for r in c.execute(
        "select subject_id::text from public.halaqah_subjects where halaqah_id=%s", (h,)).fetchall()}


# ---------------------------------------------------------------------------
# B. setujui: Masul domain lain/pengampu ditolak; Masul domain benar menetapkan;
#    periode berubah mulai X (bulan X-1 tetap lama); cermin tersinkron; atomik.
# ---------------------------------------------------------------------------
user_begin(P["mudir"])
try:
    r = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                  (hid["Level 1A"], nx, [subj["Baca"], subj["Sirah"]], None)).fetchone()[0]
    prop = r["id"]
    cek("setujui: usulan tersimpan", bool(prop))

    ganti_user(P["masul_ghayah"])
    ok, _, pesan = attempt("select public.setujui_usul_mapel(%s)", (prop,))
    cek("setujui: Masul Ghayah ditolak (domain lain)", not ok and "masul domain" in pesan.lower(), pesan)

    ganti_user(u_m1)
    ok, _, pesan = attempt("select public.setujui_usul_mapel(%s)", (prop,))
    cek("setujui: pengampu tidak boleh menetapkan", not ok and "masul domain" in pesan.lower(), pesan)

    ganti_user(P["masul_wasilah"])
    ok, res, pesan = attempt("select public.setujui_usul_mapel(%s)", (prop,))
    cek("setujui: Masul Wasilah menetapkan", ok and res["status"] == "disetujui", pesan)

    st = c.execute("select status::text, approved_by::text from public.halaqah_mapel_proposals where id=%s",
                   (prop,)).fetchone()
    cek("setujui: status disetujui oleh Masul", st[0] == "disetujui" and st[1] == P["masul_wasilah"])

    cek("setujui: periode X (mendatang) = {Baca, Sirah}",
        fset(hid["Level 1A"], nx) == {subj["Baca"], subj["Sirah"]})
    cek("setujui: periode X-1 (berjalan) tetap {Sirah, Hisab}",
        fset(hid["Level 1A"], now) == {subj["Sirah"], subj["Hisab"]})
    cek("setujui: cermin == fungsi bulan berjalan (Q5)",
        mset(hid["Level 1A"]) == fset(hid["Level 1A"], now))

    ganti_user(P["masul_wasilah"])
    ok, _, pesan = attempt("select public.setujui_usul_mapel(%s)", (prop,))
    cek("setujui: usulan kedua ditolak (sudah ditetapkan)", not ok, pesan)
finally:
    rolld()

# ---------------------------------------------------------------------------
# B2. Satu usulan 'diajukan' per (halaqah, bulan): usul kedua menggantikan.
# ---------------------------------------------------------------------------
user_begin(P["mudir"])
try:
    r1 = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                   (hid["Level 1A"], nx, [subj["Baca"]], None)).fetchone()[0]
    r2 = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                   (hid["Level 1A"], nx, [subj["Baca"], subj["Sirah"]], None)).fetchone()[0]
    s1 = c.execute("select status::text from public.halaqah_mapel_proposals where id=%s",
                   (r1["id"],)).fetchone()[0]
    s2 = c.execute("select status::text from public.halaqah_mapel_proposals where id=%s",
                   (r2["id"],)).fetchone()[0]
    cek("usul: usulan lama dibatalkan, baru diajukan", s1 == "dibatalkan" and s2 == "diajukan")
finally:
    rolld()

# ---------------------------------------------------------------------------
# C1. tolak_usul_mapel: alasan wajib; Masul domain benar menolak.
# ---------------------------------------------------------------------------
user_begin(P["mudir"])
try:
    r = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                  (hid["Level 1A"], nx, [subj["Baca"]], None)).fetchone()[0]
    prop = r["id"]
    ganti_user(P["masul_wasilah"])
    ok, _, m = attempt("select public.tolak_usul_mapel(%s,%s)", (prop, ""))
    cek("tolak: alasan kosong ditolak", not ok and "alasan" in m.lower(), m)
    ok, _, m = attempt("select public.tolak_usul_mapel(%s,%s)", (prop, "daftar belum sesuai"))
    st = c.execute("select status::text, alasan_tolak from public.halaqah_mapel_proposals where id=%s",
                   (prop,)).fetchone()
    cek("tolak: Masul menolak + alasan tersimpan", ok and st[0] == "ditolak" and st[1] == "daftar belum sesuai", m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# C2. batalkan_usul_mapel: pengusul boleh; Masul domain lain tidak.
# ---------------------------------------------------------------------------
user_begin(u_m1)
try:
    r = c.execute("select public.usul_mapel_halaqah(%s,%s,%s,%s)",
                  (hid["Level 1A"], nx, [subj["Baca"]], None)).fetchone()[0]
    prop = r["id"]
    ganti_user(P["masul_ghayah"])
    ok, _, m = attempt("select public.batalkan_usul_mapel(%s)", (prop,))
    cek("batal: Masul domain lain ditolak", not ok and "pengusul" in m.lower(), m)
    ganti_user(u_m1)
    ok, _, m = attempt("select public.batalkan_usul_mapel(%s)", (prop,))
    st = c.execute("select status::text from public.halaqah_mapel_proposals where id=%s", (prop,)).fetchone()
    cek("batal: pengusul membatalkan", ok and st[0] == "dibatalkan", m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# D1. tetap_mapel_halaqah: Masul hanya bulan berjalan; mendatang/lalu ditolak;
#     domain lain ditolak; pengampu tidak boleh; cermin tersinkron (Q2/Q5).
# ---------------------------------------------------------------------------
user_begin(P["masul_wasilah"])
try:
    ok, res, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                         (hid["Level 1A"], now, [subj["Sirah"]], False))
    cek("tetap: Masul bulan berjalan OK", ok and bool(res and res.get("tersimpan")), m)
    cek("tetap: cermin == fungsi == {Sirah} (Q5)",
        mset(hid["Level 1A"]) == fset(hid["Level 1A"], now) == {subj["Sirah"]})

    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], nx, [subj["Baca"], subj["Sirah"]], False))
    cek("tetap: Masul bulan mendatang ditolak", not ok and "mendatang" in m.lower(), m)
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], pv, [subj["Baca"], subj["Sirah"]], False))
    cek("tetap: Masul bulan lalu ditolak", not ok and "bulan lalu" in m.lower(), m)
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Kelompok 10"], now, [subj["Adab dan Iman"]], False))
    cek("tetap: Masul domain lain ditolak", not ok and "masul domain" in m.lower(), m)

    ganti_user(u_m1)
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], now, [subj["Sirah"]], False))
    cek("tetap: pengampu tidak boleh menetapkan", not ok and "masul domain" in m.lower(), m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# D2. tetap bulan lalu: hanya Mudir/Admin + p_setuju=true.
# ---------------------------------------------------------------------------
user_begin(P["mudir"])
try:
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], pv, [subj["Baca"], subj["Sirah"]], False))
    cek("tetap: bulan lalu tanpa konfirmasi ditolak", not ok and "konfirmasi" in m.lower(), m)
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], pv, [subj["Baca"], subj["Sirah"]], True))
    cek("tetap: Mudir bulan lalu + konfirmasi OK", ok, m)
    cek("tetap: periode bulan lalu = {Baca, Sirah}",
        fset(hid["Level 1A"], pv) == {subj["Baca"], subj["Sirah"]})
finally:
    rolld()

# ---------------------------------------------------------------------------
# D3. tetap pada halaqah Al Qur'an ditolak (Q1).
# ---------------------------------------------------------------------------
user_begin(P["mudir"])
try:
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid_alq, now, [subj["Baca"]], False))
    cek("tetap: Al Qur'an ditolak (Q1)", not ok and "tidak dapat diubah" in m.lower(), m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# D4. anon tidak dapat memanggil RPC tulis (GRANT ditolak).
# ---------------------------------------------------------------------------
c.execute("begin")
c.execute("reset role")
c.execute("set local role anon")
try:
    ok, _, m = attempt("select public.usul_mapel_halaqah(%s,%s,%s,%s)", (hid["Level 1A"], nx, [], None))
    cek("anon: usul ditolak", not ok and "permission denied" in m.lower(), m)
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)", (hid["Level 1A"], now, [], False))
    cek("anon: tetap ditolak", not ok and "permission denied" in m.lower(), m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# E. Target diblokir (Q4): target lama untuk mapel UTUH setelah mapel dihentikan;
#    helper benar; RPC target baru ditolak dengan pesan jelas; mapel aktif tetap OK.
# ---------------------------------------------------------------------------
ci_hisab = ci("Hisab")
ci_sirah = ci("Sirah")
c.execute("begin")
c.execute("reset role")
c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["mudir"],))
try:
    tid = c.execute(
        "insert into public.targets (domain, subject_id, target_item_id, halaqah_id, "
        "effective_month_id, amount, amount_period, status) "
        "values ('wasilah',%s,%s,%s,%s,null,'bulanan','disetujui') returning id",
        (subj["Hisab"], ci_hisab, hid["Level 1A"], now)).fetchone()[0]
    cek("target: target lama dibuat (mapel aktif)", bool(tid))

    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["mudir"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    ok, _, m = attempt("select public.tetap_mapel_halaqah(%s,%s,%s,%s)",
                       (hid["Level 1A"], now, [subj["Sirah"]], False))
    cek("target: Mudir menghentikan Hisab", ok, m)

    aktif = c.execute("select public.target_cek_mapel_aktif(%s,%s,%s)",
                      (hid["Level 1A"], subj["Hisab"], now)).fetchone()[0]
    blok = c.execute("select public.target_mapel_diblokir(%s,%s,%s)",
                     (hid["Level 1A"], subj["Hisab"], now)).fetchone()[0]
    cek("target: cek_aktif(Hisab,now)=false", aktif is False)
    cek("target: mapel_diblokir(Hisab,now)=true", blok is True)

    row = c.execute("select status::text, target_item_id, halaqah_id from public.targets where id=%s",
                    (tid,)).fetchone()
    cek("target: target lama UTUH (status+butir+halaqah)", row[0] == "disetujui"
        and str(row[1]) == ci_hisab and str(row[2]) == hid["Level 1A"])

    ganti_user(P["masul_wasilah"])
    ok, _, m = attempt(
        "select public.ajukan_target(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        ("wasilah", subj["Hisab"], None, hid["Level 1A"], now, None, "bulanan", None, False, ci_hisab))
    cek("target: RPC target baru untuk mapel berhenti DITOLAK jelas",
        not ok and "dihentikan" in m.lower(), m)

    n = c.execute("select count(*) from public.targets where halaqah_id=%s and subject_id=%s "
                  "and effective_month_id=%s", (hid["Level 1A"], subj["Hisab"], now)).fetchone()[0]
    cek("target: tidak ada target baru (hanya 1 target lama)", n == 1)

    ok, res, m = attempt(
        "select public.ajukan_target(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        ("wasilah", subj["Sirah"], None, hid["Level 1A"], now, None, "bulanan", None, False, ci_sirah))
    cek("target: mapel aktif tetap boleh diajukan", ok, m)
finally:
    rolld()

# ---------------------------------------------------------------------------
# F. halaqah_tanpa_mapel tetap benar (Level 6 tanpa mapel) & Level 1A bermapel.
# ---------------------------------------------------------------------------
c.execute("begin")
c.execute("reset role")
try:
    tanpa6 = c.execute("select public.halaqah_tanpa_mapel(%s)", (hid["Level 6"],)).fetchone()[0]
    tanpa1 = c.execute("select public.halaqah_tanpa_mapel(%s)", (hid["Level 1A"],)).fetchone()[0]
    cek("halaqah_tanpa_mapel: Level 6 = true", tanpa6 is True)
    cek("halaqah_tanpa_mapel: Level 1A = false", tanpa1 is False)
finally:
    rolld()

print(f"RINGKASAN: gagal={gagal}")
c.close()
sys.exit(0 if gagal == 0 else 1)






