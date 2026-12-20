#!/bin/sh
set -eu
read_secret() { cat "/run/catalog-secrets/$1"; }
export SECRET_KEY="$(read_secret jwt_key)"
export ADMIN_PASSWORD="$(read_secret admin_password)"
export DEMO_STUDENT_PASSWORD="$(read_secret student_password)"
if [ -z "${DATABASE_URL:-}" ]; then
  export DATABASE_URL="$(python -c 'import os, pathlib, urllib.parse; q=lambda v: urllib.parse.quote(v, safe=""); p=pathlib.Path("/run/catalog-secrets/db_password").read_text(); print("postgresql+psycopg://"+q(os.environ["POSTGRES_USER"])+":"+q(p)+"@db/"+q(os.environ["POSTGRES_DB"]))')"
fi
alembic upgrade head
python bootstrap.py
python seed_demo.py
exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
