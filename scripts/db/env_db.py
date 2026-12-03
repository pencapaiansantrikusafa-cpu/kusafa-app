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


def users_csv(lingkungan: str) -> pathlib.Path:
    """Berkas kata sandi akun dummy per lingkungan (T7g-B butir 0b).

    users.prod.csv = kata sandi produksi (TIDAK PERNAH direset).
    users.qa.csv   = kata sandi QA.
    Keduanya gitignored (scripts/seed/output/).
    """
    if lingkungan not in ENV_FILES:
        raise SystemExit(f"lingkungan tidak dikenal: {lingkungan!r} (pakai qa|prod)")
    return ROOT / "scripts" / "seed" / "output" / f"users.{lingkungan}.csv"


def users_csv_untuk_target(default: str = "qa") -> pathlib.Path:
    """Pilih berkas pengguna untuk skrip BACA (login) berdasar target (T7g-B butir 0b).

    Target diambil dari variabel lingkungan BASE_URL bila ada: URL yang memuat
    'vercel' berarti produksi, selain itu QA. Bila BASE_URL tidak diisi, pakai
    `default` (bawaan 'qa' untuk skrip uji).
    """
    base = os.environ.get("BASE_URL", "")
    ling = "prod" if "vercel" in base else ("qa" if base else default)
    return users_csv(ling)


# Target skrip uji (T7g-B butir 2). Pelari QA menyetel QA_TARGET=qa sehingga
# env_local() skrip uji membaca .env.qa.local (QA_DATABASE_URL, dsb.). Di luar
# pelari QA nilainya kosong -> perilaku lama (.env.local = produksi) tidak berubah.
TARGET = os.environ.get("QA_TARGET", "")


def env_file(lingkungan: str) -> pathlib.Path:
    """Berkas .env untuk lingkungan tsb. (untuk skrip yang membaca dict env sendiri)."""
    if lingkungan not in ENV_FILES:
        raise SystemExit(f"lingkungan tidak dikenal: {lingkungan!r} (pakai qa|prod)")
    return ROOT / ENV_FILES[lingkungan]


def env_path_override() -> str:
    """Jalur berkas .env yang harus dipakai skrip uji (T7g-B butir 2).

    Mengembalikan '' bila tidak ada penimpaan (pakai .env.local seperti biasa).
    """
    if TARGET == "qa":
        return str(ROOT / ".env.qa.local")
    return ""


def kunci_env(nama: str) -> str:
    """Petakan nama kunci env bawaan (produksi) ke kunci QA bila TARGET=qa (T7g-B).

    DATABASE_URL -> QA_DATABASE_URL, SUPABASE_URL -> QA_SUPABASE_URL,
    VITE_SUPABASE_URL -> QA_SUPABASE_URL, VITE_SUPABASE_ANON_KEY -> QA_SUPABASE_ANON_KEY,
    SUPABASE_SERVICE_ROLE_KEY -> QA_SUPABASE_SERVICE_ROLE_KEY. Selain itu kembali apa adanya.
    """
    if TARGET != "qa":
        return nama
    petakan = {
        "DATABASE_URL": "QA_DATABASE_URL",
        "SUPABASE_URL": "QA_SUPABASE_URL",
        "VITE_SUPABASE_URL": "QA_SUPABASE_URL",
        "VITE_SUPABASE_ANON_KEY": "QA_SUPABASE_ANON_KEY",
        "SUPABASE_SERVICE_ROLE_KEY": "QA_SUPABASE_SERVICE_ROLE_KEY",
    }
    return petakan.get(nama, nama)


def ambil_env(env: dict, nama: str) -> str:
    """Ambil nilai kunci env bawaan (nama produksi) dari dict env aktif (T7g-B).

    Saat TARGET=qa, `env` berasal dari .env.qa.local (kunci QA_*), jadi nama
    produksi dipetakan dulu lewat kunci_env(). Saat TARGET != qa, perilaku lama.
    """
    return env[kunci_env(nama)]


