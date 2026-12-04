#!/usr/bin/env python3
"""E2E T9: tombol aksi SETIAP dialog tidak tertutup bilah menu bawah HP.

Latar: dialog dulu dirender di dalam `<div class="isolate">` milik AppLayout,
sehingga `z-50`-nya kalah dari bilah menu bawah (`z-30`) di konteks akar dan
tombol "Batal"/aksi tertutup di HP. Perbaikan: semua dialog memakai satu
komponen bersama `DialogDasar` (portal ke <body>, footer aksi tetap + safe-area).

Uji ini, pada 360 px dan 1280 px untuk setiap dialog yang bisa dibuka:
  1. mengambil titik tengah TIAP tombol di footer dialog;
  2. `document.elementFromPoint` di titik itu HARUS mengembalikan tombol itu
     sendiri (bukan bilah menu / elemen lain);
  3. tinggi tombol >= 44 px dan seluruh kotaknya di dalam layar;
  4. klik sungguhan pada tombol tutup menutup dialog.
Ditambah pemeriksaan statis: tidak ada `role="dialog"` di luar DialogDasar.

Tidak menulis data: semua dialog ditutup dengan Batal/Tutup.

Pakai: python3 scripts/qa/qa_test.py --hanya test_t9_dialog_aman
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402

import csv
import os
import pathlib
import signal
import sys
import time

from playwright.sync_api import Page, sync_playwright

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:4173")
ROOT = pathlib.Path(__file__).resolve().parents[2]
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t9_dialog_aman.json"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []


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
    raise SystemExit(f"akun {nama} tidak ada di users")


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


# ---------------------------------------------------------------------------
# Pemeriksaan satu dialog pada dua lebar layar.
# ---------------------------------------------------------------------------
JS_TITIK = """(el, pt) => {
  const r = el.getBoundingClientRect();
  const e = document.elementFromPoint(pt.x, pt.y);
  return {
    hit: !!e && (e === el || el.contains(e)),
    tag: e ? e.tagName : null,
    teks: e ? (e.textContent || '').trim().slice(0, 40) : '',
    tinggi: r.height,
    atas: r.top,
    bawah: r.bottom,
    vw: window.innerWidth,
    vh: window.innerHeight,
  };
}"""


def periksa_dialog(page: Page, nama: str, buka, tutup: str = "Batal") -> None:
    for lebar, tinggi in ((360, 780), (1280, 900)):
        page.set_viewport_size({"width": lebar, "height": tinggi})
        page.wait_for_timeout(150)
        try:
            buka(page)
        except Exception as e:  # noqa: BLE001
            catat(f"{nama} @ {lebar}px: dialog bisa dibuka", False, galat=str(e)[:160])
            continue

        d = page.locator("[role=dialog]")
        d.wait_for(timeout=20000)
        page.wait_for_timeout(200)

        tombol = d.locator("[data-dialog-aksi] button")
        jumlah = tombol.count()
        semua_ok = jumlah > 0
        rincian = []
        for i in range(jumlah):
            b = tombol.nth(i)
            box = b.bounding_box()
            if not box:
                semua_ok = False
                rincian.append({"teks": "?", "sebab": "tanpa kotak"})
                continue
            cx = box["x"] + box["width"] / 2
            cy = box["y"] + box["height"] / 2
            info = b.evaluate(JS_TITIK, {"x": cx, "y": cy})
            layar_ok = info["atas"] >= -0.5 and info["bawah"] <= info["vh"] + 0.5
            tinggi_ok = info["tinggi"] >= 43.5
            ok = info["hit"] and layar_ok and tinggi_ok
            semua_ok = semua_ok and ok
            rincian.append({"teks": (b.inner_text() or "").strip()[:30], **info,
                            "layar_ok": layar_ok, "tinggi_ok": tinggi_ok})
        catat(
            f"{nama} @ {lebar}px: elementFromPoint di tengah {jumlah} tombol aksi = tombol itu, "
            ">=44 px, di dalam layar",
            semua_ok,
            rincian=rincian,
        )

        # Klik sungguhan (bukan dispatchEvent) lalu pastikan dialog menutup.
        try:
            d.get_by_role("button", name=tutup, exact=True).click(timeout=15000)
            d.wait_for(state="detached", timeout=15000)
            page.wait_for_timeout(150)
            catat(f"{nama} @ {lebar}px: klik sungguhan '{tutup}' berhasil menutup", True)
        except Exception as e:  # noqa: BLE001
            catat(f"{nama} @ {lebar}px: klik sungguhan '{tutup}' berhasil menutup", False,
                  galat=str(e)[:160])


def periksa_dialog_ukuran(page: Page, nama: str, buka, tutup: str, lebar_buka: int) -> None:
    """Untuk dialog yang pemicunya hanya ada di satu lebar layar: buka di lebar itu,
    lalu periksa tombol pada 360 px dan 1280 px tanpa menutup dialog."""
    page.set_viewport_size({"width": lebar_buka, "height": 780 if lebar_buka == 360 else 900})
    page.wait_for_timeout(150)
    try:
        buka(page)
    except Exception as e:  # noqa: BLE001
        catat(f"{nama}: dialog bisa dibuka", False, galat=str(e)[:160])
        return
    d = page.locator("[role=dialog]")
    d.wait_for(timeout=20000)
    page.wait_for_timeout(200)
    for lebar, tinggi in ((360, 780), (1280, 900)):
        page.set_viewport_size({"width": lebar, "height": tinggi})
        page.wait_for_timeout(250)
        tombol = d.locator("[data-dialog-aksi] button")
        n = tombol.count()
        ok = n > 0
        rincian = []
        for i in range(n):
            b = tombol.nth(i)
            box = b.bounding_box()
            if not box:
                ok = False
                continue
            info = b.evaluate(JS_TITIK, {"x": box["x"] + box["width"] / 2,
                                         "y": box["y"] + box["height"] / 2})
            layar_ok = info["atas"] >= -0.5 and info["bawah"] <= info["vh"] + 0.5
            tinggi_ok = info["tinggi"] >= 43.5
            ok = ok and info["hit"] and layar_ok and tinggi_ok
            rincian.append({"teks": (b.inner_text() or "").strip()[:30], **info,
                            "layar_ok": layar_ok, "tinggi_ok": tinggi_ok})
        catat(f"{nama} @ {lebar}px: elementFromPoint di tengah {n} tombol aksi = tombol itu, "
              ">=44 px, di dalam layar", ok, rincian=rincian)
    page.set_viewport_size({"width": 360, "height": 780})
    page.wait_for_timeout(200)
    try:
        d.get_by_role("button", name=tutup, exact=True).click(timeout=15000)
        d.wait_for(state="detached", timeout=15000)
        catat(f"{nama} @ 360px: klik sungguhan '{tutup}' berhasil menutup", True)
    except Exception as e:  # noqa: BLE001
        catat(f"{nama} @ 360px: klik sungguhan '{tutup}' berhasil menutup", False,
              galat=str(e)[:160])



def buka_ganti_bulan(page: Page) -> None:
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    page.wait_for_selector("section[aria-label='Bulan berjalan']", timeout=40000)
    page.get_by_role("button", name="Ganti bulan berjalan", exact=True).first.click()


def buka_hari_efektif(page: Page) -> None:
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    page.get_by_role("button", name="Ubah Hari Efektif", exact=True).first.click(timeout=40000)


def buka_kunci_bulan(page: Page) -> None:
    page.goto(f"{BASE}/pengaturan/kalender/alquran", wait_until="load")
    page.get_by_role("button", name="Ubah Hari Efektif", exact=True).first.wait_for(timeout=40000)
    kunci = page.get_by_role("button", name="Kunci", exact=True)
    if kunci.count() == 0:
        kunci = page.get_by_role("button", name="Buka kunci", exact=True)
    for b in kunci.all():
        if b.is_visible():
            b.click(timeout=15000)
            return
    raise RuntimeError("tombol Kunci/Buka kunci tidak terlihat")


def klik_terlihat(locator) -> None:
    for b in locator.all():
        try:
            b.scroll_into_view_if_needed(timeout=5000)
        except Exception:  # noqa: BLE001
            pass
        if b.is_visible():
            b.click(timeout=15000)
            return
    raise RuntimeError("tidak ada tombol yang terlihat")


def buka_hapus_capaian(page: Page) -> None:
    page.goto(f"{BASE}/capaian/alquran", wait_until="load")
    page.locator("button[aria-label^='Hapus capaian']").first.wait_for(
        state="attached", timeout=40000)
    klik_terlihat(page.locator("button[aria-label^='Hapus capaian']"))


def pilih_bulan_dengan_target(page: Page, domain: str) -> str:
    """Pilih bulan sampai daftar target memuat >=1 target (hanya membaca)."""
    id_dropdown = f"#target-filter-bulan-{domain}-bulan"
    page.click(id_dropdown)
    page.wait_for_selector("[role=option]", timeout=15000)
    labels = [x.strip() for x in page.locator("[role=option]").all_inner_texts() if x.strip()]
    for i, lab in enumerate(labels):
        if i > 0:
            page.click(id_dropdown)
            page.wait_for_selector("[role=option]", timeout=15000)
        page.get_by_role("option", name=lab, exact=True).first.click()
        page.wait_for_timeout(1200)
        if page.get_by_role("button", name="Riwayat", exact=True).count() > 0:
            return lab
    return ""


def buka_riwayat_santri(page: Page) -> None:
    page.goto(f"{BASE}/target/alquran", wait_until="load")
    page.get_by_role("button", name="Riwayat", exact=True).first.wait_for(
        state="attached", timeout=40000)
    page.wait_for_timeout(500)
    klik_terlihat(page.get_by_role("button", name="Riwayat", exact=True))


def buka_form_paket(page: Page) -> None:
    page.goto(f"{BASE}/target/alquran", wait_until="load")
    page.get_by_role("button", name="Ajukan target santri", exact=True).click(timeout=40000)


def buka_form_target(page: Page) -> None:
    page.goto(f"{BASE}/target/wasilah", wait_until="load")
    page.get_by_role("button", name="Ajukan target", exact=True).click(timeout=40000)


def buka_riwayat_target(page: Page) -> None:
    page.goto(f"{BASE}/target/wasilah", wait_until="load")
    page.wait_for_selector("text=Ajukan target", timeout=40000)
    # Pilih halaqah yang PASTI punya target Ilmu Wasilah (Level 2A, bulan 1).
    page.click("#target-filter-halaqah-wasilah")
    page.wait_for_selector("[role=option]", timeout=15000)
    pilihan = page.locator("[role=option]").filter(has_text="Level 2A").first
    try:
        pilihan.wait_for(timeout=10000)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError("halaqah Level 2A tidak ada di dropdown") from e
    pilihan.click()
    page.wait_for_timeout(800)
    if pilih_bulan_dengan_target(page, "wasilah") == "":
        raise RuntimeError("tidak ada target Ilmu Wasilah pada halaqah Level 2A")
    klik_terlihat(page.get_by_role("button", name="Riwayat", exact=True))


def buka_detail_capaian(page: Page) -> None:
    page.goto(f"{BASE}/capaian/alquran", wait_until="load")
    page.locator("ul.divide-y button").first.click(timeout=40000)


def periksa_statistik() -> None:
    """Semua dialog harus memakai DialogDasar; tidak boleh menyusun overlay sendiri."""
    pelanggar = []
    for f in (ROOT / "src").rglob("*.tsx"):
        if f.name == "DialogDasar.tsx":
            continue
        teks = f.read_text(encoding="utf-8")
        if 'role="dialog"' in teks or "fixed inset-0" in teks:
            pelanggar.append(str(f.relative_to(ROOT)))
    catat("Statis: tidak ada dialog di luar komponen bersama DialogDasar",
          not pelanggar, pelanggar=pelanggar)


def main() -> int:
    signal.alarm(int(os.environ.get("QA_TIMEOUT", "600")))
    HASIL.parent.mkdir(parents=True, exist_ok=True)
    periksa_statistik()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=CHROME)
        ctx = browser.new_context(viewport={"width": 360, "height": 780})
        page = ctx.new_page()
        galat_konsol: list[str] = []
        page.on("console", lambda m: galat_konsol.append(m.text) if m.type == "error" else None)

        login(page, akun("Mudir"))

        periksa_dialog(page, "DialogGantiBulanBerjalan", buka_ganti_bulan, "Batal")
        periksa_dialog(page, "DialogHariEfektif", buka_hari_efektif, "Batal")
        periksa_dialog(page, "DialogKunciBulan", buka_kunci_bulan, "Batal")
        # Tombol hapus per-bidang hanya ada di tampilan desktop; buka di 1280 lalu
        # periksa dialognya pada 360 px (tampilan HP) dan 1280 px.
        periksa_dialog_ukuran(page, "DialogHapusCapaian", buka_hapus_capaian, "Batal", 1280)
        periksa_dialog(page, "DialogRiwayatSantri", buka_riwayat_santri, "Tutup")
        periksa_dialog(page, "FormTargetPaket", buka_form_paket, "Batal")
        periksa_dialog(page, "FormTarget", buka_form_target, "Batal")
        periksa_dialog(page, "DialogRiwayatTarget", buka_riwayat_target, "Tutup")

        # Dialog detail santri hanya punya pemicu di tampilan HP; buka di 360 lalu
        # periksa ulang setelah melebar ke 1280 (dialog tetap terbuka).
        periksa_dialog_ukuran(page, "DialogDetailCapaian", buka_detail_capaian, "Tutup", 360)

        catat("Konsol browser bersih selama uji dialog", not galat_konsol, galat=galat_konsol[:3])
        browser.close()

    import json
    HASIL.write_text(json.dumps({"lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nHASIL: {LULUS} LULUS, {len(GAGAL)} GAGAL")
    if GAGAL:
        for g in GAGAL:
            print(f"  GAGAL: {g}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
