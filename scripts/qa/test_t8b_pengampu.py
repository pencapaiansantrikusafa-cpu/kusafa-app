#!/usr/bin/env python3
"""Uji T8b SESI D (migrasi 000053): pengampu per mapel, hari/sesi, halaqah.

Semua tulis di dalam transaksi lalu di-ROLLBACK; tidak ada baris tersisa.
Yang dibuktikan:
  A. Hak RPC pengampu (tetap/hentikan): Masul domain BOLEH; Masul domain lain,
     pengampu, Musyrif, Mudarris, anon DITOLAK; Mudir/Admin BOLEH.
  B. Pengampu utama + pendamping; hari/sesi boleh NULL (semua domain),
     nilai tidak valid ditolak.
  C. Ganti pengampu utama: baris lama is_active=false (riwayat, bukan DELETE),
     pengusul mapel ikut pengampu utama yang baru.
  D. Mapel tidak aktif pada bulan berjalan DITOLAK (atomik: tanpa sisa).
  E. RPC buat/ubah halaqah: hanya Masul domain + Mudir/Admin; nonaktif
     (is_active=false), tanpa DELETE.
  F. Audit change_log untuk halaqahs/halaqah_teachers (baris lama tidak diubah).
  G. Akses input pengampu tetap (teaches_halaqah_subject) mengikuti is_active.

Hanya QA (guard_target). Tidak mencetak UUID panjang / data pribadi santri.
"""
from __future__ import annotations

import pathlib
import re
import sys

_here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_here))
sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402

env_db.guard_target("test_t8b_pengampu.py", menulis=True)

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
berjalan = c.execute("select public.bulan_berjalan()::text").fetchone()[0]
# Halaqah Wasilah aktif dengan pengampu UTAMA yang TEPAT 1 baris utama dan
# mapelnya (subject) masih aktif bulan berjalan -> ganti utama menonaktifkan
# baris lama dan pengusul mapel ikut utama baru.
hlq = c.execute("""
  select h.id::text, h.code, ht.profile_id::text, ht.subject_id::text
  from public.halaqahs h
  join public.halaqah_teachers ht
    on ht.halaqah_id = h.id and ht.teacher_role = 'utama' and ht.is_active
  where h.domain = 'wasilah' and h.is_active
    and exists (select 1 from public.halaqah_mapel_aktif(h.id, %s) mp
                where mp.subject_id = ht.subject_id)
    and (select count(*) from public.halaqah_teachers ht2
         where ht2.halaqah_id = h.id and ht2.profile_id = ht.profile_id
           and ht2.teacher_role = 'utama' and ht2.is_active) = 1
  order by h.code limit 1""", (berjalan,)).fetchone()
(hlq_id, hlq_code, pengu_lama, subj_lama) = hlq if hlq else (None, None, None, None)
P["pengampu"] = pengu_lama

# Mapel aktif bulan berjalan untuk halaqah itu; dan mapel yang TIDAK aktif.
subj_aktif = c.execute("""
  select m.subject_id::text from public.halaqah_mapel_aktif(%s, %s) m
  order by m.sort_order limit 1""", (hlq_id, berjalan)).fetchone() if hlq_id else None
subj_aktif = subj_aktif[0] if subj_aktif else None
subj_mati = c.execute("""
  select s.id::text from public.subjects s
  where s.is_active and s.id not in (
    select mp.subject_id from public.halaqah_mapel_aktif(%s, %s) mp)
  order by s.name limit 1""", (hlq_id, berjalan)).fetchone() if hlq_id else None
subj_mati = subj_mati[0] if subj_mati else None

# Pengampu CALON (profil aktif, belum jadi pengampu di halaqah ini).
pengu_baru = c.execute("""
  select p.id::text from public.profiles p
  where p.is_active and p.id not in (
    select profile_id from public.halaqah_teachers where halaqah_id = %s)
  order by p.full_name limit 1""", (hlq_id,)).fetchone() if hlq_id else None
pengu_baru = pengu_baru[0] if pengu_baru else None

# Halaqah Wasilah kedua (untuk uji Masul domain lain / buat halaqah unik).
hlq2 = c.execute("""
  select h.id::text from public.halaqahs h
  where h.domain='wasilah' and h.is_active and h.id <> %s
  order by h.code limit 1""", (hlq_id,)).fetchone() if hlq_id else None
hlq2_id = hlq2[0] if hlq2 else None
tahun = c.execute("select academic_year_id::text from public.halaqahs where id=%s",
                  (hlq_id,)).fetchone()[0] if hlq_id else None
kode_baru = "UJI-" + berjalan[:4]  # kode uji (di-rollback, tak tersisa)

