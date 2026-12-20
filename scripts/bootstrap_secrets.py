"""Create persistent local development secrets without committing them."""
import os
from pathlib import Path
import secrets

directory = Path("/run/catalog-secrets")
directory.mkdir(parents=True, exist_ok=True)
video_directory = Path("/data/videos")
if video_directory.is_dir():
    os.chown(video_directory, 10001, 10001)
production = os.getenv("ENV", "development") == "production"
if production and not os.getenv("ADMIN_EMAIL", "").strip():
    raise SystemExit("ADMIN_EMAIL must be supplied in production")

for filename, variable in (("db_password", "POSTGRES_PASSWORD"), ("jwt_key", "SECRET_KEY"),
                           ("admin_password", "ADMIN_PASSWORD"), ("student_password", "DEMO_STUDENT_PASSWORD")):
    path = directory / filename
    supplied = os.getenv(variable, "")
    if production and variable in {"POSTGRES_PASSWORD", "SECRET_KEY", "ADMIN_PASSWORD"} and not supplied:
        raise SystemExit(f"{variable} must be supplied in production")
    if not path.exists():
        value = supplied or secrets.token_hex(32)
        path.write_text(value, encoding="utf-8")
        path.chmod(0o444)
    elif supplied and path.read_text(encoding="utf-8") != supplied:
        raise SystemExit(f"{variable} differs from the value already stored in the secrets volume")
