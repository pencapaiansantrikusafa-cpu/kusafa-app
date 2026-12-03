#!/usr/bin/env python3
"""Kenari baca-saja: bukti UI bahwa dist-qa HANYA bicara ke ref QA.

Langkah 2A (uji isolasi QA, 4 Desember 2026). Skrip ini MEMBUKA aplikasi dari
dist-qa/ lewat `serve_dist.py qa`, MASUK dengan akun QA, membuka layar
"Pengaturan kalender", lalu MENCATAT SEMUA host tujuan permintaan jaringan
(Supabase, dsb.). Lulus bila:
  - minimal satu permintaan menunjuk ref QA (lleltqtjnwvgqhptnmdh);
  - NOL permintaan menunjuk ref PRODUKSI (vcmamapzkhzgikpsvcdo).

Tidak MENULIS ke database (hanya login + baca). Tidak mencetak kunci/token;
hasilnya adalah daftar HOST unik + jumlah permintaan per host.

Pakai (dari root proyek):
  .venv-qa/bin/python scripts/qa/canary_isolasi_host.py
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

# ref kode proyek Supabase (informasi publik; bukan kunci)
QA_REF = "lleltqtjnwvgqhptnmdh"
PROD_REF = "vcmamapzkhzgikpsvcdo"

ROOT = pathlib.Path(__file__).resolve().parents[2]
PY = os.environ.get("QA_PYTHON", str(ROOT / ".venv-qa" / "bin" / "python"))
PORT = int(os.environ.get("CANARY_PORT", "4174"))
BASE = f"http://127.0.0.1:{PORT}"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
USERS = list(csv.DictReader(
    (ROOT / "scripts" / "seed" / "output" / "users.qa.csv").open(encoding="utf-8")))
FOTO = pathlib.Path(os.environ.get("FOTO", "docs/qa/isolasi"))


def server_up(url: str) -> bool:
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def mulai_server() -> subprocess.Popen:
    """Jalankan serve_dist.py qa (dist-qa) pada port kanari."""
    print(f"Menjalankan serve_dist.py qa pada {BASE} ...")
    p = subprocess.Popen(
        [PY, str(ROOT / "scripts" / "qa" / "serve_dist.py"), "qa", str(PORT)],
        cwd=ROOT, stdout=open("/tmp/canary_serve.log", "w"),
        stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(40):
        if server_up(BASE):
            return p
        time.sleep(0.5)
    raise SystemExit("Server dist-qa tidak merespons; lihat /tmp/canary_serve.log")


def main() -> int:
    akun = next(u for u in USERS if u["full_name"] == "Mudir")
    server = mulai_server()
    hasil = {"qa_ref": QA_REF, "prod_ref": PROD_REF, "base": BASE,
             "akun": akun["full_name"], "host": {}, "permintaan_qa": 0,
             "permintaan_prod": 0, "url_prod_ditemukan": [], "url_qa_ditemukan": 0,
             "halaman": [], "konsol_galat": []}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=CHROME)
            page = browser.new_page(viewport={"width": 1280, "height": 1100})
            page.set_default_timeout(30000)

            def _minta(req):
                url = req.url
                # catat host unik (tanpa kunci/token) + hitung ref
                from urllib.parse import urlsplit
                host = urlsplit(url).hostname or ""
                hasil["host"][host] = hasil["host"].get(host, 0) + 1
                if PROD_REF in url:
                    hasil["permintaan_prod"] += 1
                    hasil["url_prod_ditemukan"].append(
                        urlsplit(url).path + ("?" + (urlsplit(url).query[:60]) if urlsplit(url).query else ""))
                if QA_REF in url:
                    hasil["permintaan_qa"] += 1
                    hasil["url_qa_ditemukan"] += 1

            def _konsol(m):
                if m.type == "error":
                    hasil["konsol_galat"].append(m.text[:200])

            page.on("request", _minta)
            page.on("console", _konsol)

            # login akun QA
            page.goto(f"{BASE}/", wait_until="load")
            page.wait_for_selector("#email", timeout=60000)
            page.fill("#email", akun["email"])
            page.fill("#password", akun["password"])
            page.click("button[type=submit]")
            page.wait_for_selector("text=Keluar", timeout=60000)
            page.wait_for_timeout(300)

            # buka layar Pengaturan kalender (Mudir: semua domain)
            page.goto(f"{BASE}/pengaturan/kalender", wait_until="load")
            page.wait_for_selector("main h1", timeout=60000)
            page.wait_for_function(
                "() => { const h = document.querySelector('main h1'); "
                "return h && h.textContent.includes('Pengaturan kalender'); }",
                timeout=30000)
            page.wait_for_timeout(1500)
            hasil["halaman"].append(page.url)
            browser.close()
    finally:
        try:
            os.killpg(os.getpgid(server.pid), signal.SIGTERM)
        except Exception:
            pass

    hasil["lulus"] = (hasil["permintaan_qa"] > 0 and hasil["permintaan_prod"] == 0
                      and hasil["permintaan_prod"] == 0)
    hasil["daftar_host"] = sorted(hasil["host"], key=lambda h: (-hasil["host"][h], h))
    # Jangan cetak kunci/token: simpan hanya host + jumlah + ref.
    out = {k: hasil[k] for k in ("qa_ref", "prod_ref", "base", "akun", "lulus",
                                 "daftar_host", "permintaan_qa", "permintaan_prod",
                                 "url_prod_ditemukan", "halaman")}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"LULUS: {hasil['lulus']} | host unik: {len(hasil['host'])} | "
          f"permintaan QA: {hasil['permintaan_qa']} | permintaan PROD: {hasil['permintaan_prod']}")
    return 0 if hasil["lulus"] else 1


if __name__ == "__main__":
    sys.exit(main())
