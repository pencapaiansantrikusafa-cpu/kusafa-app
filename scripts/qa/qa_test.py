#!/usr/bin/env python3
"""Pelari uji QA (T7g-B butir 1 & 5).

Menjalankan seluruh suite terhadap lingkungan QA SAJA:
  - QA_TARGET=qa  -> setiap skrip uji membaca .env.qa.local (QA_DATABASE_URL, dsb.)
  - BASE_URL      -> server dist-qa (bawaan http://127.0.0.1:4173)
  - Sidik jari QA direkam sebelum & sesudah suite lalu dibandingkan (harus SAMA).

Setiap uji diberi BATAS WAKTU dan log ke /tmp/<uji>.log. Skrip yang MENULIS
menolak produksi (guard di env_db).

Jalankan: python3 scripts/qa/qa_test.py [--tanpa-server] [--hanya uji1,uji2]
"""
from __future__ import annotations

import argparse
import os
import pathlib
import signal
import subprocess
import sys
import time
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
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

ROOT = pathlib.Path(__file__).resolve().parents[2]

PY = os.environ.get("QA_PYTHON", str(ROOT / ".venv-qa" / "bin" / "python"))
PORT = int(os.environ.get("QA_PORT", "4173"))
BASE = f"http://127.0.0.1:{PORT}"

# (nama_berkas, butuh_server_browser, batas_waktu_detik)
SUITE = [
    ("test_t8a_kalender.py", False, 600),
    ("test_t8a_ui.py", True, 900),
    ("test_t8a_pengingat.py", True, 900),
    ("test_t9_dialog_aman.py", True, 900),
    ("test_t8b_mapel_aktif_identik.py", False, 300),
    ("test_t8b_mapel_periode_roles.py", False, 300),
    ("test_t8b_mapel_usulan.py", False, 600),
    ("test_t8b_tadabbur.py", False, 600),
    ("test_t8b_wajib_tadabbur.py", False, 300),
    ("test_t8b_belum_identik.py", False, 300),
    ("test_t8b_anggota_bulan.py", False, 300),
    ("test_t8b_pengampu.py", False, 300),
    ("test_t7c_target_tujuan.py", False, 600),
    ("test_t7c_simpan_gabungan.py", False, 600),
    ("test_t7h_target_usulan.py", False, 600),
    ("test_t7c3_kewajiban_target.py", False, 600),
    ("test_t7d_paket_alquran.py", False, 600),
    # PENSIUN (T7h, 2 Des 2026): test_t7_target_tulis.py. Semua 36 pernyataannya
    # sudah dipetakan ke uji pengganti (lihat docs/qa/T7H-PEMETAAN-UJI.md);
    # formulir target per-mapel Al Qur'an yang diuji sudah tidak ada sejak T7d.
    ("test_t7c3_form_e2e.py", True, 900),
    ("test_t7_target_ui.py", True, 900),
    ("test_t7c3_e2e.py", True, 1200),
    ("test_t7e_ui.py", True, 900),
    ("test_t7d_paket_ui_e2e.py", True, 900),
    ("test_t6a_tabel.py", False, 600),
    ("test_t6b_e2e.py", True, 900),
    ("test_t6d2_e2e_masul.py", True, 900),
    ("test_t6d_tab_capaian.py", True, 600),
    ("test_t6e_e2e_hapus.py", True, 900),
    ("test_t6e_hapus_capaian.py", False, 600),
    ("test_input_dropdown_e2e.py", True, 600),
    ("rls_matrix.py", False, 900),
    ("regression_execute.py", False, 600),
    ("test_auth_signup_closed.py", False, 300),
]


def jalur_log(nama: str) -> pathlib.Path:
    return pathlib.Path("/tmp") / f"{pathlib.Path(nama).stem}.log"


def jalankan(nama: str, butuh_server: bool, batas: int) -> tuple[str, str]:
    """Jalankan satu uji dengan batas waktu. Kembalikan (status, ringkasan)."""
    log = jalur_log(nama)
    env = dict(os.environ)
    env["QA_TARGET"] = "qa"
    env["BASE_URL"] = BASE
    env["HEADLESS"] = env.get("HEADLESS", "1")
    cmd = [PY, str(ROOT / "scripts" / "qa" / nama)]
    mulai = time.time()
    try:
        proses = subprocess.Popen(cmd, cwd=ROOT, env=env,
                                  stdout=open(log, "w"), stderr=subprocess.STDOUT,
                                  start_new_session=True)
    except FileNotFoundError:
        return "GAGAL", f"python tidak ditemukan: {PY}"
    try:
        proses.wait(timeout=batas)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(os.getpgid(proses.pid), signal.SIGTERM)
            proses.wait(timeout=15)
        except Exception:
            try:
                os.killpg(os.getpgid(proses.pid), signal.SIGKILL)
            except Exception:
                pass
        return "DIBATASI_WAKTU", f">{batas}s (log: {log})"
    durasi = time.time() - mulai
    if proses.returncode == 0:
        return "LULUS", f"{durasi:.0f}s"
    # tangkap baris terakhir yang bermakna dari log
    ekor = ""
    try:
        baris = [l.rstrip() for l in log.read_text(encoding="utf-8", errors="ignore").splitlines() if l.strip()]
        ekor = baris[-1][:120] if baris else ""
    except OSError:
        pass
    return "GAGAL", f"exit={proses.returncode} {durasi:.0f}s {ekor} (log: {log})"


