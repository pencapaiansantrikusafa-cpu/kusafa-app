"""E2E T7c [3/3]: Input Wasilah/Ghayah (capaian + target bulan depan) dan halaman Target.

Database lokal = produksi (satu Supabase). Uji ini MENULIS lewat tampilan, lalu
memulihkan PERSIS di blok finally (pulihkan_data) dan membandingkan sidik jari
(db_fingerprint). Hanya baris milik uji yang dibuat/diubah.

Yang diperiksa:
  1. Halaman Input siap < 1,5 detik (butir dicari di server, bukan dimuat semua).
  2. Pengampu menyimpan gabungan (capaian + target) -> tersalin ke semua anggota.
  3. Capaian mapel tanpa target DITOLAK dan capaian tidak tersimpan.
  4. Koreksi capaian tanpa mengisi ulang target DITERIMA; target tidak bertambah.
  5. Target di bawah capaian: peringatan + centang; tanpa centang DITOLAK.
  6. Masul menolak target dengan alasan wajib; lalu "Setujui semua" untuk sisanya.
  7. Lintas domain: Masul Ghayah dialihkan dari /target/wasilah.
  8. Level 6: "Tuntas, belum ada pelajaran lanjutan" di Input, Capaian, Target.
  9. Tab & URL di 1280 px dan 360 px; tidak ada geser samping di 360 px.
 10. Tangkapan layar HP + desktop.
 11. Notifikasi target per role (T7c [3c]): target "diajukan" tampil untuk Masul
     domainnya/Mudir/Admin (jumlah & daftar = database), "belum punya target"
     semantik baru, "Tuntas, menunggu keputusan Masul", Level 6 tidak dihitung,
     target DUMMY ditandai, role lain tidak melihat, hilang setelah "Setujui semua".
      Tangkapan layar notifikasi HP + desktop di qa-output/t7c3/ (bukti sengaja di-commit
      disimpan di docs/qa/t7c3/).

Pakai:
  npm run build
  python3 scripts/qa/serve_dist.py qa 4173 &
  BASE_URL=http://localhost:4173 .venv-qa/bin/python scripts/qa/test_t7c3_e2e.py
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
# Pengaman bersama (T8a, 3 Des 2026): skrip yang menulis menolak produksi.
env_db.guard_target('test_t7c3_e2e.py', menulis=True)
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
import datetime as dt
import json
import os
import pathlib
import re
import signal
import statistics
import sys
import time

import psycopg
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE_URL", "http://localhost:4173")
HASIL = pathlib.Path(os.environ.get("HASIL", "qa-output/t7c3_e2e.json"))
FOTO = pathlib.Path(os.environ.get("FOTO", "qa-output/t7c3"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

import sys  # noqa: E402

import db_fingerprint  # noqa: E402
import pulihkan_data  # noqa: E402

LULUS = 0
GAGAL: list[str] = []
RINCIAN: list[dict] = []


def _progres(teks: str) -> None:
    """Log progres ke stderr (tanpa buffer) supaya langkah macet terlihat saat uji panjang."""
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


USERS = list(csv.DictReader(env_db.users_csv_untuk_target().open(encoding="utf-8")))


def akun_nama(nama: str) -> dict:
    for u in USERS:
        if u["full_name"] == nama:
            return u
    raise SystemExit(f"akun {nama} tidak ada di users.csv")


def akun_role(role: str) -> dict:
    for u in USERS:
        if u["role"] == role:
            return u
    raise SystemExit(f"akun role {role} tidak ada")


def login(page, a: dict) -> None:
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


def pilih(page, id_tombol: str, cari: str, nama_opsi: str | None = None) -> str:
    _progres(f"  pilih {id_tombol}: klik")
    page.click(f"#{id_tombol}")
    _progres(f"  pilih {id_tombol}: tunggu kotak cari")
    page.wait_for_selector('input[type="search"]:visible', timeout=20000)
    kotak = page.locator('input[type="search"]:visible').first
    kotak.fill(cari)
    _progres(f"  pilih {id_tombol}: cari='{cari}' diisi")
    page.wait_for_timeout(900)
    _progres(f"  pilih {id_tombol}: ambil opsi")
    if nama_opsi:
        opsi = page.get_by_role("option", name=re.compile(nama_opsi)).first
    else:
        opsi = page.get_by_role("option").first
    label = opsi.inner_text().strip().split("\n")[0]
    opsi.click()
    _progres(f"  pilih {id_tombol}: opsi '{label}' diklik")
    page.wait_for_timeout(400)
    return label


def alert_teks(page) -> list[str]:
    return [t.strip() for t in page.locator('[role="alert"]').all_inner_texts() if t.strip()]


def main() -> int:  # noqa: C901
    FOTO.mkdir(parents=True, exist_ok=True)
    db = psycopg.connect(env_db.ambil_env(env_local(), "DATABASE_URL"), autocommit=True, connect_timeout=30)
    c = db.cursor()

    def satu(q: str, a: tuple = ()):
        c.execute(q, a)
        return c.fetchone()[0]

    def hitung(q: str, a: tuple = ()) -> int:
        c.execute(q, a)
        return int(c.fetchone()[0])

    hal_id = satu("select id from public.halaqahs where domain='wasilah' and code='Level Dasar A'")
    hal6_id = satu("select id from public.halaqahs where domain='wasilah' and code='Level 6'")
    bulan6 = satu("select id from public.hijri_months where month_no=6")
    bulan7 = satu("select id from public.hijri_months where month_no=7")
    nama6 = satu("select name from public.hijri_months where id=%s", (bulan6,))
    nama7 = satu("select name from public.hijri_months where id=%s", (bulan7,))

    def label_bulan(bid: str) -> str:
        """Label penuh dropdown bulan (format sama dengan src/lib/bulan.ts / 000045)."""
        return satu(
            """select case when month_no = 0 then 'Data Awal (TA ' || hijri_year || ')'
                    else name || ' ' || case when month_no between 1 and 3 then hijri_year
                         when month_no >= 4 then hijri_year + 1 else hijri_year end
                         || ' H (TA ' || hijri_year || ')' end
               from public.v_months_ordered where id=%s""",
            (bid,),
        )

    # T8a [2a-5]: label sekarang memuat tahun. Pilih opsi lewat LABEL PENUH yang
    # di-anchor (^...$), bukan sub-string nama bulan, supaya pilihan yang salah
    # (mis. bulan yang sama di tahun ajaran lain) tidak bisa lolos diam-diam.
    label6 = label_bulan(bulan6)
    label7 = label_bulan(bulan7)
    c.execute("select subject_id, name from public.halaqah_mapel_aktif(%s,%s)", (hal_id, bulan6))
    mapel = c.fetchall()
    sid0, nama_mapel0 = mapel[0]
    sid1, nama_mapel1 = mapel[1]
    anggota = hitung(
        "select count(*) from public.halaqah_members where halaqah_id=%s and left_on is null",
        (hal_id,),
    )
    pengampu_nama = satu(
        """select p.full_name from public.halaqah_teachers ht
           join public.profiles p on p.id=ht.profile_id
           where ht.halaqah_id=%s
           group by p.full_name
           order by count(*) desc limit 1""",
        (hal_id,),
    )
    akun_pengampu = akun_nama(pengampu_nama)
    akun_masul_w = akun_role("masul_wasilah")
    akun_masul_g = akun_role("masul_ghayah")
    akun_mudir = akun_role("mudir")

    MARKER = "UJI-T7C3-" + dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    asli = pulihkan_data.rekam(db)
    fp_awal = db_fingerprint.rekam()

    def item_id_1(subject: str) -> str:
        return satu(
            """select ci.id from public.curriculum_items ci join public.books b on b.id=ci.book_id
               where b.subject_id=%s and ci.is_active and b.is_active
               order by b.sort_order, b.stage_order, ci.seq limit 1""",
            (subject,),
        )

    def item_id_2(subject: str) -> str:
        return satu(
            """select ci.id from public.curriculum_items ci join public.books b on b.id=ci.book_id
               where b.subject_id=%s and ci.is_active and b.is_active
               order by b.sort_order, b.stage_order, ci.seq offset 1 limit 1""",
            (subject,),
        )

    def pe(subject: str) -> int:
        return hitung(
            "select count(*) from public.progress_entries where halaqah_id=%s and subject_id=%s and month_id=%s",
            (hal_id, subject, bulan6),
        )

    def target_live(subject: str) -> list[tuple]:
        c.execute(
            """select status, target_item_id, note from public.targets
               where halaqah_id=%s and subject_id=%s and effective_month_id=%s
               order by created_at, id""",
            (hal_id, subject, bulan7),
        )
        return c.fetchall()

    # ---------- Pembantu notifikasi target (T7c [3c]) ----------
    def angka(teks: str, pola: str):
        """Ambil angka pertama yang cocok pola (regex) dari teks kotak notifikasi."""
        m = re.search(pola, teks)
        return int(m.group(1)) if m else None

    def ekspektasi(domain: str, bulan_pilih: str) -> dict:
        """Angka yang SEHARUSNYA tampil di notifikasi target, dihitung langsung dari database
        (cermin `target_belum_domain` tanpa RLS — uji hak lihat lewat tampilan, bukan di sini)."""
        depan = satu("select public.bulan_berikutnya(%s)", (bulan_pilih,))
        menunggu = hitung(
            "select count(*) from public.targets where domain=%s and status='diajukan'", (domain,)
        )
        dummy = hitung(
            """select count(*) from public.targets t join public.v_months_ordered m on m.id=t.effective_month_id
               where t.domain=%s and t.status='disetujui' and coalesce(t.note,'') like 'DUMMY%%'
                 and m.ord <= (select ord from public.v_months_ordered where id=%s)""",
            (domain, bulan_pilih),
        )
        c.execute(
            """with baris as (
                 select h.id, mp.subject_id,
                        public.mapel_tuntas(h.id, mp.subject_id, %s) as tuntas
                 from public.halaqahs h
                 cross join lateral public.halaqah_mapel_aktif(h.id, %s) mp
                 where h.domain=%s and h.is_active)
               select count(*) filter (where not tuntas and not exists (
                          select 1 from public.targets t
                          where t.halaqah_id=baris.id and t.subject_id=baris.subject_id
                            and t.effective_month_id=%s and t.status in ('diajukan','disetujui'))),
                      count(*) filter (where tuntas)
               from baris""",
            (bulan_pilih, bulan_pilih, domain, depan),
        )
        total_tanpa, tuntas = c.fetchone()
        level6 = hitung(
            "select count(*) from public.halaqahs where domain=%s and is_active "
            "and public.halaqah_tanpa_mapel(id)",
            (domain,),
        )
        nama_depan = satu(
            """select case when month_no = 0 then 'Data Awal (TA ' || hijri_year || ')'
                    else name || ' ' || case when month_no between 1 and 3 then hijri_year
                         when month_no >= 4 then hijri_year + 1 else hijri_year end
                         || ' H (TA ' || hijri_year || ')' end
               from public.v_months_ordered where id=%s""", (depan,)
        )
        return dict(menunggu=menunggu, dummy=dummy, total_tanpa=total_tanpa,
                    tuntas=tuntas, level6=level6, nama_depan=nama_depan)

    def halaman_baru() -> "object":
        """Halaman BARU (konteks segar) untuk satu pemeriksaan notifikasi.

        Sesi lama menggantung di 13b: satu `page` dipakai berulang untuk ±15 login/navigasi,
        lalu panggilan Playwright berikutnya tidak pernah dikembalikan Chrome (renderer tetap
        hidup, event loop Playwright diam menunggu respons). Probe membuktikan halaman SEGAR
        menjalankan urutan yang sama tanpa masalah. Karena itu tiap peran notifikasi memakai
        halaman barunya sendiri, dan halaman lama ditutup (mencegah tumpukan konteks).
        """
        pg = browser.new_page(viewport={"width": 1280, "height": 1100})
        pg.set_default_timeout(30000)
        pg.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
        pg.on("response", lambda r: gagal_http.append(f"{r.status} {r.url[:180]}") if r.status >= 400 else None)
        return pg

    def tunggu_notifikasi_selesai(p, batas_ms: int = 20000) -> None:
        """Tunggu kotak notifikasi selesai diperiksa (subjudul 'Memeriksa...' hilang).

        Digunakan SATU panggilan `wait_for_function` (dijalankan di driver, dipantau di halaman),
        BUKAN polling `inner_text` berulang. Polling banyak panggilan Playwright beruntun terbukti
        memicu penggantungan driver<->Chrome pada sesi panjang; satu panggilan menunggu jauh lebih
        aman. Bila batas habis, lewati (pemeriksaan isi kotak tetap dilakukan di bawah)."""
        try:
            p.wait_for_function(
                "() => !document.body || !document.body.innerText.includes('Memeriksa...')",
                timeout=batas_ms,
            )
        except Exception:
            pass

    def buka_target_wasilah(p, a: dict, nama_bulan: str) -> str | None:
        """Login sebagai `a`, buka /input/wasilah, pilih bulan, tunggu kotak target memuat bulan itu.

        Menunggu kotak yang tepat memperlihatkan 'Belum punya target untuk <bulan berikutnya>' dengan
        SATU `locator.wait_for` (driver yang memantau), lalu SATU `inner_text`. Tidak ada loop
        polling supaya paparan penggantungan driver kecil."""
        login(p, a)
        _progres(f"login {a.get('email','')} selesai, buka /input/wasilah")
        p.goto(f"{BASE}/input/wasilah", wait_until="load")
        _progres("  goto selesai")
        # T7c[3c] temuan 25-vs-24: tunggu form (dropdown bulan) TERPASANG dulu. Dahulu
        # count() diperiksa segera setelah `load`; bila React belum me-mount halaman,
        # pilihan bulan DILEWATI diam-diam, kotak memakai bulan default (7) dan menghitung
        # "belum" untuk bulan 8 (25), tak cocok dengan cermin bulan 6 → depan bulan 7 (24).
        p.wait_for_selector("#input-wasilah-bulan", timeout=30000)
        _progres("  dropdown bulan terpasang")
        tunggu_notifikasi_selesai(p)
        _progres("  tunggu notifikasi selesai")
        if p.locator("#input-wasilah-bulan").count():
            pilih(p, "input-wasilah-bulan", nama_bulan, "^" + re.escape(nama_bulan) + "$")
        _progres("  pilih bulan selesai")
        # T7e: kotak "data belum lengkap" kini accordion TERTUTUP secara default. Buka dulu
        # supaya isi kotak (bagian Target Ilmu Wasilah) ter-render dan bisa diperiksa.
        try:
            tombol_kotak = p.locator("section button[aria-expanded]").first
            if tombol_kotak.count() and tombol_kotak.get_attribute("aria-expanded") == "false":
                tombol_kotak.click()
                p.wait_for_selector("#kotak-belum-lengkap-isi", timeout=20000)
        except Exception:
            pass
        tunggu_notifikasi_selesai(p)
        _progres("  kotak dibuka, tunggu notifikasi selesai")
        depan_label = satu(
            """select case when month_no = 0 then 'Data Awal (TA ' || hijri_year || ')'
                    else name || ' ' || case when month_no between 1 and 3 then hijri_year
                         when month_no >= 4 then hijri_year + 1 else hijri_year end
                         || ' H (TA ' || hijri_year || ')' end
               from public.v_months_ordered
               where id = (select public.bulan_berikutnya(%s))""",
            (bulan6,),
        )
        _progres(f"  depan_label={depan_label}; tunggu kotak (wait_for)")
        try:
            p.locator(
                "div.bg-sky-50",
                has_text=f"Belum punya target untuk {depan_label}",
            ).first.wait_for(timeout=20000)
        except Exception:
            pass
        kotak = p.locator("div.bg-sky-50", has_text="Target Ilmu Wasilah")
        return kotak.first.inner_text() if kotak.count() else None

    # Pengawas keras (perintah Mudir 28 Nov 2026): bila ada langkah menggantung, SIGALRM
    # melempar galat sehingga blok finally (pemulihan data) tetap jalan. Default 20 menit;
    # bisa diubah lewat env BATAS_UJI_S.
    def _pengawas(_sig, _frame):
        raise TimeoutError(f"uji melebihi batas waktu keras ({os.environ.get('BATAS_UJI_S', '1200')} s)")

    signal.signal(signal.SIGALRM, _pengawas)
    signal.alarm(int(os.environ.get("BATAS_UJI_S", "1200")))

    # Diagnostik menggantung (28 Nov 2026): bila ada panggilan Playwright yang tidak kembali,
    # cetak jejak tumpukan Python ke stderr tiap DUMP_TBI_S detik TANPA mematikan proses, agar
    # panggilan yang macet terlihat persis di log.
    import faulthandler
    faulthandler.dump_traceback_later(int(os.environ.get("DUMP_TBI_S", "120")), repeat=True)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, executable_path=CHROME)
            page = browser.new_page(viewport={"width": 1280, "height": 1100})
            page.set_default_timeout(30000)
            galat: list[str] = []
            gagal_http: list[str] = []
            page.on("console", lambda m: galat.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r: gagal_http.append(f"{r.status} {r.url[:180]}") if r.status >= 400 else None)

            # ---------------- 1-6. Pengampu mengisi Input ----------------
            login(page, akun_pengampu)
            page.goto(f"{BASE}/input/wasilah", wait_until="load")
            page.get_by_role("button", name="Simpan capaian & target").wait_for(timeout=60000)
            # Ukur 5 putaran (pemanasan cold-start tidak dihitung); laporan = median + maksimum.
            sampel_waktu: list[float] = []
            for _ in range(5):
                t0 = time.perf_counter()
                page.goto(f"{BASE}/input/wasilah", wait_until="load")
                page.get_by_role("button", name="Simpan capaian & target").wait_for(timeout=60000)
                sampel_waktu.append(round(time.perf_counter() - t0, 3))
            median = statistics.median(sampel_waktu)
            catat(
                "1. Halaman Input siap: median 5 putaran < 1,5 detik",
                median < 1.5,
                median=round(median, 3),
                maks=round(max(sampel_waktu), 3),
                sampel=sampel_waktu,
            )

            pilih(page, "input-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(page, "input-wasilah-bulan", label6, "^" + re.escape(label6) + "$")
            page.wait_for_timeout(1200)
            jml_awal0 = pe(sid0)

            # 2. Simpan gabungan mapel 0 (capaian 1 + target 2).
            pilih(page, f"wasilah-{sid0}", "1")
            pilih(page, f"target-{sid0}", "2")
            page.screenshot(path=str(FOTO / "desktop_input_terisi.png"), full_page=True)
            page.get_by_role("button", name="Simpan capaian & target").click()
            batas = time.time() + 90
            while time.time() < batas and pe(sid0) == jml_awal0:
                page.wait_for_timeout(500)
            live0 = target_live(sid0)
            catat(
                "2. Simpan gabungan: capaian tersalin ke semua anggota + target dibuat",
                pe(sid0) == anggota and len(live0) == 1 and live0[0][0] == "diajukan",
                baris=pe(sid0), anggota=anggota, target=live0,
            )

            # 3. Capaian mapel 1 tanpa target -> DITOLAK, capaian tidak tersimpan.
            jml_awal1 = pe(sid1)
            pilih(page, f"wasilah-{sid1}", "1")
            page.get_by_role("button", name="Simpan capaian & target").click()
            page.wait_for_timeout(2500)
            teks = " ".join(alert_teks(page))
            catat(
                "3. Capaian tanpa target DITOLAK dan capaian tidak tersimpan",
                "Target bulan depan belum diisi" in teks and pe(sid1) == jml_awal1,
                pesan=teks[:200], baris=pe(sid1),
            )

            # 4. Koreksi capaian mapel 0 tanpa mengisi ulang target.
            # Muat ulang dulu supaya pilihan mapel 1 yang gagal di langkah 3 tidak ikut terkirim.
            page.reload(wait_until="load")
            page.get_by_role("button", name="Simpan capaian & target").wait_for(timeout=60000)
            pilih(page, "input-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(page, "input-wasilah-bulan", label6, "^" + re.escape(label6) + "$")
            page.wait_for_timeout(1500)
            n_target0 = len(target_live(sid0))
            item_sebelum4 = satu(
                "select item_id from public.progress_entries where halaqah_id=%s and subject_id=%s and month_id=%s limit 1",
                (hal_id, sid0, bulan6),
            )
            pilih(page, f"wasilah-{sid0}", "2")
            page.get_by_role("button", name="Simpan capaian & target").click()
            page.wait_for_timeout(2500)
            item_baru = satu(
                "select item_id from public.progress_entries where halaqah_id=%s and subject_id=%s and month_id=%s limit 1",
                (hal_id, sid0, bulan6),
            )
            catat(
                "4. Koreksi capaian tanpa isi ulang target DITERIMA; target tidak bertambah",
                len(target_live(sid0)) == n_target0
                and str(item_baru) != str(item_sebelum4),
                target=target_live(sid0), item=item_baru,
            )

            # 5. Target di bawah capaian: peringatan + centang; tanpa centang ditolak.
            target_sebelum5 = next(x[1] for x in target_live(sid0) if x[0] in ("diajukan", "disetujui"))
            pilih(page, f"wasilah-{sid0}", "2")
            pilih(page, f"target-{sid0}", "1")
            page.wait_for_timeout(900)
            ada_peringatan = page.get_by_text("Target di bawah capaian bulan ini", exact=False).count() > 0
            page.get_by_role("button", name="Simpan capaian & target").click()
            page.wait_for_timeout(2500)
            teks = " ".join(alert_teks(page))
            catat(
                "5a. Peringatan target di bawah capaian tampil",
                ada_peringatan,
                pesan=teks[:200],
            )
            catat(
                "5b. Tanpa centang konfirmasi: DITOLAK",
                "bawah capaian" in teks,
                pesan=teks[:200],
            )
            page.get_by_label(re.compile("Saya tahu target bulan depan di bawah capaian")).check()
            page.get_by_role("button", name="Simpan capaian & target").click()
            page.wait_for_timeout(2500)
            live0 = target_live(sid0)
            catat(
                "5c. Dengan centang: DITERIMA; target diganti (satu target hidup)",
                sum(1 for x in live0 if x[0] in ("diajukan", "disetujui")) == 1
                and any(x[0] == "dibatalkan" for x in live0)
                and str(next(x[1] for x in live0 if x[0] in ("diajukan", "disetujui"))) != str(target_sebelum5),
                target=live0,
            )

            # 6. Simpan mapel 1 (capaian + target) untuk diuji penolakan Masul.
            pilih(page, f"wasilah-{sid1}", "1")
            pilih(page, f"target-{sid1}", "1")
            page.get_by_role("button", name="Simpan capaian & target").click()
            page.wait_for_timeout(2500)
            live1 = target_live(sid1)
            catat(
                "6. Pengampu menyimpan mapel kedua (capaian + target)",
                pe(sid1) == anggota and len(live1) == 1 and live1[0][0] == "diajukan",
                baris=pe(sid1), target=live1,
            )
            page.screenshot(path=str(FOTO / "desktop_input_tersimpan.png"), full_page=True)

            # ---------------- 6b. Pengampu TIDAK punya tombol Setujui/Tolak di /target ----------------
            page.goto(f"{BASE}/target/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            pilih(page, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(page, "target-filter-bulan-wasilah-bulan", label7, "^" + re.escape(label7) + "$")
            page.wait_for_timeout(1500)
            body6b = page.locator("body").inner_text()
            catat(
                "6b. Pengampu tidak punya tombol Setujui/Tolak di /target",
                "Setujui semua" not in body6b
                and page.get_by_role("button", name=re.compile("^Setujui$")).count() == 0
                and page.get_by_role("button", name="Tolak").count() == 0,
                ada_setujui_semua="Setujui semua" in body6b,
            )

            # ---------------- 7. Masul Wasilah: tolak + setujui semua ----------------
            login(page, akun_masul_w)
            page.goto(f"{BASE}/target/wasilah", wait_until="load")
            page.wait_for_selector("table", timeout=60000)
            pilih(page, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(page, "target-filter-bulan-wasilah-bulan", label7, "^" + re.escape(label7) + "$")
            page.wait_for_timeout(1800)

            headers = page.locator("thead th").all_inner_texts()
            kolom = {t.strip().lower(): i for i, t in enumerate(headers) if t.strip()}
            idx1 = kolom.get(nama_mapel1.lower())
            if idx1 is None:
                raise AssertionError(f"kolom {nama_mapel1} tidak ada: {headers}")
            sel1 = page.locator("tbody tr").first.locator("td").nth(max(0, idx1 - 1))
            sel1.get_by_role("button", name="Tolak").click()
            page.fill("#alasan-tolak", "UJI-T7C3 alasan penolakan")
            page.get_by_role("button", name="Tolak target").click()
            page.wait_for_timeout(2000)
            ditolak = satu(
                """select alasan_tolak from public.targets
                   where halaqah_id=%s and subject_id=%s and effective_month_id=%s and status='ditolak'
                   order by created_at desc limit 1""",
                (hal_id, sid1, bulan7),
            )
            catat(
                "7. Masul menolak target dengan alasan wajib (tersimpan)",
                ditolak == "UJI-T7C3 alasan penolakan",
                alasan=ditolak,
            )

            page.screenshot(path=str(FOTO / "desktop_target.png"), full_page=True)
            page.get_by_role("button", name="Setujui semua target halaqah ini").first.click()
            page.wait_for_timeout(2500)
            sisa = target_live(sid0)
            catat(
                "8. Setujui semua target halaqah ini: target menunggu menjadi disetujui",
                sum(1 for x in sisa if x[0] == "diajukan") == 0
                and sum(1 for x in sisa if x[0] == "disetujui") == 1,
                target=sisa,
            )

            # ---------------- 8b. Alasan tolak tampil ke pengaju di /target ----------------
            login(page, akun_pengampu)
            page.goto(f"{BASE}/target/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            pilih(page, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(page, "target-filter-bulan-wasilah-bulan", label7, "^" + re.escape(label7) + "$")
            page.wait_for_timeout(1500)
            teks8b = page.locator("body").inner_text()
            catat(
                "8b. Alasan penolakan tampil ke pengaju di /target",
                "UJI-T7C3 alasan penolakan" in teks8b,
            )

            # ---------------- 8c-8d. Bulan lewat/terkunci: setujui butuh konfirmasi Mudir/Admin ----------------
            # Target sementara (baris uji) berlaku BULAN 6 (lewat), status diajukan; kunci bulan 6
            # sementara agar jalur konfirmasi pasti terpicu. Semua dikembalikan di finally.
            item8c = item_id_1(sid0)
            pid8c = satu("select id from public.profiles where full_name=%s", (pengampu_nama,))
            c.execute(
                """insert into public.targets (domain, subject_id, halaqah_id, effective_month_id,
                       amount_period, target_item_id, status, proposed_by, note)
                   values ('wasilah', %s, %s, %s, 'bulanan', %s, 'diajukan', %s, %s)
                   returning id""",
                (sid0, hal_id, bulan6, item8c, pid8c, MARKER + " uji bulan lewat"),
            )
            id8c = c.fetchone()[0]
            try:
                c.execute(
                    "update public.month_domain_settings set is_locked=true "
                    "where month_id=%s and domain='wasilah'",
                    (bulan6,),
                )
                # Masul Wasilah (bukan akses penuh): DIBLOKIR, tidak ada dialog, target tetap diajukan.
                login(page, akun_masul_w)
                page.goto(f"{BASE}/target/wasilah", wait_until="load")
                page.wait_for_timeout(1200)
                pilih(page, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
                pilih(page, "target-filter-bulan-wasilah-bulan", label6, "^" + re.escape(label6) + "$")
                page.wait_for_timeout(1500)
                page.get_by_role("button", name="Setujui semua target halaqah ini").first.click()
                page.wait_for_timeout(1500)
                teks8c = page.locator("body").inner_text()
                status8c = satu("select status from public.targets where id=%s", (id8c,))
                catat(
                    "8c. Bulan terkunci: Masul diblokir (butuh Mudir/Admin), target tetap diajukan",
                    "Hanya Mudir atau Admin" in teks8c and status8c == "diajukan",
                    status=status8c, potongan=teks8c[:120],
                )
                # Mudir: dialog konfirmasi eksplisit -> disetujui.
                login(page, akun_mudir)
                page.goto(f"{BASE}/target/wasilah", wait_until="load")
                page.wait_for_timeout(1200)
                pilih(page, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
                pilih(page, "target-filter-bulan-wasilah-bulan", label6, "^" + re.escape(label6) + "$")
                page.wait_for_timeout(1500)
                page.once("dialog", lambda d: d.accept())
                page.get_by_role("button", name="Setujui semua target halaqah ini").first.click()
                page.wait_for_timeout(2500)
                status8d = satu("select status from public.targets where id=%s", (id8c,))
                catat(
                    "8d. Bulan terkunci: Mudir konfirmasi eksplisit -> target disetujui",
                    status8d == "disetujui",
                    status=status8d,
                )
            finally:
                c.execute(
                    "update public.month_domain_settings set is_locked=false "
                    "where month_id=%s and domain='wasilah'",
                    (bulan6,),
                )

            # ---------------- 9. Lintas domain ----------------
            login(page, akun_masul_g)
            page.goto(f"{BASE}/target/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            catat(
                "9. Masul Ghayah dialihkan dari /target/wasilah",
                page.url.rstrip("/").endswith("/target/ghayah"),
                url=page.url,
            )

            # ---------------- 10. Level 6 di Input, Capaian, Target ----------------
            login(page, akun_masul_w)
            page.goto(f"{BASE}/input/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            pilih(page, "input-halaqah-wasilah", "Level 6", r"Level 6")
            page.wait_for_timeout(1500)
            teks_input = page.locator("body").inner_text()
            catat(
                "10a. Level 6 di Input: 'Tuntas, belum ada pelajaran lanjutan'",
                "Tuntas, belum ada pelajaran lanjutan" in teks_input,
            )

            page.goto(f"{BASE}/capaian/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            pilih(page, "halaqah-wasilah", "Level 6", r"Level 6")
            page.wait_for_timeout(1500)
            catat(
                "10b. Level 6 di Capaian: pesan tuntas tampil",
                "Tuntas, belum ada pelajaran lanjutan" in page.locator("body").inner_text(),
            )

            page.goto(f"{BASE}/target/wasilah", wait_until="load")
            page.wait_for_timeout(1200)
            pilih(page, "target-filter-halaqah-wasilah", "Level 6", r"Level 6")
            pilih(page, "target-filter-bulan-wasilah-bulan", label7, "^" + re.escape(label7) + "$")
            page.wait_for_timeout(1500)
            catat(
                "10c. Level 6 di Target: pesan tuntas tampil",
                "Tuntas, belum ada pelajaran lanjutan" in page.locator("body").inner_text(),
            )

            # ---------------- 11. 360 px & 1280 px ----------------
            # Pakai Mudir: Masul hanya punya satu domain sehingga tab tidak ditampilkan.
            login(page, akun_role("mudir"))
            for lebar, nama_foto in ((1280, "desktop"), (360, "mobile")):
                page.set_viewport_size({"width": lebar, "height": 800})
                page.goto(f"{BASE}/target/wasilah", wait_until="load")
                page.wait_for_timeout(1800)
                tab_aktif = page.locator('[role="tab"][aria-selected="true"]').inner_text().strip()
                tanpa_geser = page.evaluate(
                    "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                catat(
                    f"11. {lebar} px: tab aktif Ilmu Wasilah + URL + tanpa geser samping",
                    "wasilah" in page.url and "Wasilah" in tab_aktif and tanpa_geser,
                    url=page.url, tab=tab_aktif, tanpa_geser=tanpa_geser,
                )
                page.screenshot(path=str(FOTO / f"{nama_foto}_target_360.png" if lebar == 360 else FOTO / "desktop_target_1280.png"), full_page=True)

                page.goto(f"{BASE}/capaian/wasilah", wait_until="load")
                page.wait_for_timeout(1500)
                tanpa_geser_c = page.evaluate(
                    "() => document.documentElement.scrollWidth <= window.innerWidth + 1"
                )
                catat(
                    f"12. {lebar} px: Capaian Wasilah tanpa geser samping",
                    tanpa_geser_c,
                    url=page.url,
                )
                page.screenshot(
                    path=str(FOTO / ("mobile_capaian_360.png" if lebar == 360 else "desktop_capaian_1280.png")),
                    full_page=True,
                )

            # ---------------- 13. Notifikasi target per role (T7c [3c]) ----------------
            # Kondisi uji sementara: SATU target Level Dasar A (mapel pertama) status "diajukan"
            # untuk bulan 7, diajukan pengampu — dibuat uji ini, dipulihkan PERSIS di finally.
            # Notifikasi di /input/wasilah (bulan dipilih = bulan 6, "bulan berikutnya" = bulan 7)
            # wajib menampilkan jumlah & daftar sesuai database untuk Masul Wasilah, Mudir, Admin,
            # dan TIDAK tampil untuk role di luar haknya.
            pid_notif = satu("select id from public.profiles where full_name=%s", (pengampu_nama,))
            c.execute(
                """insert into public.targets (domain, subject_id, halaqah_id, effective_month_id,
                       amount_period, target_item_id, status, proposed_by, note)
                   values ('wasilah', %s, %s, %s, 'bulanan', %s, 'diajukan', %s, %s)
                   returning id""",
                (sid0, hal_id, bulan7, item_id_1(sid0), pid_notif, MARKER + " notifikasi"),
            )
            id_notif = c.fetchone()[0]
            eks = ekspektasi("wasilah", bulan6)
            catat(
                "13a. Kondisi uji notifikasi: 1 target diajukan terbaca dari database",
                eks["menunggu"] >= 1, eks=eks,
            )

            # Bagian notifikasi (13b-13i) memakai HALAMAN BARU per peran (lihat `halaman_baru`).
            # Catatan penyebab sesi lama menggantung di 13b: `page.wait_for_timeout` di dalam loop
            # tunggu kotak tidak punya batas waktu dan bisa menggantung selamanya bila koneksi
            # driver<->Chrome tersendat. Loop itu kini memakai `time.sleep` (murni Python).
            # Menutup/membuka browser di tengah sesi TIDAK dipakai (sempat membuat driver macet).

            def periksa_notifikasi(label_uji, akun_x, boleh_lihat: bool, nama_foto: str | None = None):
                """Buka /input/wasilah (bulan 6) sebagai akun, bandingkan jumlah notifikasi dengan DB.
                boleh_lihat=False berarti role ini TIDAK boleh melihat kotak Target Ilmu Wasilah.
                Setiap peran memakai HALAMAN BARU (lihat `halaman_baru`) supaya tidak terkena
                penggantungan Playwright akibat memakai satu halaman berulang-ulang."""
                _progres(f"{label_uji}: mulai (boleh_lihat={boleh_lihat})")
                p = halaman_baru()
                try:
                    if not boleh_lihat:
                        # Jalur cepat: role tanpa hak tidak perlu menunggu kotak yang tak akan muncul.
                        login(p, akun_x)
                        p.goto(f"{BASE}/input/wasilah", wait_until="load")
                        tunggu_notifikasi_selesai(p)
                        p.wait_for_timeout(500)
                        ada = p.locator("div.bg-sky-50", has_text="Target Ilmu Wasilah").count() > 0
                        catat(label_uji, not ada, ada_kotak=ada, url=p.url)
                        return
                    teks = buka_target_wasilah(p, akun_x, label6)
                    if teks is None:
                        catat(label_uji, False, alasan="kotak Target Ilmu Wasilah tidak tampil")
                        return
                    tampil = dict(
                        menunggu=angka(teks, r"(\d+)\s*menunggu persetujuan"),
                        dummy=angka(teks, r"(\d+)\s*target DUMMY"),
                        tanpa=angka(teks, r"(\d+)\s*belum punya target"),
                        level6=angka(teks, r"(\d+)\s*tuntas \(tanpa mapel\)"),
                    )
                    ok = (
                        tampil["menunggu"] == eks["menunggu"]
                        and tampil["dummy"] == eks["dummy"]
                        and tampil["tanpa"] == eks["total_tanpa"]
                        and tampil["level6"] == eks["level6"]
                        and f"Belum punya target untuk {eks['nama_depan']}" in teks
                        and "Level Dasar A" in teks
                    )
                    catat(label_uji, ok, tampil=tampil, eks=eks)
                    if nama_foto:
                        p.screenshot(path=str(FOTO / f"desktop_{nama_foto}.png"), full_page=True)
                        p.set_viewport_size({"width": 360, "height": 800})
                        p.wait_for_timeout(600)
                        p.screenshot(path=str(FOTO / f"mobile_{nama_foto}.png"), full_page=True)
                        p.set_viewport_size({"width": 1280, "height": 1100})
                finally:
                    p.close()

            periksa_notifikasi(
                "13b. Masul Wasilah: jumlah & daftar notifikasi target sesuai database (HP+desktop)",
                akun_masul_w, True, "notif_masul_wasilah",
            )
            periksa_notifikasi(
                "13c. Mudir: jumlah & daftar notifikasi target sesuai database (HP+desktop)",
                akun_mudir, True, "notif_mudir",
            )
            periksa_notifikasi(
                "13d. Admin: jumlah & daftar notifikasi target sesuai database (HP+desktop)",
                akun_role("admin"), True, "notif_admin",
            )
            periksa_notifikasi(
                "13e. Mudarris/ah tidak melihat notifikasi target Wasilah",
                akun_role("mudarris"), False,
            )
            periksa_notifikasi(
                "13f. Masul Al Quran tidak melihat notifikasi target Wasilah",
                akun_role("masul_alquran"), False,
            )
            periksa_notifikasi(
                "13g. Musyrif/ah tidak melihat notifikasi target Wasilah",
                akun_role("musyrif"), False,
            )

            # 13h. "Tuntas, menunggu keputusan Masul": buat mapel pertama Level Dasar A TUNTAS
            # sementara (capaian bulan 6 = butir terakhir), lalu pulihkan PERSIS.
            c.execute(
                "select student_id, item_id from public.progress_entries "
                "where halaqah_id=%s and subject_id=%s and month_id=%s order by student_id",
                (hal_id, sid0, bulan6),
            )
            lama_tuntas = c.fetchall()
            c.execute(
                "update public.progress_entries set item_id=%s "
                "where halaqah_id=%s and subject_id=%s and month_id=%s",
                (satu("select public.mapel_butir_terakhir(%s)", (sid0,)), hal_id, sid0, bulan6),
            )
            try:
                hp = halaman_baru()
                teks_tuntas = buka_target_wasilah(hp, akun_masul_w, label6)
                catat(
                    "13h. Masul Wasilah: 'Tuntas, menunggu keputusan Masul' tampil untuk mapel tuntas",
                    teks_tuntas is not None
                    and "Tuntas, menunggu keputusan Masul" in teks_tuntas
                    and "Level Dasar A" in teks_tuntas
                    and angka(teks_tuntas, r"(\d+)\s*belum punya target") == eks["total_tanpa"],
                    potongan=(teks_tuntas or "")[:220],
                )
                hp.screenshot(path=str(FOTO / "desktop_notif_tuntas_1280.png"), full_page=True)
                hp.close()
            finally:
                for st, it in lama_tuntas:
                    c.execute(
                        "update public.progress_entries set item_id=%s where student_id=%s "
                        "and halaqah_id=%s and subject_id=%s and month_id=%s",
                        (it, st, hal_id, sid0, bulan6),
                    )

            # 13i. "Setujui semua" (Masul, /target bulan 7) -> notifikasi kembali 0 menunggu.
            hp = halaman_baru()
            login(hp, akun_masul_w)
            hp.goto(f"{BASE}/target/wasilah", wait_until="load")
            hp.wait_for_timeout(1200)
            pilih(hp, "target-filter-halaqah-wasilah", "Level Dasar A", r"Level Dasar A")
            pilih(hp, "target-filter-bulan-wasilah-bulan", label7, "^" + re.escape(label7) + "$")
            hp.wait_for_timeout(1500)
            hp.get_by_role("button", name="Setujui semua target halaqah ini").first.click()
            hp.wait_for_timeout(2500)
            status_notif = satu("select status from public.targets where id=%s", (id_notif,))
            teks_setelah = buka_target_wasilah(hp, akun_masul_w, label6)
            hp.close()
            catat(
                "13i. Setelah 'Setujui semua': target disetujui & notifikasi 0 menunggu",
                status_notif == "disetujui"
                and teks_setelah is not None
                and angka(teks_setelah, r"(\d+)\s*menunggu persetujuan") == 0,
                status=status_notif,
                menunggu=angka(teks_setelah or "", r"(\d+)\s*menunggu persetujuan"),
            )

            galat_nyata = [g for g in galat if "Failed to load resource" not in g]
            catat(
                "13. Konsol bersih (galat 400 = penolakan server yang memang diuji)",
                not galat_nyata and len(gagal_http) == 2,
                galat=galat[:5], http=gagal_http[:6], lain=galat_nyata[:3],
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
        catat("14. Data dipulihkan PERSIS (pulihkan_data) + sidik jari SAMA",
              sama, beda=beda, selisih=selisih)
        HASIL.parent.mkdir(parents=True, exist_ok=True)
        HASIL.write_text(
            json.dumps({"marker": MARKER, "lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                       ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        print(f"[setelah pemulihan] {LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
        for g in GAGAL:
            print("GAGAL:", g)

    HASIL.parent.mkdir(parents=True, exist_ok=True)
    HASIL.write_text(
        json.dumps({"marker": MARKER, "lulus": LULUS, "gagal": GAGAL, "rincian": RINCIAN},
                   ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"{LULUS} LULUS, {len(GAGAL)} gagal | Laporan: {HASIL}")
    for g in GAGAL:
        print("GAGAL:", g)
    return 0 if not GAGAL else 1


if __name__ == "__main__":
    raise SystemExit(main())
