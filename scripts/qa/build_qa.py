#!/usr/bin/env python3
"""Bangun dist-qa (mode qa) dengan HANYA ref QA, lalu pindai (gagal-tertutup).

Akar masalah (3 Des 2026): `npm run qa:build` dulu hanya menjalankan
`vite build --mode qa` TANPA menyetel VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY.
Vite lalu memakai `.env.local` (PRODUKSI) -> dist-qa memuat ref produksi -> uji UI
terhadap dist-qa menulis ke database PRODUKSI.

Perbaikan (dua lapis):
  1. Paksa VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY dari QA_SUPABASE_* di
     `.env.qa.local`, MENIMPA nilai warisan apa pun (process env / .env.local).
  2. Sesudah build, pindai dist-qa: bila ada ref produksi atau ref QA tidak ada,
     build GAGAL dan dist-qa dipindahkan ke `dist-qa.TIDAK-LAYAK` (tidak disajikan).

Dipanggil oleh `npm run qa:build` dan `scripts/qa/qa_prepare.py`.
Tidak menyentuh database, tidak men-deploy. Tidak pernah mencetak kunci/token.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "db"))
import scan_bundle  # noqa: E402


def baca_env_qa() -> dict:
    import env_db  # hanya stdlib; tidak membuka koneksi
    return env_db.baca_env_dict(str(ROOT / ".env.qa.local"))


def siapkan_env_qa(env: dict) -> str:
    url = (env.get("QA_SUPABASE_URL") or "").strip().rstrip("/")
    anon = (env.get("QA_SUPABASE_ANON_KEY") or "").strip()
    if not url or not anon:
        sys.exit("Build QA DITOLAK: .env.qa.local kurang QA_SUPABASE_URL / QA_SUPABASE_ANON_KEY.")
    if scan_bundle.QA_REF not in url:
        sys.exit(f"Build QA DITOLAK: QA_SUPABASE_URL tidak memuat ref QA {scan_bundle.QA_REF}.")
    # Paksa (bukan setdefault): jangan biarkan nilai produksi dari shell/.env.local ikut.
    import os
    os.environ["VITE_SUPABASE_URL"] = url
    os.environ["VITE_SUPABASE_ANON_KEY"] = anon
    return url


def tandai_tidak_layak(dist: pathlib.Path) -> None:
    """Pindahkan dist-qa yang salah ke dist-qa.TIDAK-LAYAK agar tidak pernah disajikan."""
    sasaran = ROOT / "dist-qa.TIDAK-LAYAK"
    if sasaran.exists():
        shutil.rmtree(sasaran, ignore_errors=True)
    try:
        dist.rename(sasaran)
        print(f"dist-qa dipindahkan ke {sasaran.name} (tidak layak disajikan).")
    except OSError as e:
        print(f"PERINGATAN: gagal memindahkan dist-qa: {e}")


def bangun_qa() -> None:
    env = baca_env_qa()
    siapkan_env_qa(env)
    print(f"LINGKUNGAN: QA (frontend ref {scan_bundle.QA_REF})")
    print("Membangun dist-qa (vite build --mode qa) ...")
    hasil = subprocess.run(["npx", "vite", "build", "--mode", "qa"], cwd=ROOT)
    dist = ROOT / "dist-qa"
    if hasil.returncode != 0:
        sys.exit("Build dist-qa GAGAL (vite).")
    if not (dist / "index.html").exists():
        sys.exit("dist-qa/index.html tidak ditemukan setelah build.")
    ok, pesan = scan_bundle.periksa(dist, "qa")
    if not ok:
        tandai_tidak_layak(dist)
        sys.exit(f"Build dist-qa DITOLAK: {pesan}")
    print(f"dist-qa SIAP. {pesan}")


if __name__ == "__main__":
    bangun_qa()
