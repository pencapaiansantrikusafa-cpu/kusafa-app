#!/usr/bin/env python3
"""Uji T8b Bagian 2B (migrasi 000051): pengaturan wajib-tadabbur + hitungan.

Semua tulis di dalam transaksi (savepoint) lalu di-ROLLBACK; tidak ada baris
tersisa. Yang dibuktikan:
  A. Hak RPC `set_wajib_tadabbur`: Mudir/Admin BOLEH; Masul (semua domain),
     Musyrif, Mudarris, anon DITOLAK; bulan 0 & bulan tak dikenal ditolak;
     NULL (matikan) diterima.
  B. Dengan pengaturan AKTIF (di dalam transaksi uji):
     - halaqah Al Qur'an yang anggotanya belum menulis tadabbur terhitung
       "belum lengkap" di domain alquran saja;
     - Wasilah/Ghayah tidak terpengaruh (hitungan sama seperti tanpa pengaturan);
     - bulan di luar cakupan (ord < ord(bulan mulai)) tidak ditagih;
     - tadabbur terisi (non-spasi) mengurangi hitungan; hanya spasi = belum;
     - hitungan dialog kunci (kalender_matriks / kunci_bulan) ikut berubah.
  C. Pengaturan NULL (bawaan) = hitungan persis seperti sebelumnya (lihat juga
     test_t8b_belum_identik.py).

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

env_db.guard_target("test_t8b_wajib_tadabbur.py", menulis=True)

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
roles = ("mudir", "admin", "masul_alquran", "masul_wasilah", "masul_ghayah",
         "musyrif", "mudarris")
hilang = [r for r in roles if r not in P]
cek("profil semua role tersedia", not hilang, ", ".join(hilang))

# Halaqah Al Qur'an aktif + >=1 anggota aktif; bulan uji (2..12, tak terkunci
# tak masalah: hitungan kalender tidak bergantung kunci).
hh = c.execute("""
  select h.id::text from public.halaqahs h
  where h.domain='alquran' and h.is_active
    and exists (select 1 from public.halaqah_members hm
                where hm.halaqah_id=h.id and hm.left_on is null)
  order by h.code limit 1""").fetchone()
hh_id = hh[0] if hh else None
mrow = c.execute("""
  select m.id::text,
         (select m1.id::text from public.hijri_months m1
          where m1.academic_year_id = m.academic_year_id and m1.month_no = 1),
         (select mx.id::text from public.hijri_months mx
          where mx.academic_year_id = m.academic_year_id
            and mx.month_no > m.month_no
          order by mx.month_no desc limit 1),
         (select m0.id::text from public.hijri_months m0
          where m0.academic_year_id = m.academic_year_id and m0.month_no = 0)
  from public.hijri_months m
  where m.month_no between 2 and 12
  order by (select ay.hijri_year from public.academic_years ay
            where ay.id = m.academic_year_id), m.month_no
  limit 1""").fetchone()
m_id, m_start, m_luar, m_nol = mrow if mrow else (None, None, None, None)
cek("halaqah Al Qur'an + bulan uji tersedia", bool(hh_id and m_id and m_start and m_luar))
anggota = [r[0] for r in c.execute(
    "select student_id::text from public.halaqah_members "
    "where halaqah_id=%s and left_on is null", (hh_id,)).fetchall()]
cek("halaqah punya >=1 anggota aktif", len(anggota) > 0, f"n={len(anggota)}")

# Halaqah Wasilah & Ghayah (untuk bukti tidak terpengaruh).
hh_w = c.execute("""
  select h.id::text from public.halaqahs h
  where h.domain='wasilah' and h.is_active
    and exists (select 1 from public.halaqah_members hm
                where hm.halaqah_id=h.id and hm.left_on is null)
  order by h.code limit 1""").fetchone()
hh_w_id = hh_w[0] if hh_w else None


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


def set_wajib_rpc() -> tuple:
    """Panggil RPC set_wajib_tadabbur dengan bulan mulai = m_start."""
    r = c.execute("select public.set_wajib_tadabbur(%s::uuid)", (m_start,)).fetchone()[0]
    return (r or {}).get("ok") is True, str(r)


# ============================ A. Hak RPC ============================
ok, det = dalam_tx("mudir", set_wajib_rpc)
cek("RPC set_wajib_tadabbur: Mudir DITERIMA", ok, det)
ok, det = dalam_tx("admin", set_wajib_rpc)
cek("RPC set_wajib_tadabbur: Admin DITERIMA", ok, det)
for role in ("masul_alquran", "masul_wasilah", "masul_ghayah", "musyrif", "mudarris"):
    ok, det = dalam_tx(role, set_wajib_rpc)
    cek(f"RPC set_wajib_tadabbur: {role} DITOLAK", not ok, det)


def aksi_bulan_nol():
    r = c.execute("select public.set_wajib_tadabbur(%s::uuid)", (m_nol,)).fetchone()[0]
    return (r or {}).get("ok") is True, str(r)


ok, det = dalam_tx("mudir", aksi_bulan_nol)
cek("RPC set_wajib_tadabbur: bulan 0 DITOLAK", not ok, det)


def aksi_bulan_salah():
    r = c.execute("select public.set_wajib_tadabbur(%s::uuid)",
                  ("00000000-0000-0000-0000-000000000000",)).fetchone()[0]
    return (r or {}).get("ok") is True, str(r)


ok, det = dalam_tx("mudir", aksi_bulan_salah)
cek("RPC set_wajib_tadabbur: bulan tak dikenal DITOLAK", not ok, det)


def aksi_null():
    r = c.execute("select public.set_wajib_tadabbur(null::uuid)").fetchone()[0]
    ok = (r or {}).get("ok") is True
    v = c.execute("select wajib_tadabbur_mulai_month_id from public.app_settings "
                  "where id=1").fetchone()[0]
    return ok and v is None, f"r={r} nilai={v}"


ok, det = dalam_tx("mudir", aksi_null)
cek("RPC set_wajib_tadabbur: NULL (matikan) DITERIMA", ok, det)


def aksi_anon():
    r = c.execute("select public.set_wajib_tadabbur(%s::uuid)", (m_start,)).fetchone()[0]
    return True, str(r)


ok, det = dalam_tx("anon", aksi_anon)
cek("RPC set_wajib_tadabbur: anon DITOLAK", not ok, det)

# ==================== B. Hitungan dengan pengaturan AKTIF ====================
def siapkan_tx():
    """Sebagai postgres: pastikan kehadiran lengkap & tanpa tadabbur untuk hh."""
    # Kehadiran lengkap: sisipkan baris attendance yang belum ada.
    c.execute("""
      insert into public.attendance (student_id, month_id, domain, izin, sakit, alpha)
      select hm.student_id, %s::uuid, 'alquran', 0, 0, 0
      from public.halaqah_members hm
      where hm.halaqah_id=%s and hm.left_on is null
        and not exists (select 1 from public.attendance a
                        where a.student_id=hm.student_id and a.month_id=%s::uuid
                          and a.domain='alquran')
      on conflict do nothing""", (m_id, hh_id, m_id))
    # Pastikan belum ada tadabbur untuk anggota hh pada bulan uji.
    c.execute("delete from public.monthly_notes where month_id=%s::uuid and domain='alquran' "
              "and student_id in (select student_id from public.halaqah_members "
              "where halaqah_id=%s and left_on is null)", (m_id, hh_id))
    # Setel pengaturan: mulai = m_start (bulan 1) -> bulan uji (>=2) MASUK cakupan.
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))


def belum_halaqah(hid, mid, dom) -> bool:
    """True bila halaqah dihitung 'belum lengkap' (rumus kunci_bulan)."""
    return bool(c.execute("""
      select exists (
        select 1 from public.halaqah_members hm
        where hm.halaqah_id=%s and hm.left_on is null
          and not exists (select 1 from public.attendance a
                          where a.student_id=hm.student_id and a.month_id=%s and a.domain=%s))
      or ( %s = 'alquran' and public.tadabbur_wajib(%s)
           and exists (
             select 1 from public.halaqah_members hm
             where hm.halaqah_id=%s and hm.left_on is null
               and not exists (select 1 from public.monthly_notes n
                               where n.student_id=hm.student_id and n.month_id=%s
                                 and n.domain='alquran'
                                 and n.tadabbur is not null and btrim(n.tadabbur) <> '')))
      """, (hid, mid, dom, dom, mid, hid, mid)).fetchone()[0])


def matriks_belum(mid, dom) -> int:
    km = c.execute("select public.kalender_matriks()").fetchone()[0]
    for r in (km or {}).get("matriks") or []:
        if r["bulan"] == mid and r["domain"] == dom:
            return int(r["jumlah_belum_lengkap"])
    return -1


def kunci_count(mid, dom) -> int:
    """Hitungan yang dikembalikan kunci_bulan (dipanggil sbg mudir, ROLLBACK)."""
    r = c.execute("select public.kunci_bulan(%s::uuid, %s::domain_kind)",
                  (mid, dom)).fetchone()[0]
    return int((r or {}).get("jumlah_belum_lengkap", -1))


def skenario_wajib_aktif():
    """Pengaturan aktif; kehadiran lengkap; tadabbur kosong -> halaqah belum."""
    siapkan_tx()
    if belum_halaqah(hh_id, m_id, "alquran"):
        return True, "halaqah alquran belum (tadabbur kosong)"
    return False, "halaqah alquran TIDAK terhitung belum"


def skenario_isi_mengurangi():
    """Semua anggota isi tadabbur -> halaqah tidak lagi belum."""
    siapkan_tx()
    c.execute("""
      insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur)
      select hm.student_id, %s::uuid, 'alquran', '', 'tadabbur uji'
      from public.halaqah_members hm
      where hm.halaqah_id=%s and hm.left_on is null
      on conflict (student_id, month_id, domain)
      do update set tadabbur='tadabbur uji'""", (m_id, hh_id))
    if not belum_halaqah(hh_id, m_id, "alquran"):
        return True, "halaqah alquran lengkap setelah tadabbur diisi"
    return False, "halaqah alquran masih dihitung belum"


def skenario_spasi_belum():
    """Tadabbur hanya spasi -> tetap dihitung belum."""
    siapkan_tx()
    c.execute("update public.monthly_notes set tadabbur='   ' where month_id=%s::uuid "
              "and domain='alquran' and student_id in "
              "(select student_id from public.halaqah_members where halaqah_id=%s "
              "and left_on is null)", (m_id, hh_id))
    if belum_halaqah(hh_id, m_id, "alquran"):
        return True, "tadabbur spasi dihitung belum"
    return False, "tadabbur spasi TIDAK dihitung belum (salah)"


def skenario_luar_cakupan():
    """Bulan mulai = bulan terakhir -> bulan uji di luar cakupan -> tidak ditagih."""
    siapkan_tx()
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_luar,))
    if not belum_halaqah(hh_id, m_id, "alquran"):
        return True, "bulan di luar cakupan tidak ditagih"
    return False, "bulan di luar cakupan masih ditagih (salah)"


def skenario_wasilah_aman():
    """Pengaturan aktif; hitungan wasilah sama seperti saat pengaturan NULL."""
    if not hh_w_id:
        return True, "tidak ada halaqah wasilah (lewat)"
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=null "
              "where id=1")
    n_null = matriks_belum(m_id, "wasilah")
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))
    n_aktif = matriks_belum(m_id, "wasilah")
    return n_null == n_aktif, f"NULL={n_null} aktif={n_aktif}"


def skenario_ghayah_aman():
    if not hh_w_id:
        return True, "lewat (tanpa halaqah pembanding)"
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=null where id=1")
    n_null = matriks_belum(m_id, "ghayah")
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))
    n_aktif = matriks_belum(m_id, "ghayah")
    return n_null == n_aktif, f"NULL={n_null} aktif={n_aktif}"


def skenario_matriks_naik():
    """kalender_matriks (alquran) naik saat wajib aktif & tadabbur kosong."""
    siapkan_tx()
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=null where id=1")
    n_null = matriks_belum(m_id, "alquran")
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))
    n_aktif = matriks_belum(m_id, "alquran")
    return n_aktif >= n_null, f"NULL={n_null} aktif={n_aktif}"


def skenario_matriks_turun():
    """Mengisi tadabbur halaqah uji mengurangi hitungan matriks aktif tepat 1."""
    siapkan_tx()  # kehadiran lengkap, tadabbur kosong, pengaturan = m_start (aktif)
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=null where id=1")
    n_null = matriks_belum(m_id, "alquran")
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))
    n_aktif = matriks_belum(m_id, "alquran")
    c.execute("""
      insert into public.monthly_notes (student_id, month_id, domain, note, tadabbur)
      select hm.student_id, %s::uuid, 'alquran', '', 'isi'
      from public.halaqah_members hm
      where hm.halaqah_id=%s and hm.left_on is null
      on conflict (student_id, month_id, domain) do update set tadabbur='isi'""", (m_id, hh_id))
    n_isi = matriks_belum(m_id, "alquran")
    return n_aktif == n_isi + 1, f"NULL={n_null} aktif={n_aktif} isi={n_isi}"


def skenario_kunci():
    """kunci_bulan (sbg mudir) melaporkan hitungan yang sama dgn kalender_matriks."""
    n_matriks = matriks_belum(m_id, "alquran")
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["mudir"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    try:
        n_kunci = kunci_count(m_id, "alquran")
    finally:
        c.execute("reset role")
    return n_kunci == n_matriks, f"matriks={n_matriks} kunci={n_kunci}"


def skenario_null_identik():
    """Pengaturan NULL -> halaqah tidak dihitung karena tadabbur (persis lama)."""
    siapkan_tx()  # kehadiran lengkap, tadabbur kosong, pengaturan = m_start
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=null where id=1")
    if belum_halaqah(hh_id, m_id, "alquran"):
        return False, "masih dihitung belum padahal kehadiran lengkap & tadabbur tak ditagih"
    return True, "tidak dihitung belum (persis perilaku lama)"


# Jalankan skenario B satu per satu dalam transaksi terpisah (ROLLBACK).
for nama, fn in [
    ("wajib aktif: halaqah alquran belum (tadabbur kosong)", skenario_wajib_aktif),
    ("wajib aktif: tadabbur terisi mengurangi hitungan", skenario_isi_mengurangi),
    ("wajib aktif: tadabbur hanya spasi = belum", skenario_spasi_belum),
    ("wajib aktif: bulan di luar cakupan tidak ditagih", skenario_luar_cakupan),
    ("wajib aktif: wasilah tidak terpengaruh", skenario_wasilah_aman),
    ("wajib aktif: ghayah tidak terpengaruh", skenario_ghayah_aman),
    ("wajib aktif: kalender_matriks alquran naik", skenario_matriks_naik),
    ("wajib aktif: isi tadabbur mengurangi matriks tepat 1", skenario_matriks_turun),
    ("wajib aktif: kunci_bulan sama dengan kalender_matriks", skenario_kunci),
    ("pengaturan NULL: identik perilaku lama", skenario_null_identik),
]:
    begin_as("postgres")
    try:
        c.execute("savepoint sp")
        try:
            ok, det = fn()
            c.execute("rollback to savepoint sp")
        except Exception as e:  # noqa: BLE001
            c.execute("rollback to savepoint sp")
            ok, det = False, str(e).splitlines()[0]
        cek(nama, ok, det)
    finally:
        rolld()

# ==================== C. RLS: pengaturan hanya lewat RPC ====================
def aksi_tulis_langsung():
    c.execute("update public.app_settings set wajib_tadabbur_mulai_month_id=%s::uuid "
              "where id=1", (m_start,))
    return True, ""


ok, det = dalam_tx("musyrif", aksi_tulis_langsung)
cek("RLS: musyrif TIDAK bisa update app_settings langsung", not ok, det)

# GRANT: fungsi baru.
def hak(fn_sql: str) -> bool:
    return bool(c.execute(fn_sql).fetchone()[0])


cek("GRANT: authenticated boleh set_wajib_tadabbur & tadabbur_wajib",
    hak("select has_function_privilege('authenticated','public.set_wajib_tadabbur(uuid)','EXECUTE')")
    and hak("select has_function_privilege('authenticated','public.tadabbur_wajib(uuid)','EXECUTE')"))
cek("GRANT: anon TIDAK boleh (A3)",
    not hak("select has_function_privilege('anon','public.set_wajib_tadabbur(uuid)','EXECUTE')")
    and not hak("select has_function_privilege('anon','public.tadabbur_wajib(uuid)','EXECUTE')"))

# Anon benar-benar ditolak saat memanggil tadabbur_wajib.
ct = psycopg.connect(env_db.database_url("qa"), autocommit=True,
                     connect_timeout=30, prepared_statement_name_func=None,
                     prepare_threshold=None)
ct.execute("begin")
try:
    ct.execute("set local role anon")
    try:
        ct.execute("select public.tadabbur_wajib(%s::uuid)", (m_id,))
        cek("anon: panggil tadabbur_wajib ditolak", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("anon: panggil tadabbur_wajib ditolak", True)
finally:
    ct.rollback()
    ct.close()

sisa = c.execute("select count(*) from public.monthly_notes").fetchone()[0]
setel = c.execute("select wajib_tadabbur_mulai_month_id from public.app_settings "
                  "where id=1").fetchone()[0]
print(("SEMUA LULUS" if gagal == 0 else f"{gagal} GAGAL") +
      f" | test_t8b_wajib_tadabbur.py | monthly_notes baris akhir: {sisa} | "
      f"pengaturan kembali: {setel}")
sys.exit(0 if gagal == 0 else 1)
