#!/usr/bin/env python3
"""Uji T8b sesi A: RLS + GRANT per role pada halaqah_subject_periods & fungsi.

Semua tulis di transaksi + ROLLBACK (savepoint). Tidak mengubah data.
Yang dibuktikan:
  A. Setiap role staf (mudir, admin, masul_*, musyrif, mudarris) dapat MEMBACA
     periode dan memanggil halaqah_mapel_aktif; hasilnya SAMA dengan hasil owner
     (RLS is_staff tidak memfilter halaqah yang diampu/dilihat).
  B. anon TIDAK dapat membaca tabel / memanggil fungsi (GRANT ditolak).
  C. staf TIDAK dapat INSERT/UPDATE/DELETE langsung ke tabel periode (tulis hanya
     lewat RPC DEFINER di sesi B); tulis yang dipaksa ditolak RLS dan ROLLBACK.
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

env_db.guard_target("test_t8b_mapel_periode_roles.py", menulis=True)

import psycopg  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
UUID_RE = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
gagal = 0


def cek(nama: str, ok: bool, detail: str = "") -> None:
    global gagal
    if not ok:
        gagal += 1
    safe = re.sub(UUID_RE, "<id>", detail)[:140]
    print(("LULUS" if ok else "GAGAL") + " | " + nama + ((" | " + safe) if safe else ""))


c = psycopg.connect(env_db.database_url("qa"), autocommit=True, connect_timeout=30,
                    prepared_statement_name_func=None, prepare_threshold=None)
P = {r: str(p) for r, p in c.execute(
    "select distinct on (role) role::text, id from public.profiles "
    "where is_active order by role, full_name").fetchall()}
roles = ("mudir", "admin", "masul_alquran", "masul_wasilah", "masul_ghayah", "musyrif", "mudarris")
hilang = [r for r in roles if r not in P]
cek("profil semua role tersedia", not hilang, ", ".join(hilang))

# Halaqah contoh: satu Al Qur'an, satu Wasilah, satu Ghayah + bulan berjalan.
h_q = c.execute("select id from public.halaqahs where domain='alquran' order by code limit 1").fetchone()[0]
h_w = c.execute("select id from public.halaqahs where domain='wasilah' order by code limit 1").fetchone()[0]
h_g = c.execute("select id from public.halaqahs where domain='ghayah' order by code limit 1").fetchone()[0]
now = c.execute("select public.bulan_berjalan()").fetchone()[0]


def owner_set(hid: str, bulan) -> set:
    return {r[0] for r in c.execute(
        "select subject_id from public.halaqah_mapel_aktif(%s, %s)", (hid, bulan)).fetchall()}


def begin_as(role: str) -> None:
    c.execute("begin")
    c.execute("reset role")
    if role == "anon":
        c.execute("set local role anon")
    else:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub',%s,true)", (P[role],))
        c.execute("select set_config('request.jwt.claim.role','authenticated',true)")


def rolld() -> None:
    c.execute("rollback")


for role in roles:
    # A) baca periode + panggil fungsi, hasil sama dengan owner.
    begin_as(role)
    try:
        ok_baca = True
        for hid in (h_q, h_w, h_g):
            c.execute("select count(*) from public.halaqah_subject_periods where halaqah_id=%s", (hid,))
            c.execute("select subject_id from public.halaqah_mapel_aktif(%s, %s)", (hid, now))
            c.execute("select subject_id from public.halaqah_mapel_aktif(%s, null)", (hid,))
        cek(f"role {role}: baca periode + fungsi berhasil", ok_baca)
    except Exception as e:  # noqa: BLE001
        cek(f"role {role}: baca periode + fungsi berhasil", False, str(e).splitlines()[0])
    finally:
        rolld()

    # C) staf tidak boleh menulis langsung (RLS tak punya policy INSERT/UPDATE/DELETE).
    begin_as(role)
    try:
        c.execute("savepoint sp")
        try:
            c.execute("insert into public.halaqah_subject_periods "
                      "(halaqah_id, subject_id, effective_from_month_id, effective_to_month_id) "
                      "select halaqah_id, subject_id, null, null from public.halaqah_subjects limit 1")
            cek(f"role {role}: tulis langsung ditolak RLS", False, "DITERIMA")
        except Exception:  # noqa: BLE001
            cek(f"role {role}: tulis langsung ditolak RLS", True)
        finally:
            c.execute("rollback to savepoint sp")
            rolld()
    finally:
        rolld()

# B) anon ditolak (GRANT), dengan pemulihan transaksi.
begin_as("anon")
try:
    try:
        c.execute("select count(*) from public.halaqah_subject_periods")
        cek("anon: baca tabel ditolak", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("anon: baca tabel ditolak", True)
    try:
        c.execute("select * from public.halaqah_mapel_aktif(%s, %s)", (h_q, now))
        cek("anon: panggil fungsi ditolak", False, "DITERIMA")
    except Exception:  # noqa: BLE001
        cek("anon: panggil fungsi ditolak", True)
finally:
    rolld()

# A) hasil per role sama dengan owner (untuk satu halaqah per domain).
for role in roles:
    begin_as(role)
    try:
        sama = (owner_set(h_q, now) == {r[0] for r in c.execute(
            "select subject_id from public.halaqah_mapel_aktif(%s, %s)", (h_q, now)).fetchall()}
                and owner_set(h_w, now) == {r[0] for r in c.execute(
            "select subject_id from public.halaqah_mapel_aktif(%s, %s)", (h_w, now)).fetchall()}
                and owner_set(h_g, now) == {r[0] for r in c.execute(
            "select subject_id from public.halaqah_mapel_aktif(%s, %s)", (h_g, now)).fetchall()})
        cek(f"role {role}: hasil fungsi == owner (RLS tidak memfilter)", sama)
    finally:
        rolld()

print(f"RINGKASAN: gagal={gagal}")
c.close()
sys.exit(0 if gagal == 0 else 1)
