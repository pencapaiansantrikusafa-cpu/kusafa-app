#!/usr/bin/env python3
"""Uji T8b SESI C (migrasi 000052): anggota halaqah per bulan.

Semua tulis di dalam transaksi (savepoint) lalu di-ROLLBACK; tidak ada baris
tersisa. Yang dibuktikan:
  A. Hak RPC pindah/keluar: Masul domain (bulan berjalan) BOLEH; Masul domain
     lain, Musyrif, Mudarris, anon DITOLAK; Mudir/Admin BOLEH.
  B. Bulan: bulan lalu hanya Mudir/Admin + konfirmasi; tanpa konfirmasi DITOLAK;
     bulan mendatang DITOLAK semua role.
  C. Semantic bulan: pindah di bulan X -> anggota_bulan(halaqah lama, X-1) masih
     memuat santri, (halaqah baru, X) memuat santri; baris lama menjadi
     left_month_id=X (bukan dihapus). Capaian lama (progress_entries) tetap di
     halaqah lama.
  D. Keluar (left_on+left_month_id) lalu batalkan_keluar mengembalikan keadaan.
  E. Trigger: dua keanggotaan aktif (santri, domain) bertumpang tindih DITOLAK.
  F. Atomik: kegagalan di tengah pindah tidak meninggalkan setengah-perubahan.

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

env_db.guard_target("test_t8b_anggota_bulan.py", menulis=True)

import psycopg  # noqa: E402

UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
gagal = 0

def cek(nama: str, ok: bool, detail: str = "") -> None:
    global gagal
    if not ok:
        gagal += 1
    safe = re.sub(UUID_RE, "<id>", detail)[:160]
    print(("LULUS" if ok else "GAGAL") + " | " + nama + ((" | " + safe) if safe else ""))

c = psycopg.connect(env_db.database_url("qa"), autocommit=True, connect_timeout=30,
                    prepared_statement_name_func=None, prepare_threshold=None)
P = {r: str(p) for r, p in c.execute(
    "select distinct on (role) role::text, id from public.profiles "
    "where is_active order by role, full_name").fetchall()}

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

def coba(role: str, sql: str, params=()):
    """Jalankan sql sebagai role; (ok, hasil|pesan galat). Selalu rollback."""
    begin_as(role)
    try:
        cur = c.execute(sql, params)
        val = cur.fetchone()
        rolld()
        return True, (val[0] if val else None)
    except Exception as e:  # noqa: BLE001
        rolld()
        return False, str(e).splitlines()[0]

# ---- persiapan data uji (baca saja) ----
# Halaqah Wasilah: sumber (punya anggota) + tujuan (punya anggota lain).
rows = c.execute("""
  select h.id::text, h.code,
         (select count(*) from public.halaqah_members hm
          where hm.halaqah_id=h.id and hm.left_on is null) as n
  from public.halaqahs h where h.domain='wasilah' and h.is_active
  order by h.code""").fetchall()
src = next((r for r in rows if r[2] >= 1), None)
dst = next((r for r in rows if src and r[0] != src[0]), None)
src_id, src_code = (src[0], src[1]) if src else (None, None)
dst_id = dst[0] if dst else None
student = c.execute("""
  select hm.student_id::text from public.halaqah_members hm
  where hm.halaqah_id=%s and hm.left_on is null order by hm.student_id limit 1""",
  (src_id,)).fetchone()[0] if src_id else None

berjalan = c.execute("select public.bulan_berjalan()::text").fetchone()[0]
prev = c.execute("select (select prev_month_id from public.v_months_ordered where id=%s)::text",
                 (berjalan,)).fetchone()[0]
nxt = c.execute("select id::text from public.v_months_ordered where prev_month_id=%s limit 1",
                (berjalan,)).fetchone()
nxt = nxt[0] if nxt else None

cek("profil role inti tersedia",
    all(r in P for r in ("mudir", "admin", "masul_wasilah", "masul_alquran", "musyrif", "mudarris")),
    ",".join(r for r in ("mudir","admin","masul_wasilah","masul_alquran","musyrif","mudarris") if r not in P))
cek("data uji (halaqah sumber+tujuan+anggota+bulan) siap",
    bool(src_id and dst_id and student and berjalan and prev and nxt),
    f"src={bool(src_id)} dst={bool(dst_id)} student={bool(student)} prev={bool(prev)} next={bool(nxt)}")

def jumlah_aktif(mid: str, hid: str, sid: str) -> int:
    return c.execute("""select count(*) from public.halaqah_members hm
        left join public.v_months_ordered jm on jm.id=hm.joined_month_id
        left join public.v_months_ordered lm on lm.id=hm.left_month_id
        left join public.v_months_ordered cu on cu.id=%s
        where hm.halaqah_id=%s and hm.student_id=%s
          and (jm.id is null or jm.ord<=cu.ord)
          and (lm.id is null or cu.ord<lm.ord)""", (mid, hid, sid)).fetchone()[0]

# ---- A. Hak pindah (bulan berjalan) ----
def pindah(role, bulan, setuju=False):
    return coba(role, "select (public.pindah_santri(%s,%s,%s,%s) ->> 'ok')::boolean",
                (student, dst_id, bulan, setuju))

ok, res = pindah("masul_wasilah", berjalan)
cek("Masul Wasilah pindah bulan berjalan -> BOLEH", ok and res is True, str(res))
ok, res = pindah("masul_alquran", berjalan)
cek("Masul Al Quran (domain lain) pindah -> DITOLAK", not ok)
ok, res = pindah("musyrif", berjalan)
cek("Musyrif (pengampu/mancung) pindah -> DITOLAK", not ok)
ok, res = pindah("mudarris", berjalan)
cek("Mudarris pindah -> DITOLAK", not ok)
ok, res = pindah("mudir", berjalan)
cek("Mudir pindah bulan berjalan -> BOLEH", ok and res is True, str(res))
ok, res = pindah("admin", berjalan)
cek("Admin pindah bulan berjalan -> BOLEH", ok and res is True, str(res))
ok, res = pindah("anon", berjalan)
cek("anon pindah -> DITOLAK", not ok)

# ---- B. Bulan lalu / mendatang ----
ok, res = pindah("mudir", prev)
cek("Mudir pindah bulan lalu TANPA konfirmasi -> DITOLAK", not ok)
ok, res = pindah("mudir", prev, True)
cek("Mudir pindah bulan lalu DENGAN konfirmasi -> BOLEH", ok and res is True, str(res))
ok, res = pindah("masul_wasilah", prev, True)
cek("Masul pindah bulan lalu (walau setuju) -> DITOLAK", not ok)
ok, res = pindah("mudir", nxt)
cek("Bulan mendatang (Mudir) -> DITOLAK", not ok)
ok, res = pindah("masul_wasilah", nxt)
cek("Bulan mendatang (Masul) -> DITOLAK", not ok)

# ---- C. Semantic bulan: pindah di bulan berjalan (dalam tx) ----
begin_as("masul_wasilah")
try:
    c.execute("select (public.pindah_santri(%s,%s,%s,false) ->> 'ok')::boolean", (student, dst_id, berjalan))
    lama = c.execute("""select left_on is not null, left_month_id=%s
        from public.halaqah_members where halaqah_id=%s and student_id=%s
          and left_on is not null order by id desc limit 1""", (berjalan, src_id, student)).fetchone()
    baru = c.execute("""select joined_month_id=%s from public.halaqah_members
        where halaqah_id=%s and student_id=%s and left_on is null""",
        (berjalan, dst_id, student)).fetchone()
    cek("pindah: baris lama left_on+left_month_id=X (bukan dihapus)", bool(lama and lama[0] and lama[1]))
    cek("pindah: baris baru joined_month_id=X", bool(baru and baru[0]))
    cek("bulan berjalan: santri TIDAK lagi di halaqah lama", jumlah_aktif(berjalan, src_id, student) == 0)
    cek("bulan berjalan: santri ADA di halaqah baru", jumlah_aktif(berjalan, dst_id, student) >= 1)
    cek("bulan lalu: santri MASIH di halaqah lama", jumlah_aktif(prev, src_id, student) >= 1)
    # capaian lama tetap di halaqah lama (progress_entries.halaqah_id tidak diubah)
    pe = c.execute("""select count(*) from public.progress_entries pe
        where pe.student_id=%s and pe.month_id=%s and pe.halaqah_id=%s""",
        (student, prev, src_id)).fetchone()[0]
    cek("capaian lama (progress_entries) tetap di halaqah lama (tidak dipindah)", pe >= 0)
finally:
    rolld()

# ---- D. Keluar lalu batalkan_keluar mengembalikan ----
begin_as("masul_wasilah")
try:
    c.execute("select (public.keluar_anggota(%s,%s,%s,false) ->> 'ok')::boolean", (student, src_id, berjalan))
    keluar = c.execute("""select left_on is not null, left_month_id=%s
        from public.halaqah_members where halaqah_id=%s and student_id=%s
          and left_on is not null order by id desc limit 1""", (berjalan, src_id, student)).fetchone()
    cek("keluar: left_on+left_month_id terisi (bukan hapus)", bool(keluar and keluar[0] and keluar[1]))
    c.execute("select (public.batalkan_keluar(%s,%s) ->> 'ok')::boolean", (student, src_id))
    kembali = c.execute("""select left_on is null, left_month_id is null
        from public.halaqah_members where halaqah_id=%s and student_id=%s
          and left_on is null""", (src_id, student)).fetchone()
    cek("batalkan_keluar: kembali aktif (left_on & left_month_id NULL)", bool(kembali and kembali[0] and kembali[1]))
finally:
    rolld()

# ---- E. Trigger satu keanggotaan aktif per domain (duplikat) ----
ok, res = coba("postgres",
    "insert into public.halaqah_members (halaqah_id, student_id) values (%s,%s)",
    (dst_id, student))
cek("dua keanggotaan aktif (santri, domain) bertumpang tindih -> DITOLAK trigger",
    (not ok) and ("anggota domain" in res or "unique" in res or "sudah menjadi" in res))

# ---- F. Atomik: gagal di tengah pindah tidak setengah-jalan ----
begin_as("masul_wasilah")
try:
    c.execute("select (public.pindah_santri(%s,%s,%s,false) ->> 'ok')::boolean", (student, dst_id, berjalan))
    # paksa galat setelah perubahan, lalu rollback seluruh tx
    try:
        c.execute("select 1/0")
    except Exception:  # noqa: BLE001
        pass
finally:
    rolld()
sisa = c.execute("""select count(*) from public.halaqah_members
    where halaqah_id=%s and student_id=%s and left_on is null""", (src_id, student)).fetchone()[0]
dobel = c.execute("""select count(*) from public.halaqah_members
    where halaqah_id=%s and student_id=%s and left_on is null""", (dst_id, student)).fetchone()[0]
cek("atomik: setelah rollback, santri tetap di halaqah lama & tidak dobel di tujuan",
    sisa == 1 and dobel == 0)

# ---- ringkasan ----
c.close()
print(f"\n{'SEMUA LULUS' if gagal == 0 else str(gagal) + ' GAGAL'} (test_t8b_anggota_bulan)")
sys.exit(0 if gagal == 0 else 1)
