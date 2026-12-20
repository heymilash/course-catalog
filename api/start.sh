#!/bin/sh
set -eu
read_secret() { cat "/run/catalog-secrets/$1"; }
if [ -z "${SECRET_KEY:-}" ] && [ -f /run/catalog-secrets/jwt_key ]; then
  export SECRET_KEY="$(read_secret jwt_key)"
fi
if [ -z "${ADMIN_PASSWORD:-}" ] && [ -f /run/catalog-secrets/admin_password ]; then
  export ADMIN_PASSWORD="$(read_secret admin_password)"
fi
if [ -z "${DEMO_STUDENT_PASSWORD:-}" ] && [ -f /run/catalog-secrets/student_password ]; then
  export DEMO_STUDENT_PASSWORD="$(read_secret student_password)"
fi
if [ -z "${DATABASE_URL:-}" ]; then
  export DATABASE_URL="$(python -c 'import os, pathlib, urllib.parse; q=lambda v: urllib.parse.quote(v, safe=""); p=pathlib.Path("/run/catalog-secrets/db_password").read_text(); print("postgresql+psycopg://"+q(os.environ["POSTGRES_USER"])+":"+q(p)+"@db/"+q(os.environ["POSTGRES_DB"]))')"
fi
alembic upgrade head
python bootstrap.py
python seed_demo.py
python video_backup.py
exec uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
