"""Uji T7h BACKEND: simpan gabungan saat target bulan depan SUDAH DISETUJUI.

Keputusan Mudir 2 Desember 2026:
  1a. Belum ada target disetujui -> perilaku lama (pengampu = usulan).
  1b. Sudah ada target disetujui + pengampu memilih butir BERBEDA:
      capaian TETAP tersimpan, target disetujui TIDAK berubah, perubahan menjadi
      USULAN BARU (`diajukan`).
  2.  Masul domain / Mudir / Admin menggantikan target langsung.
  3.  Pengampu tidak boleh mengosongkan target (aturan lama).
  4.  Bulan terkunci tetap menolak pengampu (T8a).
  5.  Masul domain lain ditolak.

Semua perubahan dilakukan di dalam SAVEPOINT lalu di-ROLLBACK: tidak ada data
yang berubah. Sidik jari QA tetap SAMA (diperiksa pelari QA dan manual).

Pakai (QA saja):
  QA_TARGET=qa .venv-qa/bin/python scripts/qa/test_t7h_target_usulan.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t7h_target_usulan.py', menulis=True)
# QA memakai pgbouncer mode transaksi: prepared statement psycopg bentrok.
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
import sys

import psycopg

OUT = pathlib.Path("qa-output/t7h_target_usulan.json")
LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []


def catat(nama: str, ok: bool, **info) -> None:
    global LULUS
    RINCIAN.append({"uji": nama, "ok": bool(ok), **info})
    if ok:
        LULUS += 1
    else:
        GAGAL.append(nama)


def env_local() -> dict[str, str]:
    jalur = pathlib.Path(env_db.env_path_override()) if env_db.env_path_override() else pathlib.Path(".env.local")
    env: dict[str, str] = {}
    for line in jalur.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main() -> int:  # noqa: C901 - uji berurutan
    conn = psycopg.connect(env_db.ambil_env(env_local(), "DATABASE_URL"),
                           autocommit=False, connect_timeout=30)
    c = conn.cursor()

    def satu(q: str, a: tuple = ()):
        c.execute(q, a)
        return c.fetchone()[0]

    P: dict[str, str] = {}
    for role, pid in c.execute(
        "select role, id from public.profiles where is_active order by full_name").fetchall():
        P.setdefault(role, pid)

    hal_w = satu("select id from public.halaqahs where domain='wasilah' and code='Level 1A'")
    bulan6 = satu("select id from public.hijri_months where month_no=6")
    bulan7 = satu("select id from public.hijri_months where month_no=7")
    c.execute("select subject_id, name from public.halaqah_mapel_aktif(%s,%s)", (hal_w, bulan6))
    mw = c.fetchall()
    sid0, nama0 = mw[0]

    def item(subject: str, offset: int) -> str:
        return satu("""select ci.id from public.curriculum_items ci join public.books b on b.id=ci.book_id
                       where b.subject_id=%s and ci.is_active
                       order by b.sort_order, b.stage_order, ci.seq offset %s limit 1""",
                    (subject, offset))

    cap = item(sid0, 0)      # capaian: butir pertama
    tgt_a = item(sid0, 2)    # target disetujui: di atas capaian
    tgt_b = item(sid0, 3)    # usulan baru: berbeda, tetap di atas capaian

    pengampu = satu("""select ht.profile_id from public.halaqah_teachers ht
                       where ht.halaqah_id=%s and ht.subject_id=%s limit 1""", (hal_w, sid0))

    def set_role_uid(uid: str) -> None:
        c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(uid),))
        c.execute("select set_config('request.jwt.claim.role','authenticated', true)")

    def jadi(role: str) -> None:
        if role == "anon":
            c.execute("set local role anon")
        else:
            set_role_uid(P[role])

    def panggil(capaian: list[dict], target: list[dict]) -> object:
        c.execute("select public.wasilah_simpan_gabungan(%s,%s,%s::jsonb,%s::jsonb,false)",
                  (hal_w, bulan6,
                   json.dumps(capaian, default=str), json.dumps(target, default=str)))
        return c.fetchone()[0]

    def coba(role: str, capaian: list[dict], target: list[dict]) -> tuple[str, object, str]:
        c.execute("savepoint coba")
        try:
            jadi(role)
            return "DITERIMA", panggil(capaian, target), ""
        except psycopg.errors.Error as e:  # noqa: PERF203
            return "DITOLAK", None, " ".join(str(e).split("\n")[0].split())[:300]
        finally:
            c.execute("rollback to savepoint coba")

    def bersihkan() -> None:
        """Hapus target hidup mapel uji bulan depan (di dalam savepoint induk)."""
        c.execute("""delete from public.targets
                     where halaqah_id=%s and subject_id=%s and effective_month_id=%s
                       and status in ('diajukan','disetujui')""", (hal_w, sid0, bulan7))

    def buat_disetujui(butir: str, oleh: str) -> str:
        c.execute("""insert into public.targets
                       (domain, subject_id, halaqah_id, effective_month_id, amount,
                        amount_period, target_item_id, status, proposed_by, approved_by, approved_at)
                     values ('wasilah', %s, %s, %s, null, 'bulanan', %s, 'disetujui', %s, %s, now())
                     returning id""", (sid0, hal_w, bulan7, butir, oleh, oleh))
        return str(c.fetchone()[0])

    def hidup() -> list[tuple[str, str, str]]:
        return c.execute("""select id::text, status::text, target_item_id::text from public.targets
                            where halaqah_id=%s and subject_id=%s and effective_month_id=%s
                              and status in ('diajukan','disetujui')
                            order by created_at, id""", (hal_w, sid0, bulan7)).fetchall()

    n_anggota = satu("""select count(*) from public.halaqah_members
                        where halaqah_id=%s and left_on is null""", (hal_w,))
    capaian1 = [{"subject_id": sid0, "item_id": cap}]

    # ========================================================= 1a. belum ada target disetujui
    c.execute("savepoint s1a")
    bersihkan()
    res, st, pesan = None, "DITOLAK", ""
    try:
        set_role_uid(pengampu)
        res = panggil(capaian1, [{"subject_id": sid0, "target_item_id": tgt_a}])
        st = "DITERIMA"
    except psycopg.errors.Error as e:  # noqa: PERF203
        pesan = str(e).split("\n")[0]
    h1 = hidup()
    catat("1a. Pengampu, belum ada target disetujui: capaian tersimpan + target 'diajukan'",
          st == "DITERIMA" and res and res["target"] == 1 and res["target_diajukan"] == 1
          and not res["target_disetujui_tetap"]
          and len(h1) == 1 and h1[0][1] == "diajukan" and h1[0][2] == str(tgt_a),
          res=res, hidup=len(h1), pesan=pesan)
    c.execute("rollback to savepoint s1a")

    # ========================================================= 1b. sudah disetujui + butir berbeda
    c.execute("savepoint s1b")
    bersihkan()
    id_a = buat_disetujui(tgt_a, P["mudir"])
    pe_awal = satu("""select count(*) from public.progress_entries
                      where halaqah_id=%s and month_id=%s""", (hal_w, bulan6))
    res, st, pesan = None, "DITOLAK", ""
    try:
        set_role_uid(pengampu)
        res = panggil(capaian1, [{"subject_id": sid0, "target_item_id": tgt_b}])
        st = "DITERIMA"
    except psycopg.errors.Error as e:  # noqa: PERF203
        pesan = str(e).split("\n")[0]
    pe_akhir = satu("""select count(*) from public.progress_entries
                       where halaqah_id=%s and month_id=%s""", (hal_w, bulan6))
    baris = hidup()
    lama = [r for r in baris if r[0] == id_a]
    baru = [r for r in baris if r[0] != id_a]
    catat("1b. Pengampu, target disetujui sudah ada: capaian TETAP tersimpan",
          st == "DITERIMA" and pe_akhir - pe_awal == n_anggota and pe_akhir > pe_awal,
          awal=pe_awal, akhir=pe_akhir, anggota=n_anggota, pesan=pesan)
    catat("1b. Target yang sudah disetujui TIDAK berubah (tetap disetujui, butir sama)",
          len(lama) == 1 and lama[0][1] == "disetujui" and lama[0][2] == str(tgt_a),
          baris=lama)
    catat("1b. Perubahan target menjadi USULAN BARU 'diajukan' (butir berbeda)",
          len(baru) == 1 and baru[0][1] == "diajukan" and baru[0][2] == str(tgt_b), baris=baru)
    catat("1b. Hasil RPC menandai usulan + target disetujui yang tetap berlaku",
          res is not None and res["target_diajukan"] == 1 and res["target_disetujui_tetap"] == 1
          and res["target"] == 1, res=res)
    c.execute("rollback to savepoint s1b")

    # ========================================================= 3. pengampu mengosongkan target
    c.execute("savepoint s3")
    bersihkan()
    res, st, pesan = None, "DITOLAK", ""
    try:
        set_role_uid(pengampu)
        res = panggil(capaian1, [])
        st = "DITERIMA"
    except psycopg.errors.Error as e:  # noqa: PERF203
        pesan = str(e).split("\n")[0]
    c.execute("rollback to savepoint s3")

    # ========================================================= 4. bulan terkunci
    c.execute("savepoint s4")
    bersihkan()
    c.execute("""update public.month_domain_settings set is_locked = true
                 where month_id=%s and domain='wasilah'""", (bulan6,))
    res, st, pesan = None, "DITOLAK", ""
    try:
        set_role_uid(pengampu)
        res = panggil(capaian1, [{"subject_id": sid0, "target_item_id": tgt_a}])
        st = "DITERIMA"
    except psycopg.errors.Error as e:  # noqa: PERF203
        pesan = str(e).split("\n")[0]
    c.execute("rollback to savepoint s4")
    catat("4. Bulan terkunci: pengampu DITOLAK (T8a)",
          st == "DITOLAK" and "sudah dikunci" in (pesan or ""), pesan=pesan)

    # ========================================================= 2. ganti langsung per role
    for role in ("masul_wasilah", "mudir", "admin"):
        if role not in P:
            catat(f"2. {role}: profil tidak ditemukan (LEWATI)", False)
            continue
        c.execute("savepoint sr")
        bersihkan()
        id_a = buat_disetujui(tgt_a, P["mudir"])
        pe_awal = satu("""select count(*) from public.progress_entries
                          where halaqah_id=%s and month_id=%s""", (hal_w, bulan6))
        res, st, pesan = None, "DITOLAK", ""
        try:
            jadi(role)
            res = panggil(capaian1, [{"subject_id": sid0, "target_item_id": tgt_b}])
            st = "DITERIMA"
        except psycopg.errors.Error as e:  # noqa: PERF203
            pesan = str(e).split("\n")[0]
        pe_akhir = satu("""select count(*) from public.progress_entries
                           where halaqah_id=%s and month_id=%s""", (hal_w, bulan6))
        baris = hidup()
        lama = satu("""select status::text from public.targets where id=%s""", (id_a,))
        baru = [r for r in baris if r[0] != id_a]
        disetujui_oleh = satu("""select count(*) from public.targets
                                 where id=%s and status='disetujui'
                                   and approved_by=%s""", (baru[0][0] if baru else None, P[role])) if baru else 0
        c.execute("rollback to savepoint sr")
        catat(f"2. {role}: ganti target langsung (capaian tersimpan, lama dibatalkan, baru disetujui)",
              st == "DITERIMA" and pe_akhir - pe_awal == n_anggota
              and lama == "dibatalkan"
              and len(baru) == 1 and baru[0][1] == "disetujui" and baru[0][2] == str(tgt_b)
              and disetujui_oleh == 1
              and res is not None and not res["target_disetujui_tetap"],
              pe_awal=pe_awal, pe_akhir=pe_akhir, lama=lama, baru=baru, pesan=pesan)

    # ========================================================= 5. masul domain lain
    c.execute("savepoint s5")
    bersihkan()
    buat_disetujui(tgt_a, P["mudir"])
    st, res, pesan = coba("masul_ghayah", capaian1, [{"subject_id": sid0, "target_item_id": tgt_b}])
    c.execute("rollback to savepoint s5")
    catat("5. Masul domain lain (Ghayah) di halaqah Wasilah: DITOLAK",
          st == "DITOLAK", pesan=pesan)

    conn.rollback()
    print()
    print(f"{LULUS} LULUS, {len(GAGAL)} GAGAL")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if GAGAL else 0


if __name__ == "__main__":
    sys.exit(main())
