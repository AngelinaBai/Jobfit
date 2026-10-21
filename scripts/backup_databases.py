"""Create timestamped, verified database backups without replacing live data."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
CONTAINER = "jobfit-postgres-1"


def configuration():
    entries = (line.split("=", 1) for line in (ROOT / ".env").read_text().splitlines()
               if "=" in line and not line.lstrip().startswith("#"))
    return {key.strip(): value.strip().strip("\"'") for key, value in entries}


def dburl(value):
    return value.replace("postgresql+psycopg://", "postgresql://")


def run(args, **kwargs):
    result = subprocess.run(args, stderr=subprocess.PIPE, timeout=600, **kwargs)
    if result.returncode:
        raise RuntimeError("Backup command failed; private command output suppressed")
    return result


def counts(connection, tables):
    return {table: connection.execute(
        sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier("public", table))
    ).fetchone()[0] for table in tables}


def backup():
    os.umask(0o077)
    cfg = configuration()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "archives" / "backups" / stamp
    output.mkdir(parents=True)
    report = {"created_utc": stamp, "databases": {}}

    for label, key in (("local", "DATABASE_URL"), ("neon", "CLOUD_DATABASE_URL")):
        url = dburl(cfg[key])
        dump = output / f"{label}.dump"
        with psycopg.connect(url, connect_timeout=20) as connection:
            connection.execute("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY")
            tables = [row[0] for row in connection.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
            )]
            source_counts = counts(connection, tables)
            snapshot = connection.execute("SELECT pg_export_snapshot()").fetchone()[0]
            command = (["docker", "exec", "-i", CONTAINER] if label == "local"
                       else ["docker", "run", "--rm", "-i", "postgres:18"])
            with dump.open("wb") as destination:
                # Send credentials through stdin, not command arguments or logs.
                run(command + ["sh", "-c",
                    'IFS= read -r dburl; exec pg_dump --dbname="$dburl" '
                    '--format=custom --snapshot="$1"', "sh", snapshot],
                    input=(url + "\n").encode(), stdout=destination)

        verification_db = f"jobfit_{label}_backup_{stamp.lower()}"
        run(["docker", "exec", CONTAINER, "createdb", "-U", "jobfit", verification_db],
            stdout=subprocess.PIPE)
        local_url = dburl(cfg["DATABASE_URL"])
        password = unquote(urlsplit(local_url).password or "")
        run(["docker", "run", "--rm", "-i", "--network", f"container:{CONTAINER}",
             "postgres:18", "sh", "-c",
             'IFS= read -r PGPASSWORD; export PGPASSWORD; '
             'exec pg_restore -h 127.0.0.1 -U jobfit --exit-on-error '
             '--no-owner --no-acl -d "$1"', "sh", verification_db],
            input=password.encode() + b"\n" + dump.read_bytes(), stdout=subprocess.PIPE)
        with psycopg.connect(local_url, dbname=verification_db, connect_timeout=20) as connection:
            restored_counts = counts(connection, tables)
        if source_counts != restored_counts:
            raise RuntimeError("Backup counts differ")
        report["databases"][label] = {
            "source_counts": source_counts,
            "restored_counts": restored_counts,
            "verified_database": verification_db,
            "restored_database_retained": True,
            "file": dump.name,
            "sha256": hashlib.sha256(dump.read_bytes()).hexdigest(),
        }
        (output / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
        print(label, json.dumps(report["databases"][label]), flush=True)
    print("BACKUP_DIRECTORY", output, flush=True)
    return output


def remove_verification_databases(output):
    """Remove only scratch restores from this successful run; keep every dump."""
    path = output / "verification.json"
    report = json.loads(path.read_text())
    for label, data in report["databases"].items():
        expected = f"jobfit_{label}_backup_{output.name.lower()}"
        if data["verified_database"] != expected:
            raise RuntimeError("Refusing to remove an unexpected verification database")
        run(["docker", "exec", CONTAINER, "dropdb", "-U", "jobfit", expected],
            stdout=subprocess.PIPE)
        data["restored_database_retained"] = False
        path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    try:
        backup()
    except Exception as exc:
        print(f"Backup failed ({type(exc).__name__}); private details suppressed.", file=sys.stderr)
        sys.exit(1)
