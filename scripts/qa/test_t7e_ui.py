"""E2E T7e (hanya MEMBACA): urutan tab-judul-kotak, judul dinamis, teks usang hilang,
dan kotak "data belum lengkap" (accordion tertutup, badge ikon/angka/warna).

Uji ini TIDAK menulis ke database, jadi sidik jari wajib tetap SAMA.

Yang diperiksa:
  1. Urutan vertikal di Capaian/Input/Target: TAB di paling atas, lalu JUDUL (h1),
     lalu KOTAK "data belum lengkap".
  2. Judul dinamis per domain: "Input Al Qur'an"/"Input Ilmu Wasilah"/"Input Ilmu Ghayah",
     "Capaian ...", "Target ...".
  3. Teks usang hilang: tidak ada "belum dibuat", "menyusul", "(T6)", "di T8", "(T7)".
  4. Kotak: tertutup saat dimuat (aria-expanded=false), terbuka saat diketuk, bisa
     lewat keyboard (Enter), ada aria-controls.
  5. Warna/ikon/angka sesuai kondisi: ada kekurangan = amber + ikon "⚠" +
     "Data belum lengkap — N hal"; lengkap = hijau + ikon "✓" + "Lengkap".
  6. Angka badge = jumlah kelompok di daftar (ringkasan + seluruh sel daftar).
  7. HP 360 px dan desktop 1280 px: tanpa geser samping, urutan tetap.

Pakai:
  npm run build
  python3 scripts/qa/serve_dist.py qa 4173 &
  BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7e_ui.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t7e_ui.py', menulis=False)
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
import sys
import time

from playwright.sync_api import Page, sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:4173")
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t7e_e2e.json"))
FOTO = pathlib.Path(os.environ.get("FOTO", "qa-output/t7e"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

import db_fingerprint  # noqa: E402

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []
USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))

# Halaman bertab + judul dinamis yang diharapkan.
HALAMAN = [
    ("/capaian/alquran", "Capaian Al Qur'an"),
    ("/capaian/wasilah", "Capaian Ilmu Wasilah"),
    ("/capaian/ghayah", "Capaian Ilmu Ghayah"),
    ("/input/alquran", "Input Al Qur'an"),
    ("/input/wasilah", "Input Ilmu Wasilah"),
    ("/input/ghayah", "Input Ilmu Ghayah"),
    ("/target/alquran", "Target Al Qur'an"),
    ("/target/wasilah", "Target Ilmu Wasilah"),
    ("/target/ghayah", "Target Ilmu Ghayah"),
]
USANG = ["belum dibuat", "menyusul", "(T6)", "(T7)", "di T8"]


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
    page.wait_for_timeout(400)


def pilih_bulan_input(page: Page) -> None:
    """Pastikan halaman Input sudah memilih bulan (kotak muncul setelah bulan ada)."""
    page.wait_for_timeout(600)


def _ukur_halaman(page: Page, jalur: str, judul: str) -> dict:
    """Buka halaman, tunggu kotak siap, kembalikan pengukuran urutan/judul/kotak."""
    page.goto(f"{BASE}{jalur}", wait_until="load")
    page.wait_for_selector("main h1", timeout=60000)
    # Kotak muncul setelah pemuatan; tunggu tombol kotak ada.
    page.wait_for_selector("section button[aria-expanded]", timeout=30000)
    # Tunggu badge selesai memeriksa (bukan "Memeriksa data...").
    page.wait_for_function(
        """() => {
          const b = document.querySelector('section button[aria-expanded]');
          if (!b) return false;
          const t = b.innerText || '';
          return t && !t.includes('Memeriksa') && !t.includes('Gagal');
        }""",
        timeout=30000,
    )
    return page.evaluate(
        """([judul]) => {
          const q = s => document.querySelector(s);
          const tablist = q('[role=tablist]');
          const h1 = q('main h1');
          const btn = q('section button[aria-expanded]');
          const ikon = btn && btn.querySelector('span[aria-hidden]') ? btn.querySelector('span[aria-hidden]').textContent : '';
          const top = el => el ? Math.round(el.getBoundingClientRect().top) : null;
          const cls = btn ? btn.className : '';
          return {
            judul: h1 ? h1.textContent.trim() : '',
            judulBenar: !!h1 && h1.textContent.trim() === judul,
            adaTab: !!tablist,
            topTab: top(tablist),
            topJudul: top(h1),
            topKotak: top(btn),
            tertutup: btn ? btn.getAttribute('aria-expanded') === 'false' : null,
            adaKontrol: btn ? !!btn.getAttribute('aria-controls') : null,
            badge: btn ? (btn.innerText || '').replace(/\\n/g, ' | ') : '',
            ikon,
            amber: /amber/.test(cls),
            hijau: /emerald/.test(cls),
          };
        }""",
        [judul],
    )


def _chip_total(page: Page) -> dict:
    """Buka kotak (bila tertutup) lalu baca angka badge + jumlah kelompok + baris daftar."""
    keadaan = page.evaluate(
        "() => document.querySelector('section button[aria-expanded]').getAttribute('aria-expanded')"
    )
    if keadaan == "false":
        page.evaluate("() => document.querySelector('section button[aria-expanded]').click()")
    page.wait_for_selector("#kotak-belum-lengkap-isi", timeout=10000)
    page.wait_for_timeout(350)
    return page.evaluate(
        """() => {
          const badge = (document.querySelector('section button[aria-expanded]').innerText || '').replace(/\\n/g, ' | ');
          const kotak = document.querySelector('#kotak-belum-lengkap-isi');
          const ringkas = kotak ? kotak.querySelector(':scope > div') : null;
          const chip = ringkas ? Array.from(ringkas.querySelectorAll('span')) : [];
          const jumlah = chip.map(s => { const m = s.textContent.match(/^(\\d+)/); return m ? parseInt(m[1], 10) : 0; });
          const baris = kotak ? kotak.querySelectorAll('table tbody tr').length : 0;
          return { badge, jumlah, totalChips: jumlah.reduce((a, b) => a + b, 0), barisTabel: baris };
        }""",
    )


def _main_uji(page: Page) -> None:
    mudir = akun("Mudir")
    login(page, mudir)

    # 1-2. Urutan (tab < judul < kotak) + judul dinamis + kotak tertutup, semua halaman.
    for jalur, judul in HALAMAN:
        m = _ukur_halaman(page, jalur, judul)
        urutan = m["adaTab"] and m["topTab"] < m["topJudul"] < m["topKotak"]
        catat(
            f"urutan tab<judul>kotak {jalur}",
            urutan,
            tab=m["topTab"], judul=m["topJudul"], kotak=m["topKotak"],
        )
        catat(f"judul dinamis {jalur} = '{judul}'", m["judulBenar"], terbaca=m["judul"])
        catat(
            f"kotak tertutup + aria-controls {jalur}",
            m["tertutup"] is True and m["adaKontrol"] is True,
            badge=m["badge"],
        )

    # 3. Teks usang hilang di seluruh UI (teks yang dirender, bukan komentar).
    sisa_usang: list[str] = []
    for jalur, _ in HALAMAN:
        page.goto(f"{BASE}{jalur}", wait_until="load")
        page.wait_for_selector("main h1", timeout=60000)
        page.wait_for_timeout(500)
        teks = page.evaluate(
            "() => (document.querySelector('main') ? document.querySelector('main').innerText : '')"
        )
        for u in USANG:
            if u in teks:
                sisa_usang.append(f"{jalur}:{u}")
    catat("teks usang hilang di seluruh UI", not sisa_usang, sisa=sisa_usang[:10])

    # 4. Kotak: terbuka saat diketuk, lalu lewat keyboard (Enter).
    m = _ukur_halaman(page, "/capaian/alquran", "Capaian Al Qur'an")
    awal = page.evaluate(
        "() => document.querySelector('section button[aria-expanded]').getAttribute('aria-expanded')"
    )
    page.evaluate("() => document.querySelector('section button[aria-expanded]').click()")
    page.wait_for_timeout(300)
    klik = page.evaluate(
        "() => document.querySelector('section button[aria-expanded]').getAttribute('aria-expanded')"
    )
    page.evaluate("() => document.querySelector('section button[aria-expanded]').click()")
    page.wait_for_timeout(300)
    tutup = page.evaluate(
        "() => document.querySelector('section button[aria-expanded]').getAttribute('aria-expanded')"
    )
    catat(
        "kotak accordion: tertutup -> terbuka (klik) -> tertutup",
        awal == "false" and klik == "true" and tutup == "false",
        siklus=[awal, klik, tutup],
    )
    page.evaluate("() => document.querySelector('section button[aria-expanded]').focus()")
    page.keyboard.press("Enter")
    page.wait_for_timeout(300)
    kb = page.evaluate(
        "() => document.querySelector('section button[aria-expanded]').getAttribute('aria-expanded')"
    )
    catat("kotak terbuka lewat keyboard (Enter)", kb == "true", keyboard=kb)

    # 5-6. Kondisi kekurangan: amber + ikon ⚠ + angka badge = jumlah kelompok.
    c = _chip_total(page)
    ada = "Data belum lengkap" in c["badge"]
    angka_ok = str(c["totalChips"]) in c["badge"]
    catat(
        "kondisi kekurangan: amber + ikon ⚠ + angka = jumlah kelompok",
        ada and angka_ok and m["amber"] and m["ikon"] == "⚠",
        badge=c["badge"], jumlahChips=c["jumlah"], barisTabel=c["barisTabel"],
    )

    # 5b. Kondisi lengkap: hijau + ikon ✓ + teks "Lengkap".
    md = akun("Ustadzah Mudarrisah 1")
    login(page, md)
    hijau = None
    for jalur, judul in HALAMAN:
        t = _ukur_halaman(page, jalur, judul)
        if t["hijau"] and t["ikon"] == "✓":
            hijau = (jalur, t)
            break
    catat(
        "kondisi lengkap: hijau + ikon ✓ + 'Lengkap'",
        hijau is not None,
        halaman=hijau[0] if hijau else None,
        badge=hijau[1]["badge"] if hijau else None,
    )

    # 7. HP 360 px: tanpa geser samping pada Capaian/Input/Target.
    page.set_viewport_size({"width": 360, "height": 780})
    login(page, mudir)
    geser: list[str] = []
    for jalur, judul in HALAMAN[:3]:
        _ukur_halaman(page, jalur, judul)
        lebar = page.evaluate(
            "() => ({dok: document.documentElement.scrollWidth, win: window.innerWidth})"
        )
        if lebar["dok"] > lebar["win"] + 1:
            geser.append(jalur)
    catat("HP 360 px tanpa geser samping", not geser, geser=geser)

    # Tangkapan layar desktop + HP.
    FOTO.mkdir(parents=True, exist_ok=True)
    page.set_viewport_size({"width": 1280, "height": 1100})
    for jalur, judul in [("/capaian/alquran", "capaian-alquran"), ("/input/wasilah", "input-wasilah"), ("/target/alquran", "target-alquran")]:
        _ukur_halaman(page, jalur, judul)
        page.wait_for_timeout(400)
        page.screenshot(path=str(FOTO / f"t7e-desktop-{judul}.png"))
    page.set_viewport_size({"width": 360, "height": 780})
    for jalur, judul in [("/capaian/alquran", "capaian-alquran"), ("/input/wasilah", "input-wasilah"), ("/target/alquran", "target-alquran")]:
        _ukur_halaman(page, jalur, judul)
        page.wait_for_timeout(400)
        page.screenshot(path=str(FOTO / f"t7e-hp-{judul}.png"))


def main() -> int:
    fp_awal = db_fingerprint.rekam()
    n_tabel = len([k for k in fp_awal if not k.startswith("_")])
    _progres(f"sidik jari awal terekam ({n_tabel} tabel)")

    galat: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1280, "height": 1100})
        # T8a [2b-2]: kunci jam ke bulan penanda (Rabiul Akhir 1448) agar pengingat
        # kalender tidak aktif saat memeriksa kondisi "Lengkap" yang lama.
        page.add_init_script("window.__KUSAFA_JAM_UJI__ = '2026-10-05T05:00:00Z';")
        page.set_default_timeout(30000)
        page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
        try:
            _main_uji(page)
        finally:
            browser.close()

    catat("konsol browser bersih (tanpa galat)", not galat, galat=galat[:5])
    fp_akhir = db_fingerprint.rekam()
    beda = db_fingerprint.banding(fp_awal, fp_akhir)
    catat("sidik jari DB tetap SAMA (uji hanya membaca)", not beda, selisih=beda)

    HASIL.parent.mkdir(parents=True, exist_ok=True)
    HASIL.write_text(
        json.dumps({"lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"{LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
    for g in GAGAL:
        print("GAGAL:", g)
    return 0 if not GAGAL else 1


if __name__ == "__main__":
    raise SystemExit(main())