def baca_env_dict(nama: str = ".env.local") -> dict:
    """Baca berkas .env menjadi dict (dipakai skrip yang memuat env sendiri)."""
    out: dict[str, str] = {}
    for line in open(nama, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def cocok_target(lingkungan: str, nama_skrip: str) -> None:
    """Tolak bila --env TIDAK cocok dengan BASE_URL (T7g-B butir 0b/2).

    Mencegah skrip lingkungan QA mengarah ke server produksi (atau sebaliknya).
    Bila BASE_URL tidak diisi (uji non-browser), tidak ada penimpaan.
    """
    base = os.environ.get("BASE_URL", "")
    if not base:
        return
    target_prod = "vercel" in base
    if (lingkungan == "qa" and target_prod) or (lingkungan == "prod" and not target_prod):
        raise SystemExit(
            f"{nama_skrip}: --env {lingkungan} tidak cocok dengan BASE_URL "
            f"({'produksi' if target_prod else 'lokal/QA'}). Periksa sasaran skrip.")


def guard_qa(nama_skrip: str, menulis: bool = True) -> None:
    """Pengaman awal pelari QA (T7g-B butir 2).

    Bila TARGET == "qa": pastikan host/ref QA BENAR-BENAR BERBEDA dari produksi
    (kalau sama, berhenti — jangan sampai uji QA mengarah ke produksi), lalu
    cetak label "LINGKUNGAN: QA" TANPA rahasia.
    Bila skrip MENULIS dan target produksi: tolak (kecuali pintu --ya-saya-yakin-prod
    yang sudah ditangani masing-masing skrip).
    """
    if TARGET != "qa":
        return
    qa_ref = hostref("qa")
    prod_ref = hostref("prod")
    if qa_ref == prod_ref:
        raise SystemExit(
            f"{nama_skrip}: host/ref QA SAMA dengan produksi ({qa_ref}). "
            "Uji QA tidak boleh mengarah ke produksi. Periksa QA_DATABASE_URL.")
    if menulis:
        print(f"LINGKUNGAN: QA (menulis diizinkan; host {qa_ref[0]}:{qa_ref[1]})")
    else:
        print(f"LINGKUNGAN: QA (baca; host {qa_ref[0]}:{qa_ref[1]})")


def tolak_prod(lingkungan: str, nama_skrip: str, paksa: bool = False) -> None:
    """Skrip yang MENULIS menolak produksi (T7g)."""
    if lingkungan == "prod" and not paksa:
        raise SystemExit(
            f"{nama_skrip}: menulis ke PRODUKSI ditolak. Skrip ini hanya untuk QA "
            "(--env qa). Untuk perbaikan produksi yang disetujui Mudir, jalankan "
            "dengan --env prod --ya-saya-yakin-prod.")


def guard_target(nama_skrip: str, menulis: bool = True) -> None:
    """PINTU PENGAMAN BERSAMA semua skrip uji (T8a, 3 Desember 2026).

    Akar masalah yang ditutup: sebelum ini target ditentukan variabel lingkungan
    (QA_TARGET / BASE_URL) dengan bawaan `.env.local` = PRODUKSI, dan sebagian
    besar skrip uji TIDAK memanggil penjaga apa pun. Akibatnya skrip yang
    dijalankan langsung (tanpa pelari QA, atau dengan BASE_URL ke Vercel) bisa
    MENULIS ke produksi. Penjaga lama (`guard_qa`) tidak berbuat apa-apa saat
    QA_TARGET kosong, jadi bukan pengaman yang sesungguhnya.

    Aturan (satu-satunya penentu target untuk skrip uji):
      - BASE_URL memuat 'vercel'          -> target PRODUKSI.
      - QA_TARGET == 'qa' dan bukan vercel -> target QA.
      - selain itu                          -> target TIDAK JELAS.

    Bawaan AMAN: skrip yang MENULIS hanya boleh berjalan bila target QA PASTI.
    Target produksi ATAU tidak jelas -> DITOLAK sebelum ada koneksi/penulisan.
    Melupakan QA_TARGET/BASE_URL membuat skrip DITOLAK, bukan menulis ke produksi;
    jadi keamanan tidak bergantung pada variabel yang bisa terlupa.

    Skrip BACA (menulis=False) selalu boleh berjalan, termasuk ke produksi
    (membaca tidak berbahaya; dipakai smoke baca-saja & sidik jari produksi),
    tetapi selalu mencetak label target secara eksplisit (tidak ada pengecualian
    diam-diam).
    """
    base = os.environ.get("BASE_URL", "")
    if "vercel" in base:
        target = "prod"
    elif os.environ.get("QA_TARGET") == "qa":
        target = "qa"
    else:
        target = "?"

    if not menulis:
        if target == "prod":
            r = hostref("prod")
            label = f"PRODUKSI (baca; host {r[0]}:{r[1]})"
        elif target == "qa":
            r = hostref("qa")
            label = f"QA (baca; host {r[0]}:{r[1]})"
        else:
            label = "tidak jelas (baca; bawaan .env.local)"
        print(f"LINGKUNGAN: {label}")
        return

    if target == "prod":
        raise SystemExit(
            f"{nama_skrip}: MENULIS KE PRODUKSI DITOLAK. BASE_URL={base!r} menunjuk "
            "produksi (Vercel). Skrip uji yang menulis hanya boleh ke QA "
            "(QA_TARGET=qa + BASE_URL ke server dist-qa, bukan Vercel). "
            "Perbaikan produksi hanya lewat skrip fixes yang disetujui Mudir.")
    if target == "?":
        raise SystemExit(
            f"{nama_skrip}: target TIDAK JELAS, ditolak demi keamanan. Skrip yang "
            "menulis wajib punya target QA yang pasti. Jalankan lewat pelari QA "
            "(menyetel QA_TARGET=qa) atau set QA_TARGET=qa dan BASE_URL ke server "
            "dist-qa (mis. http://127.0.0.1:4173). Bawaan aman: tanpa target yang "
            "jelas, tidak ada penulisan.")
    # target == "qa": pastikan basis data QA benar-benar BUKAN produksi.
    qa_ref = hostref("qa")
    prod_ref = hostref("prod")
    if qa_ref == prod_ref:
        raise SystemExit(
            f"{nama_skrip}: host/ref QA SAMA dengan produksi ({qa_ref}). "
            "QA_DATABASE_URL menunjuk ke produksi; uji yang menulis akan merusak "
            "produksi. Periksa .env.qa.local.")
    print(f"LINGKUNGAN: QA (menulis diizinkan; host {qa_ref[0]}:{qa_ref[1]})")
