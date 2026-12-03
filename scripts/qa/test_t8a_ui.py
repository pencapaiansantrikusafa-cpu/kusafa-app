#!/usr/bin/env python3
"""E2E T8a [2b-1]: layar Pengaturan kalender (Hari Efektif, keterangan, kunci,
bulan berjalan) per role. Hanya QA; menulis lewat tampilan lalu memulihkan PERSIS.

Cakupan:
  1. Mudir/Admin: semua tab, isi HE bulan 8 + keterangan, validasi HE di bawah
     izin+sakit+alpha DITOLAK, dialog santri terdampak muncul, kunci lalu buka
     kunci, ganti bulan berjalan ke 8 lalu kembali ke 7.
  2. Masul Wasilah: hanya domainnya, isi + kunci, tanpa tombol Buka kunci dan
     Ganti bulan berjalan, akses langsung domain lain dialihkan.
  3. Pengampu: menu Pengaturan tersembunyi dan rute ditolak.
  4. Bulan 0 tanpa isian/kunci; label bulan seragam; input pengampu menolak
     bulan terkunci (pesan di halaman Input).
  5. HP 360 px tanpa geser samping + area sentuh; desktop 1280 px tabel rapi.
  6. Waktu siap halaman < 1,5 detik; respons usang diabaikan saat ganti tab.
  7. Sidik jari QA SAMA sebelum/sesudah (semua perubahan dipulihkan).

Pakai (lewat pelari QA):
  python3 scripts/qa/qa_test.py --hanya test_t8a_ui
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t8a_ui.py', menulis=True)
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

import csv
import json
import os
import pathlib
import signal
import sys
import time

import psycopg
from playwright.sync_api import Page, sync_playwright

import db_fingerprint  # noqa: E402

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:4173")
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t8a_ui.json"))
FOTO = pathlib.Path(os.environ.get("FOTO", "docs/qa/t8a"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []
USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))

BULAN7 = "Rabiul Akhir 1448 H (TA 1447)"
BULAN8 = "Jumadal Ula 1448 H (TA 1447)"
BULAN0 = "Data Awal (TA 1447)"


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


def akun(nama: str) -> dict:
    for u in USERS:
        if u["full_name"] == nama:
            return u
    raise SystemExit(f"akun {nama} tidak ada di users.csv")


def login(page: Page, a: dict) -> None:
    page.context.clear_cookies()
    page.goto(f"{BASE}/", wait_until="load")
    page.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch (e) {} }")
    page.goto(f"{BASE}/", wait_until="load")
    page.wait_for_selector("#email", timeout=60000)
    page.fill("#email", a["email"])
    page.fill("#password", a["password"])
    page.click("button[type=submit]")
    page.wait_for_selector("text=Keluar", timeout=60000)
    page.wait_for_timeout(300)


KONEKSI: list[psycopg.Connection] = []
SNAPSHOT: dict = {}


def _db():
    if not KONEKSI:
        env = env_db.baca_env_dict(str(env_db.env_file("qa")))
        KONEKSI.append(psycopg.connect(env_db.ambil_env(env, "DATABASE_URL"),
                                       autocommit=True, connect_timeout=30))
    return KONEKSI[0]


def rekam_setelan() -> dict:
    c = _db()
    bulan = {no: str(id_) for id_, no in c.execute(
        "select id, month_no from public.hijri_months where month_no in (0,7,8)").fetchall()}
    ids = [bulan[7], bulan[8]]
    baris = c.execute(
        """select month_id, domain::text, effective_days, keterangan, is_locked
           from public.month_domain_settings where month_id = any(%s)""",
        (ids,)).fetchall()
    app = c.execute(
        "select bulan_berjalan_month_id, updated_at, updated_by from public.app_settings where id=1"
    ).fetchone()
    return {"bulan": bulan, "baris": baris, "app": app}


def pulihkan_setelan(s: dict) -> None:
    c = _db()
    ids = [s["bulan"][7], s["bulan"][8]]
    c.execute("delete from public.month_domain_settings where month_id = any(%s)", (ids,))
    for month_id, domain, he, ket, kunci in s["baris"]:
        c.execute(
            """insert into public.month_domain_settings
                 (month_id, domain, effective_days, keterangan, is_locked)
               values (%s, %s::public.domain_kind, %s, %s, %s)""",
            (month_id, domain, he, ket, kunci))
    if s["app"]:
        c.execute(
            "update public.app_settings set bulan_berjalan_month_id=%s, updated_at=%s, updated_by=%s where id=1",
            s["app"])


def _siap(page: Page, judul: str) -> None:
    page.wait_for_selector("main h1", timeout=60000)
    page.wait_for_function(
        """([judul]) => {
          const h = document.querySelector('main h1');
          return h && h.textContent.trim() === judul;
        }""",
        arg=[judul], timeout=30000)
    page.wait_for_selector("table tbody tr, article", state="attached", timeout=30000)


def baris(page: Page, label: str):
    """Baris tabel desktop untuk satu label bulan."""
    return page.locator("table tbody tr", has_text=label).first


def dialog(page: Page):
    return page.locator("[role=dialog]")


def buka_ubah(page: Page, label: str) -> None:
    baris(page, label).get_by_role("button", name="Ubah Hari Efektif").click()
    dialog(page).wait_for(timeout=10000)


def isi_he(page: Page, angka: str, ket: str | None = None) -> None:
    d = dialog(page)
    d.locator("#he-angka").fill(angka)
    if ket is not None:
        d.locator("#he-keterangan").fill(ket)


def kunci_row(page: Page, label: str, aksi: str) -> None:
    tombol = "Kunci" if aksi == "kunci" else "Buka kunci"
    baris(page, label).get_by_role("button", name=tombol, exact=True).click()
    d = dialog(page)
    d.wait_for(timeout=10000)
    d.get_by_role("button", name="Kunci bulan" if aksi == "kunci" else "Buka kunci").click()


def pilih_bulan_dialog(page: Page, label: str) -> None:
    d = dialog(page)
    d.locator("#ganti-bulan-berjalan-bulan").click()
    page.get_by_role("listbox").get_by_role("button", name=label, exact=True).click()
    page.wait_for_timeout(200)


def ganti_bulan(page: Page, label: str) -> None:
    page.get_by_role("button", name="Ganti bulan berjalan", exact=True).first.click()
    d = dialog(page)
    d.wait_for(timeout=10000)
    pilih_bulan_dialog(page, label)
    d.get_by_role("button", name="Ganti bulan berjalan", exact=True).click()
    page.get_by_role("status").filter(has_text="Bulan berjalan diganti").wait_for(timeout=30000)
    page.wait_for_timeout(300)


def tanpa_geser_samping(page: Page) -> bool:
    ukur = page.evaluate("() => ({d: document.documentElement.scrollWidth, w: window.innerWidth})")
    return ukur["d"] <= ukur["w"] + 1


def sentuh_cukup(page: Page) -> bool:
    """Semua tombol aksi di kartu HP minimal 44 px tinggi."""
    return page.evaluate(
        """() => {
          const btns = [...document.querySelectorAll('article button')];
          return btns.length > 0 && btns.every(b => b.getBoundingClientRect().height >= 43.5);
        }""")


def uji_mudir(page: Page) -> None:
    mudir = akun("Mudir")
    login(page, mudir)
    page.set_viewport_size({"width": 1280, "height": 1100})

    # Kinerja: halaman siap < 1,5 detik.
    t0 = time.perf_counter()
    page.goto(f"{BASE}/pengaturan/kalender", wait_until="load")
    _siap(page, "Pengaturan kalender - Al Qur'an")
    ms = (time.perf_counter() - t0) * 1000
    catat("Mudir: halaman siap < 1,5 detik", ms < 1500, ms=round(ms))
    catat("Mudir: /pengaturan dialihkan ke tab Al Qur'an",
          page.url.endswith("/pengaturan/kalender/alquran"), url=page.url)

    # Tab domain lengkap + label bulan seragam.
    tablist = page.get_by_role("tablist")
    tablist.get_by_role("tab", name="Ilmu Wasilah").wait_for(timeout=10000)
    catat("Mudir: tab tiga domain tampil",
          tablist.get_by_role("tab").count() == 3)
    teks = page.locator("main").inner_text()
    catat("Label bulan seragam (bulan 7/8/0)",
          all(x in teks for x in (BULAN7, BULAN8, BULAN0)))

    # Kartu bulan berjalan global + tombol ganti hanya Mudir/Admin.
    kartu = page.locator('section[aria-label="Bulan berjalan"]')
    teks_kartu = kartu.inner_text().lower()
    catat("Mudir: kartu bulan berjalan global",
          BULAN7 in kartu.inner_text() and "semua domain" in teks_kartu)
    catat("Mudir: tombol Ganti bulan berjalan tampil",
          kartu.get_by_role("button", name="Ganti bulan berjalan").is_visible())

    # Bulan 0: tanpa isian HE dan tanpa kunci.
    r0 = baris(page, BULAN0)
    catat("Bulan 0 tanpa isian Hari Efektif dan tanpa kunci",
          r0.get_by_role("button").count() == 0 and "Tidak berlaku" in r0.inner_text())
    # Bulan 8 belum diatur (sebelum diisi).
    catat("Bulan tanpa HE tampil 'belum diatur'",
          "belum diatur" in baris(page, BULAN8).inner_text())

    # Validasi HE < izin+sakit+alpha (bulan 7 punya kehadiran).
    buka_ubah(page, BULAN7)
    isi_he(page, "3")
    dialog(page).get_by_role("button", name="Simpan", exact=True).click()
    galat = dialog(page).locator("[role=alert]")
    galat.wait_for(timeout=20000)
    catat("HE di bawah izin+sakit+alpha ditolak dengan pesan server",
          "tidak boleh lebih kecil" in galat.inner_text(), pesan=galat.inner_text()[:160])
    dialog(page).get_by_role("button", name="Batal").click()

    # Dialog konfirmasi santri terdampak muncul saat mengubah HE bulan berisi kehadiran.
    buka_ubah(page, BULAN7)
    isi_he(page, "18")
    dialog(page).get_by_role("button", name="Simpan", exact=True).click()
    d = dialog(page)
    d.locator("button", has_text="Tetap simpan").wait_for(timeout=20000)
    catat("Dialog santri terdampak muncul dengan jumlah",
          "santri" in d.inner_text() and "Tetap simpan" in d.inner_text())
    d.get_by_role("button", name="Batal").click()

    # Isi HE bulan 8 + keterangan lewat layar.
    buka_ubah(page, BULAN8)
    isi_he(page, "20", "Uji T8a kalender")
    page.screenshot(path=str(FOTO / "desktop-dialog-hari-efektif-1280.png"))
    dialog(page).get_by_role("button", name="Simpan", exact=True).click()
    page.get_by_role("status").filter(has_text="disimpan").wait_for(timeout=30000)
    page.wait_for_timeout(500)
    r8 = baris(page, BULAN8)
    catat("Mudir mengisi HE bulan 8 + keterangan",
          "20 hari" in r8.inner_text() and "Uji T8a kalender" in r8.inner_text())

    # Kunci lalu buka kunci.
    kunci_row(page, BULAN8, "kunci")
    page.get_by_role("status").filter(has_text="dikunci").wait_for(timeout=30000)
    page.wait_for_timeout(500)
    catat("Kunci bulan: status terkunci", "Terkunci" in baris(page, BULAN8).inner_text())
    kunci_row(page, BULAN8, "buka")
    page.get_by_role("status").filter(has_text="dibuka").wait_for(timeout=30000)
    page.wait_for_timeout(500)
    catat("Buka kunci (Mudir): status terbuka", "Terbuka" in baris(page, BULAN8).inner_text())

    # Ganti bulan berjalan ke 8 lalu kembali ke 7.
    page.screenshot(path=str(FOTO / "desktop-kalender-alquran-1280.png"))
    catat("Desktop 1280 px: tabel tampil rapi (kartu HP tersembunyi)",
          page.locator("table").first.is_visible()
          and not page.locator("article").first.is_visible())
    page.get_by_role("button", name="Ganti bulan berjalan", exact=True).first.click()
    d = dialog(page)
    d.wait_for(timeout=10000)
    page.screenshot(path=str(FOTO / "desktop-dialog-bulan-berjalan-1280.png"))
    catat("Dialog ganti bulan berjalan menjelaskan akibatnya",
          all(x in d.inner_text() for x in ("lewat", "pilihan default", "Data belum lengkap")))
    d.get_by_role("button", name="Batal").click()

    ganti_bulan(page, BULAN8)
    catat("Bulan berjalan berubah ke bulan 8",
          BULAN8 in page.locator('section[aria-label="Bulan berjalan"]').inner_text())
    ganti_bulan(page, BULAN7)
    catat("Bulan berjalan kembali ke bulan 7",
          BULAN7 in page.locator('section[aria-label="Bulan berjalan"]').inner_text())

    # Ganti tab cepat: hasil akhir harus sesuai tab terakhir (respons usang diabaikan).
    page.get_by_role("tab", name="Ilmu Wasilah").click()
    page.get_by_role("tab", name="Ilmu Ghayah").click()
    _siap(page, "Pengaturan kalender - Ilmu Ghayah")
    catat("Ganti tab cepat: judul akhir sesuai tab terakhir",
          "Ilmu Ghayah" in page.locator("main h1").inner_text())


def uji_masul(page: Page) -> None:
    masul = akun("Ust. Masul Wasilah")
    login(page, masul)
    page.set_viewport_size({"width": 1280, "height": 1100})
    page.goto(f"{BASE}/pengaturan/kalender", wait_until="load")
    _siap(page, "Pengaturan kalender - Ilmu Wasilah")
    catat("Masul Wasilah: diarahkan ke tab domainnya",
          page.url.endswith("/pengaturan/kalender/wasilah"), url=page.url)
    catat("Masul Wasilah: tidak ditawari tab domain lain", page.get_by_role("tab").count() == 0)
    kartu = page.locator('section[aria-label="Bulan berjalan"]')
    catat("Masul Wasilah: tanpa tombol Ganti bulan berjalan",
          kartu.get_by_role("button", name="Ganti bulan berjalan").count() == 0)

    # Akses langsung domain lain dialihkan ke domainnya.
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    page.wait_for_timeout(800)
    catat("Masul Wasilah: akses langsung domain lain ditolak/dialihkan",
          page.url.endswith("/pengaturan/kalender/wasilah")
          and "Ilmu Wasilah" in page.locator("main h1").inner_text())

    # Isi HE bulan 8 domainnya, lalu kunci.
    _siap(page, "Pengaturan kalender - Ilmu Wasilah")
    buka_ubah(page, BULAN8)
    isi_he(page, "21", "Uji Masul Wasilah")
    dialog(page).get_by_role("button", name="Simpan", exact=True).click()
    page.get_by_role("status").filter(has_text="disimpan").wait_for(timeout=30000)
    page.wait_for_timeout(500)
    catat("Masul Wasilah: mengisi HE bulan 8 domainnya",
          "21 hari" in baris(page, BULAN8).inner_text())

    kunci_row(page, BULAN8, "kunci")
    page.get_by_role("status").filter(has_text="dikunci").wait_for(timeout=30000)
    page.wait_for_timeout(500)
    r8 = baris(page, BULAN8)
    catat("Masul Wasilah: boleh mengunci domainnya", "Terkunci" in r8.inner_text())
    catat("Masul Wasilah: tombol Buka kunci tersembunyi",
          page.get_by_role("button", name="Buka kunci", exact=True).count() == 0
          and "Buka kunci hanya Mudir/Admin" in r8.inner_text())

    # HP 360: kartu per bulan, tanpa geser samping, area sentuh >= 44 px.
    page.set_viewport_size({"width": 360, "height": 780})
    page.goto(f"{BASE}/pengaturan/kalender/wasilah", wait_until="load")
    _siap(page, "Pengaturan kalender - Ilmu Wasilah")
    catat("Masul 360 px: tanpa geser samping", tanpa_geser_samping(page))
    catat("Masul 360 px: kartu per bulan (tabel lebar tidak tampil)",
          not page.locator("table").first.is_visible())
    page.screenshot(path=str(FOTO / "masul-kalender-wasilah-360.png"), full_page=True)
    page.locator("article", has_text=BULAN8).screenshot(
        path=str(FOTO / "mobile-kartu-bulan-360.png"))


def uji_pengampu_dan_input(page: Page) -> None:
    # Pengampu: bulan terkunci ditolak di halaman Input.
    pengampu = akun("Ustadz Mudarris 1")
    login(page, pengampu)
    page.set_viewport_size({"width": 360, "height": 780})
    page.goto(f"{BASE}/input/wasilah", wait_until="load")
    page.wait_for_selector("text=Bulan ini sudah dikunci", timeout=60000)
    tombol = page.get_by_role("button", name="Simpan capaian & target")
    catat("Input pengampu: bulan terkunci ditolak dengan pesan jelas",
          "Hanya Mudir atau Admin" in page.locator("text=Bulan ini sudah dikunci").first.inner_text()
          and tombol.is_disabled())
    page.screenshot(path=str(FOTO / "input-wasilah-terkunci-360.png"), full_page=True)
    catat("Input 360 px: tanpa geser samping", tanpa_geser_samping(page))

    # Pengampu: menu Pengaturan tersembunyi + rute ditolak (musyrif).
    musyrif = akun("Ust. Fulan 1")
    login(page, musyrif)
    page.set_viewport_size({"width": 360, "height": 780})
    menu = page.locator("nav[aria-label='Menu bawah']")
    menu.wait_for(timeout=10000)
    catat("Musyrif: menu Pengaturan tersembunyi", "Pengaturan" not in menu.inner_text())
    page.screenshot(path=str(FOTO / "musyrif-menu-tanpa-pengaturan-360.png"))
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    page.wait_for_timeout(800)
    catat("Musyrif: rute Pengaturan ditolak",
          "/pengaturan" not in page.url
          and "Pengaturan kalender" not in page.locator("main h1").inner_text())

    # Mudarris: rute juga ditolak walau bukan domainnya.
    mudarris = akun("Ustadzah Mudarrisah 1")
    login(page, mudarris)
    page.goto(f"{BASE}/pengaturan/kalender/wasilah", wait_until="load")
    page.wait_for_timeout(800)
    catat("Mudarris: rute Pengaturan ditolak",
          "/pengaturan" not in page.url
          and "Pengaturan kalender" not in page.locator("main h1").inner_text())


def uji_hp_mudir(page: Page) -> None:
    login(page, akun("Mudir"))
    page.set_viewport_size({"width": 360, "height": 780})
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    _siap(page, "Pengaturan kalender - Al Qur'an")
    catat("Mudir 360 px: tanpa geser samping", tanpa_geser_samping(page))
    catat("Mudir 360 px: area sentuh kartu >= 44 px", sentuh_cukup(page))
    page.screenshot(path=str(FOTO / "mobile-kalender-alquran-360.png"), full_page=True)


def main() -> int:
    env_db.cocok_target("qa", "test_t8a_ui.py")
    env_db.guard_qa("test_t8a_ui.py", menulis=True)
    FOTO.mkdir(parents=True, exist_ok=True)
    HASIL.parent.mkdir(parents=True, exist_ok=True)

    global SNAPSHOT
    SNAPSHOT = rekam_setelan()
    fp_awal = db_fingerprint.rekam()
    _progres("snapshot setelan + sidik jari awal terekam")

    def batas_waktu(_signum, _frame):
        raise TimeoutError("batas waktu uji T8a UI")

    signal.signal(signal.SIGALRM, batas_waktu)
    signal.alarm(840)
    galat_konsol: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=CHROME)
            page = browser.new_page(viewport={"width": 1280, "height": 1100})
            page.set_default_timeout(30000)
            def _konsol(m):
                # 400 dari uji validasi Hari Efektif memang diharapkan (supabase-js).
                if m.type == "error" and "status of 400" not in m.text:
                    galat_konsol.append(m.text)

            page.on("console", _konsol)
            try:
                uji_mudir(page)
                uji_masul(page)
                uji_pengampu_dan_input(page)
                uji_hp_mudir(page)
            finally:
                browser.close()
            catat("Konsol browser bersih (tanpa galat)", not galat_konsol, galat=galat_konsol[:5])
    except Exception as e:  # noqa: BLE001
        catat("Uji berjalan sampai selesai", False, galat=str(e)[:300])
    finally:
        signal.alarm(0)
        try:
            pulihkan_setelan(SNAPSHOT)
            _progres("setelan dipulihkan")
        except Exception as e:  # noqa: BLE001
            catat("Pemulihan setelan berhasil", False, galat=str(e)[:300])
        finally:
            if KONEKSI:
                KONEKSI[0].close()

    fp_akhir = db_fingerprint.rekam()
    beda = db_fingerprint.banding(fp_awal, fp_akhir)
    catat("Sidik jari QA tetap SAMA (semua perubahan dipulihkan)", not beda, selisih=beda)

    HASIL.write_text(
        json.dumps({"lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")
    print(f"{LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
    for g in GAGAL:
        print("GAGAL:", g)
    return 0 if not GAGAL else 1


if __name__ == "__main__":
    raise SystemExit(main())