def server_qa_up() -> bool:
    import urllib.request
    try:
        with urllib.request.urlopen(BASE, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tanpa-server", action="store_true", help="jangan jalankan server dist-qa (asumsikan sudah jalan)")
    ap.add_argument("--hanya", help="jalankan subset: nama1,nama2 (tanpa .py juga boleh)")
    ap.add_argument("--lewati-server", action="store_true", help="lewati uji yang butuh server browser")
    a = ap.parse_args()

    env_db.guard_qa("qa_test.py", menulis=True)

    suite = SUITE
    if a.hanya:
        pilih = {s.strip().removeprefix("scripts/qa/").removesuffix(".py") for s in a.hanya.split(",")}
        suite = [s for s in SUITE if pathlib.Path(s[0]).stem in pilih]
    if a.lewati_server:
        suite = [s for s in suite if not s[1]]

    # Bersihkan residu uji sebelumnya (putaran yang dibatasi waktu bisa menyisakan
    # baris capaian Wasilah/Ghayah karena blok finally tak sempat jalan), lalu
    # sidik jari QA sebelum. Bersihkan HANYA QA (skrip menolak produksi).
    ling = dict(os.environ)
    ling["QA_TARGET"] = "qa"
    print("Membersihkan residu uji QA ...")
    subprocess.run([PY, str(ROOT / "scripts/qa/bersihkan_residu_qa.py")],
                   cwd=ROOT, env=ling)

    # sidik jari QA sebelum
    fp_sebelum = pathlib.Path("/tmp/qa_fp_sebelum.json")
    fp_sesudah = pathlib.Path("/tmp/qa_fp_sesudah.json")
    subprocess.run([PY, str(ROOT / "scripts/qa/db_fingerprint.py"), "--env", "qa",
                    "--simpan", str(fp_sebelum)],
                   cwd=ROOT, env=ling)

    server = None
    if not a.tanpa_server and any(s[1] for s in suite):
        print(f"Menjalankan server dist-qa di {BASE} ...")
        server = subprocess.Popen([PY, str(ROOT / "scripts/qa/serve_dist.py"), "qa", str(PORT)],
                                  cwd=ROOT, stdout=open("/tmp/serve_dist_qa.log", "w"),
                                  stderr=subprocess.STDOUT, start_new_session=True)
        for _ in range(40):
            if server_qa_up():
                break
            time.sleep(0.5)
        if not server_qa_up():
            print("PERINGATAN: server dist-qa belum merespons; uji browser mungkin gagal.")

    hasil = []
    try:
        for nama, butuh_server, batas in suite:
            if butuh_server and (a.lewati_server or (a.tanpa_server and not server_qa_up())):
                hasil.append((nama, "DILEWATI", "butuh server"))
                print(f"[DILEWATI] {nama}")
                continue
            status, ket = jalankan(nama, butuh_server, batas)
            hasil.append((nama, status, ket))
            print(f"[{status}] {nama} - {ket}")
    finally:
        if server is not None:
            try:
                os.killpg(os.getpgid(server.pid), signal.SIGTERM)
            except Exception:
                pass
        subprocess.run([PY, str(ROOT / "scripts/qa/db_fingerprint.py"), "--env", "qa",
                        "--simpan", str(fp_sesudah)],
                       cwd=ROOT, env=ling)
        banding = subprocess.run([PY, str(ROOT / "scripts/qa/db_fingerprint.py"),
                                  "--env", "qa", "--banding", str(fp_sebelum)],
                                 cwd=ROOT, env=ling,
                                 capture_output=True, text=True)
        sidik = banding.stdout.strip().splitlines()[-1] if banding.stdout else "?"

    # Uji dipensiunkan (T7h) tidak ada lagi: test_t7_target_tulis.py dihapus,
    # semua pernyataannya dipetakan ke uji pengganti (docs/qa/T7H-PEMETAAN-UJI.md).

    print("\n=== RINGKASAN QA ===")
    hitung: dict[str, int] = {}
    for nama, status, ket in hasil:
        hitung[status] = hitung.get(status, 0) + 1
        print(f"{status:14s} {nama}")
    print(f"Totals: {dict(hitung)}")
    print(f"Sidik jari QA: {sidik}")
    return 0 if hitung.get("GAGAL", 0) == 0 and hitung.get("DIBATASI_WAKTU", 0) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
