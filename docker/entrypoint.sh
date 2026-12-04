#!/bin/sh
# Entrypoint container web: tunggu database, migrasi + seed, lalu jalankan gunicorn.
set -e

if [ -n "$DATABASE_URL" ]; then
  echo "[entrypoint] Menunggu database..."
  python - <<'PY'
import os, sys, time
from sqlalchemy import create_engine, text
from app import normalize_db_url
url = normalize_db_url(os.environ["DATABASE_URL"])
engine = create_engine(url, pool_pre_ping=True)
deadline = time.time() + int(os.environ.get("DB_WAIT_TIMEOUT", "90"))
while True:
    try:
        with engine.connect() as c:
            c.execute(text("SELECT 1"))
        break
    except Exception as e:
        if time.time() > deadline:
            print(f"[entrypoint] Database tidak tersedia: {e}", file=sys.stderr)
            sys.exit(1)
        time.sleep(2)
PY
fi

if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  echo "[entrypoint] Menjalankan migrasi & seed..."
  flask init-db
fi

exec "$@"
