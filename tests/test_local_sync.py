from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from jobfit.models import Application, Base, Job, JobSource, ScanRun

spec = importlib.util.spec_from_file_location(
    'sync_from_cloud', Path(__file__).resolve().parents[1] / 'scripts' / 'sync_from_cloud.py'
)
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)
NOW = datetime(2026, 10, 8, tzinfo=timezone.utc)


def database():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    return Session(engine, expire_on_commit=False)


def seed(session, company='Cloud', notes='Hosted notes', updated=NOW):
    source = JobSource(company_name=company, source_type='greenhouse',
                       source_identifier=company.lower(), enabled=True)
    session.add(source)
    session.flush()
    job = Job(source_id=source.id, external_job_id='posting-1', title='Software Engineer',
              company=company, description='Description', job_url=f'https://example.com/{company}',
              content_hash='a' * 64, status='active', last_seen_at=NOW,
              date_discovered=NOW, dismissed=False)
    session.add(job)
    session.flush()
    app = Application(job_id=job.id, status='interview', notes=notes,
                      resume_version='resume.pdf', applied_at=NOW,
                      created_at=NOW, updated_at=updated)
    scan = ScanRun(source_id=source.id, started_at=NOW, completed_at=NOW,
                   jobs_found=1, new_jobs_added=1, jobs_updated=0,
                   jobs_unchanged=0, status='verified')
    session.add_all([app, scan])
    session.commit()
    return source, job, app


def test_remaps_colliding_ids_preserves_local_records_and_is_idempotent():
    with database() as remote, database() as local:
        seed(remote)
        _, original_job, original_app = seed(local, 'Local', notes='Keep me')
        report = sync.merge_snapshot(remote, local)
        local.commit()
        assert report['applications']['inserted'] == 1
        cloud_job = local.scalar(select(Job).where(Job.company == 'Cloud'))
        assert cloud_job.id != original_job.id
        imported = local.scalar(select(Application).where(Application.job_id == cloud_job.id))
        assert imported.notes == 'Hosted notes'
        assert imported.resume_version == 'resume.pdf'
        assert imported.status == 'interview'
        assert original_app.notes == 'Keep me'
        second = sync.merge_snapshot(remote, local)
        assert all(second[t]['inserted'] == 0 for t in ('job_sources', 'jobs', 'applications', 'scan_runs'))
        assert second['application_conflicts'] == []
        assert len(local.scalars(select(Application)).all()) == 2
        assert len(remote.scalars(select(Application)).all()) == 1


def test_propagates_newer_hosted_application_fields():
    with database() as remote, database() as local:
        seed(remote, notes='New status', updated=NOW + timedelta(days=1))
        _, _, local_app = seed(local, notes='Old status')
        report = sync.merge_snapshot(remote, local)
        assert report['applications']['updated'] == 1
        assert local_app.notes == 'New status'


def test_preserves_newer_or_equal_timestamp_local_edits():
    for delta in (timedelta(), timedelta(days=1)):
        with database() as remote, database() as local:
            seed(remote)
            _, _, local_app = seed(local, notes='Local edit', updated=NOW + delta)
            report = sync.merge_snapshot(remote, local)
            assert local_app.notes == 'Local edit'
            assert len(report['application_conflicts']) == 1


def test_keeps_local_dismissals_and_source_settings():
    with database() as remote, database() as local:
        seed(remote)
        source, job, _ = seed(local)
        source.enabled = False
        job.dismissed = True
        local.commit()
        sync.merge_snapshot(remote, local)
        assert not source.enabled
        assert job.dismissed


def test_merge_can_be_rolled_back_atomically():
    with database() as remote, database() as local:
        seed(remote)
        sync.merge_snapshot(remote, local)
        local.rollback()
        assert local.scalars(select(JobSource)).all() == []
        assert local.scalars(select(Application)).all() == []
