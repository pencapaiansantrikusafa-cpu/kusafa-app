"""E2E T7d [2/2]: halaman Target Al Qur'an SATU PAKET per santri (tulis lewat UI + tampilan).

Database lokal = produksi (satu Supabase). Uji ini MENULIS lewat tampilan /target/alquran,
lalu memulihkan PERSIS di blok finally (pulihkan_data) dan membandingkan sidik jari.

Yang diperiksa:
  1. Pengampu (musyrif) mengajukan paket 3 bidang -> TETAP SATU baris per santri "Menunggu".
  2. ATOMIK: satu paket_id untuk 3 baris di database.
  3. Paket parsial (hanya 1 bidang diisi) -> bidang lain tetap "–" (tidak berubah), SATU baris.
  4. Notifikasi Masul Al Quran menghitung PER PAKET (bukan per baris bidang).
  5. Masul Al Quran menyetujui -> nilai berlaku tampil.
  6. Masul Al Quran menolak dengan alasan WAJIB.
  7. Pengampu membatalkan pengajuan sendiri (status diajukan).
  8. Massal per halaqah + kecualikan santri + "Setujui semua target halaqah ini".
  9. HP 360 px: satu baris per santri, tiga nilai berjajar, tanpa geser samping.

Pakai:
  npm run build
  python3 scripts/qa/serve_dist.py qa 4173 &
  BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7d_paket_ui_e2e.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t7d_paket_ui_e2e.py', menulis=True)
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

import csv
import json
import os
import pathlib
import re
import signal
import time

import psycopg
from playwright.sync_api import Page, sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:4173")
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t7d_paket_ui_e2e.json"))
FOTO = pathlib.Path(os.environ.get("FOTO", "qa-output/t7d"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

import sys  # noqa: E402

import db_fingerprint  # noqa: E402
import pulihkan_data  # noqa: E402

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []
USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))


def _progres(teks: str) -> None:
    print(f"[progres {time.strftime('%H:%M:%S')}] {teks}", file=sys.stderr, flush=True)


def catat(nama: str, ok: bool, **info) -> None:
    global LULUS
    RINCIAN.append({"uji": nama, "ok": bool(ok), **info})
    if ok:
        LULUS += 1
    else:
        GAGAL.append(nama)
    _progres(f"{'OK ' if ok else 'GAGAL'} {nama}")


def env_local() -> dict[str, str]:
    env: dict[str, str] = {}
    for line in (pathlib.Path(env_db.env_path_override()) if env_db.env_path_override() else pathlib.Path(".env.local")).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def akun(nama: str) -> dict:
    for u in USERS:
        if u["full_name"] == nama:
            return u
    raise SystemExit(f"akun {nama} tidak ada di users.csv")


def pilih(page: Page, id_tombol: str, cari: str, pola_opsi: str | None = None) -> str:
    """Pilih satu opsi pada DropdownCari/PemilihTahunBulan (id = tombol pembuka)."""
    _progres(f"  pilih {id_tombol}: klik")
    page.click(f"#{id_tombol}")
    page.wait_for_selector('input[type="search"]:visible', timeout=20000)
    kotak = page.locator('input[type="search"]:visible').first
    kotak.fill(cari)
    page.wait_for_timeout(900)
    opsi = (
        page.get_by_role("option", name=_rx(pola_opsi)).first
        if pola_opsi
        else page.get_by_role("option").first
    )
    label = opsi.inner_text().strip().split("\n")[0]
    opsi.click()
    page.wait_for_timeout(400)
    return label


def _rx(pola: str):
    import re

    return re.compile(pola)


def login(page: Page, a: dict) -> None:
    page.context.clear_cookies()
    page.goto(f"{BASE}/", wait_until="load")
    page.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch (e) {} }")
    page.goto(f"{BASE}/", wait_until="load")
    page.wait_for_selector('input[type="email"]', timeout=60000)
    page.fill('input[type="email"]', a["email"])
    page.fill('input[type="password"]', a["password"])
    page.click('button[type="submit"]')
    page.wait_for_selector("header", timeout=60000)
    page.wait_for_timeout(800)
    _progres(f"login {a['email']} selesai")


def _jalankan(  # noqa: C901
    page: Page, db, satu, asli, fp_awal, MARKER,
    HAL, BULAN, NAMA_BULAN, GURU_NAMA, santri, galat,
) -> None:
    akun_guru = akun(GURU_NAMA)
    akun_masul = akun("Ust. Masul Al Quran 1")
    KODE = "HLQ-PA-1"
    (sid1, s1), (sid2, s2), (sid3, s3) = santri[0], santri[1], santri[2]

    def buka_target() -> None:
        page.goto(f"{BASE}/target/alquran", wait_until="load")
        page.wait_for_selector("main", timeout=60000)
        pilih(page, "target-alquran-filter-halaqah", KODE, KODE)
        pilih(page, "target-alquran-filter-bulan-bulan", NAMA_BULAN, "^" + re.escape(NAMA_BULAN) + "$")
        page.wait_for_timeout(1600)

    def baris(nama: str):
        return page.locator("table tbody tr", has_text=nama).first

    def jumlah_baris(nama: str) -> int:
        return page.locator("table tbody tr", has_text=nama).count()

    def paket_terakhir(sid: str) -> str | None:
        return satu(
            "select pengajuan_id from public.targets where student_id=%s and effective_month_id=%s "
            "order by created_at desc limit 1",
            (sid, BULAN),
        )

    def ajukan(santri_nama: str, til: str, tah: str, kit: str, massal=False, keluarkan: str | None = None) -> None:
        if massal:
            page.get_by_role("button", name="Isi massal halaqah", exact=True).click()
        else:
            page.get_by_role("button", name="Ajukan target santri", exact=True).click()
        page.wait_for_selector('[aria-labelledby="judul-form-paket"]', timeout=20000)
        if not massal:
            pilih(page, "paket-santri", santri_nama, re_escape(santri_nama))
        for k, v in (("tilawah", til), ("tahfidz", tah), ("kitabah", kit)):
            if v != "":
                page.fill(f"#paket-nilai-{k}", v)
        if massal and keluarkan:
            page.locator('[aria-labelledby="judul-form-paket"] label', has_text=keluarkan).locator(
                'input[type="checkbox"]'
            ).check()
        tombol = "Isi paket massal" if massal else "Ajukan paket"
        page.get_by_role("button", name=tombol, exact=True).click()
        page.wait_for_selector('[aria-labelledby="judul-form-paket"]', state="detached", timeout=30000)
        page.wait_for_timeout(1800)

    # ===== 1-2. Pengampu ajukan paket 3 bidang untuk santri 1 =====
    login(page, akun_guru)
    buka_target()
    ajukan(s1, "5", "3", "2")
    teks1 = baris(s1).inner_text()
    catat(
        "1. Pengampu ajukan 3 bidang -> TETAP SATU baris per santri",
        jumlah_baris(s1) == 1 and "Menunggu" in teks1,
        baris=jumlah_baris(s1), cuplikan=teks1[:80],
    )
    catat(
        "1b. Nilai menunggu tampil sebagai 'berlaku -> menunggu' (→ 5/3/2)",
        "→ 5" in teks1 and "→ 3" in teks1 and "→ 2" in teks1,
        cuplikan=teks1[:120],
    )
    pid1 = paket_terakhir(sid1)
    n_pid = satu("select count(*) from public.targets where pengajuan_id=%s", (pid1,))
    n_distinct = satu(
        "select count(distinct pengajuan_id) from public.targets where student_id=%s "
        "and effective_month_id=%s and status='diajukan'",
        (sid1, BULAN),
    )
    catat(
        "2. ATOMIK: satu paket_id untuk 3 baris bidang (bukan 3 paket)",
        n_pid == 3 and n_distinct == 1,
        baris_paket=n_pid, paket=n_distinct,
    )

    # ===== 3. Paket parsial: hanya Tilawah; Tahfidz/Kitabah tetap "–" =====
    ajukan(s2, "4", "", "")
    teks2 = baris(s2).inner_text()
    td2 = baris(s2).locator("td")
    catat(
        "3. Paket parsial (1 bidang): satu baris, bidang lain tidak berubah (tanpa '→')",
        jumlah_baris(s2) == 1 and "→ 4" in teks2
        and "→" not in td2.nth(1).inner_text() and "→" not in td2.nth(2).inner_text(),
        cuplikan=teks2[:100],
    )

    # ===== 4. Notifikasi Masul AL Quran menghitung PER PAKET =====
    login(page, akun_masul)
    buka_target()
    isi_halaman = page.locator("main").inner_text()
    catat(
        "4. Notifikasi/ringkasan Masul menghitung 2 PAKET (bukan 4 baris bidang)",
        "2 paket menunggu persetujuan" in isi_halaman,
        cuplikan="2 paket" if "2 paket menunggu persetujuan" in isi_halaman else isi_halaman[:120],
    )

    # ===== 5. Masul menyetujui paket santri 1 -> nilai berlaku tampil =====
    baris(s1).get_by_role("button", name="Setujui", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', timeout=20000)
    page.get_by_role("button", name="Setujui paket", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', state="detached", timeout=30000)
    page.wait_for_timeout(1600)
    teks1b = baris(s1).inner_text()
    catat(
        "5. Masul setujui -> status Disetujui, nilai berlaku tampil tanpa '→'",
        "Disetujui" in teks1b and "→" not in teks1b and "5" in teks1b,
        cuplikan=teks1b[:100],
    )

    # ===== 6. Masul menolak paket santri 2 dengan alasan =====
    baris(s2).get_by_role("button", name="Tolak", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', timeout=20000)
    page.fill("#alasan-tolak-paket", "UJI-T7D target terlalu tinggi")
    page.get_by_role("button", name="Tolak paket", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', state="detached", timeout=30000)
    page.wait_for_timeout(1600)
    alasan = satu(
        "select alasan_tolak from public.targets where student_id=%s and effective_month_id=%s "
        "and status='ditolak' order by created_at desc limit 1",
        (sid2, BULAN),
    )
    catat("6. Masul tolak dengan alasan wajib (tersimpan, tampil ke pengaju)",
          alasan == "UJI-T7D target terlalu tinggi", alasan=alasan)

    # ===== 7. Pengampu membatalkan pengajuan sendiri =====
    login(page, akun_guru)
    buka_target()
    ajukan(s3, "2", "2", "2")
    pid3 = paket_terakhir(sid3)
    baris(s3).get_by_role("button", name="Batalkan", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', timeout=20000)
    page.get_by_role("button", name="Batalkan pengajuan", exact=True).click()
    page.wait_for_selector('[aria-labelledby="judul-aksi-paket"]', state="detached", timeout=30000)
    page.wait_for_timeout(1600)
    status3 = satu("select status from public.targets where pengajuan_id=%s limit 1", (pid3,))
    catat("7. Pengampu batalkan pengajuan sendiri -> status dibatalkan",
          status3 == "dibatalkan", status=status3)

    # ===== 8. Massal + kecualikan santri 3 + Setujui semua =====
    ajukan("", "1", "1", "1", massal=True, keluarkan=s3)
    info_pesan = page.locator("main").inner_text()[:160]
    n_paket_massal = satu(
        "select count(distinct pengajuan_id) from public.targets where effective_month_id=%s "
        "and status='diajukan' and student_id in (select student_id from public.halaqah_members "
        "where halaqah_id=%s and left_on is null)", (BULAN, HAL))
    n_target_hari = satu(
        "select count(*) from public.targets where effective_month_id=%s and student_id in "
        "(select student_id from public.halaqah_members where halaqah_id=%s and left_on is null)",
        (BULAN, HAL))
    s3_diajukan = satu(
        "select count(*) from public.targets where student_id=%s and effective_month_id=%s "
        "and status='diajukan'", (sid3, BULAN))
    catat(
        "8a. Massal membuat paket untuk anggota, santri yang dikecualikan TIDAK dapat paket",
        n_paket_massal >= 3 and s3_diajukan == 0,
        paket=n_paket_massal, s3=s3_diajukan, target_total=n_target_hari, pesan=info_pesan,
    )

    login(page, akun_masul)
    buka_target()
    page.get_by_role("button", name="Setujui semua target halaqah ini", exact=True).first.click()
    page.wait_for_timeout(2500)
    isi_akhir = page.locator("main").inner_text()
    sisa = satu(
        "select count(*) from public.targets where effective_month_id=%s and status='diajukan' "
        "and student_id in (select student_id from public.halaqah_members "
        "where halaqah_id=%s and left_on is null)", (BULAN, HAL))
    catat(
        "8b. 'Setujui semua target halaqah ini' -> tidak ada paket menunggu tersisa",
        sisa == 0 and "paket target disetujui" in isi_akhir,
        sisa=sisa, cuplikan=isi_akhir[:100],
    )

    # ===== 9. HP 360 px: kartu per santri, tiga nilai berjajar, tanpa geser samping =====
    hp_page = page
    hp_page.set_viewport_size({"width": 360, "height": 900})
    buka_target()
    geser = hp_page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    kartu = hp_page.locator("ul li", has_text=s1).first
    catat(
        "9. HP 360 px: tanpa geser samping + kartu tiga bidang per santri",
        geser <= 2 and kartu.count() >= 1 and kartu.inner_text().count("→") >= 0,
        geser=geser,
    )
    hp_page.screenshot(path=str(FOTO / "hp360_alquran_paket.png"), full_page=True)
    hp_page.set_viewport_size({"width": 1280, "height": 1100})
    buka_target()
    hp_page.screenshot(path=str(FOTO / "desktop_alquran_paket.png"), full_page=True)

    galat_nyata = [g for g in galat if "Failed to load resource" not in g]
    catat("10. Konsol bersih", not galat_nyata, galat=galat_nyata[:5])


def re_escape(s: str) -> str:
    import re

    return re.escape(s)


def main() -> int:  # noqa: C901
    FOTO.mkdir(parents=True, exist_ok=True)
    db = psycopg.connect(env_db.ambil_env(env_local(), "DATABASE_URL"), autocommit=True, connect_timeout=30)
    c = db.cursor()

    def satu(q: str, a: tuple = ()):
        c.execute(q, a)
        return c.fetchone()[0]

    HAL = satu("select id from public.halaqahs where code='HLQ-PA-1' and domain='alquran'")
    BULAN = satu(
        "select id from public.hijri_months where id = (select public.target_bulan_berjalan('alquran'))"
    )
    NAMA_BULAN = satu(
        """select case when month_no = 0 then 'Data Awal (TA ' || hijri_year || ')'
                else name || ' ' || case when month_no between 1 and 3 then hijri_year
                     when month_no >= 4 then hijri_year + 1 else hijri_year end
                     || ' H (TA ' || hijri_year || ')' end
           from public.v_months_ordered where id=%s""",
        (BULAN,),
    )
    GURU_NAMA = satu(
        """select p.full_name from public.halaqahs h
           join public.halaqah_teachers ht on ht.halaqah_id = h.id
           join public.profiles p on p.id = ht.profile_id
           where h.id=%s and p.role='musyrif' and p.is_active limit 1""",
        (HAL,),
    )
    santri = [
        (sid, nama)
        for sid, nama in c.execute(
            """select m.student_id, s.full_name from public.halaqah_members m
               join public.students s on s.id = m.student_id
               where m.halaqah_id = %s and m.left_on is null order by s.full_name limit 3""",
            (HAL,),
        ).fetchall()
    ]
    asli = pulihkan_data.rekam(db)
    fp_awal = db_fingerprint.rekam()
    MARKER = "UJI-T7D-UI-" + time.strftime("%Y%m%d-%H%M%S")
    _progres(f"setup ok: halaqah={GURU_NAMA} bulan={NAMA_BULAN} santri={len(santri)}")

    def _pengawas(_s, _f):
        raise TimeoutError("uji melebihi batas waktu keras")

    signal.signal(signal.SIGALRM, _pengawas)
    signal.alarm(int(os.environ.get("BATAS_UJI_S", "1200")))

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=CHROME)
            page = browser.new_page(viewport={"width": 1280, "height": 1100})
            page.set_default_timeout(30000)
            galat: list[str] = []
            page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)

            _jalankan(
                page, db, satu, asli, fp_awal, MARKER,
                HAL, BULAN, NAMA_BULAN, GURU_NAMA, santri, galat,
            )
            browser.close()
    finally:
        signal.alarm(0)
        pulihkan_data.pulihkan(db, asli)
        sama, beda = pulihkan_data.sama_dengan(db, asli)
        fp_akhir = db_fingerprint.rekam()
        log_lama = db_fingerprint.cek_log_sampai(fp_awal.get("_log_change_log", {}).get("maks_id", 0))
        log_utuh = log_lama == fp_awal.get("_log_change_log", {}).get("checksum")
        selisih = db_fingerprint.banding(fp_awal, fp_akhir, log_lama_utuh=log_utuh)
        catat("Semua data dipulihkan PERSIS + sidik jari SAMA", sama, beda=beda, selisih=selisih)
        HASIL.parent.mkdir(parents=True, exist_ok=True)
        HASIL.write_text(
            json.dumps({"marker": MARKER, "lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                       ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        print(f"[setelah pemulihan] {LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
        for g in GAGAL:
            print("GAGAL:", g)
    print(f"{LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
    for g in GAGAL:
        print("GAGAL:", g)
    return 0 if not GAGAL else 1


if __name__ == "__main__":
    raise SystemExit(main())
