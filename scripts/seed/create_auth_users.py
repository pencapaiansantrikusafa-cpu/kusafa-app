#!/usr/bin/env python3
"""
Membuat akun dummy di Supabase Auth dari scripts/seed/output/users.csv (hasil build_seed.py).
Hanya memakai pustaka standar Python.

Pemakaian:
    isi SUPABASE_URL dan SUPABASE_SERVICE_ROLE_KEY di .env.local (rahasia: JANGAN di-commit, JANGAN ada di frontend), lalu:
    python scripts/seed/create_auth_users.py

Akun asli sekolah dibuat manual lewat dashboard Supabase atau fitur kelola pengguna, bukan lewat skrip ini.
"""
import argparse, csv, json, os, sys, urllib.error, urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "db")))
import env_db   # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    env_db.add_arg(ap)   # --env qa|prod (bawaan prod)
    a = ap.parse_args()
    # Membuat akun dummy = MENULIS ke Auth -> hanya QA.
    env_db.tolak_prod(a.env, "create_auth_users.py")
    env_db.cocok_target(a.env, "create_auth_users.py")
    env = a.env
    url = env_db.supabase_url(env)
    key = env_db.service_role_key(env)
    if not url or not key:
        sys.exit(f"Isi URL dan service-role key QA dulu di .env.qa.local (lingkungan {env}).")
    path = env_db.users_csv(env)
    if not os.path.exists(path):
        sys.exit(f"{path.name} belum ada (butir 0b). Salin dari users.csv atau minta Mudir "
                 f"membuatnya. Format kolom: email,full_name,role,password.")

    made = skipped = 0
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            body = json.dumps({"email": row["email"], "password": row["password"], "email_confirm": True,
                               "user_metadata": {"full_name": row["full_name"]}}).encode()
            req = urllib.request.Request(url + "/auth/v1/admin/users", data=body, method="POST",
                                         headers={"apikey": key, "Authorization": "Bearer " + key,
                                                  "Content-Type": "application/json"})
            try:
                urllib.request.urlopen(req)
                made += 1
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="ignore")
                if e.code in (409, 422) and ("already" in msg or "registered" in msg or "exists" in msg):
                    skipped += 1
                else:
                    sys.exit(f"Gagal membuat {row['email']}: HTTP {e.code} {msg[:200]}")
    print(f"[{env}] Selesai. Dibuat: {made}, sudah ada: {skipped}. "
          f"Lanjut: jalankan supabase/seed/02_school_data.sql ke {env}.")


if __name__ == "__main__":
    main()
