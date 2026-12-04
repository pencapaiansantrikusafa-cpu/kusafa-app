#!/usr/bin/env python3
"""Uji T8b Bagian 2 (migrasi 000050): tadabbur Al Qur'an per role (RLS + CHECK).

Semua tulis terjadi di dalam SATU transaksi lalu di-ROLLBACK (savepoint), jadi
tidak ada baris yang tersisa. Tiap skenario: tulis + verifikasi di transaksi yang
sama, lalu rollback. Yang dibuktikan (keputusan Mudir):
  A. Pengampu santri BOLEH mengisi dan MENGOSONGKAN (note='', tadabbur=NULL) pada
     bulan terbuka; jejak pengisi terisi otomatis (trigger catat_jejak).
  B. Pengampu pada bulan TERTUTUP (is_locked) DITOLAK; bulan 0 (Data Awal) DITOLAK.
  C. Pengampu HALAQAH LAIN DITOLAK.
  D. Masul Al Quran BOLEH menulis di domainnya; Masul Wasilah DITOLAK.
  E. Mudir (is_full_access) BOLEH menulis walau bulan terkunci.
  F. anon DITOLAK (tak punya GRANT pada monthly_notes).
  G. CHECK `monthly_notes_tadabbur_alquran`: tadabbur non-NULL hanya untuk `alquran`.
  H. `input_alquran_data` menyertakan kunci `tadabbur` pada objek `catatan`.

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

env_db.guard_target("test_t8b_tadabbur.py", menulis=True)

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
P = {r: str(p) for r, p in c.execute(
    "select distinct on (role) role::text, id from public.profiles "
    "where is_active order by role, full_name").fetchall()}
roles = ("mudir", "admin", "masul_alquran", "masul_wasilah", "musyrif", "mudarris")
hilang = [r for r in roles if r not in P]
cek("profil semua role tersedia", not hilang, ", ".join(hilang))

# Pengampu Al Quran (musyrif) + halaqah yang diampu + santri di dalamnya.
musyrif = P.get("musyrif")
ht = c.execute(
    "select halaqah_id from public.halaqah_teachers where profile_id=%s limit 1",
    (musyrif,)).fetchone() if musyrif else None
h_ampu = ht[0] if ht else None
s_ampu = c.execute(
    "select student_id from public.halaqah_members where halaqah_id=%s and left_on is null limit 1",
    (h_ampu,)).fetchone()[0] if h_ampu else None
# Santri di halaqah Al Quran LAIN yang tidak diampu musyrif.
s_lain = None
if musyrif:
    row = c.execute(
        """select hm.student_id from public.halaqah_members hm
           join public.halaqahs h on h.id = hm.halaqah_id
           where h.domain='alquran' and hm.left_on is null
             and not exists (select 1 from public.halaqah_teachers x
                             where x.halaqah_id = hm.halaqah_id and x.profile_id = %s)
           limit 1""", (musyrif,)).fetchone()
    s_lain = row[0] if row else None
cek("pengampu + halaqah + santri ditemukan", bool(musyrif and h_ampu and s_ampu and s_lain))

# Bulan terbuka (month_no > 0, tidak dikunci) dan bulan 0 (selalu tertutup).
mrow = c.execute(
    """select m.id from public.hijri_months m
       where m.month_no > 0 and public.month_is_open(m.id, 'alquran')
       order by m.month_no desc limit 1""").fetchone()
m_open = mrow[0] if mrow else None
m_zero = c.execute(
    "select id from public.hijri_months where month_no=0 limit 1").fetchone()[0]
cek("bulan terbuka & bulan 0 tersedia", bool(m_open and m_zero))


def begin_as(role: str) -> None:
    c.execute("begin")
    c.execute("reset role")
    if role == "postgres":
        return
    if role == "anon":
        c.execute("set local role anon")
    else:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P[role],))
        c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def rolld() -> None:
    c.execute("rollback")


def dalam_tx(role: str, aksi):
    """Jalankan aksi() sebagai role dalam satu tx; (ok, detail). Exception = DITOLAK."""
    begin_as(role)
    try:
        c.execute("savepoint sp")
        try:
            ok, detail = aksi()
            c.execute("rollback to savepoint sp")
            return ok, detail
        except Exception as e:  # noqa: BLE001
            c.execute("rollback to savepoint sp")
            return False, str(e).splitlines()[0]
    finally:
        rolld()


def coba_insert(sid, mid, domain, note, tadabbur):
    c.execute(
        "insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
        "values (%s,%s,%s,%s,%s)", (sid, mid, domain, note, tadabbur))
    return True, ""


def kunci_bulan(mid) -> None:
    """Kunci bulan (sebagai postgres/owner, bypass RLS). Dipakai di dalam tx uji."""
    c.execute("insert into public.month_domain_settings (month_id, domain, is_locked) "
              "values (%s,'alquran',true) on conflict (month_id, domain) "
              "do update set is_locked=true", (mid,))


# ---- A. Pengampu santri: isi tadabbur di bulan terbuka; jejak pengisi terisi. ----
def aksi_isi():
    c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
              "values (%s,%s,'alquran','catatan uji','tadabbur uji')", (s_ampu, m_open))
    baris = c.execute(
        "select note, tadabbur, entered_by from public.monthly_notes "
        "where student_id=%s and month_id=%s and domain='alquran'", (s_ampu, m_open)).fetchone()
    ok = bool(baris) and baris[0] == "catatan uji" and baris[1] == "tadabbur uji" \
        and str(baris[2]) == P["musyrif"]
    return ok, str(baris)


ok, det = dalam_tx("musyrif", aksi_isi)
cek("pengampu santri: isi tadabbur di bulan terbuka DITERIMA & tersimpan + jejak", ok, det)


# ---- A2. Pengampu santri: MENGOSONGKAN (note='', tadabbur=NULL) di bulan terbuka. ----
def aksi_kosong():
    c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
              "values (%s,%s,'alquran','isi lama','tadabbur lama')", (s_ampu, m_open))
    n = c.execute("update public.monthly_notes set note='', tadabbur=NULL "
                  "where student_id=%s and month_id=%s and domain='alquran'",
                  (s_ampu, m_open)).rowcount
    baris = c.execute(
        "select note, tadabbur from public.monthly_notes "
        "where student_id=%s and month_id=%s and domain='alquran'", (s_ampu, m_open)).fetchone()
    ok = n == 1 and bool(baris) and baris[0] == "" and baris[1] is None
    return ok, f"n={n} baris={baris}"


ok, det = dalam_tx("musyrif", aksi_kosong)
cek("pengampu santri: kosongkan catatan+tadabbur di bulan terbuka DITERIMA & tersimpan", ok, det)


# ---- B1. Pengampu: bulan terkunci DITOLAK. ----
begin_as("postgres")
try:
    c.execute("savepoint s1")
    kunci_bulan(m_open)
    c.execute("release savepoint s1")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["musyrif"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    c.execute("savepoint s2")
    try:
        c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
                  "values (%s,%s,'alquran','x','y')", (s_ampu, m_open))
        cek("pengampu: bulan terkunci DITOLAK", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("pengampu: bulan terkunci DITOLAK", True)
    c.execute("rollback to savepoint s2")
finally:
    rolld()

# ---- B2. Pengampu: bulan 0 (Data Awal) DITOLAK. ----
ok, det = dalam_tx("musyrif", lambda: coba_insert(s_ampu, m_zero, "alquran", "x", "y"))
cek("pengampu: bulan 0 (Data Awal) DITOLAK", not ok, det)

# ---- C. Pengampu: santri halaqah lain DITOLAK. ----
ok, det = dalam_tx("musyrif", lambda: coba_insert(s_lain, m_open, "alquran", "x", "y"))
cek("pengampu: santri halaqah lain DITOLAK", not ok, det)

# ---- D. Masul domain itu BOLEH; Masul domain lain DITOLAK. ----
ok, det = dalam_tx("masul_alquran", lambda: coba_insert(s_ampu, m_open, "alquran", "m", "t"))
cek("Masul Al Quran: menulis tadabbur domainnya DITERIMA", ok, det)
ok, det = dalam_tx("masul_wasilah", lambda: coba_insert(s_ampu, m_open, "alquran", "m", "t"))
cek("Masul Wasilah: menulis tadabbur Al Quran DITOLAK", not ok, det)

# ---- E. Mudir BOLEH walau bulan terkunci (is_full_access). ----
begin_as("postgres")
try:
    c.execute("savepoint s1")
    kunci_bulan(m_open)
    c.execute("release savepoint s1")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["mudir"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    c.execute("savepoint s2")
    try:
        c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
                  "values (%s,%s,'alquran','m','t')", (s_ampu, m_open))
        cek("Mudir: menulis pada bulan terkunci DITERIMA (is_full_access)", True)
    except Exception as e:  # noqa: BLE001
        cek("Mudir: menulis pada bulan terkunci DITERIMA (is_full_access)", False,
            str(e).splitlines()[0])
    c.execute("rollback to savepoint s2")
finally:
    rolld()

# ---- F. anon DITOLAK. ----
begin_as("anon")
try:
    try:
        c.execute("select count(*) from public.monthly_notes")
        cek("anon: baca monthly_notes ditolak", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("anon: baca monthly_notes ditolak", True)
    try:
        c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
                  "values (%s,%s,'alquran','x','y')", (s_ampu, m_open))
        cek("anon: tulis monthly_notes ditolak", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("anon: tulis monthly_notes ditolak", True)
finally:
    rolld()

# ---- G. CHECK: tadabbur hanya untuk domain alquran. ----
ok, det = dalam_tx("mudir", lambda: coba_insert(s_ampu, m_open, "wasilah", "n", "tadabbur-x"))
cek("CHECK: tadabbur untuk domain wasilah DITOLAK", not ok, det)
ok, det = dalam_tx("mudir", lambda: coba_insert(s_ampu, m_open, "wasilah", "n", None))
cek("CHECK: tadabbur NULL untuk domain wasilah dibolehkan", ok, det)

# ---- H. input_alquran_data menyertakan kunci tadabbur pada objek catatan. ----
def aksi_rpc():
    c.execute("insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur) "
              "values (%s,%s,'alquran','note-uji','tadabbur-uji')", (s_ampu, m_open))
    row = c.execute(
        "select public.input_alquran_data(%s,%s,null)", (h_ampu, m_open)).fetchone()[0]
    cat = (row or {}).get("catatan") or []
    entri = next((x for x in cat if str(x.get("student_id")) == str(s_ampu)), None)
    ok = bool(entri) and "tadabbur" in entri and entri["tadabbur"] == "tadabbur-uji" \
        and entri["note"] == "note-uji"
    return ok, str(entri)


ok, det = dalam_tx("mudir", aksi_rpc)
cek("input_alquran_data: catatan memuat kunci tadabbur", ok, det)

sisa = c.execute("select count(*) from public.monthly_notes").fetchone()[0]
print(("SEMUA LULUS" if gagal == 0 else f"{gagal} GAGAL") +
      f" | test_t8b_tadabbur.py | monthly_notes baris akhir: {sisa}")
sys.exit(0 if gagal == 0 else 1)
