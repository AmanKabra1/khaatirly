"""Sets a new password for an owner on the online (Neon) database.

Run from the backend folder: uv run python scripts/reset_password.py owner@example.com
"""

import getpass
import sys
from pathlib import Path

import psycopg

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.core import security


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Give the owner's email: scripts/reset_password.py you@example.com")
    email = sys.argv[1].strip().lower()
    lines = (BACKEND / ".env.neon").read_text(encoding="utf-8-sig").splitlines()
    url = next(
        line.split("=", 1)[1].strip()
        for line in lines
        if line.startswith("MIGRATION_DATABASE_URL=")
    ).replace("+psycopg", "")

    password = getpass.getpass("New password (10 characters or more): ")
    if len(password) < 10:
        raise SystemExit("Password is too short")
    if password != getpass.getpass("Type it again: "):
        raise SystemExit("The two passwords are not the same")

    with psycopg.connect(url) as db:
        changed = db.execute(
            "update staff set secret_hash = %s where login = %s and role = 'owner'",
            (security.hash_secret(password), email),
        ).rowcount
    print("Password changed" if changed else "No owner has that email")


if __name__ == "__main__":
    main()
