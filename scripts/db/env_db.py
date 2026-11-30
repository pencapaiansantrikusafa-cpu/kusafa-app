"""Resolusi koneksi database per lingkungan (T7g).

Sumber nilai:
  - prod (bawaan): .env.local  -> DATABASE_URL / SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY
  - qa           : .env.qa.local -> QA_DATABASE_URL / QA_SUPABASE_URL / QA_SUPABASE_SERVICE_ROLE_KEY

ATURAN PENGAMAN (T7g, perintah Mudir):
  - Nilai QA HANYA diambil dari variabel berawalan QA_ di .env.qa.local. TIDAK PERNAH
    menimpa .env.local dan TIDAK PERNAH menyalin QA_DATABASE_URL ke DATABASE_URL di berkas.
  - Skrip yang MENULIS boleh dipanggil ke QA saja (`--env qa`). Bila dipaksa ke prod,
    skrip menolak (keluar dengan galat) kecuali diberi --ya-saya-yakin-prod (untuk skrip
    perbaikan produksi yang memang disetujui). Seed dan pembuatan akun dummy TIDAK punya
    pintu produksi sama sekali.
  - host/ref basis data bisa dicetak TANPA kata sandi lewat describe() untuk pengaman.
"""
from __future__ import annotations

import os
import pathlib
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parents[2]
ENV_FILES = {"prod": ".env.local", "qa": ".env.qa.local"}
# Nama variabel basis data per lingkungan (database / REST / service-role).
URL_KEYS = {
    "prod": ("DATABASE_URL", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"),
    "qa": ("QA_DATABASE_URL", "QA_SUPABASE_URL", "QA_SUPABASE_SERVICE_ROLE_KEY"),
}


def baca_env(lingkungan: str) -> dict[str, str]:
    """Baca berkas .env lingkungan tsb. menjadi dict (tanpa mencetak nilainya)."""
    if lingkungan not in ENV_FILES:
        raise SystemExit(f"lingkungan tidak dikenal: {lingkungan!r} (pakai qa|prod)")
    path = ROOT / ENV_FILES[lingkungan]
    env: dict[str, str] = {}
    if not path.exists():
        raise SystemExit(f"{ENV_FILES[lingkungan]} tidak ada.")
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def muat(lingkungan: str) -> dict[str, str]:
    """Muat variabel lingkungan proses untuk lingkungan tsb. (setdefault, tidak menimpa)."""
    env = baca_env(lingkungan)
    for k, v in env.items():
        os.environ.setdefault(k, v)
    return env


def database_url(lingkungan: str) -> str:
    keys = URL_KEYS[lingkungan]
    env = baca_env(lingkungan)
    url = env.get(keys[0], "")
    if not url:
        raise SystemExit(f"{keys[0]} belum diisi di {ENV_FILES[lingkungan]}.")
    return url


def supabase_url(lingkungan: str) -> str:
    keys = URL_KEYS[lingkungan]
    env = baca_env(lingkungan)
    return env.get(keys[1], "").rstrip("/")


def service_role_key(lingkungan: str) -> str:
    keys = URL_KEYS[lingkungan]
    env = baca_env(lingkungan)
    return env.get(keys[2], "")


def describe(lingkungan: str) -> str:
    """Host/ref basis data TANPA kata sandi (untuk pengaman sebelum menulis)."""
    u = urllib.parse.urlsplit(database_url(lingkungan))
    return f"{lingkungan}: host={u.hostname} port={u.port} db={u.path.lstrip('/')}"


def hostref(lingkungan: str) -> tuple:
    u = urllib.parse.urlsplit(database_url(lingkungan))
    return (u.hostname, u.port, u.path)


def add_arg(p) -> None:
    """Tambahkan --env qa|prod (bawaan prod) ke parser."""
    p.add_argument("--env", choices=("qa", "prod"), default="prod",
                   help="lingkungan basis data (bawaan: prod)")


def tolak_prod(lingkungan: str, nama_skrip: str, paksa: bool = False) -> None:
    """Skrip yang MENULIS menolak produksi (T7g)."""
    if lingkungan == "prod" and not paksa:
        raise SystemExit(
            f"{nama_skrip}: menulis ke PRODUKSI ditolak. Skrip ini hanya untuk QA "
            "(--env qa). Untuk perbaikan produksi yang disetujui Mudir, jalankan "
            "dengan --env prod --ya-saya-yakin-prod.")
