"""Prepares an empty Neon database: the limited app user, then the tables.

Run `neon env pull` first, then from backend/:  uv run python scripts/neon_setup.py
It writes the two connection strings to backend/.env.neon, which Git ignores.
No password is printed.
"""

import os
import secrets
import subprocess
import sys
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parents[1]
PULLED = BACKEND.parent / ".env.local"
OUTPUT = BACKEND / ".env.neon"
APP_USER = "khaatirly_app"


def read_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)
    return {key.strip(): value.strip().strip("\"'") for key, value in pairs}


def main() -> None:
    owner = read_env(PULLED).get("DATABASE_URL_UNPOOLED")
    if not owner:
        raise SystemExit("No DATABASE_URL_UNPOOLED in .env.local. Run: neon env pull")
    owner_url = make_url(owner).set(drivername="postgresql+psycopg")
    saved = read_env(OUTPUT).get("DATABASE_URL")

    with psycopg.connect(owner) as db:
        exists = db.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (APP_USER,)).fetchone()
        if exists and not saved and "--new-password" not in sys.argv:
            raise SystemExit(
                f"{APP_USER} already exists but its password is not saved here. "
                "Run again with --new-password to set a new one."
            )
        if not exists or not saved:
            password = secrets.token_urlsafe(32)
            verb = "ALTER" if exists else "CREATE"
            db.execute(
                sql.SQL(verb + " ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(APP_USER), sql.Literal(password)
                )
            )
            app_url = owner_url.set(username=APP_USER, password=password)
            saved = app_url.render_as_string(hide_password=False)

    owner_text = owner_url.render_as_string(hide_password=False)
    OUTPUT.write_text(f"DATABASE_URL={saved}\nMIGRATION_DATABASE_URL={owner_text}\n")
    print(f"App user ready. Connection strings saved in {OUTPUT.name}")

    env = {**os.environ, "DATABASE_URL": saved, "MIGRATION_DATABASE_URL": owner_text}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True
    )
    print("Tables are up to date")


if __name__ == "__main__":
    main()