cek("profil role inti tersedia",
    all(r in P for r in ("mudir", "admin", "masul_wasilah", "masul_alquran",
                         "musyrif", "mudarris")),
    ",".join(r for r in ("mudir","admin","masul_wasilah","masul_alquran",
                          "musyrif","mudarris") if r not in P))
cek("data uji (halaqah wasilah + pengampu utama + mapel berjalan + calon) siap",
    bool(hlq_id and subj_aktif and pengu_baru and berjalan and tahun),
    f"hlq={hlq_code} mapel={bool(subj_aktif)} calon={bool(pengu_baru)} "
    f"mapel_mati={bool(subj_mati)} hlq2={bool(hlq2_id)}")

# ---- A. Hak RPC tetap/hentikan pengampu ----
def tetap(role, pengampu, subject, peran, hari=None, sesi=None):
    return coba(role, "select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
                (hlq_id, pengampu, subject, peran, hari, sesi))

ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping")
cek("A1 Masul Wasilah tetap pengampu -> BOLEH", ok and res is True, str(res))
ok, res = tetap("masul_alquran", pengu_baru, subj_aktif, "pendamping")
cek("A2 Masul Al Quran (domain lain) tetap -> DITOLAK", not ok, str(res))
ok, res = tetap("pengampu", pengu_baru, subj_aktif, "pendamping")
cek("A3 pengampu sendiri tetap -> DITOLAK", not ok, str(res))
ok, res = tetap("musyrif", pengu_baru, subj_aktif, "pendamping")
cek("A4 Musyrif tetap -> DITOLAK", not ok, str(res))
ok, res = tetap("mudarris", pengu_baru, subj_aktif, "pendamping")
cek("A5 Mudarris tetap -> DITOLAK", not ok, str(res))
ok, res = tetap("mudir", pengu_baru, subj_aktif, "pendamping")
cek("A6 Mudir tetap pengampu -> BOLEH", ok and res is True, str(res))
ok, res = tetap("admin", pengu_baru, subj_aktif, "pendamping")
cek("A7 Admin tetap pengampu -> BOLEH", ok and res is True, str(res))
ok, res = tetap("anon", pengu_baru, subj_aktif, "pendamping")
cek("A8 anon tetap -> DITOLAK", not ok, str(res))

# ---- B. Utama + pendamping, hari/sesi opsional ----
def baris_pengampu(pengampu, peran):
    c.execute("reset role")
    return c.execute("""select schedule_days, kbm_session, is_active
        from public.halaqah_teachers
        where halaqah_id=%s and profile_id=%s and teacher_role=%s""",
        (hlq_id, pengampu, peran)).fetchone()

