"""Uji T7d [1/2]: target Al Qur'an SATU PAKET per santri (RPC + matriks baca).

Satu transaksi + ROLLBACK (tidak ada data berubah). Semua aksi lewat RPC.
Diuji:
  1. ajukan_target_paket: satu paket 3 bidang (Tilawah/Tahfidz/Kitabah), satu pengajuan_id.
  2. ATOMIK: minimal satu bidang; bidang kosong TIDAK membuat baris (bukan nol).
  3. Pengampu -> diajukan; Masul Al Quran/Mudir/Admin -> langsung disetujui.
  4. setujui_paket; tolak_paket (alasan wajib); batalkan_paket (hanya pengaju, diajukan).
  5. Paket baru dari pengaju menggantikan paket masih diajukan (lama -> dibatalkan).
  6. ajukan_target_massal_alquran_paket: satu paket per santri; kecualikan santri tertentu.
  7. setujui_semua_alquran_halaqah: semua paket menunggu halaqah itu.
  8. target_paket_matriks: satu baris per santri; nilai berlaku + menunggu + status + pengaju.
  9. Hak per role: pengampu hanya santri halaqahnya; masul domain lain ditolak.
 10. Bulan lewat hanya Mudir/Admin + konfirmasi.

Pakai: perl -e 'alarm 120; exec @ARGV' -- python3 scripts/qa/test_t7d_paket_alquran.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t7d_paket_alquran.py', menulis=True)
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

import json
import pathlib
import time

import psycopg

OUT = pathlib.Path("qa-output/t7d_paket_alquran.json")
LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []


def catat(nama: str, ok: bool, **info) -> None:
    global LULUS
    RINCIAN.append({"uji": nama, "ok": ok, **info})
    if ok:
        LULUS += 1
    else:
        GAGAL.append(nama)


def env_local() -> dict[str, str]:
    env = {}
    for line in (pathlib.Path(env_db.env_path_override()) if env_db.env_path_override() else pathlib.Path(".env.local")).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main() -> int:  # noqa: C901
    conn = psycopg.connect(env_db.ambil_env(env_local(), "DATABASE_URL"), autocommit=False, connect_timeout=30)
    c = conn.cursor()
    P: dict[str, str] = {}
    for role, pid in c.execute(
        "select role, id from public.profiles where is_active order by full_name").fetchall():
        P.setdefault(role, pid)

    def jadi(role: str) -> None:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(P[role]),))
        c.execute("select set_config('request.jwt.claim.role','authenticated', true)")

    def sebagai(pid: str) -> None:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(pid),))
        c.execute("select set_config('request.jwt.claim.role','authenticated', true)")

    def reset() -> None:
        c.execute("reset role")
        c.execute("select set_config('request.jwt.claim.sub','',true)")

    # halaqah Al Qur'an yang punya pengampu (musyrif) aktif + anggota
    halaqah, guru = c.execute(
        """select h.id, ht.profile_id from public.halaqahs h
           join public.halaqah_teachers ht on ht.halaqah_id = h.id
           join public.profiles p on p.id = ht.profile_id and p.role = 'musyrif' and p.is_active
           where h.domain = 'alquran' and h.is_active
             and exists (select 1 from public.halaqah_members m
                         where m.halaqah_id = h.id and m.left_on is null)
           order by h.code limit 1""").fetchone()
    bulan = c.execute("select id from public.v_months_ordered where month_no = 7").fetchone()[0]
    santri, santri2 = [r[0] for r in c.execute(
        "select student_id from public.halaqah_members where halaqah_id = %s and left_on is null "
        "order by student_id limit 2", (halaqah,)).fetchall()]
    n_anggota = c.execute(
        "select count(*) from public.halaqah_members where halaqah_id = %s and left_on is null",
        (halaqah,)).fetchone()[0]

    def n_baris(paket: str) -> int:
        return c.execute("select count(*) from public.targets where pengajuan_id = %s",
                         (paket,)).fetchone()[0]

    def ajukan(args: tuple) -> tuple[bool, object, str]:
        c.execute("savepoint coba")
        try:
            c.execute("select public.ajukan_target_paket(%s,%s,%s,%s,%s,%s)", args)
            res = c.fetchone()[0]
            c.execute("release savepoint coba")
            return True, res, ""
        except Exception as e:  # noqa: BLE001
            c.execute("rollback to savepoint coba")
            return False, None, str(e).splitlines()[0]

    # Semua aksi berada di bawah SATU savepoint luar; hanya di-rollback di akhir.
    c.execute("savepoint luar")

    # ==== 1-2. ajukan paket oleh pengampu -> diajukan, 3 bidang, satu pengajuan_id
    sebagai(guru)
    _, res, _ = ajukan((santri, bulan, 5, 3, 2, False))
    ids = c.execute("select pengajuan_id from public.targets where student_id = %s "
                    "and effective_month_id = %s and status = 'diajukan'", (santri, bulan)).fetchall()
    pid = res["pengajuan_id"]
    catat("1. Pengampu ajukan paket 3 bidang -> diajukan", res["status"] == "diajukan"
          and res["jumlah_bidang"] == 3 and len(set(str(i[0]) for i in ids)) == 1,
          status=res["status"], bidang=res["jumlah_bidang"], pengajuan_sama=len(set(str(i[0]) for i in ids)))
    catat("2a. ATOMIK: satu paket_id untuk 3 baris", n_baris(pid) == 3, baris=n_baris(pid))
    # minimal satu bidang
    ok_min, _, pesan_min = ajukan((santri, bulan, None, None, None, False))
    catat("2b. Minimal satu bidang (kosong ditolak)", not ok_min, pesan=pesan_min[:50])
    # bidang kosong tidak membuat baris (bukan nol)
    _, res_k, _ = ajukan((santri, bulan, None, 4, None, False))
    kolom = c.execute("select subject_id, amount from public.targets where pengajuan_id = %s",
                      (res_k["pengajuan_id"],)).fetchall()
    catat("2c. Bidang kosong tidak membuat baris (bukan nol)",
          res_k["jumlah_bidang"] == 1 and len(kolom) == 1 and all(k[1] is not None for k in kolom),
          bidang=res_k["jumlah_bidang"])
    reset()

    # ==== 3. Masul Al Quran ajukan -> langsung disetujui
    jadi("masul_alquran")
    _, res_m, _ = ajukan((santri, bulan, 6, 6, 6, False))
    catat("3. Masul Al Quran ajukan -> langsung disetujui", res_m["status"] == "disetujui",
          status=res_m["status"])
    reset()

    # ==== 4. setujui/tolak/batalkan per paket
    sebagai(guru)
    _, res_p, _ = ajukan((santri, bulan, 5, 5, 5, False))
    reset()
    jadi("masul_alquran")
    c.execute("select public.setujui_paket(%s)", (res_p["pengajuan_id"],))
    st_stuju = c.execute("select distinct status from public.targets where pengajuan_id = %s",
                         (res_p["pengajuan_id"],)).fetchall()
    catat("4a. setujui_paket -> semua baris disetujui", st_stuju == [("disetujui",)], status=str(st_stuju))
    # tolak: alasan wajib
    c.execute("savepoint t4b")
    try:
        c.execute("select public.tolak_paket(%s,'')", (res_p["pengajuan_id"],)).fetchone()
        catat("4b. tolak_paket alasan wajib", False)
        c.execute("release savepoint t4b")
    except Exception:  # noqa: BLE001
        c.execute("rollback to savepoint t4b")
        catat("4b. tolak_paket alasan wajib", True)
    reset()
    sebagai(guru)
    _, res_q, _ = ajukan((santri, bulan, 4, None, 4, False))
    reset()
    jadi("masul_alquran")
    c.execute("select public.tolak_paket(%s,%s)", (res_q["pengajuan_id"], "tidak sesuai kurikulum"))
    st_tolak = c.execute("select distinct status from public.targets where pengajuan_id = %s",
                         (res_q["pengajuan_id"],)).fetchall()
    catat("4c. tolak_paket (alasan) -> ditolak", st_tolak == [("ditolak",)], status=str(st_tolak))
    reset()
    # batalkan: hanya pengaju + status diajukan
    sebagai(guru)
    _, res_r, _ = ajukan((santri, bulan, 9, None, None, False))
    c.execute("savepoint t4d")
    try:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(P["masul_alquran"]),))
        c.execute("select set_config('request.jwt.claim.role','authenticated', true)")
        c.execute("select public.batalkan_paket(%s)", (res_r["pengajuan_id"],)).fetchone()
        catat("4d. batalkan hanya pengaju", False)
        c.execute("release savepoint t4d")
    except Exception:  # noqa: BLE001
        c.execute("rollback to savepoint t4d")
        catat("4d. batalkan hanya pengaju (Masul ditolak)", True)
    sebagai(guru)
    batal = c.execute("select public.batalkan_paket(%s)", (res_r["pengajuan_id"],)).fetchone()[0]
    catat("4e. pengaju batalkan paket diajukan", batal["status"] == "dibatalkan"
          and n_baris(res_r["pengajuan_id"]) >= 1, status=batal["status"])
    reset()

    # ==== 5. paket baru menggantikan paket diajukan
    sebagai(guru)
    _, res_old, _ = ajukan((santri, bulan, 1, 1, 1, False))
    _, res_new, _ = ajukan((santri, bulan, 2, 2, 2, False))
    lama = c.execute("select distinct status from public.targets where pengajuan_id = %s",
                     (res_old["pengajuan_id"],)).fetchall()
    baru = c.execute("select distinct status from public.targets where pengajuan_id = %s",
                     (res_new["pengajuan_id"],)).fetchall()
    catat("5. Paket baru menggantikan paket diajukan (lama dibatalkan)",
          lama == [("dibatalkan",)] and baru == [("diajukan",)], lama=str(lama), baru=str(baru))
    reset()

    # ==== 6-7. massal per halaqah (kecualikan 1) + setujui_semua
    sebagai(guru)
    c.execute("select public.ajukan_target_massal_alquran_paket(%s,%s,7,7,null,ARRAY[%s]::uuid[])",
              (halaqah, bulan, santri))
    n_paket_massal = c.execute(
        "select count(distinct pengajuan_id) from public.targets t "
        "join public.halaqah_members m on m.student_id = t.student_id and m.left_on is null "
        "where t.domain = 'alquran' and t.effective_month_id = %s and t.status = 'diajukan' "
        "and m.halaqah_id = %s and t.student_id <> %s", (bulan, halaqah, santri)).fetchone()[0]
    catat("6. Massal: satu paket per santri, 1 kecuali", n_paket_massal == n_anggota - 1,
          paket=n_paket_massal, anggota=n_anggota)
    reset()
    jadi("masul_alquran")
    su = c.execute("select public.setujui_semua_alquran_halaqah(%s,%s)",
                   (halaqah, bulan)).fetchone()[0]
    sisa = c.execute(
        "select count(distinct pengajuan_id) from public.targets t "
        "join public.halaqah_members m on m.student_id = t.student_id and m.left_on is null "
        "where t.domain = 'alquran' and t.effective_month_id = %s and t.status = 'diajukan' "
        "and m.halaqah_id = %s", (bulan, halaqah)).fetchone()[0]
    catat("7. setujui_semua_alquran_halaqah menyetujui semua paket menunggu",
          sisa == 0 and su["jumlah_paket"] >= n_anggota - 1,
          disetujui=su["jumlah_paket"], sisa_diajukan=sisa)
    reset()

    # ==== 8. matriks baca + hak role
    jadi("masul_alquran")
    n_masul = c.execute("select count(*) from public.target_paket_matriks(%s,%s)",
                        (halaqah, bulan)).fetchone()[0]
    reset()
    jadi("masul_wasilah")
    n_lain = c.execute("select count(*) from public.target_paket_matriks(%s,%s)",
                       (halaqah, bulan)).fetchone()[0]
    reset()
    sebagai(guru)
    n_guru = c.execute("select count(*) from public.target_paket_matriks(%s,%s)",
                       (halaqah, bulan)).fetchone()[0]
    _, res_g, _ = ajukan((santri, bulan, 3, 3, 3, False))
    mat = c.execute("select status, tilawah_menunggu from public.target_paket_matriks(%s,%s) "
                    "where student_id = %s", (halaqah, bulan, santri)).fetchone()
    catat("8. Matriks baca: satu baris/santri; menunggu terlihat; hak role benar",
          n_masul == n_anggota and n_guru == n_anggota and n_lain == 0
          and mat[0] == "Menunggu" and mat[1] == 3,
          masul=n_masul, guru=n_guru, domain_lain=n_lain, status=mat[0], menunggu=float(mat[1]))
    reset()

    # ==== 9. pengampu hanya santri halaqahnya
    h_lain = c.execute(
        """select h.id from public.halaqahs h where h.domain = 'alquran' and h.is_active
           and h.id <> %s and not exists (select 1 from public.halaqah_teachers ht
           where ht.halaqah_id = h.id and ht.profile_id = %s) order by h.code limit 1""",
        (halaqah, guru)).fetchone()
    if h_lain:
        s_lain = c.execute("select student_id from public.halaqah_members where halaqah_id = %s "
                           "and left_on is null order by student_id limit 1", (h_lain[0],)).fetchone()
        if s_lain:
            sebagai(guru)
            ok_lain, _, pesan_lain = ajukan((s_lain[0], bulan, 1, 1, 1, False))
            catat("9. Pengampu hanya santri halaqahnya (halaqah lain ditolak)", not ok_lain,
                  pesan=pesan_lain[:50])
            reset()
        else:
            catat("9. Pengampu hanya santri halaqahnya", True, catatan="SKIP halaqah lain kosong")
    else:
        catat("9. Pengampu hanya santri halaqahnya", True, catatan="SKIP")

    # ==== 10. bulan lewat hanya Mudir/Admin + konfirmasi
    bulan_lewat = c.execute("select id from public.v_months_ordered where month_no = 6").fetchone()[0]
    sebagai(guru)
    ok_lewat, _, pesan_lewat = ajukan((santri, bulan_lewat, 1, 1, 1, False))
    catat("10a. Pengampu bulan lewat ditolak", not ok_lewat, pesan=pesan_lewat[:50])
    jadi("mudir")
    _, res_mudir, _ = ajukan((santri, bulan_lewat, 1, 1, 1, True))
    catat("10b. Mudir + konfirmasi boleh bulan lewat", res_mudir["status"] == "disetujui",
          status=res_mudir["status"])
    reset()

    c.execute("rollback to savepoint luar")
    n_akhir = c.execute("select count(*) from public.targets").fetchone()[0]
    kembali = n_akhir == 363
    catat("11. Rollback: targets kembali 363", kembali, targets=n_akhir)
    conn.close()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN}, indent=2))
    print(f"LULUS {LULUS} / GAGAL {len(GAGAL)}")
    for g in GAGAL:
        print(f"  GAGAL: {g}")
    return 0 if not GAGAL else 1


if __name__ == "__main__":
    raise SystemExit(main())