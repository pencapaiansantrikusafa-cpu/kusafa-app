#!/usr/bin/env python3
"""Pemindai bundel frontend: pastikan dist-qa/ hanya memuat ref QA dan dist/ hanya ref produksi.

Akar masalah (3 Des 2026): `npm run qa:build` dulu (`vite build --mode qa`) TIDAK menyetel
VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY ke QA, sehingga Vite memakai `.env.local`
(produksi) dan dist-qa/ memuat ref PRODUKSI. Uji UI terhadap dist-qa/ lalu menulis ke
database PRODUKSI. Skrip ini memindai hasil build dan GAGAL bila ref tidak sesuai, supaya
bundel yang salah tidak pernah disajikan/dipakai.

Hanya mencetak KODE PROYEK/HOST (ref) dan nama berkas. TIDAK PERNAH mencetak kunci/token.

Dipakai oleh:
  - scripts/qa/build_qa.py  (sesudah build QA; gagal bila ada ref produksi / ref QA hilang)
  - scripts/qa/qa_prepare.py
  - scripts/qa/serve_dist.py (menolak menyajikan dist-qa yang berisi ref produksi)
  - `npm run build:periksa`  (sesudah build produksi; gagal bila dist/ memuat ref QA)

Contoh:
  python scripts/qa/scan_bundle.py dist-qa qa
  python scripts/qa/scan_bundle.py dist prod
"""
from __future__ import annotations

import pathlib
import sys

# Kode proyek Supabase (20 karakter): situs PRODUKSI vs QA.
PROD_REF = "vcmamapzkhzgikpsvcdo"
QA_REF = "lleltqtjnwvgqhptnmdh"


def pindai(jalur: str | pathlib.Path) -> dict:
    """Pindai semua berkas di bawah `jalur`, cari kedua ref.

    Kembalikan {"prod": [berkas...], "qa": [berkas...]} (path relatif ke `jalur`).
    """
    root = pathlib.Path(jalur)
    hasil: dict = {"jalur": str(root), "prod": [], "qa": []}
    if not root.is_dir():
        return hasil
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        try:
            teks = p.read_bytes().decode("utf-8", "ignore")
        except OSError:
            continue
        rel = str(p.relative_to(root))
        if PROD_REF in teks:
            hasil["prod"].append(rel)
        if QA_REF in teks:
            hasil["qa"].append(rel)
    return hasil


def periksa(jalur: str | pathlib.Path, diharapkan: str) -> tuple[bool, str]:
    """Periksa `jalur` terhadap ref yang diharapkan (qa|prod).

    qa  : GAGAL bila ada ref produksi ATAU ref QA tidak ditemukan.
    prod: GAGAL bila ada ref QA ATAU ref produksi tidak ditemukan.
    Kembalikan (ok, pesan). Pesan hanya memuat ref dan nama berkas (tanpa kunci).
    """
    root = pathlib.Path(jalur)
    if not root.is_dir():
        return False, f"folder tidak ada: {root} (bangun dulu: npm run qa:build)"
    h = pindai(root)
    prod, qa = h["prod"], h["qa"]
    if diharapkan == "qa":
        if prod:
            return False, (
                f"dist-qa memuat ref PRODUKSI ({PROD_REF}) di: {', '.join(prod)}. "
                "dist-qa wajib HANYA ref QA.")
        if not qa:
            return False, (
                f"ref QA ({QA_REF}) tidak ditemukan di dist-qa. "
                "Bundel tidak dibangun dengan variabel QA (VITE_SUPABASE_URL/ANON_KEY).")
        return True, f"OK: hanya ref QA ({QA_REF}) di {', '.join(qa)}."
    if diharapkan == "prod":
        if qa:
            return False, (
                f"dist memuat ref QA ({QA_REF}) di: {', '.join(qa)}. "
                "Build produksi tidak boleh memuat ref QA (bisa menulis ke QA).")
        if not prod:
            return False, (
                f"ref PRODUKSI ({PROD_REF}) tidak ditemukan di dist. "
                "Bundel tidak dibangun dengan .env.local / VITE_* produksi.")
        return True, f"OK: hanya ref produksi ({PROD_REF}) di {', '.join(prod)}."
    raise SystemExit(f"diharapkan harus 'qa' atau 'prod', bukan {diharapkan!r}")


def main() -> int:
    if len(sys.argv) != 3:
        sys.stderr.write("Pemakaian: python scripts/qa/scan_bundle.py <folder> qa|prod\n")
        return 2
    folder, diharapkan = sys.argv[1], sys.argv[2].lower()
    ok, pesan = periksa(folder, diharapkan)
    if not ok:
        sys.stderr.write("GAGAL: " + pesan + "\n")
        return 1
    print(pesan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
