import sys as _sys, pathlib as _pl
_here = _pl.Path(__file__).resolve().parent
_sys.path.insert(0, str(_here))
_sys.path.insert(0, str(_here.parent / "db"))
import env_db  # noqa: E402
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
#!/usr/bin/env python3
"""Server statis kecil untuk menguji hasil build `dist/` (SPA: semua rute -> index.html)."""
import http.server
import os
import socketserver
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# `serve_dist.py qa` -> dist-qa (T7g-B butir 1); bawaan -> dist (produksi).
DIST = "dist-qa" if (len(sys.argv) > 1 and sys.argv[1] == "qa") else "dist"
ROOT = os.path.join(ROOT, DIST)
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 4173


class Handler(http.server.SimpleHTTPRequestHandler):
    # Akar penyebab E2E [3c] menggantung (28 Nov 2026): server tunggal (TCPServer) melayani
    # SATU koneksi pada satu waktu. Chrome membuka soket preconnect tanpa langsung
    # mengirim permintaan; server menunggu baris permintaan selamanya di readline()
    # dan SEMUA permintaan lain kelaparan -> page.goto tidak pernah selesai.
    # Solusi: thread per koneksi (ThreadingMixIn) + batas waktu soket, sehingga
    # koneksi yang diam tidak menahan yang lain.
    timeout = 30  # detik; soket ditutup bila diam selama ini

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def do_GET(self):
        jalur = self.translate_path(self.path)
        if not os.path.exists(jalur) or os.path.isdir(jalur):
            if "." not in os.path.basename(self.path):
                self.path = "/index.html"
        return super().do_GET()

    def log_message(self, *a):
        pass

    def handle_one_request(self):
        # Browser yang menutup koneksi lebih awal (navigasi cepat, render putus) memicu
        # BrokenPipeError/ConnectionResetError. Itu normal untuk server uji; jangan kotori log.
        # Socket timeout (lihat Handler.timeout) memunculkan TimeoutError pada koneksi yang
        # diam; itu juga normal (klien membuka soket tapi belum mengirim permintaan).
        try:
            super().handle_one_request()
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            self.close_connection = True


socketserver.TCPServer.allow_reuse_address = True


class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True

    # Koneksi yang ditutup browser saat server masih menulis (mis. flush di finish())
    # memunculkan BrokenPipeError/ConnectionResetError. Abaikan, jangan cetak traceback.
    def handle_error(self, request, client_address):
        import sys as _sys
        exc = _sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, TimeoutError)):
            return
        super().handle_error(request, client_address)


with Server(("127.0.0.1", PORT), Handler) as httpd:
    print(f"Serving {ROOT} on http://127.0.0.1:{PORT}")
    httpd.serve_forever()