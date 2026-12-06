from dataclasses import replace
from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import func, select

from jobfit.models import Job
from jobfit.services.ranking import posting_freshness

NOW = datetime(2026, 12, 6, 12, tzinfo=UTC)


@pytest.mark.parametrize('age,group', [
    (timedelta(hours=24), 0),
    (timedelta(hours=24, microseconds=1), 1),
    (timedelta(days=3), 1),
    (timedelta(days=3, microseconds=1), 2),
    (timedelta(days=7), 2),
    (timedelta(days=7, microseconds=1), 3),
    (timedelta(seconds=-1), 4),
])
def test_exact_posting_age_boundaries(age, group):
    assert posting_freshness(Job(date_posted=NOW-age), now=NOW)[0] == group


def test_missing_dates_are_not_presented_as_new_postings():
    assert posting_freshness(Job(date_posted=None, date_discovered=NOW), now=NOW) == (
        4, 'Posting date unavailable')
    assert posting_freshness(Job(date_posted=(NOW-timedelta(hours=2)).replace(tzinfo=None)), now=NOW)[0] == 0


@pytest.fixture
def web(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'sqlite+pysqlite:///:memory:')
    monkeypatch.setenv('PUBLIC_MODE', 'false')
    spec = importlib.util.spec_from_file_location(
        'jobfit_freshness_test', Path(__file__).parents[1]/'src/jobfit/web.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW if tz else NOW.replace(tzinfo=None)
    monkeypatch.setattr(module, 'datetime', Clock)
    yield module
    module.engine.dispose()


def add_jobs(web, specs):
    with web.SessionFactory() as s:
        source = web.JobSource(company_name='Example', source_type='greenhouse',
                               source_identifier='example', enabled=True)
        s.add(source)
        s.flush()
        for name, posted, discovered in specs:
            s.add(web.Job(source_id=source.id, external_job_id=name,
                          title=f'Software Engineer New Grad {name}', company='Example',
                          location='New York', description='Python SQL software engineer. Bachelor degree.',
                          job_url=f'https://example.com/jobs/{name}', content_hash=name.zfill(64),
                          date_posted=posted, date_discovered=discovered, last_seen_at=NOW,
                          status='active', dismissed=False))
        s.commit()


def feed(web, **overrides):
    args=dict(query='', location='', sponsorship='any', region='all', eligibility='all',
              min_score=0, status='all', limit=50, sort_mode='today',
              keyword_scope='title', career_track='all', opportunity_type='new-grad')
    return web._get_dashboard_jobs(**(args | overrides))


def test_freshness_groups_outrank_fit_and_unknown_dates(web, monkeypatch):
    specs=[('24h', NOW-timedelta(hours=24), NOW-timedelta(days=10)),
           ('3d', NOW-timedelta(days=3), NOW),
           ('7d', NOW-timedelta(days=7), NOW),
           ('older', NOW-timedelta(days=8), NOW),
           ('unknown', None, NOW),
           ('unknown-old', None, NOW-timedelta(days=8))]
    add_jobs(web, specs)
    original=web.score_job
    scores={'24h': 25, '3d': 50, '7d': 75, 'older': 99, 'unknown': 100, 'unknown-old': 100}
    monkeypatch.setattr(web, 'score_job', lambda job: replace(original(job), score=scores[job.external_job_id]))
    assert [r['job'].external_job_id for r in feed(web)] == ['24h', '3d', '7d', 'unknown']
    assert [r['job'].external_job_id for r in feed(web, posted_within=30)] == [
        '24h', '3d', '7d', 'older', 'unknown', 'unknown-old']
    assert feed(web)[-1]['freshness_label'] == 'Posting date unavailable'
    # Explicit fit-score sorting still works.
    assert feed(web, sort_mode='score')[0]['job'].external_job_id == 'unknown'
    with web.SessionFactory() as s:
        assert s.scalar(select(func.count(web.Job.id))) == len(specs)


def test_posting_time_orders_candidates_before_sql_limit(web):
    # Many newly discovered old postings cannot crowd out a fresh posting that
    # was discovered earlier than the bounded candidate window.
    add_jobs(web, [('fresh', NOW-timedelta(hours=1), NOW-timedelta(days=10))] + [
        (f'old-{i}', NOW-timedelta(days=20), NOW-timedelta(seconds=i)) for i in range(600)])
    assert feed(web, posted_within=30, limit=1)[0]['job'].external_job_id == 'fresh'


def test_fit_breaks_ties_within_a_freshness_group(web, monkeypatch):
    add_jobs(web, [('low', NOW-timedelta(hours=1), NOW),
                   ('high', NOW-timedelta(hours=23), NOW)])
    original=web.score_job
    monkeypatch.setattr(web, 'score_job', lambda j: replace(original(j), score=80 if j.external_job_id=='high' else 30))
    assert [r['job'].external_job_id for r in feed(web)] == ['high', 'low']
