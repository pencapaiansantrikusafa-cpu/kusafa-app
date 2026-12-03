#!/usr/bin/env python3
"""E2E T8a [2b-2]: tanggal Hijriah di header + pengingat pergantian bulan.

Hanya QA. Uji ini MENULIS penanda `app_settings` dan satu baris HE bulan 8
(alquran) sementara, lalu memulihkannya PERSIS di blok finally; sidik jari QA
harus SAMA. Tidak ada migrasi.

Skenario (jam disuntik lewat window.__KUSAFA_JAM_UJI__, zona Asia/Jakarta):
  1. Penanda tertinggal 2 bulan (Rabiul Akhir 1448 -> Jumadal Akhir 1448).
  2. Bulan sama (Rabiul Akhir 1448), HE bulan berjalan terisi, HE bulan
     sesudahnya kosong -> pengingat diam, lencana boleh "Lengkap".
  3. Penanda lebih baru (Jumadal Ula 1448) -> pengingat diam.
  4. HE bulan sesudah penanda sudah diisi -> pengingat aktif.
  5. HE bulan berjalan kosong -> pengampu tidak melihat "Lengkap"; angka N
     tidak bertambah; pengingat hilang setelah HE diisi.
  6. Intl Umm al-Qura tidak tersedia -> tanggal header tidak tampil, tanpa galat,
     layout header tidak rusak.

Header diuji di 1280 px dan 360 px, semua role: tanggal tampil, label
"Umm al-Qura" di desktop, bentuk ringkas di HP, tanpa geser samping, tombol
Keluar >= 44 px.

Pakai (lewat pelari QA):
  python3 scripts/qa/qa_test.py --hanya test_t8a_pengingat
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import sys
import time

import psycopg
from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "db"))
import db_fingerprint  # noqa: E402
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t8a_pengingat.py', menulis=True)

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

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:4173")
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t8a_pengingat.json"))
FOTO = pathlib.Path(os.environ.get("FOTO", "qa-output/t8a_pengingat"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []
USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))

# Jam uji (UTC). Intl memakai Asia/Jakarta.
JAM_TERTINGGAL = "2026-12-03T05:00:00Z"  # 23 Jumadal Akhir 1448
JAM_SAMA = "2026-10-05T05:00:00Z"        # 24 Rabiul Akhir 1448
JAM_BULAN8 = "2026-10-20T05:00:00Z"      # 9 Jumadal Ula 1448

KONEKSI: list[psycopg.Connection] = []
SNAPSHOT: dict = {}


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
    raise SystemExit(f"akun {nama} tidak ada di users.qa.csv")


def _db() -> psycopg.Connection:
    if not KONEKSI:
        env = env_db.baca_env_dict(str(env_db.env_file("qa")))
        KONEKSI.append(
            psycopg.connect(
                env_db.ambil_env(env, "DATABASE_URL"),
                autocommit=True,
                connect_timeout=30,
            )
        )
    return KONEKSI[0]


def _id_bulan(month_no: int) -> str:
    c = _db()
    row = c.execute(
        """select m.id from public.hijri_months m
           join public.academic_years ay on ay.id = m.academic_year_id
           where m.month_no = %s
           order by ay.hijri_year desc limit 1""",
        (month_no,),
    ).fetchone()
    if not row:
        raise SystemExit(f"bulan {month_no} tidak ada di QA")
    return str(row[0])


def rekam() -> dict:
    c = _db()
    app = c.execute(
        "select bulan_berjalan_month_id, updated_at, updated_by from public.app_settings where id=1"
    ).fetchone()
    bulan8 = _id_bulan(8)
    he8 = c.execute(
        """select month_id, domain::text, effective_days, is_locked, keterangan
           from public.month_domain_settings where month_id = %s""",
        (bulan8,),
    ).fetchall()
    return {"app": app, "bulan8": bulan8, "he8": he8}


def _tanpa_trigger(c: psycopg.Connection) -> None:
    # Perubahan setup/restore uji tidak perlu mengotori change_log.
    c.execute("set session_replication_role = replica")


def _dengan_trigger(c: psycopg.Connection) -> None:
    c.execute("set session_replication_role = origin")


def set_penanda(month_no: int) -> None:
    c = _db()
    _tanpa_trigger(c)
    try:
        c.execute(
            "update public.app_settings set bulan_berjalan_month_id = %s where id = 1",
            (_id_bulan(month_no),),
        )
    finally:
        _dengan_trigger(c)


def set_he8(he: int | None) -> None:
    c = _db()
    _tanpa_trigger(c)
    try:
        c.execute(
            "delete from public.month_domain_settings where month_id = %s and domain = 'alquran'",
            (_id_bulan(8),),
        )
        if he is not None:
            c.execute(
                """insert into public.month_domain_settings
                     (month_id, domain, effective_days, is_locked, keterangan)
                   values (%s, 'alquran'::public.domain_kind, %s, false, null)""",
                (_id_bulan(8), he),
            )
    finally:
        _dengan_trigger(c)


def pulihkan(s: dict) -> None:
    c = _db()
    _tanpa_trigger(c)
    try:
        c.execute(
            """update public.app_settings
               set bulan_berjalan_month_id = %s, updated_at = %s, updated_by = %s
               where id = 1""",
            s["app"],
        )
        c.execute(
            "delete from public.month_domain_settings where month_id = %s",
            (s["bulan8"],),
        )
        for month_id, domain, he, kunci, ket in s["he8"]:
            c.execute(
                """insert into public.month_domain_settings
                     (month_id, domain, effective_days, is_locked, keterangan)
                   values (%s, %s::public.domain_kind, %s, %s, %s)""",
                (month_id, domain, he, kunci, ket),
            )
    finally:
        _dengan_trigger(c)


# ---------------------------------------------------------------------------
# Bantuan Playwright
# ---------------------------------------------------------------------------
def pasang_jam(page: Page, iso: str) -> None:
    """Suntik jam uji; skrip terakhir menang karena dijalankan paling akhir."""
    page.add_init_script(f"window.__KUSAFA_JAM_UJI__ = {iso!r};")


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


def ukur_header(page: Page) -> dict:
    return page.evaluate(
        """() => {
          const h = document.querySelector('header');
          if (!h) return null;
          const btn = Array.from(h.querySelectorAll('button'))
            .find(b => (b.textContent || '').trim() === 'Keluar');
          const r = btn ? btn.getBoundingClientRect() : null;
          return {
            teks: (h.innerText || '').replace(/\\n/g, ' | '),
            keluarTinggi: r ? Math.round(r.height) : 0,
            keluarLebar: r ? Math.round(r.width) : 0,
            geser: document.documentElement.scrollWidth > window.innerWidth + 1,
            adaTombolKeluar: !!btn,
          };
        }"""
    )


def buka_kotak(page: Page, jalur: str) -> dict:
    """Buka halaman, tunggu kotak selesai memeriksa, baca lencana + pengingat."""
    page.goto(f"{BASE}{jalur}", wait_until="load")
    page.wait_for_selector("section button[aria-expanded]", timeout=30000)
    page.wait_for_function(
        """() => {
          const b = document.querySelector('section button[aria-expanded]');
          if (!b) return false;
          const t = b.innerText || '';
          return t && !t.includes('Memeriksa') && !t.includes('Gagal');
        }""",
        timeout=30000,
    )
    page.wait_for_timeout(200)
    return page.evaluate(
        """() => {
          const sec = document.querySelector('section');
          const btn = sec.querySelector('button[aria-expanded]');
          const peng = sec.querySelector('[data-pengingat="kalender"]');
          const teks = btn ? (btn.innerText || '').replace(/\\n/g, ' | ') : '';
          const m = teks.match(/—\\s*(\\d+)\\s*hal/);
          return {
            badge: teks,
            lengkap: /(^|\\|)\\s*✓?\\s*Lengkap\\s*(\\||$)/.test(teks) && !/belum lengkap/i.test(teks),
            angkaN: m ? parseInt(m[1], 10) : 0,
            teksPengingat: peng ? (peng.innerText || '').replace(/\\n/g, ' ') : null,
            adaTautan: peng ? !!peng.querySelector('a') : false,
          };
        }"""
    )


def catat_header(page: Page, label: str) -> None:
    """Ukur header di 1280 px dan 360 px; tanggal tampil, tanpa geser, Keluar >= 44."""
    page.set_viewport_size({"width": 1280, "height": 900})
    page.wait_for_timeout(200)
    d = ukur_header(page)
    catat(
        f"{label} 1280: tanggal 23 Jumadal Akhir 1448 H + Umm al-Qura",
        bool(d) and "23 Jumadal Akhir 1448 H" in d["teks"] and "Umm al-Qura" in d["teks"],
        teks=d["teks"] if d else None,
    )
    catat(
        f"{label} 1280: Keluar >= 44 px + tanpa geser samping",
        bool(d) and d["keluarTinggi"] >= 44 and not d["geser"],
        tinggi=d["keluarTinggi"] if d else 0,
        geser=d["geser"] if d else None,
    )
    page.set_viewport_size({"width": 360, "height": 780})
    page.wait_for_timeout(300)
    m = ukur_header(page)
    catat(
        f"{label} 360: bentuk ringkas 23 Jum. Akhir 1448 H, label Umm al-Qura disembunyikan",
        bool(m) and "23 Jum. Akhir 1448 H" in m["teks"] and "Umm al-Qura" not in m["teks"],
        teks=m["teks"] if m else None,
    )
    catat(
        f"{label} 360: Keluar >= 44 px + tanpa geser samping",
        bool(m) and m["keluarTinggi"] >= 44 and not m["geser"],
        tinggi=m["keluarTinggi"] if m else 0,
        geser=m["geser"] if m else None,
    )
    page.set_viewport_size({"width": 1280, "height": 900})


def skenario_pengingat(page: Page, mudir: dict, pengampu: dict) -> None:
    """Pemicu D: tanggal lewat, HE bulan sesudah terisi, HE berjalan kosong."""
    # 1. Penanda tertinggal 2 bulan: 23 Jumadal Akhir 1448 vs penanda Rabiul Akhir.
    set_penanda(7)
    set_he8(None)
    pasang_jam(page, JAM_TERTINGGAL)
    login(page, mudir)
    h = buka_kotak(page, "/capaian/alquran")
    t = h["teksPengingat"] or ""
    catat(
        "1. penanda tertinggal 2 bulan: pengingat aktif + sebut bulan, tanpa tanggal pasti",
        "Sudah masuk Jumadal Akhir 1448 H" in t
        and "Rabiul Akhir 1448 H" in t
        and "23 " not in t
        and "Pengaturan kalender" in t,
        pengingat=t,
    )
    catat("1. pengingat tanpa tautan kalender", h["teksPengingat"] is not None and not h["adaTautan"])

    # 2. Bulan sama (24 Rabiul Akhir 1448), HE berjalan terisi, HE berikut kosong.
    set_penanda(7)
    set_he8(None)
    pasang_jam(page, JAM_SAMA)
    login(page, mudir)
    h = buka_kotak(page, "/capaian/alquran")
    catat(
        "2. bulan sama: pengingat diam (tidak ada strip)",
        h["teksPengingat"] is None,
        badge=h["badge"],
    )

    # 3. Penanda lebih baru (Jumadal Ula) + HE-nya terisi: pengingat diam.
    set_penanda(8)
    set_he8(20)
    pasang_jam(page, JAM_SAMA)
    login(page, mudir)
    h = buka_kotak(page, "/capaian/alquran")
    catat("3. penanda lebih baru: pengingat diam", h["teksPengingat"] is None, badge=h["badge"])

    # 4. HE bulan SESUDAH penanda sudah diisi: pengingat aktif; angka N tidak bertambah.
    #    Dipakai pengampu yang kekurangan datanya nol, supaya angka N murni dari pengingat.
    set_penanda(7)
    set_he8(20)
    pasang_jam(page, JAM_SAMA)
    login(page, pengampu)
    h = buka_kotak(page, "/capaian/alquran")
    t = h["teksPengingat"] or ""
    catat(
        "4. HE bulan sesudah terisi: pengingat aktif menyebut HE Jumadal Ula 1448 H",
        "Hari Efektif Jumadal Ula 1448 H sudah diisi" in t and "Rabiul Akhir 1448 H" in t,
        pengingat=t,
    )
    catat(
        "4. pengingat tidak menambah angka N (lencana tanpa '— N hal')",
        h["angkaN"] == 0 and "belum lengkap" in h["badge"].lower(),
        badge=h["badge"],
    )

    # 5. Pengampu: HE bulan berjalan kosong -> tidak boleh "Lengkap", angka N tetap 0.
    set_penanda(8)
    set_he8(None)
    pasang_jam(page, JAM_BULAN8)
    login(page, pengampu)
    h = buka_kotak(page, "/capaian/alquran")
    t = h["teksPengingat"] or ""
    catat(
        "5. pengampu, HE bulan berjalan kosong: pengingat aktif + ajakan hubungi, bukan tautan",
        "Hari Efektif Jumadal Ula 1448 H belum diisi" in t
        and "Hubungi Mudir/Admin atau Masul Al Qur'an" in t
        and not h["adaTautan"],
        pengingat=t,
    )
    catat(
        "5. pengampu tidak melihat 'Lengkap' dan angka N tidak bertambah",
        not h["lengkap"] and h["angkaN"] == 0,
        badge=h["badge"],
    )
    set_he8(20)
    page.reload(wait_until="load")
    h = buka_kotak(page, "/capaian/alquran")
    catat("5. setelah HE bulan berjalan diisi: pengingat hilang", h["teksPengingat"] is None)

    # 5b. Cakupan HE: bulan berjalan lebih dulu, lalu "+N bulan sebelumnya".
    set_penanda(12)
    set_he8(None)
    pasang_jam(page, JAM_BULAN8)
    login(page, mudir)
    buka_kotak(page, "/capaian/alquran")
    page.evaluate(
        "() => { const b=document.querySelector('section button[aria-expanded]');"
        " if (b && b.getAttribute('aria-expanded')==='false') b.click(); }"
    )
    page.wait_for_selector("#kotak-belum-lengkap-isi", timeout=10000)
    page.wait_for_timeout(200)
    he = page.evaluate(
        """() => {
          const p = Array.from(document.querySelectorAll('#kotak-belum-lengkap-isi p'))
            .find(x => (x.textContent || '').includes('Hari Efektif belum diatur'));
          return p ? (p.innerText || '').replace(/\\n/g, ' ') : null;
        }"""
    )
    catat(
        "5b. daftar HE: bulan berjalan lebih dulu, lalu '+4 bulan sebelumnya'",
        bool(he) and "Ramadhan" in he and "+4 bulan sebelumnya" in he,
        teks=he,
    )


def skenario_intl(page: Page, mudir: dict) -> None:
    """Intl Umm al-Qura tidak tersedia: header tanpa tanggal, tanpa galat/layout rusak."""
    pasang_jam(page, JAM_TERTINGGAL)
    page.add_init_script(
        """
        (() => {
          const Asli = Intl.DateTimeFormat;
          Intl.DateTimeFormat = function (locale, opts) {
            const teks = String(locale || '');
            if (teks.includes('islamic-umalqura') || (opts && opts.calendar === 'islamic-umalqura')) {
              throw new RangeError('uji: Intl Umm al-Qura tidak tersedia');
            }
            return new Asli(locale, opts);
          };
        })();
        """
    )
    galat: list[str] = []
    page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
    login(page, mudir)
    h = ukur_header(page)
    catat(
        "6. Intl tidak tersedia: tanggal header tidak tampil, Keluar tetap ada",
        bool(h) and "1448 H" not in h["teks"] and h["adaTombolKeluar"],
        teks=h["teks"] if h else None,
    )
    page.set_viewport_size({"width": 360, "height": 780})
    page.wait_for_timeout(300)
    m = ukur_header(page)
    catat(
        "6. Intl tidak tersedia: layout header tidak rusak (tanpa geser, Keluar >= 44 px)",
        bool(m) and not m["geser"] and m["keluarTinggi"] >= 44,
        tinggi=m["keluarTinggi"] if m else 0,
        geser=m["geser"] if m else None,
    )
    catat("6. Intl tidak tersedia: tidak ada galat konsol", not galat, galat=galat[:5])


def skenario_zona_waktu(browser, mudir: dict) -> None:
    """Zona perangkat New York tidak boleh menggeser tanggal Asia/Jakarta."""
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 900}, timezone_id="America/New_York"
    )
    page = ctx.new_page()
    try:
        pasang_jam(page, "2026-12-03T18:00:00Z")  # WIB = 4 Des 01.00 -> 24 Jumadal Akhir
        login(page, mudir)
        h = ukur_header(page)
        catat(
            "zona perangkat America/New_York: header tetap memakai Asia/Jakarta (24 Jumadal Akhir)",
            bool(h) and "24 Jumadal Akhir 1448 H" in h["teks"],
            teks=h["teks"] if h else None,
        )
    finally:
        ctx.close()


def main() -> int:
    import signal

    signal.alarm(1500)  # pengawas: blok finally tetap memulihkan data
    fp_awal = db_fingerprint.rekam()
    _progres(f"sidik jari awal terekam ({len([k for k in fp_awal if not k.startswith('_')])} tabel)")

    global SNAPSHOT
    SNAPSHOT = rekam()
    FOTO.mkdir(parents=True, exist_ok=True)

    galat: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.set_default_timeout(30000)
        page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
        try:
            mudir = akun("Mudir")
            pengampu = akun("Ustadzah Mudarrisah 1")
            skenario_pengingat(page, mudir, pengampu)

            # Header untuk SEMUA role (tanggal 23 Jumadal Akhir 1448 H).
            for nama in (
                "Mudir",
                "Admin",
                "Ust. Masul Al Quran 1",
                "Ust. Masul Wasilah",
                "Ust. Masul Ghayah",
                "Ust. Fulan 1",
                "Ustadzah Mudarrisah 1",
            ):
                pasang_jam(page, JAM_TERTINGGAL)
                login(page, akun(nama))
                catat_header(page, nama)
                page.screenshot(path=str(FOTO / f"header-{nama.replace(' ', '_')}.png"))

            skenario_intl(page, mudir)
            skenario_zona_waktu(browser, mudir)
        finally:
            browser.close()
            pulihkan(SNAPSHOT)
            _progres("data uji dipulihkan")

    catat("konsol browser bersih (tanpa galat)", not galat, galat=galat[:5])
    fp_akhir = db_fingerprint.rekam()
    beda = db_fingerprint.banding(fp_awal, fp_akhir)
    catat("sidik jari QA tetap SAMA", not beda, selisih=beda)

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
