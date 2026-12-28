#!/usr/bin/env python3
"""Bootstrap and run the Uni-Club dev environment without make or Docker.

Requires a running PostgreSQL server (local or reachable via DATABASE_URL).

Usage:
    python scripts/setup_dev.py                  # full setup, then runserver
    python scripts/setup_dev.py --setup-only     # setup without starting the server
    python scripts/setup_dev.py --skip-install   # reuse existing packages

The configured PostgreSQL database is created if it does not already exist,
then Django migrations are applied before starting the development server.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
ENV_FILE = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"
MANAGE_PY = ROOT / "manage.py"
DEFAULT_DATABASE_URL = "postgres://postgres:postgres@localhost:5432/uni_club"

ENSURE_POSTGRES_DB = """
import sys
from urllib.parse import urlparse
import psycopg
from psycopg import sql

url = sys.argv[1]
parsed = urlparse(url)
dbname = parsed.path.lstrip("/")
admin_url = parsed._replace(path="/postgres").geturl()
try:
    with psycopg.connect(admin_url, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
            if cur.fetchone() is None:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
                print(f"Created PostgreSQL database '{dbname}'")
except psycopg.OperationalError as exc:
    print(f"Could not connect to PostgreSQL at {parsed.hostname}:{parsed.port or 5432}: {exc}", file=sys.stderr)
    print("Start a local PostgreSQL server or set DATABASE_URL to a reachable one.", file=sys.stderr)
    sys.exit(1)
"""


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(cmd, *, env=None, check=True, label=None):
    display = label or " ".join(
        "<inline script>" if "\n" in str(part) else str(part) for part in cmd
    )
    print(f"+ {display}", flush=True)
    return subprocess.run([str(part) for part in cmd], cwd=ROOT, env=env, check=check)


def parse_env_file(path: Path) -> dict[str, str]:
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def ensure_env() -> dict[str, str]:
    if not ENV_FILE.exists():
        lines = ENV_EXAMPLE.read_text(encoding="utf-8").splitlines()
        if not any(line.startswith("DATABASE_URL=") for line in lines):
            lines.append(f"DATABASE_URL={DEFAULT_DATABASE_URL}")
        ENV_FILE.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        print(f"Created {ENV_FILE.name}")
    return parse_env_file(ENV_FILE)


def get_database_url(env_values: dict[str, str]) -> str:
    database_url = os.environ.get("DATABASE_URL") or env_values.get("DATABASE_URL")
    if not database_url:
        database_url = DEFAULT_DATABASE_URL
    if not urlparse(database_url).scheme.startswith("postgres"):
        sys.exit(f"PostgreSQL is required; got DATABASE_URL={database_url!r}")
    return database_url


def ensure_venv(use_venv: bool) -> Path:
    python = venv_python() if use_venv else Path(sys.executable)
    if use_venv and not python.exists():
        run([sys.executable, "-m", "venv", VENV])
    return python


def install_requirements(python: Path, requirements: Path):
    run([python, "-m", "pip", "install", "--upgrade", "pip"])
    run([python, "-m", "pip", "install", "-r", requirements])


def setup_database(python: Path, database_url: str, env: dict[str, str]):
    run(
        [python, "-c", ENSURE_POSTGRES_DB, database_url],
        env=env,
        label=f"{python} -c <ensure-postgres-db>",
    )
    run([python, MANAGE_PY, "migrate"], env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--requirements",
        type=Path,
        default=ROOT / "requirements" / "development.txt",
        help="Requirements file to install",
    )
    parser.add_argument(
        "--settings",
        default="config.settings.development",
        help="Django settings module",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Runserver host")
    parser.add_argument("--port", default="8000", help="Runserver port")
    parser.add_argument("--no-venv", action="store_true", help="Use current Python instead of .venv")
    parser.add_argument("--skip-install", action="store_true", help="Skip pip install")
    parser.add_argument("--setup-only", action="store_true", help="Do not start runserver")
    args = parser.parse_args()

    try:
        env_values = ensure_env()
        database_url = get_database_url(env_values)

        python = ensure_venv(not args.no_venv)
        if not args.skip_install:
            install_requirements(python, args.requirements)

        env = os.environ.copy()
        env["DJANGO_SETTINGS_MODULE"] = args.settings
        env["DATABASE_URL"] = database_url
        setup_database(python, database_url, env)

        if not args.setup_only:
            run([python, MANAGE_PY, "runserver", f"{args.host}:{args.port}"], env=env)
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode or 1)


if __name__ == "__main__":
    main()