begin_as("masul_wasilah")
try:
    c.execute("select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "utama", "Senin", 2))
    r = baris_pengampu(pengu_baru, "utama")
    cek("B1 pengampu utama: hari/sesi tersimpan, is_active=true",
        r is not None and r[0] == "Senin" and r[1] == 2 and r[2] is True, str(r))
    c.execute("select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "pendamping", None, None))
    r = baris_pengampu(pengu_baru, "pendamping")
    cek("B2 pendamping: hari/sesi NULL diterima, is_active=true",
        r is not None and r[0] is None and r[1] is None and r[2] is True, str(r))
finally:
    rolld()

ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping", "   ", None)
cek("B3 hari spasi saja -> DITOLAK", not ok, str(res))
ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping", "", None)
cek("B4 hari string kosong -> DITOLAK", not ok, str(res))
ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping", None, 4)
cek("B5 sesi 4 -> DITOLAK", not ok, str(res))
ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping", None, 0)
cek("B6 sesi 0 -> DITOLAK", not ok, str(res))
ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "pendamping", "Kamis", 3)
cek("B7 sesi 3 (batas atas) + hari -> BOLEH", ok and res is True, str(res))
ok, res = tetap("masul_wasilah", pengu_baru, subj_aktif, "ketua", None, None)
cek("B8 peran bukan utama/pendamping ('ketua') -> DITOLAK", not ok, str(res))

# ---- C. Ganti pengampu utama: riwayat + pengusul ikut ----
begin_as("masul_wasilah")
try:
    c.execute("select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_lama, "utama", None, None))
    rl = baris_pengampu(pengu_lama, "utama")
    rb = baris_pengampu(pengu_baru, "utama")
    cek("C1 ganti utama: baris lama is_active=false (riwayat, bukan DELETE)",
        rl is not None and rl[2] is False, str(rl))
    cek("C2 ganti utama: baris baru is_active=true",
        rb is not None and rb[2] is True, str(rb))
    # pengusul (helper pengampu_utama_halaqah) ikut utama baru.
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pengu_lama,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    u_lama = c.execute("select public.pengampu_utama_halaqah(%s)",
                       (hlq_id,)).fetchone()[0]
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pengu_baru,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    u_baru = c.execute("select public.pengampu_utama_halaqah(%s)",
                       (hlq_id,)).fetchone()[0]
    cek("C3 pengusul: pengampu lama TIDAK lagi utama",
        u_lama is False, f"utama_lama={u_lama}")
    cek("C4 pengusul: pengampu baru jadi utama",
        u_baru is True, f"utama_baru={u_baru}")
    # usul_mapel_halaqah (pemakai helper) ditolak untuk pengampu lama.
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pengu_lama,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    try:
        c.execute("select public.usul_mapel_halaqah(%s,%s,%s)",
                  (hlq_id, berjalan, []))
        usul_lama = "BOLEH"
    except Exception as e:  # noqa: BLE001
        usul_lama = str(e).splitlines()[0]
    cek("C5 usul_mapel: pengampu lama DITOLAK (bukan utama)",
        "Hanya pengampu utama" in usul_lama, usul_lama)
finally:
    rolld()

# ---- D. Mapel tidak aktif + atomik ----
n_sebelum = c.execute("select count(*) from public.halaqah_teachers where halaqah_id=%s",
                      (hlq_id,)).fetchone()[0]
ok, res = tetap("masul_wasilah", pengu_baru, subj_mati, "utama")
cek("D1 mapel tidak aktif pada bulan berjalan -> DITOLAK",
    not ok and "tidak aktif" in str(res), str(res))
n_sesudah = c.execute("select count(*) from public.halaqah_teachers where halaqah_id=%s",
                      (hlq_id,)).fetchone()[0]
cek("D2 atomik: kegagalan tidak meninggalkan baris baru",
    n_sebelum == n_sesudah, f"{n_sebelum} -> {n_sesudah}")

# ---- E. RPC buat/ubah halaqah ----
def buat(role, domain, kode, nama="Halaqah Uji D", kategori=None):
    return coba(role, "select (public.buat_halaqah(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
                (tahun, domain, kode, nama, kategori, None))

ok, res = buat("masul_wasilah", "wasilah", kode_baru)
cek("E1 Masul Wasilah buat halaqah -> BOLEH", ok and res is True, str(res))
ok, res = buat("masul_alquran", "wasilah", kode_baru + "Q")
cek("E2 Masul Al Quran buat halaqah Wasilah -> DITOLAK", not ok, str(res))
ok, res = buat("musyrif", "wasilah", kode_baru + "M")
cek("E3 Musyrif buat halaqah -> DITOLAK", not ok, str(res))
ok, res = buat("mudarris", "wasilah", kode_baru + "R")
cek("E4 Mudarris buat halaqah -> DITOLAK", not ok, str(res))
ok, res = buat("anon", "wasilah", kode_baru + "A")
cek("E5 anon buat halaqah -> DITOLAK", not ok, str(res))
ok, res = buat("mudir", "wasilah", kode_baru + "D")
cek("E6 Mudir buat halaqah -> BOLEH", ok and res is True, str(res))
ok, res = buat("admin", "wasilah", kode_baru + "N")
cek("E7 Admin buat halaqah -> BOLEH", ok and res is True, str(res))
begin_as("mudir")
try:
    r_dup = c.execute("select (public.buat_halaqah(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
                      (tahun, "wasilah", kode_baru + "U1", "Uji", None, None)).fetchone()[0]
    try:
        c.execute("select (public.buat_halaqah(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
                  (tahun, "wasilah", kode_baru + "U1", "Uji", None, None))
        dup = "BOLEH"
    except Exception as e:  # noqa: BLE001
        dup = str(e).splitlines()[0]
    cek("E8 kode duplikat (transaksi sama) -> DITOLAK",
        r_dup is True and "sudah ada" in dup, dup)
finally:
    rolld()
ok, res = buat("mudir", "wasilah", kode_baru + "K", kategori="Campur")
cek("E9 kategori tidak valid -> DITOLAK", not ok, str(res))
ok, res = coba("mudir", "select (public.buat_halaqah(%s,%s,%s,%s) ->> 'ok')::boolean",
               (None, "wasilah", kode_baru + "T", "Tanpa tahun"))
cek("E10 tahun kosong -> DITOLAK", not ok, str(res))

# ubah_halaqah: nonaktif (is_active=false), tanpa DELETE.
def ubah(role, hid, is_active):
    return coba(role, "select (public.ubah_halaqah(%s,null,null,null,%s) ->> 'ok')::boolean",
                (hid, is_active))

begin_as("mudir")
try:
    r_off = c.execute("select (public.ubah_halaqah(%s,null,null,null,false) ->> 'ok')::boolean",
                      (hlq2_id,)).fetchone()[0]
    c.execute("reset role")
    act = c.execute("select is_active from public.halaqahs where id=%s",
                    (hlq2_id,)).fetchone()[0] if hlq2_id else None
    cek("E11 Mudir ubah halaqah nonaktif -> BOLEH", r_off is True, str(r_off))
    cek("E12 nonaktif tersimpan (is_active=false)", act is False,
        f"wasilah2 is_active={act}")
finally:
    rolld()
ok, res = ubah("masul_wasilah", hlq2_id, True)
cek("E13 Masul Wasilah ubah halaqah domainnya -> BOLEH", ok and res is True, str(res))
ok, res = ubah("masul_alquran", hlq2_id, False)
cek("E14 Masul Al Quran ubah halaqah Wasilah -> DITOLAK", not ok, str(res))
ok, res = ubah("pengampu", hlq2_id, False)
cek("E15 pengampu ubah halaqah -> DITOLAK", not ok, str(res))
ok, res = ubah("musyrif", hlq2_id, False)
cek("E16 Musyrif ubah halaqah -> DITOLAK", not ok, str(res))
ok, res = ubah("anon", hlq2_id, False)
cek("E17 anon ubah halaqah -> DITOLAK", not ok, str(res))

# ---- F. Audit change_log (baris lama tidak diubah) ----
def n_log(tabel: str, aksi: str, kunci_halaqah: str | None = None) -> int:
    c.execute("reset role")
    if kunci_halaqah is None:
        return c.execute("select count(*) from public.change_log "
                         "where tabel=%s and aksi=%s", (tabel, aksi)).fetchone()[0]
    return c.execute("""select count(*) from public.change_log
        where tabel=%s and aksi=%s and (kunci->>'halaqah_id')=%s""",
        (tabel, aksi, kunci_halaqah)).fetchone()[0]

begin_as("masul_wasilah")
try:
    # catat_perubahan_halaqah memakai kunci {'id': ...} untuk halaqah_teachers,
    # jadi hitung perubahan tanpa filter kunci (kunci tidak memuat halaqah_id).
    n0 = n_log("halaqah_teachers", "insert")
    c.execute("select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "pendamping", None, None))
    n1 = n_log("halaqah_teachers", "insert")
    cek("F1 audit halaqah_teachers: INSERT tercatat di change_log",
        n1 > n0, f"{n0} -> {n1}")
    n0u = n_log("halaqah_teachers", "update")
    c.execute("select (public.hentikan_pengampu(%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "pendamping"))
    n1u = n_log("halaqah_teachers", "update")
    cek("F2 audit halaqah_teachers: UPDATE (hentikan) tercatat",
        n1u > n0u, f"{n0u} -> {n1u}")
finally:
    rolld()

begin_as("mudir")
try:
    n0h = n_log("halaqahs", "insert", None)
    c.execute("select (public.buat_halaqah(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (tahun, "wasilah", kode_baru + "F", "Halaqah Uji F", None, None))
    n1h = n_log("halaqahs", "insert", None)
    cek("F3 audit halaqahs: INSERT tercatat", n1h > n0h, f"{n0h} -> {n1h}")
    n0u = n_log("halaqahs", "update", None)
    c.execute("select (public.ubah_halaqah(%s,null,null,null,false) ->> 'ok')::boolean",
              (hlq2_id,))
    n1u = n_log("halaqahs", "update", None)
    cek("F4 audit halaqahs: UPDATE tercatat", n1u > n0u, f"{n0u} -> {n1u}")
finally:
    rolld()

# ---- G. Akses input pengampu tetap (mengikuti is_active) ----
begin_as("masul_wasilah")
try:
    c.execute("select (public.tetap_pengampu(%s,%s,%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "utama", None, None))
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pengu_baru,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    a1 = c.execute("select public.teaches_halaqah_subject(%s,%s)",
                   (hlq_id, subj_aktif)).fetchone()[0]
    cek("G1 akses input pengampu aktif: teaches = true", a1 is True, f"teaches={a1}")
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P["masul_wasilah"],))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    c.execute("select (public.hentikan_pengampu(%s,%s,%s,%s) ->> 'ok')::boolean",
              (hlq_id, pengu_baru, subj_aktif, "utama"))
    c.execute("reset role")
    c.execute("set local role authenticated")
    c.execute("select set_config('request.jwt.claim.sub',%s,true)", (pengu_baru,))
    c.execute("select set_config('request.jwt.claim.role','authenticated',true)")
    a2 = c.execute("select public.teaches_halaqah_subject(%s,%s)",
                   (hlq_id, subj_aktif)).fetchone()[0]
    cek("G2 setelah hentikan: teaches = false (akses input ikut nonaktif)",
        a2 is False, f"teaches={a2}")
finally:
    rolld()

# ---- penutup ----
print()
print(f"SELESAI: {gagal} gagal" if gagal else "SELESAI: semua lulus")
sys.exit(1 if gagal else 0)


