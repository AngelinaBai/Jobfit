"""Merge hosted JobFit data into local PostgreSQL without deleting local records.

Run with the project's Python environment. Credentials are read from .env and
never printed. Each run first creates and restores fresh backups of both DBs.
The hosted connection is read-only; no changes are sent back to the website.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import sys

from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from jobfit.db import build_engine, normalize_database_url
from jobfit.models import Application, Job, JobSource, ScanRun


def values(row, excluded):
    return {column.name: getattr(row, column.name)
            for column in row.__table__.columns if column.name not in excluded}


def utc(value):
    if value is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def merge_snapshot(remote: Session, local: Session) -> dict:
    """Caller owns both transactions. IDs are remapped through natural keys.

    Never delete local records. Newer local application edits win; equal-time
    differences are reported as conflicts. The source database must be read-only.
    """
    report = {name: {"inserted": 0, "updated": 0} for name in
              ("job_sources", "jobs", "applications", "scan_runs")}
    report["application_conflicts"] = []
    source_map = {}
    sources = {(s.source_type, s.source_identifier): s for s in
               local.scalars(select(JobSource).with_for_update())}
    for source in remote.scalars(select(JobSource)):
        key = (source.source_type, source.source_identifier)
        existing = sources.get(key)
        data = values(source, {"id"})
        if existing is None:
            existing = JobSource(**data)
            local.add(existing)
            local.flush()
            sources[key] = existing
            report["job_sources"]["inserted"] += 1
        else:
            # Keep local source settings and the most recent scan date.
            if utc(source.last_scanned_at) > utc(existing.last_scanned_at):
                existing.last_scanned_at = source.last_scanned_at
                report["job_sources"]["updated"] += 1
        source_map[source.id] = existing.id

    job_map = {}
    jobs = {(j.source_id, j.external_job_id): j for j in
            local.scalars(select(Job).with_for_update())}
    for job in remote.scalars(select(Job)):
        source_id = source_map[job.source_id]
        key = (source_id, job.external_job_id)
        existing = jobs.get(key)
        data = values(job, {"id", "source_id"})
        if existing is None:
            existing = Job(source_id=source_id, **data)
            local.add(existing)
            local.flush()
            jobs[key] = existing
            report["jobs"]["inserted"] += 1
        else:
            # Preserve local dismissal choices and newer listing information.
            data["dismissed"] = existing.dismissed or job.dismissed
            if utc(job.last_seen_at) >= utc(existing.last_seen_at):
                changed = False
                for field, value in data.items():
                    if getattr(existing, field) != value:
                        setattr(existing, field, value)
                        changed = True
                report["jobs"]["updated"] += int(changed)
        job_map[job.id] = existing.id

    apps = {a.job_id: a for a in local.scalars(select(Application).with_for_update())}
    for application in remote.scalars(select(Application)):
        job_id = job_map[application.job_id]
        existing = apps.get(job_id)
        data = values(application, {"id", "job_id"})
        if existing is None:
            existing = Application(job_id=job_id, **data)
            local.add(existing)
            apps[job_id] = existing
            report["applications"]["inserted"] += 1
        else:
            differs = any((utc(getattr(existing, field)) != utc(value))
                          if field.endswith('_at') else getattr(existing, field) != value
                          for field, value in data.items())
            if differs and utc(application.updated_at) > utc(existing.updated_at):
                for field, value in data.items():
                    setattr(existing, field, value)
                report["applications"]["updated"] += 1
            elif differs:
                report["application_conflicts"].append({
                    "cloud_application_id": application.id,
                    "local_application_id": existing.id,
                    "reason": "Preserved local application with equal or newer timestamp",
                })

    scans = {(s.source_id, utc(s.started_at)): s for s in
             local.scalars(select(ScanRun).with_for_update())}
    for scan in remote.scalars(select(ScanRun)):
        source_id = source_map[scan.source_id]
        key = (source_id, utc(scan.started_at))
        existing = scans.get(key)
        data = values(scan, {"id", "source_id"})
        if existing is None:
            existing = ScanRun(source_id=source_id, **data)
            local.add(existing)
            scans[key] = existing
            report["scan_runs"]["inserted"] += 1
        elif scan.completed_at and not existing.completed_at:
            for field, value in data.items():
                setattr(existing, field, value)
            report["scan_runs"]["updated"] += 1
    local.flush()
    return report


def main():
    from backup_databases import backup, configuration, remove_verification_databases
    cfg = configuration()
    destination = make_url(normalize_database_url(cfg["DATABASE_URL"]))
    if destination.host not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Refusing to synchronize into a non-local database")
    backup_dir = backup()
    remote_engine = build_engine(cfg["CLOUD_DATABASE_URL"])
    local_engine = build_engine(cfg["DATABASE_URL"])
    try:
        with Session(remote_engine) as remote, Session(local_engine) as local:
            with remote.begin(), local.begin():
                remote.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
                remote.execute(text("SET LOCAL search_path TO public"))
                local.execute(text("SET LOCAL search_path TO public"))
                local.execute(text("SET LOCAL lock_timeout = '30s'"))
                local.execute(text("SET LOCAL statement_timeout = '120s'"))
                if not local.scalar(text("SELECT pg_try_advisory_xact_lock(74398102)")):
                    raise RuntimeError("Another local sync is running")
                before = {cls.__tablename__: len(local.scalars(select(cls.id)).all())
                          for cls in (JobSource, Job, Application, ScanRun)}
                source_counts = {cls.__tablename__: len(remote.scalars(select(cls.id)).all())
                                 for cls in (JobSource, Job, Application, ScanRun)}
                result = merge_snapshot(remote, local)
                after = {cls.__tablename__: len(local.scalars(select(cls.id)).all())
                         for cls in (JobSource, Job, Application, ScanRun)}
                for table, count in before.items():
                    if after[table] < count or after[table] < source_counts[table]:
                        raise RuntimeError("Sync verification failed; rolling back")
                result.update(source_counts=source_counts, local_before=before, local_after=after)
        (backup_dir / "sync-report.json").write_text(json.dumps(result, indent=2) + "\n")
        if not result["application_conflicts"]:
            try:
                remove_verification_databases(backup_dir)
            except Exception:
                result["cleanup_warning"] = "Sync succeeded; some temporary verification databases remain"
                (backup_dir / "sync-report.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
    finally:
        remote_engine.dispose()
        local_engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # SQL driver errors can contain connection details or private row data.
        print(f"Sync failed ({type(exc).__name__}); private error details suppressed.", file=sys.stderr)
        sys.exit(1)
